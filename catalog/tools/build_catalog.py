#!/usr/bin/env python3
"""Read the three input workbooks without saving them; rebuild and verify catalog/.

Requires Python 3 and openpyxl 3.1.2. No network, subprocesses or cloud APIs.
Run from any directory: python3 /path/to/catalog/tools/build_catalog.py
CSV: plain scalar strings; numbers, booleans, null, lists and objects use JSON
notation. Lists/objects occupy a single properly quoted CSV cell.
All editorial decisions live here; source_audit.json retains every input row.
"""
from __future__ import annotations

import csv
import hashlib
import itertools
import json
import posixpath
import re
import warnings
import zipfile
from collections import Counter, defaultdict
from datetime import date, datetime
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from xml.etree import ElementTree as ET

import openpyxl

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "catalog"
HO_FILE = "cloud-hands-on-1year-plan.xlsx"
LP_FILE = "cloud-learning-300-plan.xlsx"
LT_FILE = "LLM-tool-setup.xlsx"
FILES = [HO_FILE, LP_FILE, LT_FILE]
EXPECTED = {HO_FILE: 65, LP_FILE: 300, LT_FILE: 21}
LP_SHEETS = ["Azure_100", "AWS_100", "GoogleCloud_100"]
LANES = ["Muse VM", "OCI", "Modal", "Colab", "Codespaces", "ローカルWindows"]
RISKS = ["無料枠内", "有料リソース必要", "要確認"]
PRIORITIES = ["高", "中", "低"]
NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
      "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"}

HO_COLUMNS = ["source_id", "month_id", "monthly_theme", "cloud_original",
              "category_original", "priority_original", "japanese_support", "title",
              "url", "planned_hours", "status", "planned_start", "planned_end",
              "completed_date", "progress_formula", "notes"]
LP_COLUMNS = ["source_id", "cloud_original", "category_original", "phase", "level",
              "content_type", "title", "access_note", "url_type", "url",
              "learning_key_points", "practical_task", "target_outcome",
              "priority_original", "recommended_week"]
LT_COLUMNS = ["source_id", "phase", "title", "purpose", "priority_original", "owner",
              "status", "dependencies_original", "next_action", "deadline", "notes"]

# Sheet roles also document why supporting tables are not independent catalog items.
SHEET_ROLES = {
    HO_FILE: {
        "00_Dashboard": ("集計・説明", [4, 10]),
        "01_年間ロードマップ": ("月別の集約計画（12か月）", [4]),
        "02_ハンズオン一覧": ("主データ", [4]),
        "03_週次計画": ("週次の集約計画（52週）", [4]),
        "04_成果物管理": ("主データに対する成果物管理", [4]),
        "05_比較メモ": ("比較メモのテンプレート", [4]),
        "99_リスト": ("入力規則の凡例・選択肢", [1]),
    },
    LP_FILE: {
        "Overview": ("集計・説明", [6]),
        "52w Plan": ("主データNo.を参照する週次計画", [1]),
        "All_300": ("クラウド別主データの統合表示（全列照合）", [1]),
        **{s: ("主データ", [1]) for s in LP_SHEETS},
        "Capstones": ("300件の横断的な成果物・総合演習ガイド", [1]),
    },
    LT_FILE: {
        "Lists": ("入力規則の凡例・選択肢", [1]),
        "Dashboard": ("集計・説明（手書き件数は状態列より優先しない）", [5, 14]),
        "ツール別構成": ("ツール別の構成参照表", [1]),
        "構成方針": ("構成方針の参照表", [1]),
        "進捗管理": ("主データ", [1]),
        "リスク・論点": ("実行時のリスク参照表", [1]),
        "参考URL": ("資料・URLの参照表", [1]),
    },
}


def clean(value):
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    return value


def dump(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=False)


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compact_ranges(numbers):
    numbers = sorted(set(numbers))
    groups = []
    for _, group in itertools.groupby(enumerate(numbers), lambda pair: pair[1] - pair[0]):
        values = [v for _, v in group]
        groups.append(str(values[0]) if len(values) == 1 else f"{values[0]}-{values[-1]}")
    return ", ".join(groups) or "なし"


def xml_metadata(path):
    """Read merged regions and hyperlink relationships missed by ReadOnlyCell."""
    result = {}
    with zipfile.ZipFile(path) as archive:
        workbook = ET.fromstring(archive.read("xl/workbook.xml"))
        rels = ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
        targets = {r.attrib["Id"]: r.attrib["Target"] for r in rels}
        for sheet in workbook.findall("m:sheets/m:sheet", NS):
            target = targets[sheet.attrib[f"{{{NS['r']}}}id"]]
            entry = target.lstrip("/") if target.startswith("/") else posixpath.normpath("xl/" + target)
            node = ET.fromstring(archive.read(entry))
            rel_entry = posixpath.join(posixpath.dirname(entry), "_rels", posixpath.basename(entry) + ".rels")
            links = {}
            if rel_entry in archive.namelist():
                links = {r.attrib["Id"]: r.attrib["Target"]
                         for r in ET.fromstring(archive.read(rel_entry))}
            result[sheet.attrib["name"]] = {
                "merged_ranges": [m.attrib["ref"] for m in node.findall("m:mergeCells/m:mergeCell", NS)],
                "hyperlinks": [{"cell": h.attrib["ref"],
                                "target": links.get(h.attrib.get(f"{{{NS['r']}}}id"), h.attrib.get("location"))}
                               for h in node.findall("m:hyperlinks/m:hyperlink", NS)],
            }
    return result


def read_sources():
    sources, audit = {}, []
    for name in FILES:
        path = ROOT / "inbox" / name
        before = sha(path)
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            formulas = openpyxl.load_workbook(path, read_only=True, data_only=False, keep_links=False)
            cached = openpyxl.load_workbook(path, read_only=True, data_only=True, keep_links=False)
            metadata = xml_metadata(path)
            sheets = {}
            try:
                for sheet in formulas:
                    # Some input sheets have no dimension record. Traverse the XML to EOF.
                    sheet.reset_dimensions()
                    cached[sheet.title].reset_dimensions()
                    rows = [[clean(v) for v in r] for r in sheet.iter_rows(values_only=True)]
                    caches = [[clean(v) for v in r] for r in cached[sheet.title].iter_rows(values_only=True)]
                    if sheet.title not in SHEET_ROLES[name]:
                        raise ValueError(f"未定義シートの扱いを明示してください: {name}/{sheet.title}")
                    role, headers = SHEET_ROLES[name][sheet.title]
                    details = []
                    for number, values in enumerate(rows, 1):
                        formula_values = {}
                        for j, value in enumerate(values):
                            if isinstance(value, str) and value.startswith("="):
                                cr = caches[number - 1] if number <= len(caches) else []
                                formula_values[openpyxl.utils.get_column_letter(j + 1)] = cr[j] if j < len(cr) else None
                        details.append({"row": number, "kind": "blank" if not any(v is not None for v in values)
                                        else "header" if number in headers else "supporting",
                                        "values": values, "formula_cached_values": formula_values})
                    sheets[sheet.title] = {
                        "source_file": name, "source_sheet": sheet.title, "role": role,
                        "observed_rows": len(rows), "observed_columns": max(map(len, rows), default=0),
                        "headers": [{"row": h, "columns": [
                            {"column": openpyxl.utils.get_column_letter(j + 1), "header": v}
                            for j, v in enumerate(rows[h - 1])]} for h in headers],
                        **metadata[sheet.title], "rows": details,
                    }
            finally:
                formulas.close()
                cached.close()
        if sha(path) != before:
            raise ValueError(f"入力のハッシュが読み取り中に変化: {name}")
        file_audit = {"source_file": name, "sha256": before, "read_only": True,
                      "reader_warnings": sorted({str(w.message) for w in caught}),
                      "sheets": list(sheets.values())}
        sources[name] = sheets
        audit.append(file_audit)
    return sources, audit


def row_values(sources, filename, sheet):
    return sources[filename][sheet]["rows"]


def source_ref(filename, sheet, row, role="primary"):
    return {"source_file": filename, "source_sheet": sheet, "source_row": row, "role": role}


