# HW8 App Spec: Wildcat Capital Insights

MIS3060 Business Intelligence with AI | Brandon Le

The managing director's request: *"Give us one app where we can see how the firm, each advisor and each client is doing, and trust the numbers."* The app extends my Assignment 7 Power BI report (*Where did 2024 growth come from?*) into a four-page Streamlit app with the same verified numbers.

## 1. Users and questions

| Page | Who opens it | The one question it answers |
|---|---|---|
| Growth Overview | Managing director | Where did this year's AUM growth come from: new money or markets, and which tiers and regions drove it? |
| Advisor Explorer | Managing director, regional heads | How is each advisor doing on size, growth and price compared with the firm? |
| Client Explorer | Advisors, client service | Which clients match my filter, and is this client beating their benchmark? |
| About | Anyone checking the numbers | What does each KPI mean, what are the data limits, and can I trust the summary? |

## 2. Design from Power BI

Assignment 7 screenshots: `design/a7_page1_growth_drivers.png` (Page 1, Growth Drivers) and `design/a7_page2_segment_detail.png` (Page 2, Segment Detail drill-through). The visual-by-visual map is in `design/powerbi_to_streamlit_map.md`; summary:

| Power BI (Assignment 7) | Streamlit (Assignment 8) | Status |
|---|---|---|
| Page 1 Growth Drivers | Growth Overview page | Rebuilt |
| Insight title (`[Title Page 1]`) | `st.subheader` built from `growth_split()`; separate sentence when AUM falls or in 2020 | Rebuilt |
| 4 cards: Ending AUM (+YoY), Net Flows, Market Change, Organic Growth | 4 × `st.metric(border=True)`, YoY as the delta | Rebuilt |
| Waterfall (Net Flows, Market Change, Total change) | Plotly floating bars from **Ending AUM LY → Net flows → Market change → Ending AUM** | **Changed**: starts from last year's balance so the last bar ties to the Ending AUM card |
| Stacked bars by tier and by region | Plotly horizontal stacked bars (`barmode="relative"`), sorted, total label at the bar end | Rebuilt |
| Organic growth rate by tier (`Organic Leader Color`) | Plotly bar, leader in the accent colour | Rebuilt |
| Caveat text box | "How to read this page" panel + About page limitations | Rebuilt |
| Year and Region slicers | Sidebar `selectbox` (Year) and `multiselect` (Region), plus **Client tier** | **Added** tier as a shared filter |
| Page 2 Segment Detail (drill-through on tier) | Shared tier filter + Advisor Explorer drill | **Changed**: Streamlit has no right-click drill-through; the sidebar tier filter does the same job on every page |
| Page 2 AUM line by month | AUM trend on Growth Overview (all 60 months, selected year shaded) and per advisor | Rebuilt, wider window |
| Page 2 top 10 clients table | Top 10 clients for the selected advisor (`st.dataframe` + `st.column_config`) | Rebuilt at advisor level |
| (none) | Advisor scorecard with gap vs firm and flag | **Added** |
| (none) | Client Explorer: risk / AUM / suspect filters, CSV download, return vs benchmark chart | **Added** |
| (none) | `pytest` tests on every KPI; audited AI summary on About | **Added** |

Element rules: card → `st.metric`, slicer → sidebar widget, chart → Plotly, table → `st.dataframe` with `st.column_config` (no pandas Styler), report page → app page.

## 3. Data plan

Two tables, built once in `wildcat/data.py` and cached with `@st.cache_data` in `streamlit_app.py`:

| Table | Grain | Rows | Used by |
|---|---|---:|---|
| `build_monthly()` | month × client tier × advisor | 4,500 | Growth Overview, Advisor Explorer |
| `client_snapshots()` | client × month | 129,547 | Advisor Explorer (top 10), Client Explorer |

Joins follow the Power BI model: tier from `dim_client` by `client_id`; advisor and region from `dim_advisor` by the **advisor on the fact row** (the active relationship), not `dim_client.advisor_id`.

| Measure | Type | Rule |
|---|---|---|
| `aum`, `clients` | **Balance** | Last month in the selection, never summed across months |
| `alpha_num`, `alpha_den` | Balance parts | Used at the last month only; suspect returns (`is_return_suspect = 1`) excluded |
| `fees`, `aum_basis`, `deposits`, `withdrawals`, `net_flows` | **Flow** | Summed over the months selected |
| Fee rates, organic growth, YoY, alpha | Rate | Recomputed from sums, never averaged |
| Ending AUM LY, Market Change | Derived | Need the prior year, so pages pass all years to `growth_split(df, year)`; 2020 returns NaN |

## 4. Shared state

| Filter | Where | Stored as | Applies to |
|---|---|---|---|
| Year | Sidebar | `st.session_state["year"]` (default 2024) | Every page |
| Client tier | Sidebar | `st.session_state["tiers"]` (default all) | Every page |
| Region | Sidebar | `st.session_state["regions"]` (default all) | Every page |
| Flag threshold (bps, default 2) | Advisor Explorer | `ae_gap` | That page only |
| Advisor drill | Advisor Explorer | `advisor_pick` | That page only |
| Risk profile, AUM range, hide suspect returns | Client Explorer | `ce_risk`, `ce_aum`, `ce_suspect` | That page only |
| Client detail | Client Explorer | `ce_client` | That page only |

The sidebar lives in `streamlit_app.py`, which runs on every page, so the three shared widgets keep their keys when the user switches pages. Every page prints the active filters in a caption under its title. A selection with no rows shows `st.warning(...)` and `st.stop()`.

**Why a 2 bps flag:** advisor fee yields sit within about −3.5 to +8 bps of the firm in every year, so a wider band flags almost no one. The slider lets the MD widen it.
