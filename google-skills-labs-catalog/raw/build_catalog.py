import json, re, csv, pathlib
from collections import Counter
base = pathlib.Path.home()/"workspace/hands-on/google-skills-labs-catalog"
items = []
seen_url, seen_title = {}, {}

def norm_title(t): return re.sub(r'[^a-z0-9]+',' ', t.lower()).strip()
def url_id(u):
    m = re.search(r'/(focuses|course_templates|paths)/(\d+)', u or '')
    return f"{m.group(1)}/{m.group(2)}" if m else None

def add(it):
    uid = url_id(it.get("url",""))
    key_t = norm_title(it["title"])
    if uid and uid in seen_url:
        # merge: fill blanks
        ex = seen_url[uid]
        for k,v in it.items():
            if v and not ex.get(k): ex[k]=v
        return
    if not uid and key_t in seen_title: return
    items.append(it)
    if uid: seen_url[uid]=it
    seen_title[key_t]=it

# 1) search batches
for f in sorted((base/"raw/partials").glob("batch*.json")):
    for it in json.loads(f.read_text()):
        it.setdefault("source_group","web search / page open")
        add(it)

# 2) user plan GCP100
plan = json.loads((base/"raw/gcp100_plan.json").read_text())
type_map = {"Lab":"lab","Skill badge":"course-with-labs","Course":"course-with-labs","Learning Path":"path","Capstone/Search":"course-with-labs"}
for x in plan:
    fmt = type_map.get(x["type"],"course-with-labs")
    add({"title": x["title"], "url": x["url"] or "", "format": fmt,
         "level": x["level"] or "", "source": f"user plan GoogleCloud_100 No.{x['no']} ({x['url_type']})",
         "source_group":"user plan file", "plan_domain": x["domain"], "plan_week": x["week"],
         "note": "" if x["url_type"]=="Direct content" else "URLはカタログ検索リンク（計画表記載）。直接URLは未確認"})

# 3) 65-hands-on plan GCP skills.google items (from inbox xlsx, extracted in-session)
gcp65 = [
 ("2026-07","Gemini と Streamlit を使用した生成 AI アプリの開発","https://www.skills.google/paths/236/course_templates/978?locale=ja","course-with-labs"),
 ("2026-08","Gemini と Imagen を使用した実際の AI アプリケーションの構築","https://www.skills.google/course_templates/1076?locale=ja","course-with-labs"),
 ("2026-09","Build intelligent agents with Agent Development Kit","https://www.skills.google/course_templates/1382?locale=ja","course-with-labs"),
 ("2026-09","ADK と Agent Engine を使用してマルチエージェントシステムをデプロイする","https://www.skills.google/course_templates/1275?locale=ja","course-with-labs"),
 ("2026-10","Cloud Run でのサーバーレス アプリケーションの開発","https://www.skills.google/course_templates/741?locale=ja","course-with-labs"),
 ("2026-10","Cloud Run Functions: 3 Ways","https://www.skills.google/course_templates/696?locale=ja","course-with-labs"),
 ("2026-11","Manage Kubernetes in Google Cloud","https://www.skills.google/course_templates/783?locale=ja","course-with-labs"),
 ("2026-12","Associate Cloud Engineer 認定資格 学習パス","https://www.skills.google/paths/11?locale=ja","path"),
 ("2027-01","Google Cloud で Terraform を使ってみる","https://www.skills.google/course_templates/443?locale=ja","course-with-labs"),
 ("2027-01","Google CloudにおけるTerraformを使用したインフラストラクチャの構築","https://www.skills.google/course_templates/636?locale=ja","course-with-labs"),
 ("2027-02","Monitor and Manage Google Cloud Resources","https://www.skills.google/course_templates/653?locale=ja","course-with-labs"),
 ("2027-03","Professional Data Engineer 認定資格 学習パス","https://www.skills.google/paths/16?locale=ja","path"),
 ("2027-04","Professional Machine Learning Engineer 認定資格 学習パス","https://www.skills.google/paths/17?locale=ja","path"),
 ("2027-05","Professional Cloud Architect 認定資格 学習パス","https://www.skills.google/paths/12?locale=ja","path"),
]
for month, title, url, fmt in gcp65:
    add({"title": title, "url": url, "format": fmt, "source":"user plan 65-hands-on (GCP)", "source_group":"user plan file", "plan_month_hint": month})

