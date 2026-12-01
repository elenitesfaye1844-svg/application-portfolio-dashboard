"""Generate a synthetic, deliberately messy application inventory.

All applications, people and systems are fictional. The script uses a fixed
random seed, so every run produces the same file.
"""
import csv
import random
from datetime import date, timedelta
from pathlib import Path

SEED = 42
OUTPUT = Path(__file__).resolve().parents[1] / "data" / "raw" / "application_inventory_raw.csv"

FIELDS = [
    "name", "owner", "purpose", "technology", "hosting", "integrations",
    "data_classification", "support_status", "lifecycle_status", "last_review_date",
]

# (name, purpose, technology)
APPS = [
    ("StaffHub", "Employee self-service portal", "Java"),
    ("LeaveTrack", "Leave requests and approvals", "PHP"),
    ("PayCalc Demo", "Payroll calculation", "Oracle"),
    ("TalentGate", "Online recruitment", "SaaS Product"),
    ("LearnSpace", "Staff training courses", "PHP"),
    ("PerformPlus", "Performance appraisals", ".NET"),
    ("OnboardMe", "New staff onboarding checklist", "Power Platform"),
    ("BudgetBoard", "Budget planning", ".NET"),
    ("LedgerLite", "General ledger accounting", "Oracle"),
    ("ClaimDesk", "Expense claims", "Java"),
    ("VendorVault", "Supplier records", ".NET"),
    ("ProcureFlow", "Purchase requisitions", "Java"),
    ("ContractKeeper", "Contract register", "SharePoint"),
    ("GrantMonitor", "Grant tracking and reporting", "Python"),
    ("InvoiceScan", "Invoice capture", "SaaS Product"),
    ("AssetRegister", "Fixed asset tracking", ".NET"),
    ("FleetBook", "Vehicle booking", "PHP"),
    ("RoomReserve", "Meeting room booking", "SaaS Product"),
    ("VisitorLog", "Visitor registration", "Power Platform"),
    ("BadgePrint", "ID badge production", ".NET"),
    ("StoresStock", "Warehouse stock control", "Java"),
    ("TravelPlanner", "Official travel requests", "Java"),
    ("MaintainIt", "Facilities maintenance tickets", "PHP"),
    ("HelpPoint", "IT service desk", "SaaS Product"),
    ("PatchWatch", "Software patch reporting", "Python"),
    ("AccessGate", "Identity and access management", "Java"),
    ("BackupView", "Backup job monitoring", "Python"),
    ("NetPulse", "Network monitoring", "Python"),
    ("LicenceCount", "Software licence tracking", "SharePoint"),
    ("DeployLine", "Release pipeline dashboard", "Node.js"),
    ("CodeDepot", "Source code repository", "SaaS Product"),
    ("PasswordSafe", "Shared credential vault", "SaaS Product"),
    ("LogLens", "Central log search", "Java"),
    ("DocArchive", "Document records archive", "SharePoint"),
    ("MailRoute", "Correspondence registry", ".NET"),
    ("MeetMinutes", "Meeting minutes library", "SharePoint"),
    ("PolicyShelf", "Internal policy library", "SharePoint"),
    ("TranslateQueue", "Translation request queue", "Python"),
    ("LibraryCatalog", "Library catalogue", "PHP"),
    ("PressRoom", "Press release publishing", "WordPress"),
    ("PublicSite Demo", "Public website", "WordPress"),
    ("EventSignup", "Conference registration", "Node.js"),
    ("NewsDigest", "Internal newsletter", "SaaS Product"),
    ("MediaBin", "Photo and video library", "SaaS Product"),
    ("FeedbackBox", "Surveys and feedback forms", "Power Platform"),
    ("IntraWeb", "Staff intranet", "SharePoint"),
    ("DataLake Sandbox", "Analytics data store", "Python"),
    ("StatsPortal", "Statistical data publishing", "Python"),
    ("IndicatorTracker", "Programme indicator monitoring", "R"),
    ("SurveyCollect", "Field survey data collection", "Python"),
    ("MapViewer", "Geographic data maps", "Node.js"),
    ("ReportBuilder", "Management reporting", "Power BI"),
    ("ForecastBench", "Economic forecasting models", "R"),
    ("OpenData Hub", "Open dataset catalogue", "Python"),
    ("ProjectCompass", "Project planning and tracking", ".NET"),
    ("RiskRegister", "Organisational risk log", "SharePoint"),
    ("AuditTrail", "Audit recommendations follow-up", "Java"),
    ("TaskBoard", "Team task management", "SaaS Product"),
    ("PartnerDirectory", "Partner contact directory", "Node.js"),
    ("LegacyTimesheet", "Old timesheet system", "Visual Basic"),
]

# Fictional people. The surnames mark them as test data.
OWNERS = [
    "Amara Testwell", "Daniel Sample", "Hana Placeholder", "Samuel Demoson",
    "Lina Mockford", "Yonas Specimen", "Grace Fakely", "Omar Dummett",
    "Marta Exampleton", "Kofi Trialman",
]

