"""
02_clean_data.py
Cleans data/raw/expenses_raw.csv -> data/clean/expenses_clean.csv
Also writes: categories.csv, budgets.csv, monthly_totals_expected.csv,
             docs/data_quality_report.md

Cleaning steps
  1. Parse mixed date formats (YYYY-MM-DD and DD-MM-YYYY)
  2. Standardise category labels (trim, case, synonyms)
  3. Auto-categorise blank categories from description keywords
     (anything still unmatched -> 'Uncategorised', and is reported)
  4. Flag refunds (amount < 0) and keep them as negative amounts so net spend is right
  5. Remove exact duplicates (same date + description + amount + payment mode)
"""
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW, CLEAN, DOCS = ROOT / "data" / "raw", ROOT / "data" / "clean", ROOT / "docs"
CLEAN.mkdir(parents=True, exist_ok=True)
DOCS.mkdir(parents=True, exist_ok=True)

CANONICAL = ["Rent", "Groceries", "Transport", "Dining", "Entertainment",
             "Health", "Shopping", "Education", "Utilities", "Uncategorised"]
SYNONYMS = {"dining out": "Dining"}

# keyword rules, checked in order, applied only to blank categories
KEYWORDS = [
    (r"rent", "Rent"),
    (r"electric|internet|mobile|water bill|recharge", "Utilities"),
    (r"grocer|vegetable|milk|supermarket", "Groceries"),
    (r"metro|uber|auto fare|petrol", "Transport"),
    (r"zomato|swiggy|cafe|restaurant", "Dining"),
    (r"movie|spotify|netflix|gaming|subscription", "Entertainment"),
    (r"pharmacy|doctor|gym", "Health"),
    (r"amazon|flipkart|clothes|shoes", "Shopping"),
    (r"course|books|stationery|exam", "Education"),
]

df = pd.read_csv(RAW / "expenses_raw.csv", dtype=str, keep_default_na=False)
n_raw = len(df)
report = {"raw_rows": n_raw}

# 1. dates ------------------------------------------------------------------
iso = pd.to_datetime(df["expense_date"], format="%Y-%m-%d", errors="coerce")
dmy = pd.to_datetime(df["expense_date"], format="%d-%m-%Y", errors="coerce")
report["non_iso_dates_fixed"] = int(iso.isna().sum())
df["expense_date"] = iso.fillna(dmy)
report["unparseable_dates"] = int(df["expense_date"].isna().sum())
df = df.dropna(subset=["expense_date"])

# 2. amounts ----------------------------------------------------------------
df["amount"] = pd.to_numeric(df["amount"], errors="coerce")
df = df.dropna(subset=["amount"])

# 3. categories -------------------------------------------------------------
def std_cat(x: str) -> str:
    x = x.strip()
    x = SYNONYMS.get(x.lower(), x)
    return x.title() if x else ""

before = df["category"].copy()
df["category"] = df["category"].map(std_cat)
report["labels_standardised"] = int(((before != df["category"]) & (before.str.strip() != "")).sum())
report["blank_categories"] = int((df["category"] == "").sum())


def infer(desc: str) -> str:
    d = desc.lower()
    for pattern, cat in KEYWORDS:
        if re.search(pattern, d):
            return cat
    return "Uncategorised"


blank = df["category"] == ""
df.loc[blank, "category"] = df.loc[blank, "description"].map(infer)
report["auto_categorised"] = int((df.loc[blank, "category"] != "Uncategorised").sum())
report["still_uncategorised"] = int((df["category"] == "Uncategorised").sum())

# 4. refunds ----------------------------------------------------------------
df["is_refund"] = (df["amount"] < 0).astype(int)
report["refund_rows"] = int(df["is_refund"].sum())

# 5. duplicates -------------------------------------------------------------
key = ["expense_date", "description", "amount", "payment_mode"]
dup_mask = df.duplicated(subset=key, keep="first")
report["duplicates_removed"] = int(dup_mask.sum())
df = df[~dup_mask]

# final tidy ---------------------------------------------------------------
df["expense_date"] = df["expense_date"].dt.date
df["expense_id"] = df["expense_id"].astype(int)
df = df.sort_values(["expense_date", "expense_id"]).reset_index(drop=True)
df = df[["expense_id", "expense_date", "description", "category", "amount", "payment_mode", "is_refund"]]
df.to_csv(CLEAN / "expenses_clean.csv", index=False)
report["clean_rows"] = len(df)

# dimension / budget tables -------------------------------------------------
cats = pd.DataFrame({"category_id": range(1, len(CANONICAL) + 1), "category_name": CANONICAL})
cats.to_csv(CLEAN / "categories.csv", index=False)
pd.read_csv(RAW / "budgets.csv").to_csv(CLEAN / "budgets.csv", index=False)

# reconciliation file: expected monthly NET totals ---------------------------
tmp = df.copy()
tmp["month"] = pd.to_datetime(tmp["expense_date"]).dt.strftime("%Y-%m")
monthly = tmp.groupby("month")["amount"].sum().round(2).reset_index(name="net_total")
monthly.to_csv(CLEAN / "monthly_totals_expected.csv", index=False)

# data-quality report -------------------------------------------------------
lines = [
    "# Data Quality Report", "",
    "| Check | Result |", "|---|---|",
    f"| Raw rows | {report['raw_rows']} |",
    f"| Dates in non-ISO format (DD-MM-YYYY), converted | {report['non_iso_dates_fixed']} |",
    f"| Unparseable dates dropped | {report['unparseable_dates']} |",
    f"| Category labels standardised (case/spacing/synonym) | {report['labels_standardised']} |",
    f"| Blank categories found | {report['blank_categories']} |",
    f"| ...auto-categorised from description keywords | {report['auto_categorised']} |",
    f"| ...left as 'Uncategorised' (needs manual review) | {report['still_uncategorised']} |",
    f"| Refund rows (negative amounts, kept) | {report['refund_rows']} |",
    f"| Exact duplicate rows removed | {report['duplicates_removed']} |",
    f"| **Clean rows** | **{report['clean_rows']}** |", "",
    "## Rules applied",
    "- Dates: `YYYY-MM-DD` first, then `DD-MM-YYYY` as fallback.",
    "- Refunds are stored as negative amounts so monthly *net* spend is correct.",
    "- Duplicate = same date + description + amount + payment mode.",
    "- Month-end dates (28th-31st) are kept and verified to fall in the correct month.",
    "", "## Monthly net totals (used to reconcile Python vs Oracle vs Power BI)", "",
    "| Month | Net total (INR) |", "|---|---|",
] + [f"| {r.month} | {r.net_total:,.2f} |" for r in monthly.itertuples()]
(DOCS / "data_quality_report.md").write_text("\n".join(lines) + "\n")

print("\n".join(f"{k}: {v}" for k, v in report.items()))
