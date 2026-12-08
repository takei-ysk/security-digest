"""タスクの最後に、更新の状態を data/status/build.json に書く(共通の土台)。アプリはこれを読んで「最終更新」を表示する。

使い方: python3 scripts/status.py [--note "新しい記事がありませんでした"]
"""
import argparse
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

JST = timezone(timedelta(hours=9))
DATA = Path(__file__).resolve().parent.parent / "data"

ap = argparse.ArgumentParser()
ap.add_argument("--note", default="")
a = ap.parse_args()

now = datetime.now(JST)
today = now.strftime("%Y-%m-%d")
idx = json.loads((DATA / "index.json").read_text(encoding="utf-8"))
eds = idx.get("editions", [])
latest = eds[0] if eds else None
terms = json.loads((DATA / "terms.json").read_text(encoding="utf-8")) if (DATA / "terms.json").exists() else []
st = {
    "at": now.strftime("%Y-%m-%dT%H:%M"),
    "edition": latest["id"] if latest and latest.get("date") == today else None,
    "items": latest.get("count", 0) if latest and latest.get("date") == today else 0,
    "latest": latest["id"] if latest else None,
    "terms": len(terms),
    "terms_added": sum(1 for t in terms if t.get("added") == today),
    "note": a.note,
}
try:  # prepare.py の結果(候補の数・受信箱の更新時刻)も残す
    st["prepare"] = json.loads(Path("/tmp/prepare_summary.json").read_text(encoding="utf-8"))
except Exception:
    pass
if not st["edition"] and not a.note:
    st["note"] = "今回は新しい号を作りませんでした"
out = DATA / "status" / "build.json"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")
print("status:", json.dumps(st, ensure_ascii=False))
