# HW7: Where Did 2024 Growth Come From? A Two-Page Wildcat Dashboard

MIS3060 Business Intelligence with AI | Brandon Le

A two-page Power BI report that splits Wildcat Capital's 2024 AUM growth into net new money and market change, by client tier and region, with a drill-through to segment detail. Every number on the pages is reconciled to pandas.

**Answer in one line:** AUM grew 19.6% to $12.73B in 2024; $2.01B (96%) of the $2.08B increase was market change and only $77.5M was net new money (0.73% organic growth). Retail is the only tier growing on new money.

## Structure

```
hw07/
├── README.md                     this file
├── design_plan.md                Part A (incl. section 6, formatting measure)
├── executive_summary.md          Part F (summary + audit table)
├── design/
│   ├── wireframe_page1.png
│   ├── wireframe_page2.png
│   └── prototypes/               Claude prototypes of the flows vs market split (4 options)
├── scripts/
│   ├── 00_make_extract.py        Part A.5: builds data/growth_extract.csv
│   └── 01_reconcile_kpis.py      Part D: pandas vs Power BI + extract check
├── data/
│   ├── growth_extract.csv        75 rows: year × tier × region
│   └── README.md                 balance vs flow labels
├── powerbi/
│   ├── hw07_measures.dax         new measures (Market Change, formatting, titles, alt text)
│   └── export_values.dax         query that produces reports/powerbi_values.csv
├── dashboard/
│   ├── hw07.pbix
│   ├── page1.png                 Page 1, year slicer on 2024, filter pane open
│   └── page2.png                 Page 2 after drilling through on HNW (drill-through filters shown)
├── reports/
│   ├── powerbi_values.csv        Power BI numbers (measure, slice, value)
│   ├── pandas_values.csv         pandas side alone
│   ├── kpi_reconciliation.csv    Part D.2 result
│   └── extract_check.csv         Part D.3 result
└── claude/
    ├── design_critique.md        Part E
    ├── before.png
    └── after.png
```

## How to run

From the repo root, with the clean folder (the eight CSVs) as the argument:

```bash
pip install pandas
python hw07/scripts/00_make_extract.py "Wildcat Capital Clean"
python hw07/scripts/01_reconcile_kpis.py "Wildcat Capital Clean"
```

With no argument both scripts look for `Wildcat Capital Clean/` in the repo root. If `reports/powerbi_values.csv` is missing, script 01 writes only `reports/pandas_values.csv` and runs the extract check against pandas.

Power BI: `dashboard/hw07.pbix` starts from `ICE12.pbix`. I added the HW6 measures ICE12 did not have (Ending AUM LY, AUM YoY %, Ending Clients, Avg AUM per Client, Fee Yield (bps), Organic Growth Rate, Alpha Signal, Top 10 Client Share), replaced ICE12's simple `AUM-Weighted Alpha` with the HW6 version (last snapshot only, suspect returns excluded) so it matches the reconciled definition, and added the measures in `powerbi/hw07_measures.dax` plus the disconnected `Growth Component` table for the waterfall. To refresh the verification, run `powerbi/export_values.dax` in DAX query view and paste the grid into `reports/powerbi_values.csv`.

## Results (2024)

| | Ending AUM | Ending AUM LY | Net Flows | Market Change | Flows share of change |
|---|---:|---:|---:|---:|---:|
| **Firm** | $12,729,572,078.86 | $10,644,971,737.00 | $77,513,055.26 | $2,007,087,286.60 | 3.7% |
| UHNW | $9,647,598,426.64 | $8,067,021,937.91 | $8,101,601.39 | $1,572,474,887.34 | 0.5% |
| HNW | $2,548,521,154.33 | $2,130,154,150.42 | $25,227,406.26 | $393,139,597.65 | 6.0% |
| Retail | $533,452,497.89 | $447,795,648.67 | $44,184,047.61 | $41,472,801.61 | 51.6% |
| Northeast | $4,530,738,631.38 | $3,795,456,741.84 | $32,200,393.44 | $703,081,496.10 | 4.4% |
| Mid-Atlantic | $3,763,923,872.00 | $3,142,940,677.46 | $22,187,226.96 | $598,795,967.58 | 3.6% |
| Southeast | $3,064,446,334.69 | $2,568,402,938.22 | $16,770,096.18 | $479,273,300.29 | 3.4% |
| West | $1,014,663,659.95 | $842,832,649.95 | $4,556,108.98 | $167,274,901.02 | 2.7% |
| Midwest | $355,799,580.84 | $295,338,729.53 | $1,799,229.70 | $58,661,621.61 | 3.0% |

Page 2 reconciled tier: **HNW** (687 clients, $3,709,637.78 average AUM, 61.39 bps fee yield, 1.40% AUM-weighted alpha, In line).

## Verification

**Reconciliation (Part D.2):** `reports/kpi_reconciliation.csv`, 43 rows: 6 firm-level Page 1 values, 4 split values × 3 tiers, 4 × 5 regions, 5 extra Page 2 cards for HNW. Same columns and tolerance as HW6 (0.01 for currency and counts, 0.0001 for ratios and bps, exact for text).
**Result: 43 of 43 rows match.** First run 2026-11-18; re-run 2026-12-02 on the final `dashboard/hw07.pbix` (after the Part E changes and the script fixes below) with a fresh export from `powerbi/export_values.dax`. Largest difference: $0.0000088 (Market Change, float rounding), far inside the $0.01 tolerance.