def parse_sheet(sources, filename, sheet, names, required_header, id_pattern):
    data = sources[filename][sheet]
    header = data["headers"][0]
    values = [c["header"] for c in header["columns"]]
    if values[:len(required_header)] != required_header or len(values) != len(names):
        raise ValueError(f"列構成が変化: {filename}/{sheet}: {values!r}")
    parsed = []
    for row in data["rows"]:
        if row["row"] <= header["row"] or row["kind"] == "blank":
            continue
        vals = row["values"] + [None] * (len(names) - len(row["values"]))
        raw = dict(zip(names, vals))
        if not re.fullmatch(id_pattern, str(raw["source_id"])):
            raise ValueError(f"未判定の非空行（小計等を明示分類してください）: {filename}/{sheet}:{row['row']}")
        row["kind"] = "data"
        title = raw.get("title")
        inferred = not bool(title)
        if inferred:
            title = raw.get("practical_task") or raw.get("purpose") or raw.get("notes") or f"{sheet} 項目 {raw['source_id']}"
        cells = []
        for j, value in enumerate(vals):
            column = openpyxl.utils.get_column_letter(j + 1)
            cells.append({"column": column, "header": values[j], "value": value,
                          "cached_value": row["formula_cached_values"].get(column)})
        item = {
            "id": None, "source_file": filename, "source_sheet": sheet,
            "source_row": row["row"], "source_id": str(raw["source_id"]),
            "source_references": [source_ref(filename, sheet, row["row"])],
            "title": str(title), "title_inferred": inferred,
            "title_note": "元表にタイトルがないため内容から補完" if inferred else "元表のタイトルを保持",
            "cloud": None, "cloud_reason": None, "service": None, "services": [],
            "service_reason": None, "category": None,
            "status": raw.get("status"), "is_completed": raw.get("status") == "完了" if raw.get("status") else None,
            "url": raw.get("url"), "reference_urls": [],
            "phase": raw.get("phase"), "level": raw.get("level"),
            "content_type": raw.get("content_type"), "access_note": raw.get("access_note"),
            "url_type": raw.get("url_type"), "notes": raw.get("notes"),
            "planned_hours": raw.get("planned_hours"), "month_id": raw.get("month_id"),
            "monthly_theme": raw.get("monthly_theme"), "recommended_week": raw.get("recommended_week"),
            "planned_start": raw.get("planned_start"), "planned_end": raw.get("planned_end"),
            "completed_date": raw.get("completed_date"), "deadline": raw.get("deadline"),
            "owner": raw.get("owner"), "purpose": raw.get("purpose"),
            "next_action": raw.get("next_action"), "learning_key_points": raw.get("learning_key_points"),
            "practical_task": raw.get("practical_task"), "target_outcome": raw.get("target_outcome"),
            "japanese_support": raw.get("japanese_support"),
            "progress_formula": raw.get("progress_formula"),
            "progress_cached_value": row["formula_cached_values"].get("O"),
            "priority_original": str(raw["priority_original"]) if raw.get("priority_original") is not None else None,
            "dependencies_original": raw.get("dependencies_original"), "dependency_ids": [],
            "duplicate_group": None, "duplicate_reason": None, "duplicate_evidence": [],
            "lane": None, "lane_reason": None, "billing_risk": None, "billing_note": None,
            "duration_estimate": None, "duration_reason": None,
            "priority": None, "priority_reason": None, "prerequisites": None,
            "prerequisite_details": [], "related_source_rows": [],
            "source_fields": raw, "source_cells": cells,
        }
        parsed.append(item)
    return parsed


def parse_items(sources):
    items = parse_sheet(sources, HO_FILE, "02_ハンズオン一覧", HO_COLUMNS, ["ID", "月ID", "月テーマ", "クラウド"], r"\d+")
    for number, item in enumerate(items, 1):
        item["id"] = f"HO-{number:03d}"
    lp = []
    for sheet in LP_SHEETS:
        lp.extend(parse_sheet(sources, LP_FILE, sheet, LP_COLUMNS, ["No.", "Cloud", "Domain", "Phase"], r"\d+"))
    for number, item in enumerate(lp, 1):
        item["id"] = f"LP-{number:03d}"
    # A multiset match over EVERY column. Only proven mirror rows are projections.
    by_values = defaultdict(list)
    for item in lp:
        by_values[dump(list(item["source_fields"].values()))].append(item)
    projection_count, unmatched = 0, []
    integrated = parse_sheet(sources, LP_FILE, "All_300", LP_COLUMNS, ["No.", "Cloud", "Domain", "Phase"], r"\d+")
    consumed = Counter()
    for item in integrated:
        key = dump(list(item["source_fields"].values()))
        matches = by_values.get(key, [])
        if consumed[key] < len(matches):
            canonical = matches[consumed[key]]
            canonical["source_references"].append(source_ref(LP_FILE, "All_300", item["source_row"], "verified_projection"))
            sources[LP_FILE]["All_300"]["rows"][item["source_row"] - 1]["kind"] = "verified_projection"
            consumed[key] += 1
            projection_count += 1
        else:
            item["id"] = f"LP-{len(lp) + len(unmatched) + 1:03d}"
            unmatched.append(item)
    # Future source differences are preserved as items, never forced to 300.
    lp.extend(unmatched)
    lt = parse_sheet(sources, LT_FILE, "進捗管理", LT_COLUMNS, ["ID", "フェーズ", "タスク"], r"T-\d+")
    for number, item in enumerate(lt, 1):
        item["id"] = f"LT-{number:03d}"
    items.extend(lp)
    items.extend(lt)
    return items, {"matched_rows": projection_count, "unmatched_integrated_rows": len(unmatched),
                   "cloud_specific_rows": len(lp) - len(unmatched),
                   "all_columns_equal": projection_count == len(integrated) == len(lp)}


CATEGORY_MAP = {
    "基礎": ["Foundations", "Administration", "Infrastructure", "AI入門", "基礎/IAM/ネットワーク"],
    "生成AI": ["生成AI", "生成AI/マルチモーダル", "Generative AI"],
    "AIエージェント": ["AIエージェント", "AIエージェント/業務アプリ", "AIエージェント/マルチエージェント"],
    "RAG・検索": ["RAG/検索", "Agentic RAG", "Search/RAG"],
    "サーバーレス・連携": ["サーバーレス", "サーバーレス/ワークフロー", "サーバーレス入門", "イベント駆動", "Serverless", "Functions", "Integration", "Messaging", "Dev/App", "App Service"],
    "コンテナ": ["コンテナ", "Kubernetes", "Kubernetes/スケーリング", "Containers"],
    "コンピュート": ["コンピュート", "Compute", "Compute/App", "Virtual Machines", "VDI", "SAP"],
    "ネットワーク": ["ネットワーク", "ネットワーク/閉域", "ネットワーク/復習", "Networking"],
    "ID・セキュリティ": ["IAM", "ゼロトラスト/セキュリティ", "セキュリティ", "Security", "Identity/Governance", "Governance", "Storage Security"],
    "IaC・DevOps": ["IaC", "CI/CD", "DevOps", "DevOps/Git", "DevSecOps"],
    "監視・運用": ["監視", "監視/運用", "監視/可観測性", "監視/ガバナンス復習", "Observability", "Operations", "Monitoring/BCDR"],
    "コスト管理": ["AIコスト最適化", "Cost"],
    "データ・分析": ["データ基盤", "データ分析", "データ基盤/ETL", "DWH/BI", "データ/AI統合", "データストレージ/分析", "Data", "Analytics", "Data/AI", "Data Factory", "Synapse", "Databricks"],
    "ストレージ・DB": ["Storage", "Database", "Cosmos DB", "Azure SQL"],
    "AI・機械学習": ["AI", "AI/ML", "AI/Vision", "AI/NLP", "AI/Speech", "AI Platform", "Azure ML"],
    "MLOps・AI統制": ["MLOps", "GenAIOps", "AIガバナンス"],
    "設計・移行": ["Well-Architected", "アーキ設計", "Architecture", "Migration", "Hybrid"],
    "認定学習": ["Exam Prep"],
    "総合演習": ["総合演習", "Capstone", "Hands-on"],
}
CATEGORY_LOOKUP = {v: k for k, values in CATEGORY_MAP.items() for v in values}

