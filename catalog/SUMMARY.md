# 学習計画カタログ

全 **386件**。元表の主項目を保持し、実質重複はフラグのみ付与。入力は読み取り専用で全シート・全行を走査した。外部通信・クラウド実行・課金・Git操作は行っていない。

## 再生成とデータの読み方

`python3 catalog/tools/build_catalog.py`（Python 3 + openpyxl 3.1.2）。スクリプト位置から入出力先を解決するため、他ディレクトリからの絶対パス実行も可能。

`items.json`と`items.csv`は同じ全フィールドを持つ。CSVはUTF-8、複合値（リスト・オブジェクト）とnull/真偽値はJSON表記で1セルに保存する。nullは欠損であり未着手や未完了を意味しない。LPの状態は元表に列がないためnull、HO/LTの状態は元表の値。

`source_fields`は全元列を英語snake_caseで保存。`source_cells`は元の列記号・日本語見出し・値・数式キャッシュを保持。日付はISO 8601、数式は式のまま保持し再計算しない。`source_references`は統合表の対応行も保持。`related_source_rows`は補助表への参照。

`source_audit.json`は主表以外も含む全21シートの全行・全セル値、空行、見出し、結合範囲、URL関係、数式キャッシュ、読み取り警告、入力SHA-256を保存。`verification.json`に検証結果と機械可読集計を記録する。元ファイルに保存処理は行わないので、openpyxlの拡張機能を保存時に除去する旨の警告があっても入力は変化しない。

## 元表との件数照合

| ファイル | 想定 | 実件数 | 差分 |
| --- | --- | --- | --- |
| cloud-hands-on-1year-plan.xlsx | 65 | 65 | 0 |
| cloud-learning-300-plan.xlsx | 300 | 300 | 0 |
| LLM-tool-setup.xlsx | 21 | 21 | 0 |
| 合計 | 386 | 386 | 0 |

<!-- catalog_total:386 -->

300件計画のAll_300は、Azure_100/AWS_100/GoogleCloud_100の各行と**15列すべて**を多重集合として比較。対応300行、統合表だけの未対応0行。対応した表示行は別項目にせず、各項目の参照に保存。クラウド別表内に重複があっても削除しない。未対応の統合表行があれば追加項目として保持する。

Capstonesの8行は300件に対する横断成果物・演習ガイドであり、主項目の追加8件とは扱わない。年間ロードマップ12行、週次52行、成果物管理42行、比較メモ13行、構成方針・リスク・URL・凡例も主項目とは分離し、監査JSONに原文を保持。小計/集計式は独立項目にしない。主表の非空行はID形式で確認し、未判定行があれば処理を止める。

LLMの進捗管理は2-22行が21タスク、23-200行の178行は書式だけの空行。Dashboardの値や凡例の「完了」はタスク件数に含めない。

### 全シートの構造・採否

