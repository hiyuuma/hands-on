#!/usr/bin/env python3
"""Build Azure Learn hands-on catalog from Catalog API dumps (en-us + ja-jp).
Source of truth: raw/learn_catalog_en-us.json (+ ja-jp for Japanese titles/summaries).
Outputs: files/learn_hands_on_catalog.csv / .json
"""
import json, re, csv, html, collections, pathlib

BASE = pathlib.Path.home() / "workspace/hands-on/azure-learn-hands-on-catalog"
en = json.loads((BASE / "raw/learn_catalog_en-us.json").read_text())
ja = json.loads((BASE / "raw/learn_catalog_ja-jp.json").read_text())

units_en = {u["uid"]: u for u in en["units"]}
units_ja = {u["uid"]: u for u in ja["units"]}
mods_ja = {m["uid"]: m for m in ja["modules"]}
skills_ja = {s["uid"]: s for s in ja["appliedSkills"]}

def clean(text):
    if not text:
        return ""
    t = re.sub(r"<[^>]+>", " ", html.unescape(text))
    t = t.replace("*", "").replace("`", "")
    return re.sub(r"\s+", " ", t).strip()

def first_sentences(text, n=2):
    t = clean(text)
    parts = re.split(r"(?<=[。．.!?])\s*", t)
    parts = [p for p in parts if p]
    return "".join(parts[:n]) if parts else t[:300]

# ---------- Azure-family product set (justification recorded in LEDGER/SUMMARY) ----------
def is_azure_family(pid):
    return (
        pid == "azure"
        or pid.startswith("azure-")
        or pid == "entra" or pid.startswith("entra-")
        or pid == "microsoft-foundry" or pid.startswith("foundry-")
        or pid in {"defender-for-cloud", "microsoft-sentinel", "static-web-apps"}
    )

AZURE_BASIS_NOTE = (
    "products: 'azure'/'azure-*' (Azure services), 'entra'/'entra-*' (Microsoft Entra ID = Azure identity), "
    "'microsoft-foundry'/'foundry-*' (Microsoft Foundry / Azure AI Foundry), plus Azure-native security/static hosting "
    "ids without the azure prefix: defender-for-cloud, microsoft-sentinel, static-web-apps"
)