# Match titles first: generic key-point templates often mention unrelated services.
# Extra matches from key points are retained separately in services, not the primary count.
SERVICE_RULES = {
    "Azure": [
        ("Azure Cost Management", r"cost management|コスト.*最適化|コスト効率"),
        ("Azure AI Governance", r"AI 対応インフラストラクチャ"),
        ("Azure AI Search", r"ai search|search/rag|ナレッジ.?マイニング|rag chat"),
        ("Azure AI Foundry / OpenAI", r"foundry|openai|生成.?ai|生成型.?ai|ai エージェント|aiアプリケーションとエージェント"),
        ("Azure Machine Learning", r"machine learning|azure ml|予測モデル|回帰モデル"),
        ("Azure Kubernetes Service", r"kubernetes|\baks\b"),
        ("Azure Container Instances / Registry", r"container instances|\baci\b|\bacr\b|コンテナ|コンテナー"),
        ("Azure Functions", r"functions"), ("Azure App Service", r"app service|web apps"),
        ("Azure Storage", r"blob|storage|ストレージ"), ("Azure Cosmos DB", r"cosmos"),
        ("Azure SQL Database", r"sql database|sql db|(?<!非)リレーショナル"),
        ("Azure Data Factory", r"data factory"), ("Azure Synapse Analytics", r"synapse|ウェアハウス"),
        ("Azure Databricks", r"databricks"), ("Azure AI Speech", r"speech|音声"),
        ("Azure AI Vision", r"vision|画像|ocr"), ("Azure AI Language", r"language|自然言語"),
        ("Azure AI Services", r"ai サービス|azure ai fundamentals|ai fundamentals"),
        ("Microsoft Entra ID / RBAC", r"entra|認証|承認|\bid\b"),
        ("Azure Key Vault", r"key vault|セキュリティで保護されたクラウド"),
        ("Azure API Management", r"api management"), ("Azure Event Grid / Event Hubs", r"イベント ベース"),
        ("Azure Service Bus", r"メッセージ ベース"),
        ("Azure Monitor / Application Insights", r"monitor|監視|インストルメント|インストルメンテーション"),
        ("Azure Firewall", r"firewall"), ("Azure Application Gateway / WAF", r"application gateway|\bwaf\b"),
        ("Azure Bastion", r"bastion"), ("Azure Virtual Network", r"ネットワーク|vnet|networking|az-700"),
        ("SAP on Azure", r"\bsap\b"),
        ("Azure Virtual Machines", r"仮想マシン|virtual machines|コンピューティング|iaas"),
        ("Microsoft Defender for Cloud", r"defender|microsoft セキュリティ ソリューション"),
        ("Microsoft Sentinel", r"sentinel"), ("Microsoft Purview", r"コンプライアンス ソリューション|purview"),
        ("Azure Policy", r"policy|ガバナンス"), ("Terraform", r"terraform"),
        ("Bicep / ARM", r"bicep|\barm\b"), ("Git / GitHub Actions / Azure Pipelines", r"git|pipelines|\bci\b|リリース戦略|devops|devsecops|セキュリティとコンプライアンス計画"),
        ("Azure Migrate", r"migrate|移行"), ("Azure Arc", r"azure arc\b"),
        ("Azure Virtual Desktop", r"virtual desktop|fslogix"),
        ("Azure Well-Architected / Architecture", r"az-305|well-architected|アーキテクチャ|ソリューション.*設計"),
    ],
    "AWS": [
        ("AWS Billing / Cost Management", r"pricing|billing|cost management"),
        ("AWS Cloud Quest", r"cloud quest"), ("AWS SimuLearn", r"simulearn"),
        ("Amazon Bedrock AgentCore / Agents", r"agentcore|bedrock agents"),
        ("Amazon Bedrock", r"bedrock|生成系 ai 体験"),
        ("AWS Step Functions", r"step functions"), ("Amazon EventBridge", r"eventbridge|イベント駆動"),
        ("Amazon ECS / Fargate", r"\becs\b|fargate"), ("Amazon EKS / Karpenter", r"\beks\b|karpenter"),
        ("Amazon VPC", r"\bvpc\b|networking"), ("AWS IAM", r"\biam\b|identity and access"),
        ("AWS Security / Zero Trust", r"security|zero trust|data perimeter|shared responsibility|threat modeling"),
        ("AWS CDK", r"\bcdk\b|cloud development kit"), ("AWS CloudFormation", r"cloudformation"),
        ("AWS CI/CD / CodeBuild / CodeDeploy / X-Ray", r"ci/cd|codebuild|codedeploy|devops|x-ray"),
        ("Amazon CloudWatch / Observability", r"cloudwatch|observability|monitoring"),
        ("AWS Glue", r"\bglue\b"), ("Amazon Redshift / QuickSight", r"redshift|quicksight"),
        ("Amazon SageMaker", r"sagemaker"), ("Elastic Load Balancing", r"load balancing"),
        ("Amazon Route 53", r"route 53"), ("AWS Direct Connect", r"direct connect"),
        ("AWS Transit Gateway", r"transit gateway"), ("AWS Global Accelerator", r"global accelerator"),
        ("Amazon CloudFront", r"cloudfront"), ("Amazon EC2 / Auto Scaling", r"\bec2\b|auto scaling"),
        ("AWS Elastic Beanstalk", r"beanstalk"), ("AWS Batch", r"\bbatch\b"), ("AWS Outposts", r"outposts"),
        ("Amazon S3", r"\bs3\b"), ("Amazon EBS", r"\bebs\b"), ("Amazon EFS", r"\befs\b"),
        ("AWS Backup", r"backup"), ("Amazon DynamoDB", r"dynamodb"), ("Amazon RDS / Aurora", r"\brds\b|aurora"),
        ("Amazon ElastiCache", r"elasticache"), ("Amazon OpenSearch", r"opensearch"),
        ("AWS Organizations / Control Tower", r"organizations|control tower"), ("AWS Config", r"aws config"),
        ("AWS CloudTrail", r"cloudtrail"), ("Amazon GuardDuty", r"guardduty"),
        ("AWS KMS", r"key management"), ("AWS WAF", r"\bwaf\b"), ("AWS Systems Manager", r"systems manager"),
        ("AWS Lambda / API Gateway", r"lambda|api gateway|サーバーレス|serverless"),
        ("Amazon SQS / SNS", r"\bsqs\b|\bsns\b"), ("AWS AppSync", r"appsync"), ("AWS Amplify", r"amplify"),
        ("AWS Well-Architected / CAF", r"well-architected|adoption framework"),
        ("AWS 認定学習", r"certified|exam|domain .*review|domain .*practice"),
    ],
    "GCP": [
        ("Gemini / Vertex AI", r"gemini|imagen|generative ai|生成 ai|大規模言語モデル|responsible ai"),
        ("Agent Development Kit / Agent Engine", r"\badk\b|agent development kit|agent engine"),
        ("Cloud Run / Cloud Functions", r"cloud run|cloud functions|cloud run functions"),
        ("Google Kubernetes Engine", r"kubernetes|\bgke\b"),
        ("Terraform / Cloud Foundation Toolkit", r"terraform|cloud foundation toolkit"),
        ("Cloud Monitoring / Cloud Logging", r"monitor|observability|logging|error reporting|debugging"),
        ("Google Cloud 認定学習", r"認定資格|professional .*journey"),
        ("BigQuery / BigQuery ML", r"bigquery"), ("Vertex AI", r"vertex ai|ai と ml|machine learning|mlops|ai platform"),
        ("VPC / Cloud Load Balancing", r"network|load balancing|private google access|cloud nat"),
        ("Cloud DNS", r"cloud dns"), ("Cloud IAM / Service Accounts", r"iam|service accounts|access.*identity"),
        ("Cloud KMS", r"cloud kms"), ("Identity-Aware Proxy", r"identity-aware proxy"),
        ("Security Command Center / Cloud Security", r"security|セキュリティ"),
        ("Apigee", r"apigee"), ("Pub/Sub", r"pub/sub"), ("App Engine", r"app engine"),
        ("Dataflow / Dataproc", r"パイプライン|dataflow|dataproc"), ("Bigtable", r"bigtable"),
        ("Cloud Composer", r"composer"), ("Google Cloud Data Platform", r"データ|big data|analytics|data warehouse"),
        ("Google SRE / FinOps", r"reliability|sre|finops"),
        ("Google Cloud Infrastructure / Architecture", r"インフラストラクチャ|infrastructure|compute engine|architecture"),
    ],
}


def service_matches(cloud, text):
    return [name for name, pattern in SERVICE_RULES.get(cloud, []) if re.search(pattern, text, re.I)]


