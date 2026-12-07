# セキュリティ情報ダイジェスト(スマホアプリ版)

情報処理安全確保支援士の勉強の後も、最新のセキュリティ情報と用語を学び続けるための個人用アプリ(PWA)。

- 公開:GitHub Pages(`https://<ユーザー名>.github.io/<リポジトリ名>/`)
- 記事の取得:GitHub Actions(`.github/workflows/fetch.yml`)が毎日2回、情報源のRSSを `inbox/feeds.json` に貯める
- 号の作成:Claudeのスケジュールされたタスクが、月・水・金の朝に `CLAUDE.md` の手順で要約し、`scripts/build_edition.py` が日付・並び順・一覧を整えて `data/` に書く
- 記録(既読・保存・用語の学習)は、使っている端末のブラウザの中(localStorage)に保存される

## フォルダ構成
| パス | 内容 |
|---|---|
| `index.html` | アプリ本体 |
| `core.js` | 共通の土台(検索・Claudeに聞く・バックアップ・更新の状態)。全アプリで同じファイル |
| `.github/workflows/fetch.yml`・`inbox/feeds.json` | 記事の取得(GitHub Actions)と受信箱 |
| `data/status/` | 取得(fetch.json)と号の作成(build.json)の状態 |
| `manifest.webmanifest`・`sw.js`・`icons/` | ホーム画面に追加してアプリとして動かすための設定 |
| `data/index.json` | 号の一覧 |
| `data/editions/YYYY-MM-DD.json` | 1号分の記事 |
| `data/terms.json` | 用語集 |
| `scripts/feeds.json`・`fetch_feeds.py` | 情報源の一覧と、RSSの取得 |
| `scripts/prepare.py`・`build_edition.py`・`status.py` | 候補の取り出し、号の組み立て、状態の記録 |
| `scripts/validate.py` | data/ の形が正しいか確かめる |
| `CLAUDE.md` | Claudeが更新するときの手順 |
