# セキュリティ情報ダイジェスト:更新の手順(Claude向け)

このリポジトリは、武井さんがiPhoneで読むスマホアプリ(PWA、GitHub Pagesで公開)です。
スケジュールされたタスクから起動されたら、次の手順で**最新号の追加**と**用語の追加**を行い、`main` に push する。
ユーザーへの質問はせず、最後まで自分で判断して進める。index.html・sw.js・アイコンなど、data/ 以外は変更しない。

## データの置き場所
- `data/index.json`:号の一覧 `{"updated": "...", "editions": [{"id":"YYYY-MM-DD","date":"YYYY-MM-DD","count":件数}, ...]}`(新しい順)
- `data/editions/YYYY-MM-DD.json`:1号分
- `data/terms.json`:用語集(配列)

## (A) 号の作成
1. `data/index.json` の先頭の号を開き、その `created_at` を確認する(号がなければ4日前)。直近3号の記事URLも集める(重複掲載を避けるため)。
2. 記事を集める:`python3 scripts/fetch_feeds.py --since <前号のcreated_at> > /tmp/feeds.json`
   - 読めなかった情報源は出力の `sources` に `ok:false` で出る。全て失敗した場合や、ネットワークで弾かれた場合は、WebFetch ツールで各フィードのURL(scripts/fetch_feeds.py の FEEDS)を読んで代わりにする。
   - 窓の杜はセキュリティ関連の記事だけ使う。
3. 最大35件を選ぶ。除外:セミナー・展示会・製品宣伝・人事・セキュリティと無関係な記事、直近3号に載せたURL。同じ話題は1件にまとめ、source に「窓の杜(JVN・JPCERT/CCも公表)」のように併記。
4. 各記事の形(全て日本語。要約は自分の言葉で書き、記事の文章を写さない。情報源にない事実を足さない。不確かなら控えめに):
   ```json
   {"title": "記事タイトル(そのまま)", "url": "https://...", "source": "情報源名", "date": "YYYY-MM-DD",
    "cats": ["now","tech","defense" のうち当てはまる全て(1つ以上)], "importance": 1-5,
    "summary": "何が起きたか2〜3文", "point": "なぜ重要か・仕組み(支援士試験の知識と結び付けて)1〜2文",
    "action": "利用者や管理者がすべきこと1〜2文", "terms": ["理解に必要な専門用語2〜4個"]}
   ```
   - terms は、用語集にある用語ならその `term` の値をそのまま使う。
   - 分類:now=いま起きていること(インシデント・被害・脆弱性の公表・修正版・注意喚起)/tech=技術・攻撃手法(手口・マルウェア分析・新技術・研究・動向)/defense=対策(対処方法・ガイドライン・設定や運用の考え方)
   - 重要度:5=悪用確認済みで広く使われる製品、又は社会的に大きな被害/4=広く使われる製品の深刻な脆弱性、大規模な漏えい、教訓の大きい原因公表、重要な動向/3=通常/2=参考/1=ほぼ影響なし
5. `highlights` を3つ(各80字以内、重要度の高い話題から)。
6. `data/editions/<今日の日本時間の日付>.json` に書く:
   `{"date","created_at":"<今の日本時間 YYYY-MM-DDTHH:MM>","period","highlights":[...],"sources":[{"name","ok"}],"items":[...]}`
   同じ日付のファイルが既にあれば、既存の items にURLが重複しない記事を足す。
7. `data/index.json` の editions の先頭に `{"id","date","count"}` を追加(同じidがあれば更新)し、`updated` を今の時刻にする。40号を超えたら古い号を index から外し、そのファイルも削除する。

## (B) 用語の追加(1回あたり10〜12語)
1. `data/terms.json` の term・aliases・en を全て集め、重複を避ける。
2. 追加する用語:まず今回の号の terms に出てきたが用語集にないもの(最大6語)。残りは下の候補リストの先頭から、まだないものを順に。
   候補リスト:クリックジャッキング、セッション固定化、オープンリダイレクト、DNSキャッシュポイズニング、ARPスプーフィング、水飲み場攻撃、パスワードスプレー攻撃、Pass-the-Hash、Kerberoasting、リプレイ攻撃、バッファオーバーフロー、Use-After-Free、XXE、安全でないデシリアライゼーション、HTTPヘッダインジェクション、LDAPインジェクション、ドメインフロンティング、MFA疲労攻撃、SIMスワップ、ドライブバイダウンロード、辞書攻撃、レインボーテーブル、ファイルレスマルウェア、Living off the Land、ルートキット、キーロガー、ワーム、トロイの木馬、Webシェル、エクスプロイト、HTTPS、HSTS、Cookieの属性、SameSite属性、CSP、X-Frame-Options、CORS、JWT、PKCE、mTLS、SNMP、NTP、SMTP、OP25B、S/MIME、POP3とIMAP、DHCP、ARP、ICMP、BGP、QUIC、WPA3、EAP-TLS、RDP、SMB、syslog、Active Directory、UTM、NGFW、ロードバランサ、CDN、VLAN、ネットワークセグメンテーション、ハニーポット、サンドボックス、URLフィルタリング、TLSインスペクション、SASE、CASB、SWG、NAC、MDM、ミラーポート、オープンリゾルバ、踏み台サーバ、TPM、HSM、前方秘匿性、Diffie-Hellman鍵交換、楕円曲線暗号、CRLとOCSP、証明書ピンニング、Certificate Transparency、HMAC、リスクベース認証、生体認証、脆弱性診断、SAST、DAST、ファジング、パッチ管理、EOL、CWE、バグバウンティ、脅威モデリング、ASM、インシデントレスポンス、トリアージ、ログ管理、揮発性の順序、TTP、MITRE ATT&CK、脅威インテリジェンス、スレットハンティング、ISMS、リスクアセスメント、BCP、情報セキュリティポリシー、個人情報保護法、不正アクセス禁止法、NISC、JPCERT/CC、IPA、CISA、内部不正、職務分掌、委託先管理、CSPM、IaC、コンテナ、CI/CD、シークレット管理、IAM、IaaS・PaaS・SaaS、AIエージェント、データポイズニング、サーバレス
3. 各用語の形(日本語、初心者が仕組みまで理解できるように。正確さを最優先し、確かでない内容は書かない):
   ```json
   {"id": "英小文字・数字・ハイフンのスラッグ(例 tls-inspection)", "term": "正式名", "en": "英語表記", "aliases": ["略称・別名"],
    "cat": "attack|proto|net|crypto|vuln|incident|ops|cloud のどれか",
    "one": "一言で40〜60字", "role": "役割(何のためにあるか・攻撃者は何に使うか)1〜2文", "how": "仕組み2〜3文",
    "example": "具体例・どこで出てくるか1〜2文(今回の記事に関係すればそれに触れる)", "exam": "試験・実務のポイント1〜2文",
    "related": ["関連用語2〜4個"], "added": "YYYY-MM-DD"}
   ```
   cat:attack=攻撃手法、proto=プロトコル、net=ネットワーク機器・構成、crypto=暗号・認証、vuln=脆弱性・診断、incident=インシデント・マルウェア、ops=運用・組織・法令、cloud=クラウド・AI・新技術
4. `data/terms.json` の配列の末尾に追加する。

## (C) 確認とpush
1. `python3 scripts/validate.py` を実行し、OK になるまで直す。
2. `git add data && git commit -m "<日付>号と用語を追加"` して `git push origin main`。
3. 最後に、追加した記事の件数(分類ごと)、追加した用語の一覧、読めなかった情報源を3〜4行で報告する。