def normalize(item):
    raw_cloud = item["source_fields"].get("cloud_original")
    if raw_cloud:
        item["cloud"] = {"Google Cloud": "GCP", "Cross-cloud": "複数", "Oracle": "Oracle(OCI)"}.get(raw_cloud, raw_cloud)
        item["cloud_reason"] = f"元表のクラウド列 {raw_cloud!r} を正規化"
        # Do not silently reinterpret the four capstones whose source says Cross-cloud.
    else:
        t = item["title"]
        n = int(item["source_id"].split("-")[1])
        if n in {10, 11, 12, 13, 14, 15, 19, 20}:
            item["cloud"] = "複数"
        elif re.search(r"GCP|Vertex|Gemini", t, re.I):
            item["cloud"] = "GCP"
        elif any(s in t for s in ["OpenClaw", "Hermes", "LiteLLM", "Dify", "HTTPS", "fallback", "ログ/コスト"]):
            item["cloud"] = "複数" if "Vertex" in str(item["notes"]) else "Oracle(OCI)"
        elif "サービスアカウント" in t:
            item["cloud"] = "GCP"
        else:
            item["cloud"] = "なし"
        item["cloud_reason"] = "元表にクラウド列なし。タイトルと構成・メモから対象を推定。SaaS認証のみは「なし」"
    raw_category = item["source_fields"].get("category_original")
    if raw_category:
        if raw_category not in CATEGORY_LOOKUP:
            raise ValueError(f"カテゴリの正規化規則なし: {raw_category}")
        item["category"] = CATEGORY_LOOKUP[raw_category]
    else:
        item["category"] = ("LLMツール設定" if "Phase 0" in str(item["phase"]) else
                            "LLM接続基盤" if "Phase 1" in str(item["phase"]) else "LLM運用・コスト管理")
    if item["source_file"] == LT_FILE:
        title_services = [s for s in ["Cline", "OpenClaw", "Hermes Agent", "Dify", "LiteLLM", "Vertex AI", "Gemini", "GCP Billing"]
                          if s.lower() in item["title"].lower()]
        if not title_services:
            title_services = ["Google Cloud IAM"] if "サービスアカウント" in item["title"] else ["LiteLLM"]
        if "プロジェクト/請求" in item["title"] or "消化計画" in item["title"]:
            title_services = ["GCP Billing"]
        if "Vertex AI API" in item["title"]:
            title_services = ["Vertex AI"]
        primary = title_services[0]
        services = title_services
        reason = "元表のタスク名から主対象ツールを抽出（同じツールでも別作業は別項目）"
    else:
        if item["cloud"] == "複数":
            # The source marks even single-cloud capstones as Cross-cloud.
            # Retain that cloud value but still extract the named services.
            target_clouds = (["Azure"] if item["title"].startswith("Azure") else
                             ["AWS"] if item["title"].startswith("Amazon") else
                             ["GCP"] if item["title"].startswith("Gemini") else [])
            title_services = list(dict.fromkeys(s for cloud in target_clouds
                                               for s in service_matches(cloud, item["title"])))
        else:
            title_services = service_matches(item["cloud"], item["title"])
        if "非リレーショナル" in item["title"]:
            title_services = ["Azure Cosmos DB", "Azure Storage"]
        if not title_services:
            fallback = service_matches(item["cloud"], str(item["learning_key_points"] or item["monthly_theme"] or ""))
            primary = fallback[0] if fallback else f"{item['cloud']} 基礎・横断"
            reason = "タイトルに特定サービスなし。学習内容から推定、未特定は基礎・横断"
        else:
            primary = title_services[0]
            reason = "元表のタイトルのサービス名を優先して正規化"
        # Do not promote services mentioned only in an unrelated category template.
        services = list(dict.fromkeys([primary] + title_services))
    item["service"], item["services"], item["service_reason"] = primary, services, reason


def choose_lane(item):
    title = item["title"]
    if item["source_file"] == LT_FILE:
        n = int(item["source_id"].split("-")[1])
        if n in {4, 12}:
            return "ローカルWindows", "既存のWindows上のVS Code/Clineを操作し、必要時はOCIへSSHトンネルを張る"
        if n in {6, 7, 21}:
            return "Muse VM", "請求・API設定の確認と計画整理。軽量なCLI照会・文書作業として進める"
        return "OCI", "元表の既存OCI上のOpenClaw/Hermes/Dify/LiteLLMを対象とする設定・常駐運用作業"
    if re.search(r"Cloud Quest|SimuLearn|Storage Explorer|Windows 仮想マシン|Virtual Desktop|Designer|ノーコード", title, re.I):
        return "ローカルWindows", "ブラウザ型の対話演習、GUIまたはWindows管理操作が主になるため"
    if re.search(r"ローカル モデルをトレーニング", title):
        return "Colab", "NotebookでSDK・学習コードを試す。まずCPUを使用し、教材のAzure ML接続は維持する"
    return "Muse VM", "4 CPU・約8GB RAMで資料整理・CLI/SDK/IaCを実行。クラウド実サービスは各対象クラウド側で動かす"


def billing(item):
    title, access = item["title"], item["access_note"] or "記載なし"
    if item["source_file"] == LT_FILE:
        n = int(item["source_id"].split("-")[1])
        if n in {6, 7, 8, 10, 16, 19, 21}:
            return "無料枠内", "既存環境の設定・照会・設計だけを行う前提で追加実行費なし。既存OCI、契約料、ログ保存や疎通推論の追加費用は含めない"
        if n in {11, 12, 13, 14, 15}:
            return "有料リソース必要", "元表のLiteLLM→Vertex AI実推論を行うタスク。API従量利用として扱う。既存クレジットの残額・期限・適用範囲は要確認、金額未検証"
        return "要確認", "既存サブスク/OCIで実施する想定だが、契約枠・VM利用条件・fallback先API料金の適用は未確認。利用前に確認"
    task = item["practical_task"] or ""
    # Source explicitly warns about paid Azure resources. Classify the entire exercise,
    # even though simply reading the training material may be free.
    if "一部Azure利用料" in access and re.search(r"(?:を|へ|で|付き).*(?:デプロイ|起動|構築|格納|実装)|Private Endpoint付きBlob|VNet/VMをTerraform|8つのミニプロジェクト", task):
        return "有料リソース必要", f"元表の利用条件「{access}」。課題「{task}」は実リソースの利用を伴うため有料扱い。クレジット・無料SKUの適用と削除手順は実行前に確認"
    if item["source_file"] == HO_FILE and item["category"] in {"RAG・検索", "コンテナ"} and item["cloud"] in {"Azure", "AWS"}:
        return "有料リソース必要", "実サービスを使う検索/RAGまたはコンテナ構築演習として有料リソースを見込む。元表に無料保証なし。SKU・利用時間・クレジット適用は要確認"
    local_topics = r"クラウドの概念|アーキテクチャとサービスについて|管理とガバナンスについて|Azure 管理者向けの前提条件|AI を開始する|生成 AI の基礎を調べる|コア データの概念|非リレーショナル データを調べる|データ ウェアハウス分析|AZ-305|Well-Architected|変革の旅|Git を操作|Shared Responsibility|Pricing and Cost|Learner Guide|Job Roles"
    # Restrict free claims to identifiable document/design exercises. In particular,
    # "無料" describes course access, not VMs, backups, ML jobs, CI or logging usage.
    if (access == "無料" and re.search(local_topics, title, re.I)) or (item["source_file"] == HO_FILE and re.search(r"Framework 日本語版|比較資料と勉強会資料", title)):
        return "無料枠内", f"元表の利用条件「{access}」。資料閲覧・ローカルの文書/設計/CLI基礎操作を範囲とする。クラウド実資源や有料APIを追加する場合は再判定"
    return "要確認", f"元表の利用条件「{access}」。教材の無料表記だけでは実習費を保証できない。受講契約/ラボ枠、対象アカウントの無料枠・残クレジット、実リソース・API利用費を確認"


def estimate(item):
    if item["planned_hours"] is not None:
        return f"{item['planned_hours']:g}時間", "元表の予定時間（単位:時間）を採用"
    if item["source_file"] == LT_FILE:
        n = int(item["source_id"].split("-")[1])
        return ("1-3時間" if n in {8, 9, 16, 17, 18, 20} else "0.5-1.5時間"), "設定・疎通・記録を含む実装者見積り。完了項目も再実施目安であり実績ではない。OCI初回接続は別途"
    content = item["content_type"] or ""
    if "Capstone" in content or item["category"] == "総合演習":
        return "4-8時間", "総合演習・成果物作成の概算（元表に時間なし）"
    if re.search(r"Lab|Module|Question Set|Domain|Summary", content, re.I):
        return "1-2時間", "単体モジュール/ラボ/問題演習と記録の概算（元表に時間なし）"
    if re.search(r"Learning Path|Skill badge|Classroom|Quest", content, re.I):
        return "4-8時間", "複数モジュール/ラボを含む構成の概算（元表に時間なし）"
    return "2-4時間", "教材受講・指定課題・記録の概算（元表に時間なし）"


def set_priority(item):
    if item["is_completed"]:
        return "低", "元表の状態列で完了済み。再学習より未完了の前提整備を優先（元の優先度は保持）"
    if item["status"] in {"保留", "中止", "スキップ"}:
        return "低", f"元表で{item['status']}。再開判断が先。元表の意向を保ち自動再開しない"
    if re.search(r"Pricing|Billing|Cost Management|virtual keys|HTTPS/認証|ログ/コスト|クラウドの概念|管理とガバナンス|Shared Responsibility|前提条件|ID とガバナンス|Git を操作|Terraform", item["title"], re.I):
        return "高", "課金管理・安全な接続・CLI/Git/IaC/ID等の基礎で、他の演習の前提になる"
    if item["category"] in {"基礎", "ID・セキュリティ"} and str(item["level"] or "初級").startswith("初級"):
        return "高", "初級の共通知識・権限管理を先に固めることで後続演習を進めやすくする"
    if item["source_file"] == LT_FILE:
        return "中", "既存Gatewayの後続接続・運用作業。依存タスクと接続準備を満たしてから着手"
    if item["level"] == "上級" or item["category"] in {"認定学習", "総合演習", "MLOps・AI統制"}:
        return "低", "専門・認定・総合演習は基礎と小規模検証の後に進める。内容を不要とする評価ではない"
    return "中", "基礎を使う実践項目。実行費と前提条件を確認して順次進める"


