# AWS Builder Labs 全件カタログ — チェックポイント台帳

開始: 2026-11-16 12:31 JST（ユーザーが計画を承認）
主担当レーン: 収集・分類は1レーンに集中（Muse サブエージェント）。Muse 本体は台帳管理・検収。
成果物置き場: ~/workspace/hands-on/aws-builder-labs-catalog/
- raw/ — 収集生データ
- files/ — ユーザー向け成果物（スプレッドシート＋要約レポート）

## ステージ
- [x] S0 収集方法の確定 — 完了 (2026-11-16 12:34)
  - 確認済み: skillbuilder.aws/search?typeId=aws_builder_lab はページ送り可能。browser.open のレンダリングでタイトル/概要/時間/レベル/評価/言語/サブスク区分が取れる（page=1 で4件、page=2 で5件を確認）
  - 注意: 検索ページは並びが安定せず同一ラボが複数ページに出る（DMSが page1/2 両方に出た）。ページ走査だけでは取りこぼすため、ドメイン別カテゴリページ＋学習プランページも併用し、タイトルで重複排除する
  - SPA の検索 API は XPS LiveComponents 方式で複雑、sitemap.xml はラボを含まず（27 URLのみ）。API直叩きは断念し、レンダリング済みページ収集に確定
- [x] S1 収集 — 完了 (2026-11-16 12:44 JST): ユニーク 167件を raw/labs_raw.json に保存。経路: 検索ページ p1-23、キーワード絞り込み検索（lambda/serverless/dynamodb/api gateway/emr/route53/organizations/cloudfront/cognito/sns/kinesis/migration 等）、browser.search の Skill Builder インデックス、カテゴリ/学習プラン系リスト、AWS Training 公式ブログの月次新着（2025-12, 2026-01/03/04, 19本ブログ, 2023-03）。子エージェント3レーン（AI 30件／コンテナ+DevOps 25件／ネットワーク・セキュリティ・データ 52件、raw/partials/）を統合。
- [x] S2 重複排除・総数確定 — 167件（タイトル正規化キー: 先頭の "Lab - " と [RETIRING] 表記を除去して照合）
- [x] S3 分類 — 完了: 全167件に domain / main_services / summary_ja（実説明に基づく）/ plan_month / priority_for_user（高58・中103・低6）を付与。raw/labs_classified_draft.json
- [x] S4 成果物作成 — files/labs_catalog.csv / files/labs_catalog.json（全フィールド入り）。要約レポートは本台帳末尾と完了報告に記載（独立レポートファイルは未作成）
- [x] S5 検収（簡易）— 件数照合済み（raw 167 = catalog 167）。Fargate/EventBridge/Guardrails/IAM Access Issues/SQS など複数ラボは独立した複数経路で重複出現し、タイトル・所要時間・レベルの一致を確認。詳細ページ全件照合は未実施（サンプル照合に留まる）

## カバレッジ注意（重要）
- AWS公式の総数表現は「200超」（2026-08 Builder Center記事）／「hundreds」（2025-12ブログ）。本カタログは 167件 = 公式総数の少なくとも約8割弱〜8割程度と推定されるが、正確な母数は公式に確定できない。
- 取りこぼしの可能性が高い領域: 試験系アセスメントラボ（ANS以外の認定ラボ等、検索がタイムアウト）、Rekognition/Lex/Polly/Translate等のAI個別サービス専用ラボ（検索で実見できず）、日本語などローカライズ版を別件数とする場合の差分、ページネーション深部のみに現れるラボ。
- 4件（CloudFormation Designer、Service Catalog、X-Ray監視、Configコンプライアンス自動化）は子エージェントが Class Central の Skill Builder ミラーで確認したもの（source欄に明記）。Skill Builder公式ページでの直接確認は未実施。
- URLが入っているのは23件のみ（実見した verbatim URL のみ収録、推測URLは入れていない）。所要時間は124件で取得、43件は未確認（空欄）。

## チェックバック
- 初回チェック: 2026-11-16 13:15 JST 目安（cron で起床して進捗確認）
- cron id: builder-labs-catalog-check1
- 主担当レーン: Muse サブエージェント 1本（2026-11-16 12:35 起動、収集→分類→成果物まで一貫担当）

## 中断・再開記録
- 2026-11-16 12:36〜 収集実行中（サブエージェント本体）: 検索ページ p1-23 走査＋キーワード絞り込み検索（lambda/serverless/dynamodb/api gateway）＋browser.search インデックス併用。本体分で 60件ユニーク確保し raw/labs_raw.json に随時保存済み。
- 並行レーン: AI系／コンテナ+DevOps系／ネットワーク・セキュリティ・データ系 の3スライスを子エージェントに委任（raw/partials/*.json に出力予定）。
- 注意: browser.open が一時的に 429（レート制限）。取得系を止め、ローカル作業（AWS_100 計画表の抽出→ raw/aws100_plan.json）に切替中。制限解除後に再開する。
- 注意: page21-22 は「more than 100 results」表示で実質空（ページネーション上限/不安定）。キーワード絞り込み検索の方が取りこぼしが少ない。
- 2026-11-16 12:44 JST 収集・分類・成果物まで完了（167件）。429は後に解消しキーワード検索を再開できたが、assessment/troubleshooting 検索が連続タイムアウトしたため収集を打ち切った。残差は上記「カバレッジ注意」に記録。