# ---------- Domain classification ----------
DOMAIN_RULES = [
    ("AIエージェント / Foundry", ["foundry-agent-service", "azure-bot-service", "agent-framework", "microsoft-agents"]),
    ("AI / 機械学習", ["azure-machine-learning", "azure-machine-learning-designer", "azure-machine-learning-studio",
                        "azure-openai", "microsoft-foundry", "foundry-models", "foundry-tools",
                        "azure-custom-vision", "azure-face", "azure-speech", "azure-translator-speech",
                        "azure-translator-text", "language-service", "document-intelligence", "content-safety",
                        "azure-vision-foundry-tools", "ai-builder", "azure-data-science-vm"]),
    ("検索 / RAG", ["azure-cognitive-search"]),
    ("コンテナ / Kubernetes", ["azure-kubernetes-service", "azure-container-apps", "azure-container-instances",
                                "azure-container-registry", "azure-redhat-openshift"]),
    ("ネットワーク", ["azure-virtual-network", "azure-dns", "azure-firewall", "azure-firewall-manager",
                        "azure-front-door", "azure-application-gateway", "azure-load-balancer", "azure-vpn-gateway",
                        "azure-expressroute", "azure-private-link", "azure-traffic-manager", "azure-virtual-wan",
                        "azure-cdn", "azure-network-watcher", "azure-ddos-protection", "azure-bastion",
                        "azure-web-application-firewall"]),
    ("ID / セキュリティ / ガバナンス", ["entra", "entra-id", "entra-external-id", "entra-id-protection",
                                          "entra-identity-governance", "entra-permissions-management", "entra-verified-id",
                                          "entra-workload-identities", "active-directory", "azure-rbac",
                                          "azure-key-vault", "azure-policy", "defender-for-cloud", "microsoft-sentinel",
                                          "azure-information-protection", "azure-disk-encryption", "microsoft-purview",
                                          "security-copilot", "azure-dedicated-hsm"]),
    ("サーバーレス / 統合", ["azure-functions", "azure-logic-apps", "azure-event-grid", "azure-event-hubs",
                              "azure-service-bus", "azure-api-management", "azure-signalr-service",
                              "azure-web-pubsub", "static-web-apps", "azure-app-configuration",
                              "azure-communication-services"]),
    ("データ / 分析", ["azure-cosmos-db", "azure-sql-database", "azure-sql-managed-instance",
                        "azure-sql-virtual-machines", "azure-sqlserver-vm", "azure-database-mysql",
                        "azure-database-postgresql", "azure-database-migration", "azure-data-factory",
                        "azure-data-explorer", "azure-data-lake", "azure-data-lake-storage", "azure-databricks",
                        "azure-synapse-analytics", "azure-stream-analytics", "azure-hdinsight", "fabric",
                        "azure-documentdb", "azure-table-storage", "azure-powerbi-embedded", "azure-data-box-family"]),
    ("ストレージ / バックアップ", ["azure-storage", "azure-storage-accounts", "azure-blob-storage", "azure-files",
                                     "azure-disk-storage", "azure-managed-disks", "azure-netapp-files",
                                     "azure-backup", "azure-site-recovery", "azure-storage-explorer"]),
    ("コンピューティング / アプリ", ["azure-virtual-machines", "azure-virtual-machines-windows", "azure-vm-scalesets",
                                       "azure-app-service", "azure-batch", "azure-cloud-services", "azure-cyclecloud",
                                       "azure-managed-lustre", "azure-virtual-desktop", "windows-365", "azure-spring-apps"]),
    ("DevOps / IaC", ["azure-devops", "azure-pipelines", "azure-boards", "azure-repos", "azure-artifacts",
                       "azure-test-plans", "azure-resource-manager", "azure-automation", "azure-blueprints",
                       "azure-managed-applications", "github", "github-copilot"]),
    ("監視 / 運用 / コスト", ["azure-monitor", "azure-log-analytics", "azure-cost-management", "azure-advisor",
                               "azure-service-health", "update-manager", "azure-app-testing"]),
    ("移行 / ハイブリッド", ["azure-migrate", "azure-arc", "azure-stack", "azure-stack-hub", "azure-local",
                              "azure-vmware-solution", "azure-us-government", "mscloud-sovereignty"]),
    ("IoT", ["azure-iot", "azure-iot-central", "azure-iot-edge", "azure-iot-hub", "defender-for-iot",
             "azure-digital-twins"]),
]

TITLE_FALLBACK = [
    ("検索 / RAG", ["knowledge mining", "ai search"]),
    ("AI / 機械学習", ["openai", "generative ai", "machine learning", "deep learning", "classification model", "content safety", "ai model"]),
    ("ネットワーク", ["network security", "virtual network", "firewall", "dns"]),
    ("データ / 分析", ["database", "sql", "data lake", "redis", "data with python", "analyze data"]),
    ("コンピューティング / アプリ", ["app service", "web app", "web application"]),
    ("ID / セキュリティ / ガバナンス", ["authentication and authorization", "security group"]),
]

def classify_domain(products, subjects, title=""):
    t = title.lower()
    if re.search(r"\brag\b", t) or "retrieval-augmented" in t:
        return "検索 / RAG"
    for domain, pids in DOMAIN_RULES:
        if any(p in products for p in pids):
            return domain
    for domain, keys in TITLE_FALLBACK:
        if any(k in t for k in keys):
            return domain
    return "Azure基礎 / 管理"

MONTH_BY_DOMAIN = {
    "AIエージェント / Foundry": ("2026-09", "AIエージェント"),
    "AI / 機械学習": ("2026-07", "生成AIアプリ基礎"),
    "検索 / RAG": ("2026-08", "RAG / 検索 / データ活用"),
    "コンテナ / Kubernetes": ("2026-11", "コンテナ / Kubernetes"),
    "ネットワーク": ("2026-12", "ネットワーク / 閉域 / IAM"),
    "ID / セキュリティ / ガバナンス": ("2026-12", "ネットワーク / 閉域 / IAM"),
    "サーバーレス / 統合": ("2026-10", "サーバーレス / イベント駆動"),
    "データ / 分析": ("2027-03", "データ基盤 / 分析"),
    "ストレージ / バックアップ": ("2027-03", "データ基盤 / 分析"),
    "コンピューティング / アプリ": ("2026-10", "サーバーレス / イベント駆動"),
    "DevOps / IaC": ("2027-01", "IaC / CI-CD"),
    "監視 / 運用 / コスト": ("2027-02", "監視 / 運用 / コスト"),
    "移行 / ハイブリッド": ("2027-06", "総合演習 / Capstone"),
    "IoT": ("2027-06", "総合演習 / Capstone"),
    "Azure基礎 / 管理": ("2026-07", "生成AIアプリ基礎"),
}

