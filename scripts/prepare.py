"""号を作る前の下ごしらえ(共通の土台):受信箱から「前号より後の、まだ載せていない記事」を取り出す。

使い方: python3 scripts/prepare.py > /tmp/candidates.json
 - 受信箱(inbox/feeds.json)が12時間以上更新されていなければ、自分で fetch_feeds.py を動かして補う
   (タスクの環境から情報源に届かない場合は、受信箱にある分だけで進める)。
 - 出力:since(前号の作成時刻)、inbox_updated、stale、sources(取得の状態)、recent_keywords(直近3号のキーワード)、
   candidates(候補の記事。c1, c2, … の番号付き)
"""
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

JST = timezone(timedelta(hours=9))
ROOT = Path(__file__).resolve().parent.parent
DATA, INBOX = ROOT / "data", ROOT / "inbox" / "feeds.json"
now = datetime.now(JST)
fmt = "%Y-%m-%dT%H:%M"


def load(p, default):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return default


idx = load(DATA / "index.json", {"editions": []})
eds = idx.get("editions", [])[:3]
recent = [load(DATA / "editions" / f"{e['id']}.json", {}) for e in eds]
since = (recent[0].get("created_at") if recent and recent[0].get("created_at") else (now - timedelta(days=3)).strftime(fmt))
used = {i.get("url") for ed in recent for i in ed.get("items", [])}
kw = []
for ed in recent:
    for k in ed.get("keywords", []):
        name = k.get("k") if isinstance(k, dict) else k
        if name and name not in kw:
            kw.append(name)

box = load(INBOX, {"items": []})
upd = box.get("updated", "")
# 受信箱が前号の作成より後に更新されていない、又は3時間以上前なら、自分でも直接取得する(GitHub の予定実行は遅れたり飛ばされたりするため)
stale = (not upd) or upd <= since or datetime.fromisoformat(upd).replace(tzinfo=JST) < now - timedelta(hours=3)
items = box.get("items", [])
sources = load(DATA / "status" / "fetch.json", {}).get("sources", [])
if stale:  # 受信箱が古い → 自分で取りに行く(届かなければ受信箱の分だけ)
    try:
        r = subprocess.run([sys.executable, str(ROOT / "scripts" / "fetch_feeds.py"), "--since", since], capture_output=True, text=True, timeout=300)
        got = json.loads(r.stdout)
        if any(s["ok"] for s in got["sources"]):
            known = {i["url"] for i in items}
            items += [dict(i, fetched_at=now.strftime(fmt)) for i in got["items"] if i["url"] not in known]
            sources = got["sources"]
    except Exception as e:
        print(f"直接の取得に失敗: {e}", file=sys.stderr)

cands = [i for i in items if i.get("url") not in used and max(i.get("date", ""), i.get("fetched_at", "")) > since]
cands.sort(key=lambda i: i.get("date") or i.get("fetched_at", ""), reverse=True)
for n, c in enumerate(cands, 1):
    c["cid"] = f"c{n}"
Path("/tmp/prepare_summary.json").write_text(json.dumps({"candidates": len(cands), "inbox_updated": upd, "stale": stale, "since": since}, ensure_ascii=False), encoding="utf-8")
json.dump({"now": now.strftime(fmt), "since": since, "inbox_updated": upd, "stale": stale, "sources": sources,
           "recent_keywords": kw[:40], "candidates": cands}, sys.stdout, ensure_ascii=False, indent=1)
print(f"候補 {len(cands)} 件(前号 {since} 以降)、受信箱の更新 {upd or 'なし'}{'(古い)' if stale else ''}", file=sys.stderr)