<!-- sheet_inventory -->
| ファイル | シート | 走査行数 | 列数 | 見出し行 | 採用データ行 | 採用件数 | 統合表示行数 | 空行 | 他の非データ行数 | 扱い |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| cloud-hands-on-1year-plan.xlsx | 00_Dashboard | 30 | 12 | 4,10 | なし | 0 | 0 | 3, 6-7, 9, 23-24 | 24 | 集計・説明 |
| cloud-hands-on-1year-plan.xlsx | 01_年間ロードマップ | 16 | 12 | 4 | なし | 0 | 0 | 3 | 15 | 月別の集約計画（12か月） |
| cloud-hands-on-1year-plan.xlsx | 02_ハンズオン一覧 | 69 | 16 | 4 | 5-69 | 65 | 0 | 3 | 3 | 主データ |
| cloud-hands-on-1year-plan.xlsx | 03_週次計画 | 56 | 12 | 4 | なし | 0 | 0 | 3 | 55 | 週次の集約計画（52週） |
| cloud-hands-on-1year-plan.xlsx | 04_成果物管理 | 46 | 10 | 4 | なし | 0 | 0 | 3 | 45 | 主データに対する成果物管理 |
| cloud-hands-on-1year-plan.xlsx | 05_比較メモ | 17 | 10 | 4 | なし | 0 | 0 | 3 | 16 | 比較メモのテンプレート |
| cloud-hands-on-1year-plan.xlsx | 99_リスト | 43 | 5 | 1 | なし | 0 | 0 | なし | 43 | 入力規則の凡例・選択肢 |
| cloud-learning-300-plan.xlsx | Overview | 13 | 5 | 6 | なし | 0 | 0 | 5, 11 | 11 | 集計・説明 |
| cloud-learning-300-plan.xlsx | 52w Plan | 53 | 9 | 1 | なし | 0 | 0 | なし | 53 | 主データNo.を参照する週次計画 |
| cloud-learning-300-plan.xlsx | All_300 | 301 | 15 | 1 | なし | 0 | 300 | なし | 1 | クラウド別主データの統合表示（全列照合） |
| cloud-learning-300-plan.xlsx | Azure_100 | 101 | 15 | 1 | 2-101 | 100 | 0 | なし | 1 | 主データ |
| cloud-learning-300-plan.xlsx | AWS_100 | 101 | 15 | 1 | 2-101 | 100 | 0 | なし | 1 | 主データ |
| cloud-learning-300-plan.xlsx | GoogleCloud_100 | 101 | 15 | 1 | 2-101 | 100 | 0 | なし | 1 | 主データ |
| cloud-learning-300-plan.xlsx | Capstones | 9 | 7 | 1 | なし | 0 | 0 | なし | 9 | 300件の横断的な成果物・総合演習ガイド |
| LLM-tool-setup.xlsx | Lists | 7 | 4 | 1 | なし | 0 | 0 | なし | 7 | 入力規則の凡例・選択肢 |
| LLM-tool-setup.xlsx | Dashboard | 23 | 11 | 5,14 | なし | 0 | 0 | 2, 4, 12-13, 21-22 | 17 | 集計・説明（手書き件数は状態列より優先しない） |
| LLM-tool-setup.xlsx | ツール別構成 | 7 | 11 | 1 | なし | 0 | 0 | なし | 7 | ツール別の構成参照表 |
| LLM-tool-setup.xlsx | 構成方針 | 7 | 11 | 1 | なし | 0 | 0 | なし | 7 | 構成方針の参照表 |
| LLM-tool-setup.xlsx | 進捗管理 | 200 | 11 | 1 | 2-22 | 21 | 0 | 23-200 | 1 | 主データ |
| LLM-tool-setup.xlsx | リスク・論点 | 7 | 11 | 1 | なし | 0 | 0 | なし | 7 | 実行時のリスク参照表 |
| LLM-tool-setup.xlsx | 参考URL | 17 | 11 | 1 | なし | 0 | 0 | なし | 17 | 資料・URLの参照表 |
<!-- /sheet_inventory -->

見出しの全列構成はsource_audit.jsonのheadersに、結合セル範囲はmerged_rangesに保存。走査行数はXMLの最終行まで（書式だけの行を含む）。「他の非データ行数」は見出しと補助・集計・説明行の合計であり、空行/統合表示行を含まない。

### 元表に関する注意点

- HOの65件はすべて未着手。元の計画期間は2026-07-01〜2027-06-30で、予定日を現在へ自動移動していない。
- HO-062〜HO-065の元クラウド列はCross-cloud。題名が個別クラウドの構成でも、クラウド列の正規化値は「複数」として保持し、タイトルの内容で上書きしない。
- HO-041/HO-052（GenAIOps）、HO-042/HO-053（AIガバナンス）は表内重複。AZ-700やMonitorの再演習は意図された重複として保持。
- AWSの多くのHO行は同じjp-contents-hubの総合リンク。各教材の個別URLではないため、リンク一致だけで重複扱いにしない。LPのOfficial searchも同様に教材の特定が必要。
- LPのAWS/Google Cloud行では学習内容や課題が分野ごとの定型文である場合がある。同じ課題文だけでは重複としない。GCP認定学習は個別path URLと公式検索URLが混在するため、タイトルとURLの双方を保持して実行時に特定する。
- タイトルは元表を採用し、補完の有無をtitle_inferred/title_noteに明示。サービス/カテゴリ/クラウドの推定と元表の表記を区別する。

