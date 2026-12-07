"""情報源のRSSをまとめて取得し、JSONで出力する(標準ライブラリだけで動く)。

使い方:
  python3 scripts/fetch_feeds.py --since 2026-12-06T20:30 > /tmp/feeds.json
--since より後に公開された記事だけを出す(省略時は過去4日)。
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

JST = timezone(timedelta(hours=9))
UA = "Mozilla/5.0 (compatible; SecDigestBot/1.0; personal study)"

FEEDS = [
    ("サイバーセキュリティ.com", "https://cybersecurity-jp.com/news/feed"),
    ("Security NEXT", "https://www.security-next.com/feed"),
    ("ScanNetSecurity", "https://scan.netsecurity.ne.jp/rss20/index.rdf"),
    ("IPA", "https://www.ipa.go.jp/security/alert-rss.rdf"),
    ("JPCERT/CC", "https://www.jpcert.or.jp/rss/jpcert.rdf"),
    ("窓の杜", "https://forest.watch.impress.co.jp/data/rss/1.0/wf/feed.rdf"),
    ("piyolog", "https://piyolog.hatenadiary.jp/rss"),
    ("JVN", "https://jvn.jp/rss/jvn.rdf"),
]


def text(el):
    return "".join(el.itertext()).strip() if el is not None else ""


def clean(s, n=400):
    s = re.sub(r"<[^>]+>", " ", html.unescape(s or ""))
    s = re.sub(r"\s+", " ", s).strip()
    return s[:n]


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
    """RSS 1.0 / 2.0 / Atom の item(entry) を、名前空間を気にせず取り出す。"""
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


def fetch(name, url, since):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=25) as r:
        root = ET.fromstring(r.read())
    out = []
    for f in items_of(root):
        d = parse_date(f.get("pubDate") or f.get("date") or f.get("published") or f.get("updated") or f.get("issued"))
        link = f.get("link") or f.get("about") or ""
        if not link or (d and d <= since):
            continue
        out.append({
            "source": name,
            "title": clean(f.get("title", ""), 200),
            "url": link.strip(),
            "date": d.isoformat(timespec="minutes") if d else "",
            "summary": clean(f.get("description") or f.get("summary") or f.get("encoded") or f.get("content") or ""),
        })
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", help="この日時(日本時間 YYYY-MM-DDTHH:MM)より後の記事だけ")
    a = ap.parse_args()
    since = datetime.fromisoformat(a.since).replace(tzinfo=JST) if a.since else datetime.now(JST) - timedelta(days=4)
    result = {"since": since.isoformat(timespec="minutes"), "sources": [], "items": []}
    for name, url in FEEDS:
        try:
            got = fetch(name, url, since)
            result["sources"].append({"name": name, "ok": True, "count": len(got)})
            result["items"].extend(got)
        except Exception as e:  # 1つ失敗しても他は続ける
            result["sources"].append({"name": name, "ok": False, "error": str(e)[:200]})
    json.dump(result, sys.stdout, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
