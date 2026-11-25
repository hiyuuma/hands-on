# AWS Builder Labs カタログ — 要約

作成: 2026-11-16 / 出典: AWS Skill Builder 公式検索・カテゴリ・学習プラン・公式ブログ（いずれも実見したもののみ）
成果物: `labs_catalog.csv` / `labs_catalog.json`（全167行、1行 = Builder Lab 1件）

## 件数とカバレッジ（正直な注記）
- 列挙できたユニーク件数: **167件**（タイトル正規化で重複排除、重複0を検収で確認）
- 公式の総数表現は「200超／hundreds」で正確な母数は公式未確定のため、本カタログは推定で約8割前後のカバレッジ。「全件」とは言い切れない
- 取りこぼしの可能性が高い領域: 試験系アセスメントラボの一部、Rekognition/Lex/Polly/Translate 等の AI 個別サービス専用ラボ（実見できず）、検索ページネーション深部のみのラボ
- URL入りは23件のみ（実見した verbatim URL のみ収録、推測なし）。所要時間は124件取得、43件は未確認のため空欄
- 4件は Class Central の Skill Builder ミラーでの確認で、公式ページでの直接確認は未実施（CSV の source 欄に明記）

## ドメイン別内訳（167件）
Artificial Intelligence 26、Serverless 23、Security, Identity & Compliance 20、Networking & Content Delivery 18、Artificial Intelligence (Agents) 15、Database 12、Analytics & Data 10、Storage 10、Containers 10、Developer Tools / IaC 8、Compute 4、Management & Operations 3、Internet of Things 3、Architecture / Well-Architected 3、Application Integration 2

## 区分・優先度
- Access: Subscription 139件 / Free 10件（公式の無料「Introduction to AWS Cloud」プランの10ラボ）/ unknown 18件
- 優先度（ユーザー学習計画基準）: 高58件（2026-11 コンテナ、12月ネットワーク/IAM、AgentCore/MCP/Bedrock エージェント系を重点化）/ 中103件 / 低6件
- 各行に plan_month（65本計画の月テーマ対応）、priority_reason_ja、summary_ja（実説明に基づく1–2文、全件記入済み）を付与

## 収集経路
Skill Builder 検索ページ p1–23 走査（並び不安定・重複あり）、キーワード絞り込み検索、カテゴリ／学習プラン系リスト、AWS Training 公式ブログの月次新着。途中で検索側の 429 とタイムアウトが発生し、解消後に再開、連続タイムアウト時点で打ち切り（台帳 LEDGER.md に記録）。
