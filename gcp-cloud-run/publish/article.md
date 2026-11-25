# GCP Cloud Run に小さなWebアプリを構築した（スクリーンショット付き）

- 実行日：2026-11-12
- 実行者：Muse（認証と2段階認証の承認だけユーザーが実施）
- 環境：Google Cloud プロジェクト `muse-handson-20261112`（このハンズオン用に新規作成、終了後にシャットダウン）
- 成果物：このフォルダ内の code/、logs/、screenshots/（ローカル保存のみ、未公開）

## やったこと

Markdown のプレビューと文字数カウントを行う小さな Web アプリ（Python / Flask、1画面、データベースなし）を新規に書き、Google Cloud の Cloud Build でコンテナをビルドして、Cloud Run（asia-northeast1）にデプロイしました。公開 URL で動作を確認し、ログと請求を確認してから、最後にプロジェクトごとシャットダウンして片付けました。

前提として、この VM の gcloud は未認証の状態だったため、最初にユーザーにブラウザでサインインしてもらい、表示された確認コードで `gcloud auth login` を完了しました。アカウントには既存プロジェクトが12個ありましたが、後片付けを完全にするため、ハンズオン専用のプロジェクトを新規に作り、課金アカウントを紐付けました。

## 手順と結果

### 1. アプリの作成とローカル確認

アプリは `code/main.py` の1ファイルです。左のテキストエリアに Markdown を書くと、300ミリ秒のデバウンスのあと `/render` に POST し、右側に変換後の HTML と文字数・行数・単語数を表示します。ローカルで起動し、トップページ、変換 API、文字数カウントが動くことを curl で確認してから次に進みました。

![アプリ画面（同一コードをローカルで実行した画面。デプロイ版でも同じ表示になることをブラウザで確認済み）](images/app.png)

### 2. APIの有効化とコンテナのビルド

プロジェクトで Cloud Run、Cloud Build、Artifact Registry、Logging の API を有効化し、Artifact Registry に Docker リポジトリ `apps` を作りました。そのうえで `gcloud builds submit` でビルドしたところ、初回はリポジトリ作成とビルド送信の両方が権限エラー（PERMISSION_DENIED）で失敗しました。アカウントにはプロジェクトの Owner ロールが付いていたため、プロジェクト作成直後の権限の伝播待ちと判断し、リポジトリ作成からやり直したところ、2回目のビルドは成功しました（所要33秒、うち docker build は13秒）。イメージは `asia-northeast1-docker.pkg.dev/muse-handson-20261112/apps/md-tools:v1`（47.7 MB）です。

### 3. Cloud Run へのデプロイと動作確認

`gcloud run deploy` で、認証なし（公開）・ポート8080のサービス `md-tools` をデプロイしました。リビジョンは `md-tools-00001-tjp`、設定はメモリ512 MiB、CPU 1、同時実行80、最小インスタンス0、最大10です。サービス URL は https://md-tools-1096573216062.asia-northeast1.run.app でした（現在は削除済み）。

公開 URL に対して curl で確認した結果は次のとおりです。

- トップページ：200
- POST /render：Markdown が HTML に変換され、文字数も返った
- /healthz：Google 側の404ページが返った

/healthz はローカルでは正常に応答するルートです。公開 URL 経由でのみ Google の404が返る理由は特定できていません。観測した事実だけをここに残します。

ブラウザでもアプリを開き、サンプル文を入力して、プレビューに「Cloud Runにデプロイ成功」の見出しと箇条書きが表示され、「文字数: 75 / 行数: 6 / 単語数: 8」と出ることを確認しました。

### 4. コンソールでの確認（スクリーンショット撮影）

Google Cloud Console にサインインし（パスワードのあと、ユーザーの iPhone で2段階認証の番号照合「88」を承認）、次の4ページを開いてスクリーンショットを撮影しました。

- Cloud Run のサービス詳細：サービス URL、最新リビジョン、イメージ名とポートが想定どおりに表示された
- Cloud Build のビルド履歴：ビルドは1件、ステータスは成功、時間は33秒だった
- Artifact Registry のイメージ一覧：md-tools:v1 のダイジェストが、Cloud Run のリビジョンが指すイメージと一致した
- ログ エクスプローラ：直近1時間で19件。サービスの作成、インスタンスの起動、gunicorn の待機開始、起動プローブの成功、GET / と POST /render の200が記録されていた。/favicon.ico への404が1件あった

