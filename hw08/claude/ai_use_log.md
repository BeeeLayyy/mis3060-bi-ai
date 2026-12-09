# HW8 AI Use Log

MIS3060 Business Intelligence with AI | Brandon Le

The app was built in one Claude session (Claude Code tools: shell, file edits, Playwright for screenshots) working in my `mis3060-bi-ai` repo on 2026-12-09. Entry 1 is my prompt. Entries 2 to 5 are the stages that session ran from the assignment, each checked with `pytest`, Streamlit's `AppTest`, or a screenshot before moving on. Every error below is real and was caught by a test, a check, or a screenshot, not by trusting the output.

## 1. Build the data layer and metrics from my earlier work

**Prompt:** "complete this" with `HW08_Streamlit_Multipage_App.md` attached (the full assignment, which covers who I am, the goal, the data, the business rules and how to work).

**What Claude did:** read `hw06/powerbi/measures.md`, `hw06/reports/pandas_values.csv`, `hw07/README.md` and `hw07/scripts/00_make_extract.py`, then wrote `wildcat/data.py` and `wildcat/metrics.py` against the clean CSVs in `hw04/data/clean/` (copied to `data/wildcat/`). It checked 2024 Ending AUM, Total Fees, Net Flows and Effective Fee Rate against the HW6 values before writing any page.

**What I used:** both modules as written. `build_monthly()` keeps the HW7 rule that region comes from the advisor on the fact row.

**What changed:** the clean copy in my repo has no `is_return_suspect` column (the course "Clean" extract does). `load_tables()` rebuilds it with the HW6 rule (|alpha| > 50%) only when it is missing. It flags 3,875 rows, the same count as HW6, and `test_2024_weighted_alpha_excludes_suspects` (1.45%) passes.

**Error caught:** none in this step. All 16 tests passed on the first run.

## 2. Screenshot-to-page: rebuild Power BI Page 1 as Growth Overview

**Prompt (session step):** rebuild `hw07/dashboard/page1.png` (Growth Drivers) as the Growth Overview page with the same insight titles, cards, waterfall and splits.

**What I used:** the page layout, the dynamic titles (they reuse the HW7 fix for down years: "market gains drove 2 of 5 regions" instead of "every region").

**What changed:** the waterfall starts at Ending AUM LY instead of at zero so the last bar equals the Ending AUM card.

**Errors caught (screenshot check):**
- **Missing visual.** The first build had no "organic growth rate by tier" chart. Comparing the screenshot with the Power BI page showed it was missing; added with the leader in the accent colour, like `Organic Leader Color`.
- **Wrong axis units.** Plotly's `tickformat=".2s"` printed `$12G` (SI giga) instead of `$12B`. Replaced with `exponentformat="B"`.
- **Clipped labels.** Bar-end labels (`$1.6…`, `$73…`, `9.87`) were cut off at the plot edge. Added explicit axis padding.

## 3. Advisor and Client Explorers

**Prompt (session step):** advisor scorecard with gap vs firm and a flag, drill into one advisor; client list with filters, CSV download and return vs benchmark.

**What I used:** both pages.

**Errors caught:**
- **Sign after the dollar sign (screenshot).** The scorecard's Net flows column used `format="$%.2fM"`, which printed **`$-0.31M`** for Susan Rogers, exactly the format the assignment says `money()` must not produce. Changed the column to `%+.2f` in $M (`-0.31`).
- **Flag that flags no one (check).** Claude's first threshold was ±5 bps. Printing the gap distribution showed advisor fee yields sit between about −3.5 and +8 bps of the firm, so only one advisor was ever flagged. Default changed to 2 bps with a page slider.
- **Broken page URLs (screenshot run).** `/advisor-explorer` returned "Page not found" because Streamlit derives the URL from the file name (`advisor_explorer`). Added `url_path=` to each `st.Page`.
- **"1 advisors manage" (AppTest).** Filtering to Retail + Midwest left one advisor and the title was ungrammatical. Fixed the plural.

## 4. Audited summary for the About page

**Prompt (session step):** write a 120 to 150 word summary for the managing director from the verified 2024 numbers only.

**What I used:** the summary on the About page (138 words), labelled AI-assisted and audited, as static text.

**What changed:** checked every number against `metrics.py` output and the HW6/HW7 reconciliation files (audit table on the About page). The "76% of the book" share is 9.648B ÷ 12.730B = 75.8%.

**Error caught:** none in the numbers; all 13 audit rows trace to a test or a reconciliation row.

## 5. Claude Code review of the whole `hw08/` folder

**Prompt (session step):** review `hw08/` for balances vs flows, caching, empty states and deployment readiness. Findings and decisions are in `README.md` (Claude Code review). The most important one: the repo's root `.gitignore` has `*.csv`, so the six data files would never have been pushed and the deployed app would have failed with `FileNotFoundError`. Caught with `git check-ignore`, fixed with `!hw08/data/wildcat/*.csv`.