# ---- classification ----
RULES = [
 ("AIエージェント", ["agent development kit","adk","agent2agent","a2a","multi-agent","agent engine","agents with"], ["Agent Development Kit (ADK)","Vertex AI Agent Engine"]),
 ("生成AI / Gemini", ["gemini","imagen","vertex ai","gen ai","genai","multimodal","document ai","machine learning","mlops","bigquery ml","tensorflow","ai applications","innovation","lakehouse data\""], ["Vertex AI","Gemini"]),
 ("コンテナ / Kubernetes", ["kubernetes","gke","anthos","container","docker","istio"], ["Google Kubernetes Engine"]),
 ("サーバーレス / アプリ開発", ["cloud run","cloud functions","serverless","app engine","firebase","firestore","flask","website","web app"], ["Cloud Run"]),
 ("データ / 分析", ["bigquery","dataflow","dataproc","looker","lookml","data warehouse","data lake","lakehouse","bigtable","data fusion","composer","predictive","data analyst","data engineer","insights from","connected sheets","spans and"], ["BigQuery"]),
 ("データベース", ["cloud sql","spanner","alloydb","database","datastore"], ["Cloud SQL / Spanner / AlloyDB"]),
 ("ネットワーク", ["vpc","network","load balancing","cloud dns","cloud nat","private google access","hybrid connectivity"], ["VPC / Cloud Load Balancing"]),
 ("セキュリティ / IAM", ["iam","identity","security","kms","chronicle","siem","sensitive data","access & identity","trustとセキュリティ","信頼とセキュリティ"], ["Cloud IAM"]),
 ("ストレージ", ["cloud storage","filestore","storage"], ["Cloud Storage"]),
 ("DevOps / IaC / 運用", ["terraform","cloud build","monitoring","observability","devops","sre","logging","error reporting","operations","costs for google kubernetes","infrastructure"], ["Terraform / Cloud Build / Cloud Monitoring"]),
 ("コンピュート / 基礎", ["compute engine","virtual machine","cloud sdk","基礎","fundamentals","core infrastructure","インフラストラクチャ","getting started","cloud architect","cloud engineer","cloud developer","modernization","モダナイゼーション"], ["Compute Engine"]),
 ("API / 統合", ["apigee","api gateway","pub/sub","apps script","messaging"], ["Apigee / Pub/Sub"]),
 ("Workspace / ChromeOS", ["workspace","chromeos","chrome os","admin console"], ["Google Workspace / ChromeOS"]),
]
def classify(title):
    t = title.lower()
    for dom, kws, svcs in RULES:
        if any(k in t for k in kws): return dom, svcs
    return "その他", []

