# HW8: Wildcat Capital Insights

MIS3060 Business Intelligence with AI | Brandon Le

**Live app:** https://wildcat-insights-brandonle.streamlit.app/

My Assignment 7 Power BI report (*Where did 2024 growth come from?*) rebuilt as a multi-page Streamlit app, extended with advisor and client drill-downs. Every KPI comes from a tested function in `wildcat/metrics.py` and matches my Assignment 6 verified values and the Assignment 7 Power BI export.

## Pages

| Page | Question it answers | Assignment 7 page |
|---|---|---|
| **Growth Overview** | Where did this year's AUM growth come from (new money or markets), and which tiers and regions drove it? | Replaces Page 1 *Growth Drivers* (cards, waterfall, tier and region splits, organic growth by tier) and adds the 60-month AUM trend from Page 2 |
| **Advisor Explorer** | How does each advisor compare with the firm on size, growth and price? Drill into one advisor's KPIs, trend and top 10 clients | Extends Page 2 *Segment Detail* (cards, trend, top 10) to the advisor level; the scorecard is new |
| **Client Explorer** | Which clients match my filters, and is this client beating their benchmark? CSV download | New |
| **About** | KPI definitions, data limitations, AI-assisted audited summary | Replaces the Page 1 caveat box; summary from HW7 Part F updated |

Shared sidebar filters (Year, Client tier, Region) apply to every page and persist when you switch pages. Each page states the active filters in a caption.

## Structure

```
hw08/
├── streamlit_app.py        entry point: page config, cached load, shared sidebar, st.navigation
├── app_pages/              growth_overview.py · advisor_explorer.py · client_explorer.py · about.py
├── wildcat/
│   ├── data.py             load_tables(), build_monthly() (4,500 rows), client_snapshots()
│   ├── metrics.py          KPI functions, no Streamlit
│   └── ui.py               shared page helpers (filters, captions, empty states, chart style)
├── tests/test_metrics.py   16 pytest tests
├── conftest.py             empty: lets pytest import wildcat/
├── data/wildcat/           the six Wildcat Capital Clean CSVs
├── design/                 Assignment 7 screenshots, Power BI → Streamlit map, side-by-side
├── screenshots/            one screenshot per page, 2024 defaults
├── .streamlit/config.toml  theme (copied to the repo root for Community Cloud)
├── requirements.txt · .gitignore · spec.md
└── claude/ai_use_log.md
```

## Run locally and test

```bash
cd hw08
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run streamlit_app.py

pip install pytest
pytest -q
```

### Test output

```
$ pytest -q
................                                                         [100%]
16 passed in 1.13s
```

The tests call `wildcat/metrics.py` directly (not the app) and cover: 2024 firm Ending AUM, Total Fees, Net Flows and Effective Fee Rate (ICE 13 Checkpoint 2b); Fee Yield and Ending Clients; AUM-weighted alpha with suspects excluded; the 2024 growth split; HNW and West segments; tiers and regions adding back to the firm; the **trap test** (Ending AUM $12.73B is not the $135.46B sum of monthly AUM); the **first-year test** (2020 LY, YoY, Market Change and Organic Growth are NaN); 2022's negative market change; `money()` sign and NaN handling; and empty selections.

## Reconciliation (2024 default filters)

Screenshots: `screenshots/01_growth_overview.png`, `02_advisor_explorer.png`, `03_client_explorer.png`, `04_about.png`. Side-by-side: `design/side_by_side_growth.png`.