## クラウド別・サービス別・カテゴリ別

サービス別は主サービスserviceで各項目を1回だけ数える。複数の対象がある場合はservicesに併記する。分類は元表からの推定であり、実行時の動作検証ではない。

<!-- aggregate:cloud -->
| 区分 | 件数 |
| --- | --- |
| AWS | 126 |
| Azure | 120 |
| GCP | 119 |
| Oracle(OCI) | 8 |
| なし | 1 |
| 複数 | 12 |
<!-- /aggregate:cloud -->

<!-- aggregate:service -->
| 区分 | 件数 |
| --- | --- |
| AWS Amplify | 1 |
| AWS AppSync | 1 |
| AWS Backup | 1 |
| AWS Batch | 1 |
| AWS Billing / Cost Management | 2 |
| AWS CDK | 2 |
| AWS CI/CD / CodeBuild / CodeDeploy / X-Ray | 6 |
| AWS Cloud Quest | 3 |
| AWS CloudFormation | 2 |
| AWS CloudTrail | 1 |
| AWS Config | 1 |
| AWS Direct Connect | 1 |
| AWS Elastic Beanstalk | 1 |
| AWS Global Accelerator | 1 |
| AWS Glue | 2 |
| AWS IAM | 4 |
| AWS KMS | 1 |
| AWS Lambda / API Gateway | 5 |
| AWS Organizations / Control Tower | 2 |
| AWS Outposts | 1 |
| AWS Security / Zero Trust | 6 |
| AWS SimuLearn | 2 |
| AWS Step Functions | 2 |
| AWS Systems Manager | 1 |
| AWS Transit Gateway | 1 |
| AWS WAF | 1 |
| AWS Well-Architected / CAF | 4 |
| AWS 基礎・横断 | 6 |
| AWS 認定学習 | 11 |
| Agent Development Kit / Agent Engine | 2 |
| Amazon Bedrock | 8 |
| Amazon Bedrock AgentCore / Agents | 3 |
| Amazon CloudFront | 1 |
| Amazon CloudWatch / Observability | 4 |
| Amazon DynamoDB | 2 |
| Amazon EBS | 1 |
| Amazon EC2 / Auto Scaling | 2 |
| Amazon ECS / Fargate | 3 |
| Amazon EFS | 1 |
| Amazon EKS / Karpenter | 3 |
| Amazon ElastiCache | 1 |
| Amazon EventBridge | 2 |
| Amazon GuardDuty | 1 |
| Amazon OpenSearch | 1 |
| Amazon RDS / Aurora | 2 |
| Amazon Redshift / QuickSight | 3 |
| Amazon Route 53 | 1 |
| Amazon S3 | 2 |
| Amazon SQS / SNS | 2 |
| Amazon SageMaker | 4 |
| Amazon VPC | 5 |
| Apigee | 1 |
| App Engine | 1 |
| Azure AI Foundry / OpenAI | 7 |
| Azure AI Governance | 2 |
| Azure AI Language | 2 |
| Azure AI Search | 6 |
| Azure AI Services | 2 |
| Azure AI Speech | 1 |
| Azure AI Vision | 2 |
| Azure API Management | 1 |
| Azure App Service | 3 |
| Azure Application Gateway / WAF | 1 |
| Azure Arc | 1 |
| Azure Bastion | 1 |
| Azure Container Instances / Registry | 4 |
| Azure Cosmos DB | 4 |
| Azure Cost Management | 2 |
| Azure Data Factory | 2 |
| Azure Databricks | 1 |
| Azure Event Grid / Event Hubs | 1 |
| Azure Firewall | 1 |
| Azure Functions | 5 |
| Azure Key Vault | 1 |
| Azure Kubernetes Service | 3 |
| Azure Machine Learning | 4 |
| Azure Migrate | 1 |
| Azure Monitor / Application Insights | 5 |
| Azure Policy | 2 |
| Azure SQL Database | 3 |
| Azure Service Bus | 1 |
| Azure Storage | 10 |
| Azure Synapse Analytics | 2 |
| Azure Virtual Desktop | 1 |
| Azure Virtual Machines | 6 |
| Azure Virtual Network | 5 |
| Azure Well-Architected / Architecture | 5 |
| Azure 基礎・横断 | 2 |
| Bicep / ARM | 1 |
| BigQuery / BigQuery ML | 8 |
| Bigtable | 1 |
| Cline | 2 |
| Cloud Composer | 1 |
| Cloud DNS | 1 |
| Cloud IAM / Service Accounts | 3 |
| Cloud KMS | 1 |
| Cloud Monitoring / Cloud Logging | 5 |
| Cloud Run / Cloud Functions | 6 |
| Dataflow / Dataproc | 3 |
| Dify | 1 |
| Elastic Load Balancing | 2 |
| GCP Billing | 2 |
| GCP 基礎・横断 | 4 |
| Gemini | 1 |
| Gemini / Vertex AI | 15 |
| Git / GitHub Actions / Azure Pipelines | 5 |
| Google Cloud Data Platform | 4 |
| Google Cloud IAM | 1 |
| Google Cloud Infrastructure / Architecture | 9 |
| Google Cloud 認定学習 | 12 |
| Google Kubernetes Engine | 8 |
| Google SRE / FinOps | 3 |
| Hermes Agent | 2 |
| Identity-Aware Proxy | 1 |
| LiteLLM | 7 |
| Microsoft Defender for Cloud | 2 |
| Microsoft Entra ID / RBAC | 6 |
| Microsoft Purview | 1 |
| Microsoft Sentinel | 1 |
| OpenClaw | 4 |
| Pub/Sub | 1 |
| SAP on Azure | 3 |
| Security Command Center / Cloud Security | 6 |
| Terraform | 2 |
| Terraform / Cloud Foundation Toolkit | 5 |
| VPC / Cloud Load Balancing | 6 |
| Vertex AI | 10 |
| 複数 基礎・横断 | 1 |
<!-- /aggregate:service -->

