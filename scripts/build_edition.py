"""Claude が書いた下書き(/tmp/draft.json)から号を組み立てる(セキュリティ版)。
計算で決まること(日付・作成時刻・期間・並び順・同じ日の号へのまとめ・index の更新・古い号の削除)はここで行う。

使い方: python3 scripts/build_edition.py /tmp/draft.json
"""
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

JST = timezone(timedelta(hours=9))
DATA = Path(__file__).resolve().parent.parent / "data"
KEEP = 40
FIELDS = ("title", "url", "source", "date", "cats", "importance", "summary", "point", "action", "terms", "detail")


def load(p, d):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return d


def main():
    draft = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    now = datetime.now(JST)
    today = now.strftime("%Y-%m-%d")
    idx = load(DATA / "index.json", {"editions": []})
    eds = [e for e in idx.get("editions", []) if e.get("id") != today]
    prev = load(DATA / "editions" / f"{eds[0]['id']}.json", {}) if eds else {}
    since = prev.get("created_at", "")

    path = DATA / "editions" / f"{today}.json"
    old = load(path, {})
    items, seen = [], set()
    for it in old.get("items", []) + draft.get("items", []):
        if not it.get("url") or it["url"] in seen:
            continue
        seen.add(it["url"])
        o = {k: it[k] for k in FIELDS if k in it}
        if it.get("also") and "も" not in o["source"]:
            o["source"] = f"{o['source']}({'・'.join(it['also'])}も報道)"
        o["date"] = str(o.get("date", today))[:10]
        o["importance"] = max(1, min(5, int(o.get("importance", 3))))
        items.append(o)
    if not items:
        print("記事が0件なので号は作りません(status.py に --note を付けて記録してください)")
        return
    items.sort(key=lambda o: o["date"], reverse=True)
    items.sort(key=lambda o: -o["importance"])  # 重要度の高い順、同じなら新しい順

    ed = {"date": today, "created_at": now.strftime("%Y-%m-%dT%H:%M"),
          "period": f"{since[5:10].replace('-', '/')}〜{today[5:].replace('-', '/')}" if since else today,
          "highlights": draft.get("highlights") or old.get("highlights", []),
          "sources": draft.get("sources") or old.get("sources", []),
          "items": items}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(ed, ensure_ascii=False, indent=1), encoding="utf-8")
    eds.insert(0, {"id": today, "date": today, "count": len(items)})
    for e in eds[KEEP:]:
        (DATA / "editions" / f"{e['id']}.json").unlink(missing_ok=True)
    (DATA / "index.json").write_text(json.dumps({"updated": ed["created_at"], "editions": eds[:KEEP]}, ensure_ascii=False, indent=1), encoding="utf-8")
    cnt = {c: sum(c in o.get("cats", []) for o in items) for c in ("now", "tech", "defense")}
    print(f"{today}号:{len(items)}件(いま {cnt['now']}・技術 {cnt['tech']}・対策 {cnt['defense']})")


if __name__ == "__main__":
    main()