NICHE_HINTS = ["sap", "quantum", "cyclecloud", "data-box", "hsm", "lustre", "vmware", "stack", "hololens", "mrtk"]

def priority(domain, products, levels, title, kind, azure_related=True):
    t = title.lower()
    if kind == "applied_skill":
        if azure_related:
            return "高", "Applied Skillsはホスト型ラボ評価で資格証明が得られ、件数も有限なため優先度高"
        return "低", "Applied SkillsだがAzure以外（M365/Dynamics/開発一般）のため参考扱い"
    if domain == "コンテナ / Kubernetes":
        return "高", "2026-11の月テーマ（コンテナ/Kubernetes）に直結"
    if domain in ("ネットワーク", "ID / セキュリティ / ガバナンス"):
        return "高", "2026-12の月テーマ（ネットワーク/閉域/IAM）に直結"
    if domain == "AIエージェント / Foundry":
        return "高", "AIエージェント/Foundryはユーザーの重点テーマ（2026-09）"
    if domain == "サーバーレス / 統合" and "azure-functions" in products:
        return "高", "サーバーレスの中核（Functions）で2026-10テーマに直結"
    if any(h in t for h in NICHE_HINTS) or any(h in p for p in products for h in NICHE_HINTS):
        return "低", "ニッチ領域（SAP/Quantum/HPC等）で現在の学習計画との接点が薄い"
    if domain in ("AI / 機械学習", "検索 / RAG", "データ / 分析", "監視 / 運用 / コスト", "DevOps / IaC", "サーバーレス / 統合"):
        return "中", f"{domain}は学習計画の月テーマに対応"
    if levels == ["beginner"] and domain == "Azure基礎 / 管理":
        return "中", "基礎モジュール。AZ-900/AZ-104系の土台として有用"
    return "中", "Azure実務の周辺知識として有用"

rows = []
stats = {}

# ---------- A) Applied Skills (all 37) ----------
azure_skill_count = 0
for s in en["appliedSkills"]:
    products = s.get("products", [])
    azure_related = any(is_azure_family(p) for p in products) or "azure" in s["title"].lower()
    if azure_related:
        azure_skill_count += 1
    domain = classify_domain(products, s.get("subjects", []), s["title"])
    month, theme = MONTH_BY_DOMAIN.get(domain, ("", ""))
    pri, reason = priority(domain, products, s.get("levels", []), s["title"], "applied_skill", azure_related)
    js = skills_ja.get(s["uid"], {})
    rows.append({
        "kind": "applied_skill",
        "uid": s["uid"],
        "title": s["title"],
        "title_ja": js.get("title", ""),
        "url": s["url"],
        "url_ja": js.get("url", ""),
        "duration_in_minutes": "",  # API has no duration field; see SUMMARY.md for the FAQ vs page-display discrepancy
        "levels": ";".join(s.get("levels", [])),
        "roles": ";".join(s.get("roles", [])),
        "products": ";".join(products),
        "subjects": ";".join(s.get("subjects", [])),
        "domain": domain,
        "main_services": ";".join(products),
        "summary": first_sentences(s.get("summary", "")),
        "summary_ja": first_sentences(js.get("summary", "")) if js else "",
        "exercise_units": "",
        "exercise_unit_count": "",
        "exercise_minutes_total": "",
        "azure_related": "yes" if azure_related else "no",
        "azure_basis": "applied-skill product/title Azure判定",
        "plan_month": month,
        "plan_theme": theme,
        "priority_for_user": pri,
        "priority_reason_ja": reason,
        "assessment_format": "interactive lab (virtual environment; tasks given via email messages in the lab; 72-hour wait to relaunch after launching)",
        "last_modified": s.get("last_modified", ""),
    })
stats["applied_skills_total"] = len(en["appliedSkills"])
stats["applied_skills_azure_related"] = azure_skill_count