<!-- aggregate:category -->
| 区分 | 件数 |
| --- | --- |
| AIエージェント | 5 |
| AI・機械学習 | 16 |
| ID・セキュリティ | 39 |
| IaC・DevOps | 18 |
| LLMツール設定 | 5 |
| LLM接続基盤 | 10 |
| LLM運用・コスト管理 | 6 |
| MLOps・AI統制 | 6 |
| RAG・検索 | 5 |
| コスト管理 | 2 |
| コンテナ | 10 |
| コンピュート | 20 |
| サーバーレス・連携 | 38 |
| ストレージ・DB | 25 |
| データ・分析 | 38 |
| ネットワーク | 25 |
| 基礎 | 25 |
| 生成AI | 22 |
| 監視・運用 | 20 |
| 総合演習 | 12 |
| 設計・移行 | 21 |
| 認定学習 | 18 |
<!-- /aggregate:category -->

## レーン別

<!-- aggregate:lane -->
| 区分 | 件数 |
| --- | --- |
| Muse VM | 357 |
| OCI | 16 |
| Modal | 0 |
| Colab | 1 |
| Codespaces | 0 |
| ローカルWindows | 12 |
<!-- /aggregate:lane -->

レーンは手順を進める操作・計算環境。Azure/AWS/GCPのマネージドサービスをOCI等へ置き換える意味ではない。Muse VMは軽量なCLI/SDK/IaC・文書整理、OCIは既存の常駐LLM基盤、WindowsはGUI/対話演習に使う。OCIの全項目にMuseからの接続未確立を記録する。元表でOCI設定が完了していることと、Museから接続できることは別。

