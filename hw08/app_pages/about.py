"""About: KPI definitions, data limitations, and the AI-assisted, audited summary (static text, no API calls)."""

import pandas as pd
import streamlit as st

from wildcat import metrics as M
from wildcat.ui import filter_caption

st.title("About this app")
filter_caption("definitions below do not change with filters")

st.markdown(
    "**Wildcat Capital Insights** extends the Assignment 7 Power BI report *Where did 2024 growth come from?* "
    "into a web app. Every KPI is computed by a tested function in `wildcat/metrics.py` and matches the "
    "Assignment 6 verified values and the Assignment 7 Power BI export."
)

# ---- AI-assisted, audited summary ------------------------------------------------------
st.subheader("2024 summary for the managing director")
with st.container(border=True):
    st.caption(":material/smart_toy: AI-assisted (drafted with Claude from verified 2024 numbers), "
               "edited and audited by Brandon Le. Static text: the app makes no live AI calls.")
    st.markdown(
        "Wildcat Capital ended 2024 with **$12.73B** in AUM, up **19.6%** from $10.64B. Almost all of the "
        "$2.08B increase came from markets: market change added **$2.01B** (96%), while net new money "
        "(deposits minus withdrawals) was only **$77.5M**, an organic growth rate of **0.73%**.\n\n"
        "All three tiers grew about 19 to 20%, but for different reasons. UHNW, 76% of the book, grew almost "
        "entirely on markets ($1.57B of market change against $8.1M of net flows). Retail is the only tier "
        "growing on new money: $44.2M of net flows and **9.87%** organic growth.\n\n"
        "The firm billed $48.7M in fees, a 43.2 bps fee yield on average AUM, and client portfolios beat their "
        "benchmarks by 1.45% on an AUM-weighted basis (In line). With flows this thin, a down market like 2022, "
        "when AUM fell 7.0%, would erase most of a year's growth."
    )

audit = pd.DataFrame([
    ("Ending AUM $12.73B", "ending_aum", "test_2024_ending_aum; README reconciliation row 1"),
    ("Up 19.6% from $10.64B", "growth_split → aum_yoy, ending_aum_ly", "test_2024_growth_split"),
    ("$2.08B increase", "growth_split → aum_change", "test_2024_growth_split (flows + market = change)"),
    ("Market change $2.01B (96%)", "growth_split → market_change", "test_2024_growth_split; README row 2"),
    ("Net flows $77.5M", "net_flows", "test_2024_net_flows; README row 3"),
    ("Organic growth 0.73%", "growth_split → organic_growth", "test_2024_growth_split"),
    ("UHNW 76% of the book", "ending_aum by tier ÷ firm", "HW7 results table (9.648B ÷ 12.730B)"),
    ("UHNW $1.57B market change, $8.1M flows", "growth_split (tier = UHNW)", "HW7 kpi_reconciliation, tier=UHNW"),
    ("Retail $44.2M flows, 9.87% organic", "growth_split (tier = Retail)", "HW6 pandas_values, tier=Retail"),
    ("Fees $48.7M", "total_fees", "test_2024_total_fees"),
    ("Fee yield 43.2 bps", "fee_yield_bps", "test_2024_fee_yield_and_clients"),
    ("Alpha 1.45% (In line)", "weighted_alpha, alpha_signal", "test_2024_weighted_alpha_excludes_suspects"),
    ("2022 AUM fell 7.0%", "growth_split(2022) → aum_yoy", "test_2022_market_change_negative"),
], columns=["Number in the summary", "Metric function", "Test or reconciliation row"])
with st.expander("Audit table: every number → function → check", expanded=True):
    st.dataframe(audit, hide_index=True, width="stretch", height=38 + 35 * len(audit),
                 column_config={c: st.column_config.TextColumn(c) for c in audit.columns})

# ---- KPI definitions ---------------------------------------------------------------------
st.subheader("KPI definitions")
defs = pd.DataFrame([
    ("Ending AUM", "Balance", "Sum of AUM at the last month in the selection; never summed across months", "ending_aum"),
    ("Ending Clients", "Balance", "Clients holding an account at the last month in the selection", "ending_clients"),
    ("Net Flows", "Flow", "Deposits minus Withdrawals (other transaction types excluded)", "net_flows"),
    ("Total Fees", "Flow", "Sum of fee amounts billed", "total_fees"),
    ("Effective Fee Rate", "Rate", "Fees × 12 × 10,000 ÷ Σ billed aum_basis (bps)", "effective_fee_rate_bps"),
    ("Fee Yield", "Rate", "Fees × 12 × 10,000 ÷ Σ monthly AUM (bps); includes unbilled months", "fee_yield_bps"),
    ("Market Change", "Derived", "(Ending AUM − Ending AUM LY) − Net Flows", "growth_split"),
    ("Organic Growth", "Rate", "Net Flows ÷ Ending AUM a year earlier", "growth_split"),
    ("AUM-weighted alpha", "Rate", "Σ(AUM × YTD alpha) ÷ Σ AUM at the last month, suspect returns excluded", "weighted_alpha"),
    ("Alpha Signal", "Label", f"Outperforming ≥ {M.ALPHA_OUTPERFORM:.0%}, Lagging ≤ {M.ALPHA_LAG:.0%}, else In line",
     "alpha_signal"),
    ("Gap vs firm", "Rate", "Advisor fee yield − firm fee yield (bps); flagged at ±2 bps by default (slider on the page)", "advisor_scorecard"),
], columns=["KPI", "Type", "Definition", "Function"])
st.dataframe(defs, hide_index=True, width="stretch", height=38 + 35 * len(defs))

# ---- Limitations ----------------------------------------------------------------------------
st.subheader("Data limitations")
st.markdown(
    "- **Synthetic data.** Wildcat Capital is a teaching dataset (2020 to 2024, 2,500 clients, 25 advisors). "
    "Names and places are generated.\n"
    "- **Market Change is a residual.** It is whatever is left after net flows, so it includes fees, dividends "
    "kept as cash, balances of clients who left and any cash not booked as a Deposit or Withdrawal. It overstates "
    "pure investment performance.\n"
    "- **Suspect returns.** 3,875 snapshot rows have |YTD alpha| above 50% (`is_return_suspect = 1`). They are "
    "excluded from AUM-weighted alpha (including them adds about 22 bps in 2024) and can be hidden in the Client "
    "Explorer.\n"
    "- **First year.** 2020 has no prior year, so Ending AUM LY, YoY, Market Change and Organic Growth show n/a.\n"
    "- **Unbilled months.** 1,684 client-months in 2024 hold AUM but have no fee row, so Effective Fee Rate "
    "(45.5 bps, billed months only) is higher than Fee Yield (43.2 bps).\n"
    "- **Current tier and region.** Tier is today's tier in `dim_client`; region comes from the advisor on each "
    "fact row (the active relationship in the Power BI model), as in Assignment 7."
)
