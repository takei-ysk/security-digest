"""情報源のRSS/Atom/RDFをまとめて取得する(共通の土台。標準ライブラリだけで動く)。
情報源の一覧は scripts/feeds.json に書く(このファイルはアプリごとに書き換えない)。

使い方:
  # GitHub Actions から:受信箱(inbox/feeds.json)に新しい記事を足し、取得の状態を data/status/fetch.json に書く
  python3 scripts/fetch_feeds.py --inbox inbox/feeds.json --status data/status/fetch.json
  # 手元やタスクから直接:--since より後の記事を標準出力へ
  python3 scripts/fetch_feeds.py --since 2026-12-06T20:30 > /tmp/feeds.json
"""
import argparse
import html
import json
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

JST = timezone(timedelta(hours=9))
CONF = json.loads((Path(__file__).resolve().parent / "feeds.json").read_text(encoding="utf-8"))
UA = CONF.get("ua", "Mozilla/5.0 (compatible; PersonalDigestBot/1.0; personal study)")
KEEP_DAYS = CONF.get("keep_days", 5)          # 受信箱に残す日数
MAX_PER_SOURCE = CONF.get("max_per_source", 60)


def now_jst():
    return datetime.now(JST).strftime("%Y-%m-%dT%H:%M")


def text(el):
    return "".join(el.itertext()).strip() if el is not None else ""


def clean(s, n):
    s = re.sub(r"<[^>]+>", " ", html.unescape(s or ""))
    return re.sub(r"\s+", " ", s).strip()[:n]


def norm_url(u):
    """utm_ などの計測用パラメータを外して、同じ記事を同じURLにする。"""
    p = urlsplit(u.strip())
    q = [(k, v) for k, v in parse_qsl(p.query) if not k.lower().startswith(("utm_", "fbclid", "gclid"))]
    return urlunsplit((p.scheme, p.netloc, p.path, urlencode(q), ""))


def parse_date(s):
    s = (s or "").strip()
    if not s:
        return None
    try:
        d = parsedate_to_datetime(s)  # RSS 2.0 (RFC 822)
    except (TypeError, ValueError):
        try:
            d = datetime.fromisoformat(s.replace("Z", "+00:00"))  # RDF / Atom (ISO 8601)
        except ValueError:
            return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=JST)
    return d.astimezone(JST)


def local(tag):
    return tag.rsplit("}", 1)[-1]


def items_of(root):
    for el in root.iter():
        if local(el.tag) in ("item", "entry"):
            f = {}
            for c in el:
                name = local(c.tag)
                if name == "link" and c.get("href"):
                    f.setdefault("link", c.get("href"))
                else:
                    f.setdefault(name, text(c))
            yield f


def fetch(feed, since):
    req = urllib.request.Request(feed["url"], headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=25) as r:
        root = ET.fromstring(r.read())
    out = []
    for f in items_of(root):
        d = parse_date(f.get("pubDate") or f.get("date") or f.get("published") or f.get("updated") or f.get("issued"))
        link = f.get("link") or f.get("about") or ""
        if not link.startswith("http") or (d and d <= since):
            continue
        it = {"source": feed["name"], "title": clean(f.get("title", ""), 200), "url": norm_url(link),
              "date": d.strftime("%Y-%m-%dT%H:%M") if d else "",
              "summary": clean(f.get("description") or f.get("summary") or f.get("encoded") or f.get("content") or "", 220)}
        if feed.get("kind"):
            it["kind"] = feed["kind"]
        if f.get("bookmarkcount", "").isdigit():  # はてなブックマーク数(反響の目安)
            it["hatena"] = int(f["bookmarkcount"])
        out.append(it)
        if len(out) >= MAX_PER_SOURCE:
            break
    return out


def fetch_all(since):
    sources, items = [], []
    for feed in CONF["feeds"]:
        try:
            got = fetch(feed, since)
            sources.append({"name": feed["name"], "ok": True, "count": len(got)})
            items.extend(got)
        except Exception as e:  # 1つ失敗しても他は続ける
            sources.append({"name": feed["name"], "ok": False, "error": str(e)[:160]})
    return sources, items


def to_inbox(inbox_path, status_path):
    p = Path(inbox_path)
    box = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"items": []}
    since = datetime.now(JST) - timedelta(days=KEEP_DAYS)
    sources, got = fetch_all(since)
    at = now_jst()
    by_url = {i["url"]: i for i in box.get("items", [])}
    new = 0
    for it in got:
        old = by_url.get(it["url"])
        if old:
            if "hatena" in it:
                old["hatena"] = it["hatena"]  # 反響は最新の数に更新
        else:
            it["fetched_at"] = at
            by_url[it["url"]] = it
            new += 1
    cut = since.strftime("%Y-%m-%dT%H:%M")
    items = [i for i in by_url.values() if (i.get("date") or i.get("fetched_at", "")) >= cut]
    items.sort(key=lambda i: i.get("date") or i.get("fetched_at", ""), reverse=True)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"updated": at, "items": items}, ensure_ascii=False, indent=0), encoding="utf-8")
    s = Path(status_path)
    s.parent.mkdir(parents=True, exist_ok=True)
    s.write_text(json.dumps({"at": at, "new_items": new, "inbox": len(items), "sources": sources}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"取得 {len(got)} 件(新規 {new})、受信箱 {len(items)} 件、失敗 {[x['name'] for x in sources if not x['ok']]}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", help="この日時(日本時間 YYYY-MM-DDTHH:MM)より後の記事だけ(標準出力モード)")
    ap.add_argument("--inbox", help="受信箱のJSON(GitHub Actions 用)")
    ap.add_argument("--status", default="data/status/fetch.json")
    a = ap.parse_args()
    if a.inbox:
        return to_inbox(a.inbox, a.status)
    since = datetime.fromisoformat(a.since).replace(tzinfo=JST) if a.since else datetime.now(JST) - timedelta(days=4)
    sources, items = fetch_all(since)
    json.dump({"since": since.strftime("%Y-%m-%dT%H:%M"), "sources": sources, "items": items}, sys.stdout, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
