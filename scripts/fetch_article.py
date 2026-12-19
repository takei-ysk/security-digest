"""記事ページの本文を取り出して表示する(標準ライブラリだけ。結果はリポジトリに保存しない)。
使い方: python3 scripts/fetch_article.py <URL> [最大文字数(既定 8000)]
"""
import ipaddress
import re
import sys
import urllib.parse
import urllib.request
from html.parser import HTMLParser

SKIP = {"script", "style", "noscript", "nav", "header", "footer", "aside", "form", "svg", "iframe", "button"}
BLOCK = {"p", "div", "li", "br", "h1", "h2", "h3", "h4", "tr", "section", "article", "pre", "blockquote", "dd", "dt"}
HINT = re.compile(r"(article|entry|post|content|body|main|text|honbun|cmsBody|news)", re.I)


class Extract(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.skip = 0
        self.stack = []      # 本文らしい要素の中にいるか
        self.all, self.main = [], []
        self.title = ""
        self.in_title = False

    def handle_starttag(self, tag, attrs):
        if tag in SKIP:
            self.skip += 1
        a = dict(attrs)
        mark = tag in ("article", "main") or bool(HINT.search((a.get("class") or "") + " " + (a.get("id") or "")))
        self.stack.append(mark)
        if tag == "title":
            self.in_title = True
        if tag in BLOCK:
            self.all.append("\n")
            if any(self.stack):
                self.main.append("\n")

    def handle_endtag(self, tag):
        if tag in SKIP and self.skip:
            self.skip -= 1
        if self.stack:
            self.stack.pop()
        if tag == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.in_title:
            self.title += data
            return
        if self.skip:
            return
        self.all.append(data)
        if any(self.stack):
            self.main.append(data)


def decode(raw, ctype):
    m = re.search(r"charset=([\w-]+)", ctype or "", re.I) or re.search(rb'charset=["\']?([\w-]+)', raw[:3000], re.I)
    enc = m.group(1) if m else "utf-8"
    enc = enc.decode() if isinstance(enc, bytes) else enc
    for e in (enc, "utf-8", "cp932", "euc-jp"):
        try:
            return raw.decode(e)
        except (LookupError, UnicodeDecodeError):
            continue
    return raw.decode("utf-8", "replace")


def tidy(parts):
    text = "".join(parts)
    lines = [re.sub(r"[ \t\u3000]+", " ", l).strip() for l in text.split("\n")]
    return "\n".join(l for l in lines if len(l) >= 2)


def check_url(url):
    """https 以外・IPアドレス直接指定・localhost は読まない。問題があれば理由を返す。"""
    u = urllib.parse.urlsplit(url)
    if u.scheme != "https":
        return "https:// 以外のURLは読みません"
    host = (u.hostname or "").rstrip(".").lower()
    if not host:
        return "ホスト名がありません"
    if host == "localhost" or host.endswith(".localhost"):
        return "localhost は読みません"
    try:
        ipaddress.ip_address(host)
        return "IPアドレスを直接指定したURLは読みません"
    except ValueError:
        pass
    return ""


def main():
    url, limit = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 8000
    bad = check_url(url)
    if bad:
        print(f"エラー: {bad}: {url}", file=sys.stderr)
        sys.exit(1)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; PersonalDigestBot/1.0; personal study)"})
    with urllib.request.urlopen(req, timeout=20) as r:
        html = decode(r.read(), r.headers.get("Content-Type"))
    p = Extract()
    p.feed(html)
    main_text, all_text = tidy(p.main), tidy(p.all)
    body = main_text if len(main_text) >= 300 else all_text  # 本文らしい部分が短すぎるときはページ全体
    print("TITLE:", p.title.strip())
    print("URL:", url)
    print("CHARS:", len(body))
    print("---")
    print(body[:limit])


if __name__ == "__main__":
    main()