def enrich(items, sources):
    lt_index = {i["source_id"]: i for i in items if i["source_file"] == LT_FILE}
    for item in items:
        normalize(item)
        item["lane"], item["lane_reason"] = choose_lane(item)
        item["billing_risk"], item["billing_note"] = billing(item)
        item["duration_estimate"], item["duration_reason"] = estimate(item)
        item["priority"], item["priority_reason"] = set_priority(item)
        pre = []
        if item["source_file"] == LT_FILE:
            for original in re.findall(r"T-\d+", item["dependencies_original"] or ""):
                if original not in lt_index:
                    raise ValueError(f"依存IDが見つからない: {original}")
                dependency = lt_index[original]
                item["dependency_ids"].append(dependency["id"])
                pre.append(f"{dependency['id']}（元ID {original}、状態: {dependency['status']}）")
            pre.append("元表の構成に対応する本人のアカウント・認証権限（認証情報そのものはカタログへ追加しない）")
            if item["source_id"] in {"T-004", "T-012"}:
                pre.append("WindowsのVS CodeとCline。既存サブスク/OAuthまたは許可された接続先")
            if item["source_id"] in {"T-012", "T-013", "T-014", "T-015", "T-011"}:
                pre.append("LiteLLMのmodel alias、認証キー、Vertex AIのproject/IAM/請求・有効クレジット。予算確認後に最小回数で疎通")
            if item["source_id"] == "T-012":
                pre.append("Windows→OCIのTailscale/SSH到達性とSSHトンネル（127.0.0.1:4000向け）を確認。Muse→OCI接続は未確立")
            if item["source_id"] == "T-018":
                pre.append("virtual keys/budgetに必要なLiteLLM永続DB・対応機能を確認（元表T-009はDB未接続）")
            if item["status"] == "保留":
                pre.append("元表の保留判断を維持。着手前に再開要否を決定")
            for original in item["dependency_ids"]:
                dependency = next(i for i in items if i["id"] == original)
                if dependency["status"] != "完了":
                    pre.append("未完了の依存タスクを先に完了する。保留中の前提があればその判断も必要")
            relevant_tools = [t for t in ["Cline", "OpenClaw", "Hermes", "Dify", "LiteLLM", "Google Cloud", "OpenRouter"]
                              if t.lower() in (item["title"] + " " + str(item["notes"])).lower()]
            if "GCP" in item["title"] or "Vertex" in item["title"]:
                relevant_tools.extend(["Google Cloud", "LiteLLM"])
            for row in row_values(sources, LT_FILE, "参考URL")[1:]:
                values = row["values"]
                if values and values[0] in relevant_tools:
                    item["reference_urls"].append(values[2])
                    item["related_source_rows"].append(source_ref(LT_FILE, "参考URL", row["row"], "reference"))
        elif item["source_file"] == LP_FILE:
            pre.append(f"{item['cloud']}の学習ポータルと受講アカウント。公式検索URLの場合はタイトルで教材を特定")
            if item["billing_risk"] != "無料枠内":
                pre.append(f"{item['cloud']}の権限付き実習アカウントまたは教材提供の一時ラボ。自分の契約とラボ契約を区別")
            week = item["recommended_week"]
            for row in row_values(sources, LP_FILE, "52w Plan")[1:]:
                if row["values"] and row["values"][0] == week:
                    item["related_source_rows"].append(source_ref(LP_FILE, "52w Plan", row["row"], "weekly_plan"))
        else:
            if item["title"].startswith("3クラウドAI基盤比較"):
                pre.append("既存の学習ログ・構成図・比較メモ")
            else:
                pre.append(f"{item['cloud']}の対象学習アカウント/実習権限。リンク集URLは元タイトルに対応する教材を個別特定")
            for sheet in ["01_年間ロードマップ", "03_週次計画", "04_成果物管理"]:
                for row in row_values(sources, HO_FILE, sheet)[4:]:
                    vals = row["values"]
                    idx = 0 if sheet == "01_年間ロードマップ" else 3 if sheet == "03_週次計画" else 1
                    if len(vals) > idx and vals[idx] == item["month_id"]:
                        item["related_source_rows"].append(source_ref(HO_FILE, sheet, row["row"], "schedule_or_deliverable"))
        if item["lane"] == "OCI":
            pre.append("Muse→OCI接続は未確立。Tailscale経由の到達性・SSH認証/ホスト鍵・権限を設定して接続確認（元表の完了は既存環境の記録）")
            pre.append("既存Ampere A1（4 OCPU/24GB）の空き容量とarm64対応を確認")
        if item["lane"] == "Colab":
            pre.append("Google Colabアカウントと月200 CUの残量。まずCPUで検証。Azure ML実習は別途Azure認証・権限が必要")
        if item["lane"] == "Modal":
            pre.append("Modalアカウント・月30ドルクレジット残量・GPUバッチの上限と停止設定を確認")
        if item["lane"] == "Codespaces":
            pre.append("対話SSH不可。postCreateCommandのバッチ実行とgit回収のみ。月120コア時間の残量と秘密情報の安全な注入手段を確認")
        if item["lane"] == "ローカルWindows":
            pre.append("本人のWindows PCと必要なGUI/ブラウザ。本人の対話ログインが必要な場合がある")
        if item["billing_risk"] != "無料枠内":
            pre.append("実行前に課金対象・無料枠/クレジット残量・上限・削除手順を確認。有料利用が発生する場合は課金承認")
        item["prerequisite_details"] = list(dict.fromkeys(pre))
        item["prerequisites"] = "；".join(item["prerequisite_details"]) or "なし"


def canonical_url(url):
    if not url:
        return None
    parts = urlsplit(url)
    # Portals, blog announcements, index pages and searches do not identify a course.
    if ("jp-contents-hub" in url or "/search" in parts.path or "/catalog" in parts.path
            or "/browse" in parts.path or "/blogs/" in parts.path):
        return None
    match = re.search(r"/(course_templates|paths)/(\d+)", parts.path)
    if parts.netloc in {"www.skills.google", "www.cloudskillsboost.google"} and match:
        return "skills.google/" + "/".join(match.groups())
    query = urlencode([(k, v) for k, v in parse_qsl(parts.query) if k not in {"locale", "hl", "language"} and not k.startswith("utm_")])
    return urlunsplit(("https", parts.netloc.lower(), parts.path.rstrip("/"), query, ""))


def normalized_title(title):
    import unicodedata
    title = unicodedata.normalize("NFKC", title).lower()
    title = re.sub(r"\s*学習パス$", "", title)
    return re.sub(r"[\W_]+", "", title)


# Reviewed semantic equivalences; keep the evidence explicit rather than use fuzzy
# similarity thresholds that conflate different Cloud Quest/exam courses.
SEMANTIC_PAIRS = [
    ("HO-005", "LP-277", "Gemini+Streamlitの生成AIアプリ開発という同一テーマの日本語/英語表題。公式検索導線側は教材同一性を未確認の実質重複候補"),
    ("HO-010", "LP-275", "Gemini/Imagen実アプリ構築の日本語/英語表題。Course/Skill badgeの種別差を保持する実質重複候補"),
    ("HO-034", "LP-091", "AzureでのTerraform基礎。元表のstate/provider/moduleとVNet/VM構築の学習目的が重なる。検索URL側の教材同一性は未確認"),
    ("HO-036", "LP-293", "Google CloudでTerraformを用いたインフラ構築という日本語/英語の同一学習目的。検索URL側は実質重複候補"),
    ("LP-103", "LP-104", "AWS Cloud Practitioner Essentialsの日本語実写版/字幕版。同一基礎コースの形式違いで、URLと版の差は保持"),
]


