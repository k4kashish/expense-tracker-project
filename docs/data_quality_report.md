# Data Quality Report

| Check | Result |
|---|---|
| Raw rows | 453 |
| Dates in non-ISO format (DD-MM-YYYY), converted | 7 |
| Unparseable dates dropped | 0 |
| Category labels standardised (case/spacing/synonym) | 9 |
| Blank categories found | 14 |
| ...auto-categorised from description keywords | 10 |
| ...left as 'Uncategorised' (needs manual review) | 4 |
| Refund rows (negative amounts, kept) | 10 |
| Exact duplicate rows removed | 5 |
| **Clean rows** | **448** |

## Rules applied
- Dates: `YYYY-MM-DD` first, then `DD-MM-YYYY` as fallback.
- Refunds are stored as negative amounts so monthly *net* spend is correct.
- Duplicate = same date + description + amount + payment mode.
- Month-end dates (28th-31st) are kept and verified to fall in the correct month.

## Monthly net totals (used to reconcile Python vs Oracle vs Power BI)

| Month | Net total (INR) |
|---|---|
| 2026-01 | 50,794.43 |
| 2026-02 | 47,950.11 |
| 2026-03 | 47,498.29 |
| 2026-04 | 52,537.47 |
| 2026-05 | 52,594.69 |
| 2026-06 | 55,354.83 |
| 2026-07 | 50,424.96 |
| 2026-08 | 48,191.78 |
| 2026-09 | 51,198.32 |
| 2026-10 | 55,365.16 |
