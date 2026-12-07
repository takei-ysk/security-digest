# セキュリティ情報ダイジェスト(スマホアプリ版)

情報処理安全確保支援士の勉強の後も、最新のセキュリティ情報と用語を学び続けるための個人用アプリ(PWA)。

- 公開:GitHub Pages(`https://<ユーザー名>.github.io/<リポジトリ名>/`)
- 更新:Claudeのスケジュールされたタスクが、月・水・金の朝に `CLAUDE.md` の手順で `data/` を更新して push する
- 記録(既読・保存・用語の学習)は、使っている端末のブラウザの中(localStorage)に保存される

## フォルダ構成
| パス | 内容 |
|---|---|
| `index.html` | アプリ本体(画面・機能の全て) |
| `manifest.webmanifest`・`sw.js`・`icons/` | ホーム画面に追加してアプリとして動かすための設定 |
| `data/index.json` | 号の一覧 |
| `data/editions/YYYY-MM-DD.json` | 1号分の記事 |
| `data/terms.json` | 用語集 |
| `scripts/fetch_feeds.py` | 情報源のRSSを集める |
| `scripts/validate.py` | data/ の形が正しいか確かめる |
| `CLAUDE.md` | Claudeが更新するときの手順 |