def duplicates(items):
    parent = {i["id"]: i["id"] for i in items}
    edges = []
    by_id = {i["id"]: i for i in items}

    def root(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def connect(a, b, rule, reason, confidence):
        if a == b:
            return
        parent[root(b)] = root(a)
        edges.append({"item_ids": sorted([a, b]), "rule": rule,
                      "reason": reason, "confidence": confidence})

    for a, b in itertools.combinations(items, 2):
        if a["cloud"] != b["cloud"] or a["source_file"] == LT_FILE or b["source_file"] == LT_FILE:
            continue
        if normalized_title(a["title"]) == normalized_title(b["title"]):
            connect(a["id"], b["id"], "normalized_title", "同一クラウドで正規化タイトルが一致（空白・句読点・末尾の学習パスを除去）", "高")
        elif a["category"] != "総合演習" and b["category"] != "総合演習":
            url_a, url_b = canonical_url(a["url"]), canonical_url(b["url"])
            if url_a and url_a == url_b:
                connect(a["id"], b["id"], "canonical_content_url", f"個別コンテンツの正規化URL一致: {url_a}。再演習や表題差は残す", "高")
    for aid, bid, reason in SEMANTIC_PAIRS:
        # IDs are stable for the supplied workbooks; fail closed after reordering.
        if aid in by_id and bid in by_id:
            a, b = by_id[aid], by_id[bid]
            expected_tokens = {("HO-005", "LP-277"): ["Gemini", "Streamlit"],
                               ("HO-010", "LP-275"): ["Gemini", "Imagen"],
                               ("HO-034", "LP-091"): ["Terraform", "Azure"],
                               ("HO-036", "LP-293"): ["Terraform", "Google Cloud"],
                               ("LP-103", "LP-104"): ["Cloud Practitioner Essentials"]}[(aid, bid)]
            if not all(token.lower() in a["title"].lower() and token.lower() in b["title"].lower() for token in expected_tokens):
                raise ValueError(f"レビュー済み重複ペアの内容が変化: {aid}, {bid}")
            connect(aid, bid, "reviewed_semantic_overlap", reason, "中")
    groups = defaultdict(list)
    for item in items:
        groups[root(item["id"])].append(item["id"])
    groups = sorted((sorted(ids) for ids in groups.values() if len(ids) > 1), key=lambda ids: ids[0])
    report = []
    for number, ids in enumerate(groups, 1):
        gid = f"DUP-{number:03d}"
        group_edges = [e for e in edges if set(e["item_ids"]).issubset(ids)]
        for item_id in ids:
            direct = [e for e in group_edges if item_id in e["item_ids"]]
            by_id[item_id]["duplicate_group"] = gid
            by_id[item_id]["duplicate_reason"] = "；".join(dict.fromkeys(e["reason"] for e in direct))
            by_id[item_id]["duplicate_evidence"] = direct
        report.append({"group_id": gid, "item_ids": ids, "evidence": group_edges})
    return report


def finalize_audit(audit):
    for file in audit:
        for sheet in file["sheets"]:
            sheet["row_kind_counts"] = dict(Counter(r["kind"] for r in sheet["rows"]))
            sheet["row_ranges"] = {kind: compact_ranges(r["row"] for r in sheet["rows"] if r["kind"] == kind)
                                   for kind in sheet["row_kind_counts"]}


FIRST_TEN = [
    ("LP-113", "AWSの費用・課金用語を先に整理し、実習前の予算確認に使う"),
    ("LP-003", "Azureのコスト・タグ・Policyの最小設計を作り、後続実習の管理基準にする"),
    ("LP-110", "責任共有モデルを理解し、IAMやセキュリティ演習の責任範囲を明確にする"),
    ("LP-001", "クラウドの基本概念と責任分界を整理し、3クラウド共通の土台にする"),
    ("LP-002", "Azureの主要サービスと可用性の選択軸を固める"),
    ("LP-005", "CLI・ARM・Entraの前提をそろえる。リソースグループ操作までの軽量検証から始める"),
    ("LP-006", "最小権限とタグポリシーを先に設計する。実装時の利用条件は要確認"),
    ("LP-045", "Gitの履歴・レビュー手順を整え、以後の学習ログとIaCを再利用できるようにする"),
    ("HO-034", "Terraform基礎を習得し、手順を再現可能にする。まずローカルで構文検証し、applyは課金条件確認後"),
    ("LP-201", "GCPのプロジェクト/リソース階層と基本操作を確認する。ラボ/Proの適用条件を先に確認"),
]


def stats(items, duplicate_groups):
    return {
        "total": len(items),
        "source_file": dict(sorted(Counter(i["source_file"] for i in items).items())),
        "source_sheet": dict(sorted(Counter(i["source_file"] + " / " + i["source_sheet"] for i in items).items())),
        "cloud": dict(sorted(Counter(i["cloud"] for i in items).items())),
        "service": dict(sorted(Counter(i["service"] for i in items).items())),
        "category": dict(sorted(Counter(i["category"] for i in items).items())),
        "lane": {k: sum(i["lane"] == k for i in items) for k in LANES},
        "billing_risk": {k: sum(i["billing_risk"] == k for i in items) for k in RISKS},
        "priority": {k: sum(i["priority"] == k for i in items) for k in PRIORITIES},
        "lt_status": dict(sorted(Counter(i["status"] for i in items if i["source_file"] == LT_FILE).items())),
        "duplicate_group_count": len(duplicate_groups),
        "duplicate_item_count": sum(i["duplicate_group"] is not None for i in items),
        "first_ten": [item_id for item_id, _ in FIRST_TEN],
    }


def md_cell(value):
    return str(value).replace("|", "\\|").replace("\n", "<br>")


def table(headers, rows):
    return "\n".join(["| " + " | ".join(map(md_cell, headers)) + " |",
                      "| " + " | ".join("---" for _ in headers) + " |"] +
                     ["| " + " | ".join(map(md_cell, row)) + " |" for row in rows])


def aggregate_table(key, values):
    return f"<!-- aggregate:{key} -->\n" + table(["区分", "件数"], values.items()) + f"\n<!-- /aggregate:{key} -->"


def make_summary(items, audit, mirrors, duplicate_groups, totals):
    by_id = {i["id"]: i for i in items}
    file_counts = totals["source_file"]
    total_expected = sum(EXPECTED.values())
    lines = ["# 学習計画カタログ", "",
             f"全 **{len(items)}件**。元表の主項目を保持し、実質重複はフラグのみ付与。入力は読み取り専用で全シート・全行を走査した。外部通信・クラウド実行・課金・Git操作は行っていない。", "",
             "## 再生成とデータの読み方", "",
             "`python3 catalog/tools/build_catalog.py`（Python 3 + openpyxl 3.1.2）。スクリプト位置から入出力先を解決するため、他ディレクトリからの絶対パス実行も可能。", "",
             "`items.json`と`items.csv`は同じ全フィールドを持つ。CSVはUTF-8、複合値（リスト・オブジェクト）とnull/真偽値はJSON表記で1セルに保存する。nullは欠損であり未着手や未完了を意味しない。LPの状態は元表に列がないためnull、HO/LTの状態は元表の値。", "",
             "`source_fields`は全元列を英語snake_caseで保存。`source_cells`は元の列記号・日本語見出し・値・数式キャッシュを保持。日付はISO 8601、数式は式のまま保持し再計算しない。`source_references`は統合表の対応行も保持。`related_source_rows`は補助表への参照。", "",
             "`source_audit.json`は主表以外も含む全21シートの全行・全セル値、空行、見出し、結合範囲、URL関係、数式キャッシュ、読み取り警告、入力SHA-256を保存。`verification.json`に検証結果と機械可読集計を記録する。元ファイルに保存処理は行わないので、openpyxlの拡張機能を保存時に除去する旨の警告があっても入力は変化しない。", "",
             "## 元表との件数照合", "",
             table(["ファイル", "想定", "実件数", "差分"],
                   [(f, EXPECTED[f], file_counts.get(f, 0), file_counts.get(f, 0) - EXPECTED[f]) for f in FILES] +
                   [("合計", total_expected, len(items), len(items) - total_expected)]), "",
             "<!-- catalog_total:" + str(len(items)) + " -->", ""]
    if len(items) != total_expected or any(file_counts.get(f, 0) != EXPECTED[f] for f in FILES):
        lines.extend(["**想定との差分あり。** 件数を合わせる加工はしない。下表の実データ行と統合表照合結果を参照。", ""])
    lines.extend([
        f"300件計画のAll_300は、Azure_100/AWS_100/GoogleCloud_100の各行と**15列すべて**を多重集合として比較。対応{mirrors['matched_rows']}行、統合表だけの未対応{mirrors['unmatched_integrated_rows']}行。対応した表示行は別項目にせず、各項目の参照に保存。クラウド別表内に重複があっても削除しない。未対応の統合表行があれば追加項目として保持する。", "",
        "Capstonesの8行は300件に対する横断成果物・演習ガイドであり、主項目の追加8件とは扱わない。年間ロードマップ12行、週次52行、成果物管理42行、比較メモ13行、構成方針・リスク・URL・凡例も主項目とは分離し、監査JSONに原文を保持。小計/集計式は独立項目にしない。主表の非空行はID形式で確認し、未判定行があれば処理を止める。", "",
        "LLMの進捗管理は2-22行が21タスク、23-200行の178行は書式だけの空行。Dashboardの値や凡例の「完了」はタスク件数に含めない。", "",
        "### 全シートの構造・採否", "",
    ])
    sheet_rows = []
    for file in audit:
        for sheet in file["sheets"]:
            counts = sheet["row_kind_counts"]
            sheet_rows.append((file["source_file"], sheet["source_sheet"], sheet["observed_rows"], sheet["observed_columns"],
                               ",".join(str(h["row"]) for h in sheet["headers"]),
                               sheet["row_ranges"].get("data", "なし"), counts.get("data", 0),
                               counts.get("verified_projection", 0), sheet["row_ranges"].get("blank", "なし"),
                               counts.get("header", 0) + counts.get("supporting", 0), sheet["role"]))
    lines.extend(["<!-- sheet_inventory -->", table(
        ["ファイル", "シート", "走査行数", "列数", "見出し行", "採用データ行", "採用件数", "統合表示行数", "空行", "他の非データ行数", "扱い"], sheet_rows),
        "<!-- /sheet_inventory -->", "",
        "見出しの全列構成はsource_audit.jsonのheadersに、結合セル範囲はmerged_rangesに保存。走査行数はXMLの最終行まで（書式だけの行を含む）。「他の非データ行数」は見出しと補助・集計・説明行の合計であり、空行/統合表示行を含まない。", "",
        "### 元表に関する注意点", "",
        "- HOの65件はすべて未着手。元の計画期間は2026-07-01〜2027-06-30で、予定日を現在へ自動移動していない。", 
        "- HO-062〜HO-065の元クラウド列はCross-cloud。題名が個別クラウドの構成でも、クラウド列の正規化値は「複数」として保持し、タイトルの内容で上書きしない。",
        "- HO-041/HO-052（GenAIOps）、HO-042/HO-053（AIガバナンス）は表内重複。AZ-700やMonitorの再演習は意図された重複として保持。",
        "- AWSの多くのHO行は同じjp-contents-hubの総合リンク。各教材の個別URLではないため、リンク一致だけで重複扱いにしない。LPのOfficial searchも同様に教材の特定が必要。",
        "- LPのAWS/Google Cloud行では学習内容や課題が分野ごとの定型文である場合がある。同じ課題文だけでは重複としない。GCP認定学習は個別path URLと公式検索URLが混在するため、タイトルとURLの双方を保持して実行時に特定する。",
        "- タイトルは元表を採用し、補完の有無をtitle_inferred/title_noteに明示。サービス/カテゴリ/クラウドの推定と元表の表記を区別する。", "",
        "## クラウド別・サービス別・カテゴリ別", "",
        "サービス別は主サービスserviceで各項目を1回だけ数える。複数の対象がある場合はservicesに併記する。分類は元表からの推定であり、実行時の動作検証ではない。", "",
        aggregate_table("cloud", totals["cloud"]), "",
        aggregate_table("service", totals["service"]), "",
        aggregate_table("category", totals["category"]), "",
        "## レーン別", "",
        aggregate_table("lane", totals["lane"]), "",
        "レーンは手順を進める操作・計算環境。Azure/AWS/GCPのマネージドサービスをOCI等へ置き換える意味ではない。Muse VMは軽量なCLI/SDK/IaC・文書整理、OCIは既存の常駐LLM基盤、WindowsはGUI/対話演習に使う。OCIの全項目にMuseからの接続未確立を記録する。元表でOCI設定が完了していることと、Museから接続できることは別。", "",
        "ColabはNotebook/学習コードの試行に使う。GPUが必須と読み取れる主項目がないため、AIという語だけでModal/GPUに割り振らない。Codespacesも必要性がないため割当なし。今後割り当てる場合はpostCreateCommandのバッチ実行＋git回収専用とし、対話SSHを前提にしない。Modal月30ドル、Colab月200 CU、Codespaces月120コア時間はユーザー提示の枠で、残量や料金の現在値は検証していない。", "",
        "## 重複グループ", "",
        f"**{totals['duplicate_group_count']}グループ、{totals['duplicate_item_count']}項目**にフラグを付与。削除なし。統合表の表示上の重複300行は、学習項目間のduplicate_groupとは別の照合結果。", "",
        "<!-- duplicate_group_count:" + str(totals["duplicate_group_count"]) + " -->",
        "<!-- duplicate_item_count:" + str(totals["duplicate_item_count"]) + " -->", "",
        "同一クラウド内の正規化タイトル、個別コンテンツの正規化URL、レビュー済みの対訳/学習目的/版違いを根拠とする。総合演習が基礎教材URLを再利用しただけの場合はURL判定から除外。単なるサービス名・カテゴリ・語の類似は不採用。confidence「高」は同一タイトル/URL、「中」は実質重複候補であり教材が完全同一との断定ではない。異なる作業のLLM設定21件は同じツール名でも統合しない。", "",
        "以下は全グループ。各項目のduplicate_reason/duplicate_evidenceで直接の根拠と相手IDを確認できる。同一グループは関係の連結成分であり、グループ内の全組が完全一致するとは限らない。", "",
        "<!-- duplicate_groups -->", table(["グループ", "項目", "代表タイトル", "根拠"],
            [(g["group_id"], ", ".join(g["item_ids"]), by_id[g["item_ids"][0]]["title"],
              " / ".join(dict.fromkeys(e["reason"] for e in g["evidence"]))) for g in duplicate_groups]),
        "<!-- /duplicate_groups -->", "",
        "## 課金リスク別", "",
        aggregate_table("billing_risk", totals["billing_risk"]), "",
        "範囲は教材閲覧だけでなく指定課題まで。「無料枠内」は資料/設計・既存環境の設定照会等の追加費用なしの範囲に限定する。新規リソース・ログ保存・API疎通を加える場合は再判定。「有料リソース必要」は元表の利用料記載や実API/構築課題から有料利用を見込むもの。クレジットで相殺できる場合も含む。「要確認」は受講契約・無料SKU・ラボ/クレジット等を元表だけで保証できないもの。金額や残額を推測していない。", "",
        "この分類はローカル資料に基づく計画用の暫定判定。料金ページへの外部照会は行っていない。元表の「無料」やサブスク推奨、約7万円という過去のGCPクレジット記載は現在の無料保証・残高証明ではない。", "",
        "## 優先度別", "",
        aggregate_table("priority", totals["priority"]), "",
        "基礎、費用管理、ID/Git/IaCを高く評価。完了済み/保留は低くし、専門・認定・総合演習は後続にする。元表の優先度はpriority_originalにも保持する。低優先度は不要という意味ではない。依存関係は順序の制約として優先度より先に確認する。", "",
        "## 最初にやるべき10件", "",
        "未完了の基礎・費用管理を中心に選定。元の予定順とは独立した提案で、既に完了したLLM設定のやり直しは含めない。有料/未確認の項目はprerequisitesを満たしてからクラウド操作に進む。", "",
        "<!-- first_ten -->", table(["順", "ID", "タイトル", "理由", "レーン", "課金リスク"],
            [(n, item_id, by_id[item_id]["title"], why, by_id[item_id]["lane"], by_id[item_id]["billing_risk"])
             for n, (item_id, why) in enumerate(FIRST_TEN, 1)]), "<!-- /first_ten -->", "",
        "## LLM-tool-setupの完了状況", "",
        aggregate_table("lt_status", totals["lt_status"]), "",
    ])
    done = [i for i in items if i["source_file"] == LT_FILE and i["is_completed"]]
    lines.extend([
        f"進捗管理G列の状態を正として **{len(done)} / {file_counts.get(LT_FILE, 0)}件完了**。既知情報12件とは{'一致' if len(done) == 12 else '不一致'}。完了率は{len(done) / file_counts[LT_FILE]:.2%}。",
        "完了ID: " + ", ".join(i["source_id"] + "（" + i["id"] + "）" for i in done) + "。", "",
        "Dashboard!D7の「6件完了」は古い手入力であり採用しない。DashboardのCOUNTIF/COUNTA数式は保持し、Python側で状態列を再集計する。T-016は保留、T-017以降には未完了の依存がある。T-018はvirtual keys/budgetに必要な永続DB等の前提を確認（T-009の元メモではDB未接続）。", "",
        "## 検証", "",
        f"JSON **{len(items)}件** / CSV **{len(items)}データ行**。全セルを型に応じて復元し全項目・全フィールド一致を検証。CSVは改行を含むセルがある場合もcsv.DictReaderのレコード数を使い、物理行数とは区別する。",
        "SUMMARYのクラウド/サービス/カテゴリ/レーン/課金リスク/優先度/LLM状態の全表を再読込し、JSONから再集計した値と照合する。ファイル別/シート別の採用件数・走査行数・空行・非データ行と全重複グループも照合する。IDの一意性、必須属性、元セルとの対応、統合表示の対応、依存ID、OCI接続前提、入力SHA-256の不変を確認する。実行時に不一致があれば失敗終了する。詳細はverification.json。", "",
    ])
    return "\n".join(lines)


def csv_encode(value):
    return value if isinstance(value, str) else dump(value)


def verify(items, audit, mirrors, groups):
    saved = json.loads((OUT / "items.json").read_text(encoding="utf-8"))
    with (OUT / "items.csv").open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        fields = reader.fieldnames
        csv_rows = list(reader)
    assert saved == items
    assert len(csv_rows) == len(saved)
    assert fields == list(saved[0])
    restored = []
    for expected, row in zip(saved, csv_rows):
        restored.append({k: row[k] if isinstance(v, str) else json.loads(row[k]) for k, v in expected.items()})
    assert restored == saved, "CSV全フィールド不一致"
    ids = [i["id"] for i in saved]
    assert len(ids) == len(set(ids)), "ID重複"
    assert len({(i["source_file"], i["source_sheet"], i["source_row"]) for i in saved}) == len(saved)
    sources = {(f["source_file"], s["source_sheet"]): s for f in audit for s in f["sheets"]}
    primary_refs = Counter()
    projection_refs = Counter()
    for item in saved:
        assert set(item) == set(saved[0])
        assert all(re.fullmatch(r"[a-z][a-z0-9_]*", key) for key in item)
        for key in ["title", "cloud", "service", "category", "lane_reason", "billing_note", "duration_estimate", "priority_reason", "prerequisites"]:
            assert item[key], (item["id"], key)
        assert item["lane"] in LANES and item["billing_risk"] in RISKS and item["priority"] in PRIORITIES
        assert item["service"] in item["services"]
        if item["lane"] == "OCI":
            assert "Muse→OCI接続は未確立" in item["prerequisites"]
        assert set(item["dependency_ids"]).issubset(ids)
        if not item["duplicate_group"]:
            assert item["duplicate_reason"] is None and not item["duplicate_evidence"]
        for ref in item["source_references"]:
            source = sources[(ref["source_file"], ref["source_sheet"])]["rows"][ref["source_row"] - 1]
            actual = [c["value"] for c in item["source_cells"]]
            assert source["values"] == actual[:len(source["values"])]
            if ref["role"] == "primary":
                primary_refs[(ref["source_file"], ref["source_sheet"], ref["source_row"])] += 1
            else:
                projection_refs[(ref["source_file"], ref["source_sheet"], ref["source_row"])] += 1
    for file in audit:
        for sheet in file["sheets"]:
            assert sum(sheet["row_kind_counts"].values()) == sheet["observed_rows"]
            for row in sheet["rows"]:
                key = (file["source_file"], sheet["source_sheet"], row["row"])
                if row["kind"] == "data":
                    assert primary_refs[key] == 1
                if row["kind"] == "verified_projection":
                    assert projection_refs[key] == 1
                if row["kind"] == "blank":
                    assert all(v is None for v in row["values"])
    recalculated = stats(saved, groups)
    summary = (OUT / "SUMMARY.md").read_text(encoding="utf-8")
    for key in ["cloud", "service", "category", "lane", "billing_risk", "priority", "lt_status"]:
        block = re.search(rf"<!-- aggregate:{key} -->\n(.*?)\n<!-- /aggregate:{key} -->", summary, re.S).group(1)
        parsed = {r.split("|")[1].strip(): int(r.split("|")[2].strip()) for r in block.splitlines()[2:]}
        assert parsed == recalculated[key], (key, parsed, recalculated[key])
        if key != "lt_status":
            assert sum(parsed.values()) == len(saved)
    assert f"<!-- catalog_total:{len(saved)} -->" in summary
    # Independently recount duplicate groups from exported flags.
    actual_groups = defaultdict(list)
    for item in saved:
        if item["duplicate_group"]:
            actual_groups[item["duplicate_group"]].append(item["id"])
    assert all(len(v) > 1 for v in actual_groups.values())
    assert {g["group_id"]: sorted(g["item_ids"]) for g in groups} == {k: sorted(v) for k, v in actual_groups.items()}
    group_block = summary.split("<!-- duplicate_groups -->\n")[1].split("\n<!-- /duplicate_groups -->")[0]
    parsed_groups = {}
    for row in group_block.splitlines()[2:]:
        cols = [c.strip() for c in row.split("|")]
        parsed_groups[cols[1]] = cols[2].split(", ")
    assert parsed_groups == {g["group_id"]: g["item_ids"] for g in groups}
    assert f"<!-- duplicate_group_count:{len(actual_groups)} -->" in summary
    assert f"<!-- duplicate_item_count:{sum(map(len, actual_groups.values()))} -->" in summary
    inventory = summary.split("<!-- sheet_inventory -->\n")[1].split("\n<!-- /sheet_inventory -->")[0]
    summary_files = Counter()
    inventory_keys = set()
    for row in inventory.splitlines()[2:]:
        cols = [c.strip() for c in row.split("|")]
        inventory_keys.add((cols[1], cols[2]))
        sheet = sources[(cols[1], cols[2])]
        assert int(cols[3]) == sheet["observed_rows"]
        assert int(cols[4]) == sheet["observed_columns"]
        assert cols[5] == ",".join(str(h["row"]) for h in sheet["headers"])
        assert cols[6] == sheet["row_ranges"].get("data", "なし")
        assert int(cols[7]) == sheet["row_kind_counts"].get("data", 0)
        assert int(cols[8]) == sheet["row_kind_counts"].get("verified_projection", 0)
        assert cols[9] == sheet["row_ranges"].get("blank", "なし")
        assert int(cols[10]) == sum(sheet["row_kind_counts"].get(k, 0) for k in ["header", "supporting"])
        summary_files[cols[1]] += int(cols[7])
    assert inventory_keys == set(sources)
    assert dict(summary_files) == recalculated["source_file"]
    for name in FILES:
        expected_row = f"| {name} | {EXPECTED[name]} | {recalculated['source_file'][name]} | {recalculated['source_file'][name] - EXPECTED[name]} |"
        assert expected_row in summary
    assert f"| 合計 | {sum(EXPECTED.values())} | {len(saved)} | {len(saved) - sum(EXPECTED.values())} |" in summary
    first = summary.split("<!-- first_ten -->\n")[1].split("\n<!-- /first_ten -->")[0]
    first_ids = []
    by_id = {i["id"]: i for i in saved}
    for row in first.splitlines()[2:]:
        cols = [c.strip() for c in row.split("|")]
        iid = cols[2]
        first_ids.append(iid)
        assert by_id[iid]["is_completed"] is not True
        assert cols[-3:-1] == [by_id[iid]["lane"], by_id[iid]["billing_risk"]]
    assert first_ids == recalculated["first_ten"] and len(set(first_ids)) == 10
    lt = [i for i in saved if i["source_file"] == LT_FILE]
    done_count = sum(i["status"] == "完了" for i in lt)
    assert f"{done_count} / {len(lt)}件完了" in summary
    assert f"{done_count / len(lt):.2%}" in summary
    inputs_unchanged = {f["source_file"]: sha(ROOT / "inbox" / f["source_file"]) == f["sha256"] for f in audit}
    assert all(inputs_unchanged.values())
    return {"passed": True, "json_count": len(saved), "csv_data_rows": len(csv_rows),
            "json_csv_all_fields_equal": True, "summary_aggregates_equal": True,
            "sheet_inventory_equal": True, "source_cell_and_projection_coverage_equal": True,
            "unique_ids": True, "first_ten_verified": True, "input_sha256_unchanged": inputs_unchanged,
            "expected_counts": EXPECTED,
            "count_differences": {f: recalculated["source_file"].get(f, 0) - EXPECTED[f] for f in FILES},
            "lt_known_completed": 12, "lt_actual_completed": done_count,
            "lt_known_completed_matches": done_count == 12,
            "mirror_comparison": mirrors, "statistics": recalculated,
            "duplicate_groups": groups}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    sources, audit = read_sources()
    items, mirrors = parse_items(sources)
    enrich(items, sources)
    groups = duplicates(items)
    finalize_audit(audit)
    totals = stats(items, groups)
    write_json(OUT / "source_audit.json", {"schema_version": 1, "files": audit, "mirror_comparison": mirrors})
    write_json(OUT / "items.json", items)
    with (OUT / "items.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(items[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows({k: csv_encode(v) for k, v in item.items()} for item in items)
    (OUT / "SUMMARY.md").write_text(make_summary(items, audit, mirrors, groups, totals), encoding="utf-8")
    result = verify(items, audit, mirrors, groups)
    write_json(OUT / "verification.json", result)
    print(json.dumps({"verified": result["passed"], "total": len(items), "source_file": totals["source_file"],
                      "duplicate_groups": len(groups), "duplicate_items": totals["duplicate_item_count"],
                      "lane": totals["lane"], "billing_risk": totals["billing_risk"],
                      "priority": totals["priority"], "lt_status": totals["lt_status"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