ColabはNotebook/学習コードの試行に使う。GPUが必須と読み取れる主項目がないため、AIという語だけでModal/GPUに割り振らない。Codespacesも必要性がないため割当なし。今後割り当てる場合はpostCreateCommandのバッチ実行＋git回収専用とし、対話SSHを前提にしない。Modal月30ドル、Colab月200 CU、Codespaces月120コア時間はユーザー提示の枠で、残量や料金の現在値は検証していない。

## 重複グループ

**17グループ、35項目**にフラグを付与。削除なし。統合表の表示上の重複300行は、学習項目間のduplicate_groupとは別の照合結果。

<!-- duplicate_group_count:17 -->
<!-- duplicate_item_count:35 -->

同一クラウド内の正規化タイトル、個別コンテンツの正規化URL、レビュー済みの対訳/学習目的/版違いを根拠とする。総合演習が基礎教材URLを再利用しただけの場合はURL判定から除外。単なるサービス名・カテゴリ・語の類似は不採用。confidence「高」は同一タイトル/URL、「中」は実質重複候補であり教材が完全同一との断定ではない。異なる作業のLLM設定21件は同じツール名でも統合しない。

以下は全グループ。各項目のduplicate_reason/duplicate_evidenceで直接の根拠と相手IDを確認できる。同一グループは関係の連結成分であり、グループ内の全組が完全一致するとは限らない。

<!-- duplicate_groups -->
| グループ | 項目 | 代表タイトル | 根拠 |
| --- | --- | --- | --- |
| DUP-001 | HO-005, LP-277 | Gemini と Streamlit を使用した生成 AI アプリの開発 | Gemini+Streamlitの生成AIアプリ開発という同一テーマの日本語/英語表題。公式検索導線側は教材同一性を未確認の実質重複候補 |
| DUP-002 | HO-010, LP-271, LP-275 | Gemini と Imagen を使用した実際の AI アプリケーションの構築 | 同一クラウドで正規化タイトルが一致（空白・句読点・末尾の学習パスを除去） / Gemini/Imagen実アプリ構築の日本語/英語表題。Course/Skill badgeの種別差を保持する実質重複候補 |
| DUP-003 | HO-017, LP-237 | Cloud Run でのサーバーレス アプリケーションの開発 | 同一クラウドで正規化タイトルが一致（空白・句読点・末尾の学習パスを除去） |
| DUP-004 | HO-022, LP-008 | AZ-104: Azure コンピューティング リソースのデプロイと管理 | 個別コンテンツの正規化URL一致: https://learn.microsoft.com/ja-jp/training/paths/az-104-manage-compute-resources。再演習や表題差は残す |
| DUP-005 | HO-028, HO-060 | AZ-700: Azure ネットワーク ソリューションの設計と実装 | 個別コンテンツの正規化URL一致: https://learn.microsoft.com/ja-jp/training/paths/design-implement-microsoft-azure-networking-solutions-az-700。再演習や表題差は残す |
| DUP-006 | HO-029, LP-009 | AZ-104: Azure 管理者向け仮想ネットワーク管理 | 個別コンテンツの正規化URL一致: https://learn.microsoft.com/ja-jp/training/paths/az-104-manage-virtual-networks。再演習や表題差は残す |
| DUP-007 | HO-033, LP-215 | Associate Cloud Engineer 認定資格 学習パス | 同一クラウドで正規化タイトルが一致（空白・句読点・末尾の学習パスを除去） |
| DUP-008 | HO-034, LP-091 | Azure 上の Terraform の基礎 | AzureでのTerraform基礎。元表のstate/provider/moduleとVNet/VM構築の学習目的が重なる。検索URL側の教材同一性は未確認 |
| DUP-009 | HO-036, LP-293 | Google CloudにおけるTerraformを使用したインフラストラクチャの構築 | Google CloudでTerraformを用いたインフラ構築という日本語/英語の同一学習目的。検索URL側は実質重複候補 |
| DUP-010 | HO-040, HO-061 | Azure Monitor をデプロイして構成する | 個別コンテンツの正規化URL一致: https://learn.microsoft.com/ja-jp/training/paths/deploy-configure-azure-monitor。再演習や表題差は残す |
| DUP-011 | HO-041, HO-052 | 生成 AI アプリケーションの運用化 | 同一クラウドで正規化タイトルが一致（空白・句読点・末尾の学習パスを除去） |
| DUP-012 | HO-042, HO-053 | AI 対応インフラストラクチャを管理する | 同一クラウドで正規化タイトルが一致（空白・句読点・末尾の学習パスを除去） |
| DUP-013 | HO-046, LP-299 | Professional Data Engineer 認定資格 学習パス | 同一クラウドで正規化タイトルが一致（空白・句読点・末尾の学習パスを除去） |
| DUP-014 | HO-051, LP-013 | Azure データストレージ / 分析系 Learn パス | 個別コンテンツの正規化URL一致: https://learn.microsoft.com/ja-jp/training/paths/design-data-storage-solutions。再演習や表題差は残す |
| DUP-015 | HO-054, LP-300 | Professional Machine Learning Engineer 認定資格 学習パス | 同一クラウドで正規化タイトルが一致（空白・句読点・末尾の学習パスを除去） |
| DUP-016 | HO-059, LP-216 | Professional Cloud Architect 認定資格 学習パス | 同一クラウドで正規化タイトルが一致（空白・句読点・末尾の学習パスを除去） |
| DUP-017 | LP-103, LP-104 | AWS Cloud Practitioner Essentials (日本語実写版) | AWS Cloud Practitioner Essentialsの日本語実写版/字幕版。同一基礎コースの形式違いで、URLと版の差は保持 |
<!-- /duplicate_groups -->