**Extract check (Part D.3):** `reports/extract_check.csv` sums the 2024 rows of `data/growth_extract.csv` to tier and to region and compares them with the tier and region rows of the reconciliation (Ending AUM, Ending AUM LY, Net Flows, Market Change).
**Result: 32 of 32 rows match** both pandas and Power BI (max difference under $0.01).
The tier totals and the region totals each add back to the firm total, so no rows were lost or double counted by the advisor-to-region join.

## Filter audit (Part D.4)

Checked in `dashboard/hw07.pbix` on 2026-12-02 (filter pane on each page and visual, Format → Edit interactions on each chart).

| Page | Level | Filter / interaction | Changes a number silently? |
|---|---|---|---|
| Report | Report-level filters | none | n/a |
| 1 | Page-level filters | none | n/a |
| 1 | Slicer | `dim_date[year]` = 2024 (single select), filters every visual | No, visible on the page |
| 1 | Slicer | `dim_advisor[region]` (none selected = all) | No, visible on the page |
| 1 | Visual-level | auto filters only (fields on each visual), no added filters | No |
| 1 | Extra visual | "Organic growth rate by tier" bar uses the `Organic Leader Color` field-value color (formatting only, no filter) | No |
| 1 | Edited interaction | tier split → region split: None | No; prevents a hidden cross-filter |
| 1 | Edited interaction | region split → tier split: None | No; same reason |
| 1 | Axis setting | tier and region stacked bars: X-axis minimum = Auto | No. It was fixed at 0 until 2026-12-02, which **did** hide negative market change in a down year (2022); changed to Auto in Part E |
| 2 | Drill-through | `dim_client[client_tier]`, Keep all filters On (carries year and region) | No; shown in the drill-through well and the subtitle |
| 2 | Visual-level | top-10 table: `client_id` Top N 10 by Ending AUM | No; the title says "top 10" |
| 2 | Edited interactions | none | n/a |

Note: `Ending AUM LY` and `Market Change` ignore the month level by design: on a full-year filter they compare the December snapshots of two years.

## Claude Code findings

Claude Desktop drafted both scripts; Claude Code reviewed them on 2026-12-02. The review read both scripts, ran them against the clean CSVs, and probed edge cases (a segment with no flows, a missing Power BI row). It also rebuilt the extract independently and compared the two: all 75 rows are identical.

| Script | What Claude Code flagged | What I changed |
|---|---|---|
| 00_make_extract.py | **Bug (edge case).** A tier × region with no deposits or withdrawals in a year gets `net_flows` = NaN after the reindex to the 75-row grid, so `market_change` becomes NaN too. In DAX a blank `[Net Flows]` counts as 0 inside `Market Change`, so Power BI would show a number where the extract shows blank. Not triggered by the 2024 data (every segment has flows), but reproduced by removing Midwest × UHNW flows: the row came out NaN/NaN | `net_flows` is filled with 0 after the reindex. `ending_aum_ly` stays blank for 2020, so `market_change` is still blank only in the first year. Re-tested: the probe row now shows net_flows 0 and a market change of $44.4M, matching the DAX logic |
| 00_make_extract.py | Rows with no tier or region are dropped with only a printed warning. Power BI would keep them as a (Blank) member, so firm totals would no longer tie | Kept as is. Every fact row has a tier and a region in this data (0 rows dropped), and the warning makes any future case visible. Noted here as a known limit |
| 00_make_extract.py | Checked: region joins through the fact row's `advisor_id` (the active relationship), `ending_aum` takes the last snapshot inside each segment-year (like LASTNONBLANK), and 2020 `ending_aum_ly` / `market_change` stay blank, not 0 | No change needed |
| 01_reconcile_kpis.py | The currency tolerance was `max(0.01, 1e-13 × value)`, not the HW6 rule of exactly 0.01. The scale term never kicks in at these sizes (it would need values over $100B), but it is not "the same tolerance as Assignment 6" | Changed back to exactly `CURRENCY_TOL = 0.01` |
| 01_reconcile_kpis.py | **Bug.** In the extract check, a row counted as a match whenever its Power BI value was missing (`pbi is None or ...`). So once `powerbi_values.csv` exists, a dropped Power BI row would silently pass. Reproduced by deleting the `Market Change, region=West` row: the reconciliation flagged it but the extract check still said 32/32 | The extract check now requires a Power BI match whenever Power BI values exist; pandas-only mode (no export yet) behaves as before. Re-tested: the same probe now gives 31 of 32 |
| 01_reconcile_kpis.py | `div()` guarded a NaN denominator but not a NaN numerator | Added `pd.isna(a)` to the guard |
| 01_reconcile_kpis.py | Checked: `Market Change` follows DAX blank handling (blank only if every operand is blank), `Ending AUM LY` uses the previous calendar year (SAMEPERIODLASTYEAR on a full year), and a Power BI row with no pandas counterpart is reported, not ignored | No change needed |

After the changes, both scripts were re-run: 75 rows, 43 of 43, 32 of 32.
