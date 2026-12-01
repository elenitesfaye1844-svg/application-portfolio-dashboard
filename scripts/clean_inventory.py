"""Clean the raw application inventory and report data gaps.

Outputs:
    data/processed/application_inventory_clean.csv   one row per application
    data/processed/data_gaps_report.csv              applications needing follow-up
"""
import argparse
import re
from datetime import date, datetime
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_FILE = ROOT / "data" / "raw" / "application_inventory_raw.csv"
OUTPUT_DIR = ROOT / "data" / "processed"
CLEAN_NAME = "application_inventory_clean.csv"
GAPS_NAME = "data_gaps_report.csv"

# A fixed reporting date keeps the outputs reproducible. Override with --as-of.
DEFAULT_AS_OF = date(2026, 12, 1)
REVIEW_INTERVAL_DAYS = 365

FIELDS = [
    "name", "owner", "purpose", "technology", "hosting", "integrations",
    "data_classification", "support_status", "lifecycle_status", "last_review_date",
]

# Text that looks like a value but really means "we don't know".
# "None" is not listed: in the integrations field it means "no integrations".
PLACEHOLDERS = {"", "n/a", "tbd", "tbc", "unknown", "pending"}

# Slash dates are day first in this dataset.
DATE_FORMATS = ["%Y-%m-%d", "%d/%m/%Y", "%d %b %Y", "%B %d, %Y", "%d-%b-%y"]

# Standard value -> accepted alternative spellings. Matching ignores case,
# spaces and punctuation. Typos are listed explicitly so nothing is guessed.
VALUE_ALIASES = {
    "hosting": {
        "On-Premises": ["on prem", "on premise"],
        "Cloud": ["cloud hosted"],
        "SaaS": ["software as a service"],
        "Hybrid": [],
    },
    "data_classification": {
        "Public": [],
        "Internal": ["internal use"],
        "Confidential": ["confidental"],
        "Strictly Confidential": [],
    },
    "support_status": {
        "Supported": ["suported"],
        "Limited Support": ["limited", "partially supported"],
        "Unsupported": ["not supported"],
    },
    "lifecycle_status": {
        "Planned": ["in planning"],
        "In Development": ["in dev", "development"],
        "Production": ["prod", "live", "producton"],
        "Phasing Out": ["phase out", "sunsetting"],
        "Retired": ["decommissioned"],
    },
    "technology": {
        "Java": [],
        ".NET": ["dotnet"],
        "Python": ["pyhton"],
        "PHP": [],
        "SharePoint": [],
        "Node.js": [],
        "WordPress": [],
        "Power Platform": [],
        "Power BI": [],
        "SaaS Product": [],
        "Oracle": [],
        "R": [],
        "Visual Basic": [],
    },
}


def match_key(text):
    """Reduce text to lowercase letters and digits so spellings can be compared."""
    return re.sub(r"[^a-z0-9]", "", text.lower())


LOOKUPS = {
    field: {
        match_key(spelling): standard
        for standard, aliases in values.items()
        for spelling in [standard, *aliases]
    }
    for field, values in VALUE_ALIASES.items()
}


def tidy_text(value):
    """Trim and collapse spaces, and turn placeholders into empty strings."""
    value = " ".join(str(value).split())
    return "" if value.lower() in PLACEHOLDERS else value


def standardise(value, field):
    """Return (clean value, recognised). Unrecognised values are kept as typed."""
    if not value:
        return "", True
    standard = LOOKUPS[field].get(match_key(value))
    return (standard, True) if standard else (value, False)


def parse_date(value):
    """Return the date, or None if the text matches no known format."""
    for date_format in DATE_FORMATS:
        try:
            return datetime.strptime(value, date_format).date()
        except ValueError:
            continue
    return None


def split_integrations(value):
    return [part.strip() for part in re.split(r"[;,|]", value) if part.strip()]


def best_spellings(df):
    """Find the properly capitalised spelling of each application name.

    Looks at the name column and at names mentioned in integrations. A spelling
    with mixed case is preferred over one typed all in upper or lower case.
    """
    mentions = list(df["name"])
    for value in df["integrations"]:
        mentions += split_integrations(value)

    best = {}
    for spelling in mentions:
        key = spelling.casefold()
        mixed_case = not (spelling.islower() or spelling.isupper())
        if key not in best or mixed_case:
            best[key] = spelling
    return best


def clean_rows(raw):
    """Standardise every row. Returns the rows and a list of issues per row."""
    df = raw[FIELDS].map(tidy_text)
    if (df["name"] == "").any():
        raise ValueError("Every row needs an application name.")

    spellings = best_spellings(df)
    df["name"] = df["name"].map(lambda n: spellings[n.casefold()])

    def standard_integrations(value):
        if value.lower() == "none":
            return "None"
        parts = [spellings.get(p.casefold(), p) for p in split_integrations(value)]
        return "; ".join(dict.fromkeys(parts))

    df["integrations"] = df["integrations"].map(standard_integrations)

    issues = [[] for _ in range(len(df))]
    for position, index in enumerate(df.index):
        for field in LOOKUPS:
            value, recognised = standardise(df.at[index, field], field)
            df.at[index, field] = value
            if not recognised:
                issues[position].append(f"Unrecognised {field}: '{value}'")

        text = df.at[index, "last_review_date"]
        if text:
            parsed = parse_date(text)
            if parsed is None:
                issues[position].append(f"Unreadable review date: '{text}'")
            df.at[index, "last_review_date"] = parsed.isoformat() if parsed else ""

    df["_issues"] = issues
    return df


