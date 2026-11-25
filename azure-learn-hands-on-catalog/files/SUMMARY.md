# Microsoft Learn（Azure）ハンズオン全件カタログ — 要約

作成: 2026-11-16 / 出典: Microsoft Learn Catalog API（en-us / ja-jp、2026-11-16取得、無認証・公式API）
成果物: `learn_hands_on_catalog.csv` / `learn_hands_on_catalog.json`（全550行、1行 = Applied Skills 1件 または 演習付きAzureモジュール1件、`kind` 列で区別）

## 件数の内訳と数え方

API総数（en-us）: modules 3,473 / units 28,004 / learningPaths 834 / appliedSkills 37 / courses 135。

### A) Microsoft Applied Skills — 全37件（うちAzure関連 21件）
- カタログAPIの `appliedSkills` 全件を収録。Azure関連の判定は「製品タグがAzure系（下記の製品集合）」または「タイトルに Azure を含む」（GitHub Actionsで Azure Load Testing を自動化する1件がタイトル判定）。
- Azure以外（16件）も削除せず `azure_related=no` で収録：内訳は Microsoft 365 Copilot / Copilot Studio 5件、GitHub Copilot 3件、Microsoft Purview（コンプライアンス）3件、Power Platform 2件、Fabric 1件、Defender XDR 1件、C#（VS Code）1件、Active Directory DS 1件 ※分類は製品タグ基準のため件数は概数。
- 形式（公式ページでサンプル確認）: インタラクティブ・ラボ評価。仮想環境で実際のソフトウェアを操作し、課題はラボ内のメールで提示される。起動後は再挑戦まで72時間待つ必要がある。
- **所要時間はAPIに無いためカタログでは空欄（未確認）**。公式の評価ラボFAQ／サポートページは「beginner 30分、intermediate/expert 45分」と記載する一方、個別の資格ページのサンプル表示では「2 hr」と出る例が複数（例: Get started with Azure management tasks、Configure secure access to your workloads using Azure networking、Secure storage for Azure Files and Azure Blob Storage）あり、**公式情報同士で食い違う**。実際に受ける前に各資格ページの表示を確認すること。

### B) 演習付きAzureモジュール — 513件（演習ユニット 798件）
- 演習の定義: ユニットのタイトルが `Exercise - ` で始まるもの（APIのユニット type は全て "unit" で演習判別できないため、タイトル基準が唯一の機械的判定）。
- 全製品では演習ユニット 2,367件 / 演習を含むモジュール 1,388件。そのうちAzure関連が 513モジュール / 798演習ユニット。
- Azure関連の判定（`azure_basis` 列）:
- `product`（508件）: 製品タグが次の集合に含まれる — `azure` / `azure-*`（Azure各サービス）、`entra` / `entra-*`（Microsoft Entra ID = AzureのID基盤）、`microsoft-foundry` / `foundry-*`（Microsoft Foundry = Azure AI Foundry）、および接頭辞を持たないAzureネイティブ製品 `defender-for-cloud`、`microsoft-sentinel`、`static-web-apps`（Azure Static Web Apps）。
- `title`（5件）: 製品タグは Dynamics 365 / Teams 等だがタイトルに Azure を含むもの。参考扱いとして優先度「低」に分類。
- 台帳S0時点の「203件」は製品タグが正確に `azure` のみの素朴な数え方。本カタログは `azure-*` のサービス別タグ（例: azure-kubernetes-service）まで含めたため513件になった。
- モジュール所要時間の合計 32,142分（約536時間）、うち演習ユニット分は 14,788分（約246時間）。レベル別: intermediate 317 / beginner 154 / advanced 40 / 混在 2。

## ドメイン別（全550行）
データ/分析 182、AI/機械学習 99、Azure基礎/管理 49、ID/セキュリティ/ガバナンス 43、DevOps/IaC 36、ネットワーク 32、ストレージ/バックアップ 25、コンピューティング/アプリ 23、コンテナ/Kubernetes 19、サーバーレス/統合 18、AIエージェント/Foundry 8、監視/運用/コスト 8、移行/ハイブリッド 4、検索/RAG 4。
（ドメインは製品タグ＋タイトルキーワードによる機械分類。複数ドメインにまたがるモジュールは代表1ドメインに寄せている。）

主要製品タグ（出現数）: azure 208、azure-cosmos-db 69、azure-sql-database 58、microsoft-foundry 54、foundry-tools 34、azure-database-postgresql 31、entra-id 28、azure-virtual-network 26、azure-virtual-machines 23、azure-databricks 22。

## 学習計画への対応付け
- `plan_month` / `plan_theme` は、1年計画の月テーマ（2026-07 生成AI基礎 … 2027-06 Capstone）にドメイン単位で対応付けたもの。月別件数: 2026-07: 148、2026-08: 4、2026-09: 8、2026-10: 41、2026-11: 19、2026-12: 75、2027-01: 36、2027-02: 8、2027-03: 207、2027-06: 4。
- 注意: Azure 100項目（300項目計画）の多くは「ラーニングパス」単位で、本カタログは「モジュール」単位のため、タイトルでの1対1対応ではなくテーマ対応である。
- 優先度（`priority_for_user`）: 高 120件（2026-11 コンテナ、2026-12 ネットワーク/IAM、AIエージェント/Foundry、Functions、Azure関連Applied Skills）、中 385件、低 45件（ニッチ領域とタイトル判定のみの5件、Azure以外Applied Skills 16件を含む）。

## サンドボックス終了の公式確認
- **Microsoft Learn の無料サンドボックスは終了している**。公式FAQ（Microsoft Learn frequently asked questions）の記載: 「Sandboxes are no longer available. To complete exercises in training modules, you'll need access to an Azure subscription. If you don't have one yet, you can sign up for a free 30-day Azure trial or a pay-as-you-go subscription.」
- 出典: https://learn.microsoft.com/en-us/training/support/faq （セクション "Are sandboxes still available?"）
- つまりモジュール演習（B）は **自分の Azure サブスクリプション**で実施し、作ったリソースには課金が発生しうる。演習後はリソース削除まで含めて計画すること。
- 例外: Applied Skills（A）の評価ラボは Microsoft がホストする仮想環境で実施するため、自分のサブスクリプションは不要（形式は上記サンプル確認の通り）。

## カバレッジと留保
- 存在と件数の出典は Catalog API のみ。タイトル・時間・URLはAPIの値をそのまま使用し、推測で補っていない。日本語タイトル／要約は ja-jp ロケールの同APIの公式訳（全550行で取得できた）。
- ja-jp カタログは en-us と件数が微妙に異なる（modules 3,518 等、ja側のみのモジュール45件）。本カタログの母集団は en-us に統一した。
- 演習判定はタイトル接頭辞 `Exercise - ` 基準。タイトル形式が異なる実習ユニット（例: "Lab - " 形式やガイド付きプロジェクト内の実習）があれば拾えていない可能性がある。
- 日本語要約（`summary_ja`）はAPIの summary の先頭2文まで。ドメイン・優先度・plan_month は本カタログ側の分類であり、Microsoft公式の分類ではない。
