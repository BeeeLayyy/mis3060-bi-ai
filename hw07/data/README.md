# data/growth_extract.csv

Built by `scripts/00_make_extract.py` with pandas from the Wildcat source CSVs (`Wildcat Capital Clean/`), not exported from Power BI.

**Grain:** one row per year × client tier × region. 5 years (2020–2024) × 3 tiers (HNW, Retail, UHNW) × 5 regions = **75 rows**. Every combination has a row, even with no activity.

| Column | Type | Definition | Can you add it across years? |
|---|---|---|---|
| `year` | key | Calendar year | n/a |
| `client_tier` | key | `dim_client[client_tier]` via `client_id` | n/a |
| `region` | key | `dim_advisor[region]` via the fact's `advisor_id` (the model's active relationship) | n/a |
| `ending_aum` | **balance** | Sum of `aum` on the December snapshot of `year` (dated `YYYY-12-01`; snapshots fall on the 1st of the month) | **No.** It's a point-in-time snapshot. Adding 2023 and 2024 counts the same money twice. It *can* be added across tiers and regions within one year. |
| `ending_aum_ly` | **balance** | `ending_aum` of the same tier × region one year earlier. Blank in 2020 (no prior year in the data) | **No**, same reason |
| `net_flows` | **flow** | Deposits − withdrawals (`fact_transactions`, `txn_type` Deposit / Withdrawal) summed over the calendar year. Same definition as the `Net Flows` measure, including post-departure transactions | Yes |
| `market_change` | **flow** | `ending_aum − ending_aum_ly − net_flows`. Blank in 2020 | Yes (it's a change over the year) |

**Caveat:** `market_change` is everything that moved AUM other than net new money: investment returns, plus advisory fees and other cash effects. It isn't a pure market return.

**Check:** the 2024 rows summed to tier and to region match the tier and region rows of `reports/kpi_reconciliation.csv` (see `reports/extract_check.csv`, 32/32).