def merge_duplicates(df):
    """Merge rows that share a name, ignoring case.

    The most recently reviewed row wins. Its blank fields are filled from older
    rows. If two rows hold different values, the difference is reported.
    """
    df = df.assign(
        _key=df["name"].str.casefold(),
        _filled=(df[FIELDS] != "").sum(axis=1),
    )
    merged = []
    for _, group in df.groupby("_key", sort=True):
        # ISO dates sort correctly as text, and blank dates sort last.
        group = group.sort_values(
            ["last_review_date", "_filled"], ascending=False, kind="stable"
        )
        record = {}
        issues = [issue for row in group["_issues"] for issue in row]
        for field in FIELDS:
            values = [v for v in group[field] if v]
            record[field] = values[0] if values else ""
            if field != "last_review_date" and len(set(values)) > 1:
                issues.append(
                    f"Duplicate rows disagree on {field} (kept '{values[0]}')"
                )
        record["source_rows"] = len(group)
        record["_issues"] = list(dict.fromkeys(issues))
        merged.append(record)
    return pd.DataFrame(merged)


def add_completeness(df):
    """Percentage of the inventory fields that have a value."""
    df["completeness_score"] = (
        (df[FIELDS] != "").sum(axis=1) / len(FIELDS) * 100
    ).round().astype(int)
    return df


def follow_up_reasons(record, known_names, as_of):
    """List every reason this application needs follow-up."""
    reasons = [
        f"Missing {field.replace('_', ' ')}" for field in FIELDS if not record[field]
    ]
    reasons += record["_issues"]

    reviewed = record["last_review_date"]
    if reviewed:
        age = (as_of - date.fromisoformat(reviewed)).days
        if age < 0:
            reasons.append(f"Review date is in the future ({reviewed})")
        elif age > REVIEW_INTERVAL_DAYS and record["lifecycle_status"] != "Retired":
            reasons.append(f"Review overdue (last reviewed {reviewed})")

    if (record["lifecycle_status"] == "Production"
            and record["support_status"] == "Unsupported"):
        reasons.append("In production but unsupported")

    if record["integrations"] not in ("", "None"):
        unknown = [
            name for name in split_integrations(record["integrations"])
            if name.casefold() not in known_names
        ]
        reasons += [f"Integration not in inventory: {name}" for name in unknown]

    if record["name"].islower() or record["name"].isupper():
        reasons.append("Check capitalisation of name")
    return reasons


def priority(record, reasons):
    """High: a live system with an ownership, protection or support problem."""
    live = record["lifecycle_status"] in ("Production", "Phasing Out", "")
    serious = (
        not record["owner"]
        or not record["data_classification"]
        or "In production but unsupported" in reasons
    )
    if live and serious:
        return "High"
    only_overdue = all(r.startswith("Review overdue") for r in reasons)
    return "Low" if only_overdue else "Medium"


def build_gap_report(clean, as_of):
    known_names = set(clean["name"].str.casefold())
    rows = []
    for record in clean.to_dict("records"):
        reasons = follow_up_reasons(record, known_names, as_of)
        if reasons:
            rows.append({
                "name": record["name"],
                "owner": record["owner"],
                "lifecycle_status": record["lifecycle_status"],
                "completeness_score": record["completeness_score"],
                "priority": priority(record, reasons),
                "issue_count": len(reasons),
                "follow_up_reasons": "; ".join(reasons),
            })
    columns = [
        "name", "owner", "lifecycle_status", "completeness_score",
        "priority", "issue_count", "follow_up_reasons",
    ]
    report = pd.DataFrame(rows, columns=columns)
    rank = report["priority"].map({"High": 0, "Medium": 1, "Low": 2})
    return (report.assign(_rank=rank)
            .sort_values(["_rank", "completeness_score", "name"])
            .drop(columns="_rank"))


def clean_inventory(raw, as_of=DEFAULT_AS_OF):
    """Return (clean inventory, data gaps report) for a raw inventory table."""
    clean = add_completeness(merge_duplicates(clean_rows(raw)))
    gaps = build_gap_report(clean, as_of)
    return clean[FIELDS + ["completeness_score", "source_rows"]], gaps


def read_inventory(path):
    # keep_default_na=False stops pandas reading the text "None" as missing.
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--input", type=Path, default=RAW_FILE)
    parser.add_argument("--output-dir", type=Path, default=OUTPUT_DIR)
    parser.add_argument("--as-of", type=date.fromisoformat, default=DEFAULT_AS_OF,
                        help="reporting date, YYYY-MM-DD")
    args = parser.parse_args()

    raw = read_inventory(args.input)
    clean, gaps = clean_inventory(raw, args.as_of)

    args.output_dir.mkdir(parents=True, exist_ok=True)
    clean.to_csv(args.output_dir / CLEAN_NAME, index=False, encoding="utf-8")
    gaps.to_csv(args.output_dir / GAPS_NAME, index=False, encoding="utf-8")

    print(f"Raw rows:             {len(raw)}")
    print(f"Duplicate rows merged:{len(raw) - len(clean):>3}")
    print(f"Applications:         {len(clean)}")
    print(f"Needing follow-up:    {len(gaps)}")
    for level in ("High", "Medium", "Low"):
        print(f"  {level:<8}{(gaps['priority'] == level).sum():>3}")


if __name__ == "__main__":
    main()