## 課金リスク別

<!-- aggregate:billing_risk -->
| 区分 | 件数 |
| --- | --- |
| 無料枠内 | 29 |
| 有料リソース必要 | 30 |
| 要確認 | 327 |
<!-- /aggregate:billing_risk -->

範囲は教材閲覧だけでなく指定課題まで。「無料枠内」は資料/設計・既存環境の設定照会等の追加費用なしの範囲に限定する。新規リソース・ログ保存・API疎通を加える場合は再判定。「有料リソース必要」は元表の利用料記載や実API/構築課題から有料利用を見込むもの。クレジットで相殺できる場合も含む。「要確認」は受講契約・無料SKU・ラボ/クレジット等を元表だけで保証できないもの。金額や残額を推測していない。

この分類はローカル資料に基づく計画用の暫定判定。料金ページへの外部照会は行っていない。元表の「無料」やサブスク推奨、約7万円という過去のGCPクレジット記載は現在の無料保証・残高証明ではない。

## 優先度別

<!-- aggregate:priority -->
| 区分 | 件数 |
| --- | --- |
| 高 | 48 |
| 中 | 266 |
| 低 | 72 |
<!-- /aggregate:priority -->

基礎、費用管理、ID/Git/IaCを高く評価。完了済み/保留は低くし、専門・認定・総合演習は後続にする。元表の優先度はpriority_originalにも保持する。低優先度は不要という意味ではない。依存関係は順序の制約として優先度より先に確認する。

## 最初にやるべき10件

未完了の基礎・費用管理を中心に選定。元の予定順とは独立した提案で、既に完了したLLM設定のやり直しは含めない。有料/未確認の項目はprerequisitesを満たしてからクラウド操作に進む。