# ---------- B) Azure modules containing Exercise units ----------
exercise_unit_uids = {uid for uid, u in units_en.items() if u["title"].startswith("Exercise")}
stats["exercise_units_total_all_products"] = len(exercise_unit_uids)

azure_modules = []
tier_counts = collections.Counter()
total_exercise_units_azure = 0
for m in en["modules"]:
    ex_uids = [u for u in m.get("units", []) if u in exercise_unit_uids]
    if not ex_uids:
        continue
    products = m.get("products", [])
    by_product = any(is_azure_family(p) for p in products)
    by_title = "azure" in m["title"].lower()
    if by_product:
        basis = "product"
        tier_counts["product"] += 1
    elif by_title:
        basis = "title"
        tier_counts["title_only"] += 1
    else:
        continue
    azure_modules.append((m, ex_uids, basis))

for m, ex_uids, basis in azure_modules:
    products = m.get("products", [])
    domain = classify_domain(products, m.get("subjects", []), m["title"])
    month, theme = MONTH_BY_DOMAIN.get(domain, ("", ""))
    pri, reason = priority(domain, products, m.get("levels", []), m["title"], "module")
    if basis == "title":
        pri, reason = "低", "タイトルにAzureを含むが製品タグは他製品（Dynamics 365 / Teams等）が主体のため参考扱い"
    jm = mods_ja.get(m["uid"], {})
    ex_list = []
    ex_minutes = 0
    for uid in ex_uids:
        u = units_en[uid]
        ju = units_ja.get(uid, {})
        ex_minutes += u.get("duration_in_minutes") or 0
        ex_list.append(f"{u['title']} ({u.get('duration_in_minutes','?')} min)" + (f" / {ju['title']}" if ju else ""))
    total_exercise_units_azure += len(ex_uids)
    rows.append({
        "kind": "azure_exercise_module",
        "uid": m["uid"],
        "title": m["title"],
        "title_ja": jm.get("title", ""),
        "url": m["url"],
        "url_ja": jm.get("url", ""),
        "duration_in_minutes": m.get("duration_in_minutes", ""),
        "levels": ";".join(m.get("levels", [])),
        "roles": ";".join(m.get("roles", [])),
        "products": ";".join(products),
        "subjects": ";".join(m.get("subjects", [])),
        "domain": domain,
        "main_services": ";".join([p for p in products if is_azure_family(p)] or products),
        "summary": first_sentences(m.get("summary", "")),
        "summary_ja": first_sentences(jm.get("summary", "")) if jm else "",
        "exercise_units": " | ".join(ex_list),
        "exercise_unit_count": len(ex_uids),
        "exercise_minutes_total": ex_minutes,
        "azure_related": "yes",
        "azure_basis": basis,
        "plan_month": month,
        "plan_theme": theme,
        "priority_for_user": pri,
        "priority_reason_ja": reason,
        "assessment_format": "",
        "last_modified": m.get("last_modified", ""),
    })

stats["azure_exercise_modules"] = len(azure_modules)
stats["azure_exercise_modules_by_basis"] = dict(tier_counts)
stats["exercise_units_in_azure_modules"] = total_exercise_units_azure
stats["modules_total_api"] = len(en["modules"])
stats["units_total_api"] = len(en["units"])
stats["modules_with_exercises_all_products"] = sum(
    1 for m in en["modules"] if any(u in exercise_unit_uids for u in m.get("units", [])))

(BASE / "files").mkdir(parents=True, exist_ok=True)
fields = list(rows[0].keys())
with open(BASE / "files/learn_hands_on_catalog.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    w.writerows(rows)
with open(BASE / "files/learn_hands_on_catalog.json", "w", encoding="utf-8") as f:
    json.dump({"generated_from": "Microsoft Learn Catalog API (en-us + ja-jp), fetched 2026-11-16",
               "azure_product_basis": AZURE_BASIS_NOTE, "stats": stats, "items": rows}, f, ensure_ascii=False, indent=1)
with open(BASE / "raw/build_stats.json", "w", encoding="utf-8") as f:
    json.dump(stats, f, ensure_ascii=False, indent=1)
print(json.dumps(stats, ensure_ascii=False, indent=1))
print("rows:", len(rows))
print("domain counts:", collections.Counter(r["domain"] for r in rows))
print("priority counts:", collections.Counter(r["priority_for_user"] for r in rows))