# Canonical value -> (weight, messy spellings)
HOSTING = {
    "On-Premises": (35, ["On-Prem", "on premise", "ON PREMISES", "On Premise", "onprem"]),
    "Cloud": (30, ["cloud", "CLOUD", "Cloud ", "Cloud-hosted"]),
    "SaaS": (25, ["saas", "SAAS", "Saas", "Software as a Service"]),
    "Hybrid": (10, ["hybrid", "HYBRID", "Hybrid "]),
}
CLASSIFICATION = {
    "Public": (15, ["public", "PUBLIC"]),
    "Internal": (40, ["internal", "Internal Use", "INTERNAL"]),
    "Confidential": (35, ["confidential", "Confidental", "CONFIDENTIAL"]),
    "Strictly Confidential": (10, ["strictly confidential", "Strictly-Confidential"]),
}
SUPPORT = {
    "Supported": (65, ["supported", "SUPPORTED", "Suported", "Supported "]),
    "Limited Support": (20, ["limited support", "Limited", "Partially Supported"]),
    "Unsupported": (15, ["unsupported", "Not Supported", "Un-supported"]),
}
LIFECYCLE = {
    "Planned": (8, ["planned", "PLANNED", "In Planning"]),
    "In Development": (10, ["in development", "In Dev", "Development"]),
    "Production": (62, ["production", "Prod", "PRODUCTION", "Live", "Producton"]),
    "Phasing Out": (12, ["phasing out", "Phase-Out", "Sunsetting"]),
    "Retired": (8, ["retired", "RETIRED", "Decommissioned"]),
}
TECH_VARIANTS = {
    "Java": ["java", "JAVA"],
    ".NET": ["dotnet", ".Net", "DotNet"],
    "Python": ["python", "Pyhton"],
    "PHP": ["php", "Php"],
    "SharePoint": ["Sharepoint", "Share Point"],
    "Node.js": ["NodeJS", "node js"],
    "WordPress": ["Wordpress", "Word Press"],
    "Power Platform": ["PowerPlatform", "power platform"],
    "Power BI": ["PowerBI", "power bi"],
    "SaaS Product": ["SaaS product", "saas product"],
}

DATE_FORMATS = [
    "%Y-%m-%d",    # 2025-03-07
    "%d/%m/%Y",    # 07/03/2025 (slash dates are always day first)
    "%d %b %Y",    # 07 Mar 2025
    "%B %d, %Y",   # March 07, 2025
    "%d-%b-%y",    # 07-Mar-25
]


def messy(rng, table, mess_rate=0.35):
    """Pick a value by weight, then sometimes return a variant spelling."""
    values = list(table)
    value = rng.choices(values, weights=[table[v][0] for v in values])[0]
    if rng.random() < mess_rate:
        return rng.choice(table[value][1])
    return value


def build_records(rng):
    names = [app[0] for app in APPS]
    records = []
    for name, purpose, tech in APPS:
        if tech in TECH_VARIANTS and rng.random() < 0.3:
            tech = rng.choice(TECH_VARIANTS[tech])

        targets = rng.sample([n for n in names if n != name], rng.randint(0, 3))
        if targets:
            integrations = rng.choice(["; ", ", ", " | "]).join(targets)
        else:
            integrations = "None"

        reviewed = date(2023, 6, 1) + timedelta(days=rng.randint(0, 1270))

        records.append({
            "name": name,
            "owner": rng.choice(OWNERS),
            "purpose": purpose,
            "technology": tech,
            "hosting": messy(rng, HOSTING),
            "integrations": integrations,
            "data_classification": messy(rng, CLASSIFICATION),
            "support_status": messy(rng, SUPPORT),
            "lifecycle_status": messy(rng, LIFECYCLE),
            "last_review_date": reviewed.strftime(rng.choice(DATE_FORMATS)),
        })
    return records


def blank_out(rng, records, field, count, placeholders):
    """Replace a field with a 'missing' marker in a number of random records."""
    for record in rng.sample(records, count):
        record[field] = rng.choice(placeholders)


def add_name_noise(rng, records, count):
    for record in rng.sample(records, count):
        record["name"] = rng.choice([
            record["name"].lower(), record["name"].upper(), f"  {record['name']} ",
        ])


def make_duplicates(rng, records):
    """Return 7 duplicate rows of three different kinds."""
    picked = rng.sample(records, 7)
    duplicates = []

    # Exact copies
    duplicates += [dict(r) for r in picked[:2]]

    # Same data, with the name typed differently
    for record, restyle in zip(picked[2:5], [str.lower, str.upper, lambda s: f"{s.strip()}  "]):
        copy = dict(record)
        copy["name"] = restyle(copy["name"])
        duplicates.append(copy)

    # Outdated entries: older review date and some information missing
    for record in picked[5:]:
        copy = dict(record)
        copy["owner"] = ""
        copy["data_classification"] = ""
        copy["last_review_date"] = "2022-11-15"
        duplicates.append(copy)

    return duplicates


def main():
    rng = random.Random(SEED)
    records = build_records(rng)

    blank_out(rng, records, "owner", 8, ["", "", "N/A", "TBD", "unknown"])
    blank_out(rng, records, "data_classification", 7, ["", "", "", "TBC"])
    blank_out(rng, records, "support_status", 3, ["", "Unknown"])
    blank_out(rng, records, "integrations", 5, [""])
    blank_out(rng, records, "hosting", 2, [""])
    blank_out(rng, records, "last_review_date", 4, ["", "", "pending"])
    add_name_noise(rng, records, 4)

    records += make_duplicates(rng, records)
    rng.shuffle(records)

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(records)

    print(f"Wrote {len(records)} rows to {OUTPUT}")


if __name__ == "__main__":
    main()
