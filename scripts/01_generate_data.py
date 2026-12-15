"""
01_generate_data.py
Generates a realistic, self-made personal expense dataset (INR) for Jan-Oct 2026.

Deliberately plants the data issues listed in the project test cases:
  * uncategorised expenses (blank category)
  * refund entries (negative amounts)
  * month-end boundary dates (30th/31st/28th)
  * messy category labels, mixed date formats, duplicate rows

Output: data/raw/expenses_raw.csv, data/raw/budgets.csv
"""
import calendar
import random
from pathlib import Path

import pandas as pd

random.seed(42)
OUT = Path(__file__).resolve().parent.parent / "data" / "raw"
OUT.mkdir(parents=True, exist_ok=True)

YEAR = 2026
MONTHS = range(1, 11)  # Jan..Oct

# category -> (descriptions, amount range, transactions per month range)
SPEC = {
    "Groceries":     (["Big Bazaar groceries", "Vegetable market", "Milk and eggs", "Supermarket weekly shop"], (300, 1800), (7, 10)),
    "Transport":     (["Metro recharge", "Uber ride", "Auto fare", "Petrol"], (50, 650), (10, 15)),
    "Dining":        (["Zomato order", "Swiggy dinner", "Cafe coffee", "Restaurant lunch"], (200, 1500), (5, 9)),
    "Entertainment": (["Movie tickets", "Spotify subscription", "Netflix", "Gaming credits"], (150, 1500), (2, 4)),
    "Health":        (["Pharmacy medicines", "Doctor consultation", "Gym membership"], (200, 2500), (1, 2)),
    "Shopping":      (["Amazon order", "Clothes shopping", "Flipkart order", "Shoes"], (500, 4000), (2, 4)),
    "Education":     (["Online course fee", "Books and stationery", "Exam fee"], (400, 2000), (1, 2)),
    "Utilities":     (["Electricity bill", "Internet bill", "Mobile recharge", "Water bill"], (200, 1800), (3, 4)),
}
PAYMENT_MODES = ["UPI", "Credit Card", "Debit Card", "Cash"]

BUDGETS = {  # monthly budget in INR, set a little above average spend so heavy months breach
    "Rent": 15000, "Groceries": 10500, "Transport": 5200, "Dining": 5500,
    "Entertainment": 4500, "Health": 2500, "Shopping": 6500,
    "Education": 2200, "Utilities": 4000,
}

rows = []


def add(date, desc, cat, amount, mode):
    rows.append({"expense_date": date, "description": desc, "category": cat,
                 "amount": round(amount, 2), "payment_mode": mode})


for m in MONTHS:
    last_day = calendar.monthrange(YEAR, m)[1]
    add(f"{YEAR}-{m:02d}-01", "Monthly house rent", "Rent", 15000, "UPI")
    for cat, (descs, (lo, hi), (nlo, nhi)) in SPEC.items():
        for _ in range(random.randint(nlo, nhi)):
            d = random.randint(1, last_day)
            add(f"{YEAR}-{m:02d}-{d:02d}", random.choice(descs), cat,
                random.uniform(lo, hi), random.choice(PAYMENT_MODES))
    # month-end boundary transactions (test case: month-end dates)
    add(f"{YEAR}-{m:02d}-{last_day:02d}", "Month-end subscription renewal", "Entertainment", 499, "Credit Card")
    add(f"{YEAR}-{m:02d}-{last_day:02d}", "Month-end grocery top-up", "Groceries", random.uniform(300, 900), "UPI")

df = pd.DataFrame(rows)

# ---- Plant refunds (negative amounts) -------------------------------------
shop_idx = df[df["category"].isin(["Shopping", "Dining", "Groceries"])].sample(10, random_state=1).index
for i in shop_idx:
    r = df.loc[i]
    add(r["expense_date"], "Refund - " + r["description"], r["category"], -abs(r["amount"]) * random.choice([1, 0.5]), r["payment_mode"])
df = pd.DataFrame(rows)

# ---- Plant uncategorised expenses (blank category) -------------------------
blank_idx = df[df["category"] != "Rent"].sample(14, random_state=2).index
df.loc[blank_idx, "category"] = ""
# 4 of them get vague descriptions that no keyword rule can resolve
vague_idx = list(blank_idx[:4])
df.loc[vague_idx, "description"] = ["Payment to R Kumar", "Misc transfer", "UPI-9821 payment", "Cash withdrawal ATM"]

# ---- Messy category labels --------------------------------------------------
messy_idx = df[df["category"].isin(["Groceries", "Dining", "Transport"])].sample(12, random_state=3).index
for i in messy_idx:
    c = df.loc[i, "category"]
    df.loc[i, "category"] = random.choice([c.lower(), c.upper(), c + " ", "Dining Out" if c == "Dining" else c])

# ---- Mixed date formats (DD-MM-YYYY) ---------------------------------------
fmt_idx = df.sample(6, random_state=4).index
for i in fmt_idx:
    y, mo, d = df.loc[i, "expense_date"].split("-")
    df.loc[i, "expense_date"] = f"{d}-{mo}-{y}"

# ---- Duplicate rows ---------------------------------------------------------
dups = df[df["category"].isin(["Shopping", "Health"])].sample(5, random_state=5)
df = pd.concat([df, dups], ignore_index=True)

# ---- Shuffle, assign IDs ----------------------------------------------------
df = df.sample(frac=1, random_state=7).reset_index(drop=True)
df.insert(0, "expense_id", range(1, len(df) + 1))

df.to_csv(OUT / "expenses_raw.csv", index=False)
pd.DataFrame(list(BUDGETS.items()), columns=["category", "monthly_budget"]).to_csv(OUT / "budgets.csv", index=False)
print(f"Wrote {len(df)} raw expense rows and {len(BUDGETS)} budgets to {OUT}")