MONTH = {"コンテナ / Kubernetes":"2026-11","ネットワーク":"2026-12","セキュリティ / IAM":"2026-12","AIエージェント":"2026-09","生成AI / Gemini":"2026-07","サーバーレス / アプリ開発":"2026-10","データ / 分析":"2027-03","データベース":"2027-03","DevOps / IaC / 運用":"2027-01","ストレージ":"2026-07","コンピュート / 基礎":"2026-07","API / 統合":"2026-10","Workspace / ChromeOS":"","その他":""}
HIGH = {"コンテナ / Kubernetes","ネットワーク","セキュリティ / IAM","AIエージェント","生成AI / Gemini","サーバーレス / アプリ開発","データ / 分析"}
SUMMARY = {
 "AIエージェント":"ADK／Vertex AI系のエージェント構築・デプロイを実環境で試すハンズオン。",
 "生成AI / Gemini":"Gemini／Vertex AIを使った生成AIアプリやマルチモーダル処理を実習するハンズオン。",
 "コンテナ / Kubernetes":"GKEクラスタの構築・運用やコンテナのデプロイを実習するハンズオン。",
 "サーバーレス / アプリ開発":"Cloud Run／Functions／Firebase等でサーバーレスアプリを構築・デプロイするハンズオン。",
 "データ / 分析":"BigQueryやデータパイプラインを使ったデータ処理・分析を実習するハンズオン。",
 "データベース":"マネージドDBの作成・管理・移行を実習するハンズオン。",
 "ネットワーク":"VPCやロードバランシングなどネットワーク構成を実習するハンズオン。",
 "セキュリティ / IAM":"IAMやセキュリティ設定を実習するハンズオン。",
 "ストレージ":"Cloud Storage等のストレージ操作を実習するハンズオン。",
 "DevOps / IaC / 運用":"Terraform／CI-CD／監視など運用・自動化を実習するハンズオン。",
 "コンピュート / 基礎":"Compute EngineやGoogle Cloud基礎を実習するハンズオン／コース。",
 "API / 統合":"API管理やメッセージング連携を実習するハンズオン。",
 "Workspace / ChromeOS":"管理コンソールでのデバイス／ユーザー管理を実習するラボ。",
 "その他":"Google Skills上のハンズオンコンテンツ（詳細はタイトル参照）。",
}
for it in items:
    dom, svcs = classify(it["title"])
    it["domain"] = dom; it["main_services"] = "; ".join(svcs)
    it["summary_ja"] = SUMMARY[dom]
    it["plan_month"] = it.get("plan_month_hint") or MONTH.get(dom,"")
    if dom in HIGH: it["priority_for_user"]="高"; it["priority_reason"]="ユーザーの月テーマ／重点領域（コンテナ・ネットワーク/IAM・エージェント・生成AI・サーバーレス・データ）に直結"
    elif dom in ("データベース","DevOps / IaC / 運用","ストレージ","コンピュート / 基礎","API / 統合"): it["priority_for_user"]="中"; it["priority_reason"]="基盤・運用系として計画の土台になる"
    else: it["priority_for_user"]="低"; it["priority_reason"]="重点領域の周辺、または対象外寄り（Workspace等）"
    it.setdefault("duration",""); it.setdefault("credits",""); it.setdefault("level",""); it.setdefault("code",""); it.setdefault("language","")
    # clean URL: strip locale/query for canonical catalog URL when it's a content URL
    u = it.get("url","")
    m = re.match(r'(https://www\.skills\.google/(?:paths/\d+/)?(?:focuses|course_templates|paths)/\d+)', u)
    if m: it["url"] = m.group(1)

items.sort(key=lambda x:(x["domain"], x["title"].lower()))
out = base/"files"
fields = ["title","url","format","code","domain","main_services","level","duration","credits","language","summary_ja","plan_month","priority_for_user","priority_reason","source","note"]
with open(out/"google_skills_labs_catalog.csv","w",newline="",encoding="utf-8-sig") as f:
    w=csv.DictWriter(f, fieldnames=fields, extrasaction="ignore"); w.writeheader()
    for it in items: w.writerow(it)
(out/"google_skills_labs_catalog.json").write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
(base/"raw/labs_raw.json").write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
print("total", len(items))
print("format", Counter(x["format"] for x in items))
print("domain", Counter(x["domain"] for x in items))
print("source_group", Counter(x.get("source_group","") for x in items))
print("with direct content url", sum(1 for x in items if re.search(r'/(focuses|course_templates|paths)/\d+$', x.get("url",""))))
print("search-link url", sum(1 for x in items if "catalog?locale" in x.get("url","")))
print("no url", sum(1 for x in items if not x.get("url")))