| # | Page and element | On screen | `metrics.py` value | Assignment 6 verified (`hw06/reports`) | Assignment 7 Power BI (`hw07/reports/powerbi_values.csv`) | Match |
|---|---|---|---:|---:|---:|---|
| 1 | Growth Overview, Ending AUM card | $12.73B | 12,729,572,078.86 | 12,729,572,078.86 (Ending AUM, year=2024) | 12,729,572,078.86 | Yes |
| 2 | Growth Overview, Market Change card | $2.01B | 2,007,087,286.60 | Derived: 12,729,572,078.86 − 10,644,971,737.00 − 77,513,055.26 | 2,007,087,286.60 | Yes |
| 3 | Growth Overview, Net Flows card | $77.5M | 77,513,055.26 | 77,513,055.26 (ICE 13 Checkpoint 2b) | 77,513,055.26 | Yes |
| 4 | Growth Overview, Organic Growth card | 0.73% | 0.0072817 | 0.0072817 (Organic Growth Rate, year=2024) | 0.0072817 | Yes |
| 5 | Advisor Explorer, firm fee yield in title | 43.2 bps | 43.1543 | 43.1543 (Fee Yield, year=2024) | 43.1543 (HW6 export) | Yes |

Same filters on both sides: year 2024, all tiers, all regions. Tolerance as in HW6/HW7: $0.01 for currency, 0.0001 for ratios and bps.

## Deployment

Streamlit Community Cloud, main file `hw08/streamlit_app.py`. `.streamlit/config.toml` is also at the repo root because Community Cloud only reads it there. `requirements.txt` lists everything the app imports (`streamlit`, `pandas`, `plotly`, `numpy`); all paths are built from `__file__`.

## Claude Code review

A review of the whole `hw08/` folder checked balances vs flows, caching, empty states and deployment readiness. The session ran the tests, `AppTest` on every page for 2020, 2022, 2024 and empty filter combinations, and `git check-ignore` on the data files.

| # | Finding | Decision |
|---|---|---|
| 1 | **Deployment blocker.** The repo-root `.gitignore` has `*.csv`, so `hw08/data/wildcat/*.csv` were ignored. The deployed app would fail with `FileNotFoundError` | **Fixed:** added `!hw08/data/wildcat/*.csv`; `git check-ignore` now passes |
| 2 | Advisor drill used `st.metric(..., delta_arrow="off")`, which is not available in every Streamlit version that `streamlit>=1.50` allows | **Fixed:** the signal is now in the card label; no version-specific argument |
| 3 | Client Explorer stopped on an empty selection before printing the filter caption, so the warning did not say which filters caused it | **Fixed:** caption shown before `st.stop()` |
| 4 | Advisor Explorer's scorecard table formatted Net flows as `$%.2fM`, printing `$-0.31M` | **Fixed:** `%+.2f` in $M |
| 5 | `advisor_scorecard()` is recomputed on every rerun instead of cached | **Won't fix:** about 165 ms for 25 advisors; caching it would mean hashing the filtered frame on every call for little gain |
| 6 | Pages get the data through `st.session_state["wc_data"]` instead of calling the cached loader | **Won't fix:** it holds a reference to the `@st.cache_data` result (no copy, no re-read) and avoids importing the entry script from a page |
| 7 | `load_tables()` rebuilds `is_return_suspect` when the column is missing | **Kept:** the copy in this repo (from HW4) lacks it; the rule matches HW6 and flags the same 3,875 rows. With the course extract the column is used as is |
| 8 | Checked: Ending AUM and Ending Clients use the last month only; flows and fees are summed; rates are recomputed from sums; net flows are Deposits − Withdrawals only; 2020 returns NaN; growth_split receives all years so LY exists | No change needed (covered by tests) |

## Known limitations

- **Synthetic data**, 2020 to 2024.
- **Market Change is a residual**: it includes fees, cash effects and balances of departed clients, so it overstates pure market performance.
- **Suspect returns** (|alpha| > 50%, 3,875 rows) are excluded from alpha; the Client Explorer hides them by default, which is why its total ($12.71B) is a little under Ending AUM ($12.73B) with defaults.
- **No drill-through**: Streamlit has no right-click drill; the shared tier filter replaces Power BI's Segment Detail drill.
- **Tier is today's tier** in `dim_client`, applied to every year, as in Power BI.
- **Community Cloud apps sleep** after inactivity; the first open can take about 30 seconds to wake.