<!-- first_ten -->
| 順 | ID | タイトル | 理由 | レーン | 課金リスク |
| --- | --- | --- | --- | --- | --- |
| 1 | LP-113 | AWS Pricing and Cost Management (Japanese) | AWSの費用・課金用語を先に整理し、実習前の予算確認に使う | Muse VM | 無料枠内 |
| 2 | LP-003 | Azure の管理とガバナンスについて説明する | Azureのコスト・タグ・Policyの最小設計を作り、後続実習の管理基準にする | Muse VM | 無料枠内 |
| 3 | LP-110 | AWS Shared Responsibility Model (Japanese) | 責任共有モデルを理解し、IAMやセキュリティ演習の責任範囲を明確にする | Muse VM | 無料枠内 |
| 4 | LP-001 | クラウド インフラストラクチャの概要: クラウドの概念について説明する | クラウドの基本概念と責任分界を整理し、3クラウド共通の土台にする | Muse VM | 無料枠内 |
| 5 | LP-002 | Azure のアーキテクチャとサービスについて説明する | Azureの主要サービスと可用性の選択軸を固める | Muse VM | 無料枠内 |
| 6 | LP-005 | AZ-104: Azure 管理者向けの前提条件 | CLI・ARM・Entraの前提をそろえる。リソースグループ操作までの軽量検証から始める | Muse VM | 無料枠内 |
| 7 | LP-006 | AZ-104: Azure での ID とガバナンスの管理 | 最小権限とタグポリシーを先に設計する。実装時の利用条件は要確認 | Muse VM | 要確認 |
| 8 | LP-045 | AZ-400: エンタープライズ DevOps のために Git を操作する | Gitの履歴・レビュー手順を整え、以後の学習ログとIaCを再利用できるようにする | Muse VM | 無料枠内 |
| 9 | HO-034 | Azure 上の Terraform の基礎 | Terraform基礎を習得し、手順を再現可能にする。まずローカルで構文検証し、applyは課金条件確認後 | Muse VM | 要確認 |
| 10 | LP-201 | Google Cloud の基礎 | GCPのプロジェクト/リソース階層と基本操作を確認する。ラボ/Proの適用条件を先に確認 | Muse VM | 要確認 |
<!-- /first_ten -->

## LLM-tool-setupの完了状況

<!-- aggregate:lt_status -->
| 区分 | 件数 |
| --- | --- |
| 保留 | 1 |
| 完了 | 12 |
| 未着手 | 8 |
<!-- /aggregate:lt_status -->

進捗管理G列の状態を正として **12 / 21件完了**。既知情報12件とは一致。完了率は57.14%。
完了ID: T-001（LT-001）, T-002（LT-002）, T-003（LT-003）, T-004（LT-004）, T-005（LT-005）, T-006（LT-006）, T-007（LT-007）, T-008（LT-008）, T-009（LT-009）, T-010（LT-010）, T-011（LT-011）, T-015（LT-015）。

Dashboard!D7の「6件完了」は古い手入力であり採用しない。DashboardのCOUNTIF/COUNTA数式は保持し、Python側で状態列を再集計する。T-016は保留、T-017以降には未完了の依存がある。T-018はvirtual keys/budgetに必要な永続DB等の前提を確認（T-009の元メモではDB未接続）。

## 検証

JSON **386件** / CSV **386データ行**。全セルを型に応じて復元し全項目・全フィールド一致を検証。CSVは改行を含むセルがある場合もcsv.DictReaderのレコード数を使い、物理行数とは区別する。
SUMMARYのクラウド/サービス/カテゴリ/レーン/課金リスク/優先度/LLM状態の全表を再読込し、JSONから再集計した値と照合する。ファイル別/シート別の採用件数・走査行数・空行・非データ行と全重複グループも照合する。IDの一意性、必須属性、元セルとの対応、統合表示の対応、依存ID、OCI接続前提、入力SHA-256の不変を確認する。実行時に不一致があれば失敗終了する。詳細はverification.json。
