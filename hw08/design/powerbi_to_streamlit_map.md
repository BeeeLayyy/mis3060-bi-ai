# Power BI → Streamlit map

Source report: `hw07/dashboard/hw07.pbix`. Screenshots: `a7_page1_growth_drivers.png`, `a7_page2_segment_detail.png`. Side-by-side: `side_by_side_growth.png`.

## Page 1: Growth Drivers → Growth Overview (`app_pages/growth_overview.py`)

| # | Power BI visual | Fields / measure | Streamlit element | Function | Note |
|---|---|---|---|---|---|
| 1 | Insight title | `[Title Page 1]` | `st.subheader` | `growth_split` | Handles growth, decline, and the first year |
| 2 | Card: Ending AUM + YoY reference | `[Ending AUM]`, `[AUM YoY %]` | `st.metric` with delta | `ending_aum`, `growth_split` | |
| 3 | Card: Net Flows | `[Net Flows]` | `st.metric` | `net_flows` | |
| 4 | Card: Market Change | `[Market Change]` | `st.metric` | `growth_split` | n/a in 2020 |
| 5 | Card: Organic Growth Rate | `[Organic Growth Rate]` | `st.metric` | `growth_split` | n/a in 2020 |
| 6 | Waterfall | `Growth Component`, `[Growth Component Value]` | Plotly bars with `base=` | `growth_split` | **Changed**: starts at Ending AUM LY so it ends at the Ending AUM card |
| 7 | Stacked bar by tier | `client_tier`, `[Net Flows]`, `[Market Change]` | Plotly `go.Bar` stacked, horizontal | `growth_split` per tier | Same accent: net flows blue, market grey |
| 8 | Stacked bar by region | `region`, same measures | Plotly `go.Bar` stacked, horizontal | `growth_split` per region | Title counts market-led regions like `Title Region Split` |
| 9 | Organic growth by tier | `[Organic Growth Rate]`, `[Organic Leader Color]` | Plotly `go.Bar`, leader in accent | `growth_split` | |
| 10 | Caveat text box | static | `st.markdown` panel | | Also on About |
| 11 | Year slicer | `dim_date[year]` | Sidebar `st.selectbox(key="year")` | | Shared |
| 12 | Region slicer | `dim_advisor[region]` | Sidebar `st.multiselect(key="regions")` | | Shared |
| + | (new) | | Sidebar `st.multiselect(key="tiers")` | | **Added** |
| + | (new) | | AUM trend line, 60 months | `ending_aum` by month | **Added** (was only on Page 2) |

## Page 2: Segment Detail (drill-through) → shared tier filter + Advisor Explorer

| # | Power BI visual | Streamlit equivalent | Note |
|---|---|---|---|
| 1 | Drill-through on `client_tier`, Keep all filters | Sidebar tier filter (every page) | **Changed**: no right-click drill in Streamlit; selecting HNW in the sidebar gives the same segment everywhere |
| 2 | Subtitle | Filter caption on every page | |
| 3 | 5 cards (Ending AUM, Clients, Avg AUM per Client, Fee Yield, Alpha + Signal) | Advisor drill: 5 `st.metric` cards | Moved to advisor level; Fee Yield shows the gap vs firm |
| 4 | AUM line by month | Advisor AUM line | |
| 5 | Top 10 clients table | Top 10 clients for the advisor (`st.dataframe` + `st.column_config`) | |

## New pages (beyond Power BI)

- **Advisor Explorer**: scorecard for all 25 advisors (`advisor_scorecard`) with `ProgressColumn` for AUM, gap vs firm in bps and a flag
- **Client Explorer**: risk profile / AUM range / hide-suspect filters, CSV download, return vs benchmark chart for one client
- **About**: KPI definitions, data limitations, AI-assisted audited summary with audit table
