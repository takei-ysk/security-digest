"""data/ の中身がアプリの読める形になっているかを確かめる。問題があれば終了コード1。

使い方: python3 scripts/validate.py
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "data"
CATS = {"now", "tech", "defense"}
DETAIL_SINCE = "2026-12-19"  # この日以降に作られた号から detail(詳しい解説)を確かめる
READS = {"full", "partial", "none"}
TCATS = {"attack", "proto", "net", "crypto", "vuln", "incident", "ops", "cloud"}
errors = []
BAD = ("<script", "javascript:", "<iframe", "onerror=", "onload=")
# 例外:この変更より前からある用語の説明文(XSS の仕組みとして「<script>」という文字を説明しているだけ。画面では文字として表示される)。
# 文字列が完全に一致するときだけ許す。書き換えたり、新しく同じ文字を入れたりすればエラーになる。
ALLOW = {
    "利用者の入力をHTMLにそのまま出力すると、<script>などがタグとして解釈される。入力が保存されて表示される格納型、URLの値が即座に反映される反射型、ブラウザ上のスクリプトだけで起きるDOMベース型がある。",
}


def err(msg):
    errors.append(msg)


def load(p):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception as e:
        err(f"{p}: JSONとして読めません ({e})")
        return None


idx = load(ROOT / "index.json") or {}
eds = idx.get("editions", [])
if not eds:
    err("index.json: editions が空です")
for e in eds:
    eid = e.get("id")
    p = ROOT / "editions" / f"{eid}.json"
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(eid)):
        err(f"index.json: id の形が不正 {eid}")
    if not p.exists():
        err(f"index.json にある {eid} のファイルがありません")
        continue
    if p.stat().st_size > 400_000:
        err(f"{p.name}: 大きすぎます({p.stat().st_size} bytes)")
    ed = load(p) or {}
    for k in ("date", "created_at", "highlights", "sources", "items"):
        if k not in ed:
            err(f"{p.name}: {k} がありません")
    for i, it in enumerate(ed.get("items", [])):
        for k in ("title", "url", "source", "date", "cats", "importance", "summary"):
            if k not in it:
                err(f"{p.name} items[{i}]: {k} がありません")
        if not str(it.get("url", "")).startswith("https://"):
            err(f"{p.name} items[{i}]: url は https:// で始まる必要があります")
        if not set(it.get("cats", [])) <= CATS or not it.get("cats"):
            err(f"{p.name} items[{i}]: cats が不正 {it.get('cats')}")
        if it.get("importance") not in (1, 2, 3, 4, 5):
            err(f"{p.name} items[{i}]: importance は1〜5の整数")
        if str(ed.get("created_at", "")) < DETAIL_SINCE:
            continue
        d = it.get("detail")
        if d is None:
            if it.get("importance") in (4, 5):
                err(f"{p.name} items[{i}]: 重要度4以上なのに detail がありません")
            continue
        if not isinstance(d, dict) or d.get("read") not in READS:
            err(f"{p.name} items[{i}]: detail.read は full / partial / none のどれか")
            continue
        if d["read"] != "none":
            for k in ("points", "body"):
                v = d.get(k)
                if not isinstance(v, list) or not 1 <= len(v) <= 3 or not all(isinstance(x, str) and x.strip() for x in v):
                    err(f"{p.name} items[{i}]: detail.{k} は1〜3個の空でない文字列")

terms = load(ROOT / "terms.json") or []
ids, names = set(), set()
for i, t in enumerate(terms):
    for k in ("id", "term", "cat", "one", "role", "how"):
        if not t.get(k):
            err(f"terms.json [{i}]: {k} がありません ({t.get('term')})")
    if not re.fullmatch(r"[a-z0-9][a-z0-9\-]*", str(t.get("id", ""))):
        err(f"terms.json [{i}]: id は英小文字・数字・ハイフン ({t.get('id')})")
    if t.get("id") in ids:
        err(f"terms.json: id が重複 {t.get('id')}")
    if str(t.get("term", "")).lower() in names:
        err(f"terms.json: 用語名が重複 {t.get('term')}")
    if t.get("cat") not in TCATS:
        err(f"terms.json [{i}]: cat が不正 {t.get('cat')}")
    ids.add(t.get("id"))
    names.add(str(t.get("term", "")).lower())



def strings(v):
    if isinstance(v, str):
        yield v
    elif isinstance(v, dict):
        for k, x in v.items():
            yield from strings(k)
            yield from strings(x)
    elif isinstance(v, list):
        for x in v:
            yield from strings(x)


for p in sorted(ROOT.rglob("*.json")):  # 号・用語・状態の全ての文字列に、スクリプトになりうる文字列がないか
    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        continue  # 読めないファイルは上のチェックで報告済み(又は対象外)
    for s in strings(doc):
        if s in ALLOW:
            continue
        low = s.lower()
        hit = [b for b in BAD if b in low]
        if hit:
            err(f"{p.relative_to(ROOT)}: 危険な文字列 {hit[0]} を含みます: {s[:60]}")

if errors:
    print("NG:\n" + "\n".join(errors[:50]))
    sys.exit(1)
print(f"OK: 号 {len(eds)} 件、用語 {len(terms)} 語")