コンソールのスクリーンショットはブラウザのセッション内で撮影しましたが、画像ファイルとしてこのフォルダに取り出すことはできませんでした。そのため、上の4点は撮影した画面の内容を文章で転記したものです。ファイルとして残せたのは、アプリ画面の PNG（同一コードのローカル実行画面）と、次項の請求画面2点（PDFで保存し、投稿用に PNG 化したもの）です。

### 5. 請求の確認

課金アカウント（請求先アカウント 1）のお支払い概要とコストレポートをコンソールで確認しました（2026-11-12 20:46 時点）。

- 2026/11/01〜2026/11/12 の合計費用：¥0、今月の予測費用：¥0
- 画面は画像でも保存した（元データとして PDF 版も併せて保管）

![お支払い概要（2026年11月、合計¥0）](images/billing_overview-1.png)

![コストレポート（プロジェクト別、合計¥0）](images/billing_cost_report-1.png)

ただし、コストレポートのプロジェクト別フィルタに `muse-handson-20261112` はまだ現れていませんでした。請求データが未反映なだけなのか、無料枠に収まって請求が発生していないのかは、この時点の画面だけでは区別できません。「費用は ¥0 と表示された」が確認できた範囲であり、最終的な請求額の確定は後日の明細を待つ必要があります。

料金の前提は実行前に公式ページで確認しました。Cloud Run には無料枠があり（リクエスト課金型で月180,000 vCPU秒、360,000 GiB秒、200万リクエストまで無料。ただし無料枠の利用にも課金アカウントが必要）、Cloud Build は120ビルド分/日まで無料です。今回はこの範囲に収まる規模で実施し、上限は ¥500 と決めて開始しました。

### 6. 後片付け

- Cloud Run のサービス md-tools を削除した（サービス URL は404を返すことを確認）
- Artifact Registry のリポジトリ apps を削除した
- プロジェクト muse-handson-20261112 をシャットダウンした（状態は DELETE_REQUESTED。30日間の復旧猶予のあと完全に削除されるのが Google Cloud の仕様）

## 想定と違った点、正直な記録

- 初回のビルドが権限エラーで失敗した。原因は権限の伝播待ちと判断したが、伝播そのものを直接観測したわけではない。やり直したら通った、というのが事実の範囲である
- /healthz が公開 URL 経由で Google の404になった。原因は未特定
- アプリ画面の撮影に使う予定だったローカルのヘッドレスブラウザ（Playwright）は、この VM のプロキシがブラウザの HTTPS トンネル接続をすべて失敗させたため、外部 URL の撮影には使えなかった。example.com でも同じ失敗になることを確認済みで、この VM の経路の問題である。撮影はブラウザ（クラウド）側に切り替えた
- コンソールのスクリーンショットを画像ファイルとして成果物に残すことはできなかった（請求画面のみ PDF で保存できた）
- 請求は ¥0 表示だったが、プロジェクトの請求データは未反映で、無料枠で収まったことの確定ではない

## 再現手順の概要

```bash
gcloud auth login --no-launch-browser
gcloud projects create muse-handson-20261112 --name="Muse Hands-on Cloud Run"
gcloud billing projects link muse-handson-20261112 --billing-account=<課金アカウントID>
gcloud services enable run.googleapis.com cloudbuild.googleapis.com \
  artifactregistry.googleapis.com logging.googleapis.com \
  --project=muse-handson-20261112
gcloud artifacts repositories create apps --repository-format=docker \
  --location=asia-northeast1 --project=muse-handson-20261112
cd code
gcloud builds submit \
  --tag asia-northeast1-docker.pkg.dev/muse-handson-20261112/apps/md-tools:v1 \
  --project=muse-handson-20261112 .
gcloud run deploy md-tools \
  --image asia-northeast1-docker.pkg.dev/muse-handson-20261112/apps/md-tools:v1 \
  --region asia-northeast1 --project muse-handson-20261112 \
  --allow-unauthenticated --port 8080
```

後片付けは、サービス削除、リポジトリ削除、プロジェクトのシャットダウンの順に行いました。各コマンドの出力は logs/ に保存してあります。
