# Microsoft Learn（Azure）ハンズオン全件カタログ — チェックポイント台帳

開始: 2026-11-16 12:41 JST（ユーザーが「可能な限り全件」を承認）
主担当レーン: Muse サブエージェント 1本。Muse 本体は台帳管理・検収。
成果物: ~/workspace/hands-on/azure-learn-hands-on-catalog/files/（スプレッドシート＋要約）

## S0 収集方法の確定 — 完了（Muse 本体が実測）
- Microsoft Learn Catalog API が公開・無認証で使える: https://learn.microsoft.com/api/catalog/?locale=en-us&types=modules,appliedSkills
- 実測 (2026-11-16): modules 3,473 / units 28,004 / learningPaths 834 / appliedSkills 37 / courses 135
- 生データを raw/learn_catalog_en-us.json に保存済み（14MB）
- ユニットの type は全て "unit" で演習判別はできないが、タイトルが "Exercise - " で始まるユニットが 2,367 件あり、これがハンズオン演習の実体
- 演習ユニットを含むモジュールは 1,388 件、そのうち products に 'azure' を含むものは 203 件（他に azure 系 product id やタイトル判定で広がる可能性あり、担当が精査）
- Applied Skills は全 37 件（カタログAPI内）。Azure 関連の切り分けは担当が行う

## ステージ
- [x] S0 方法確定
- [x] S1 Applied Skills 全件の詳細化 — 37件全件（Azure関連21件）。所要時間はAPIに無く、公式FAQ（30/45分）と個別ページ表示（2 hr の例複数）が食い違うため空欄＋SUMMARYに明記。形式は資格ページのサンプル確認で確定（インタラクティブラボ、72時間再挑戦待ち）
- [x] S2 Azure 演習モジュール全件 — 513モジュール／演習ユニット798件。製品集合の定義: `azure`/`azure-*`、`entra`/`entra-*`（Entra ID=AzureのID基盤）、`microsoft-foundry`/`foundry-*`（Azure AI Foundry）、接頭辞なしのAzureネイティブ製品 defender-for-cloud / microsoft-sentinel / static-web-apps。これで508件、タイトルにAzureを含むもの（他製品主体）5件を basis=title で追加。S0の203件は製品タグが正確に `azure` のみの数え方だった
- [x] S3 分類・日本語要約・学習計画対応付け — ドメイン機械分類（製品タグ＋タイトル補正）、日本語タイトル/要約は ja-jp API の公式訳を全550行で取得、plan_month は月テーマ対応、優先度 高120/中385/低45
- [x] S4 成果物 — files/learn_hands_on_catalog.csv / .json（550行）、files/SUMMARY.md、生成スクリプト build_catalog.py
- [x] S5 検収 — 独立再集計（ユニット側から再計算: 演習ユニット2,367 / 演習含むモジュール1,388）と一致、カタログのuid重複0、全URLが learn.microsoft.com、CSV行数=JSON行数=550

## 裏取り事項
- Learn の無料サンドボックス終了説 → **公式FAQで確定**: 「Sandboxes are no longer available. To complete exercises in training modules, you'll need access to an Azure subscription... free 30-day Azure trial or a pay-as-you-go subscription.」出典 https://learn.microsoft.com/en-us/training/support/faq 。Applied Skills の評価ラボはホスト型仮想環境のため自分のサブスクリプション不要

## チェックバック
- 初回チェック: 2026-11-16 14:37 JST（cron google-azure-catalog-check1）
- 主担当レーン: Muse サブエージェント 1本（2026-11-16 12:43 起動）
