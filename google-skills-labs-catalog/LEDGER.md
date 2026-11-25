# Google Skills ハンズオン全件カタログ — チェックポイント台帳

開始: 2026-11-16 12:41 JST（ユーザーが「可能な限り全件」を承認）
主担当レーン: Muse サブエージェント 1本。Muse 本体は台帳管理・検収。
成果物: ~/workspace/hands-on/google-skills-labs-catalog/files/（スプレッドシート＋要約）

## S0 収集方法 — 一部確定
- 公式の打ち出し: プラットフォーム全体で約3,000コース/ラボ、ハンズオンラボ 700超（Google 発表）。旧 Skills Boost 系カタログは 1,300超のラボという情報もあり、母数の定義を担当が公式ページで確認する
- skills.google/catalog は JS 描画でテキスト抽出が薄い（curl は 134 バイト、browser.open でも概要のみ）。AWS編と同じく「検索エンジン経由の発見＋個別ページレンダリング」が本線
- 個別コンテンツ URL 形式: /course_templates/<id>, /paths/<id>, /labs 系。コースページは含まれるアクティビティ（ラボ等）を列挙する
- API の当たり付けは時間上限を設けて試し、ダメなら検索ルートに固定する

## ステージ
- [x] S0 母数と収集ルートの確定（2026-11-16: 公開APIなし→検索＋個別ページ＋計画表の3ルートに確定。母数は公式「700+ labs and courses」表記と約3,000件プラットフォームを併記）
- [x] S1 全件収集 → raw/partials/batch01〜06.json にバッチ保存済み
- [x] S2 重複排除・総数確定: **176件**（lab 60 / course-with-labs 105 / path 11）。カバレッジ注記は files/SUMMARY.md
- [x] S3 分類＋学習計画対応付け（plan_month / priority_for_user を全件付与）
- [x] S4 成果物: files/google_skills_labs_catalog.csv / .json、files/SUMMARY.md
- [x] S5 検収: course_templates/978（45分・Intermediate）と /783（30分・Intermediate、kubectl/GKE/CD の説明）を実ページで照合し一致。783 の時間・レベルをカタログへ反映済み

## 収集ルートの内訳
- Web検索・ページ表示で発見: 70件
- ユーザー計画表（GoogleCloud_100＋65本計画のGCP分）由来: 106件

## 注意
- 「手を動かせるもの」が対象: ラボ単体＋ラボを含むコース（course_templates）。動画のみのコースは対象外と明記して区別する
- 取れなかった分は推測で埋めず、カバレッジとして正直に報告する

## チェックバック
- 初回チェック: 2026-11-16 14:37 JST（cron google-azure-catalog-check1）
- 主担当レーン: Muse サブエージェント 1本（2026-11-16 12:43 起動）
