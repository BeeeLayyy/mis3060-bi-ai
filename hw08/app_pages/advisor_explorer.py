"""Advisor Explorer: scorecard for every advisor plus a drill into one advisor (new beyond Power BI)."""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from wildcat import metrics as M
from wildcat.ui import ACCENT, GREY, apply_filters, filter_caption, filters, get_data, stop_if_empty, style

year, tiers, regions = filters()
d = get_data()
df = apply_filters(d["monthly"])
cur = df[df["year"] == year]

st.title("Advisor Explorer")
filter_caption()
stop_if_empty(cur)

GAP = st.slider("Flag advisors whose fee yield is this far from the firm's (bps, page filter)",
                0.5, 10.0, 2.0, 0.5, key="ae_gap")
card = M.advisor_scorecard(df, year, gap_bps=GAP)
firm_rate = M.fee_yield_bps(cur)
below = card[card["flag"] == "Below firm"]

st.subheader(
    f"{len(card)} advisor{'s' if len(card) != 1 else ''} manage{'' if len(card) != 1 else 's'} "
    f"{M.money(M.ending_aum(cur), 2)}; "
    + (f"{len(below)} price {GAP:.1f}+ bps below the firm's {M.bps(firm_rate)} fee yield"
       if len(below) else f"none prices more than {GAP:.1f} bps below the firm's {M.bps(firm_rate)} fee yield")
)

# ---- Scorecard ---------------------------------------------------------------------------
show = card.assign(
    aum_yoy=card["aum_yoy"] * 100, alpha=card["alpha"] * 100,
    ending_aum_m=card["ending_aum"] / 1e6, net_flows_m=card["net_flows"] / 1e6,
)[["advisor", "region", "ending_aum_m", "aum_yoy", "clients", "net_flows_m",
   "fee_yield_bps", "gap_vs_firm_bps", "flag", "alpha"]]
st.dataframe(
    show, hide_index=True, width="stretch", height=min(38 + 35 * len(show), 520),
    column_config={
        "advisor": st.column_config.TextColumn("Advisor"),
        "region": st.column_config.TextColumn("Region"),
        "ending_aum_m": st.column_config.ProgressColumn(
            "Ending AUM ($M)", format="$%.1fM", min_value=0, max_value=float(show["ending_aum_m"].max())),
        "aum_yoy": st.column_config.NumberColumn("AUM YoY", format="%.1f%%"),
        "clients": st.column_config.NumberColumn("Clients", format="%d"),
        "net_flows_m": st.column_config.NumberColumn("Net flows ($M)", format="%+.2f",
                                                     help="Deposits - Withdrawals in $M; sign first"),
        "fee_yield_bps": st.column_config.NumberColumn("Fee yield (bps)", format="%.1f"),
        "gap_vs_firm_bps": st.column_config.NumberColumn(
            "Gap vs firm (bps)", format="%+.1f", help=f"Advisor fee yield minus firm fee yield ({firm_rate:.1f} bps)"),
        "flag": st.column_config.TextColumn("Flag", help=f"Below/Above firm if the gap is {GAP:.1f} bps or more"),
        "alpha": st.column_config.NumberColumn("AUM-wtd alpha", format="%.2f%%"),
    },
)
st.caption(f"Sorted by Ending AUM. Fee yield = fees x 12 x 10,000 / sum of monthly AUM. Firm = {M.bps(firm_rate)} "
           "for the current filters. AUM YoY is n/a in the first year.")

# ---- Drill into one advisor --------------------------------------------------------------
st.divider()
names = card["advisor"].tolist()
if st.session_state.get("advisor_pick") not in names:   # a region filter can remove the last pick
    st.session_state.pop("advisor_pick", None)
pick = st.selectbox("Drill into an advisor (page filter)", names, key="advisor_pick")
row = card[card["advisor"] == pick].iloc[0]
a_all = df[df["advisor"] == pick]
a_cur = a_all[a_all["year"] == year]
split = M.growth_split(a_all, year)

st.subheader(f"{pick} ({row['region']}): {M.money(split['ending_aum'], 2)} across {int(row['clients'])} clients, "
             f"{row['flag'].lower()} on price")
k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Ending AUM", M.money(split["ending_aum"], 2),
          delta=None if pd.isna(split["aum_yoy"]) else f"{M.pct(split['aum_yoy'], 1)} YoY", border=True)
k2.metric("Clients", f"{int(row['clients']):,}", border=True)
k3.metric("Net flows", M.money(split["net_flows"]), border=True)
k4.metric("Fee yield", M.bps(row["fee_yield_bps"]), delta=f"{row['gap_vs_firm_bps']:+.1f} bps vs firm",
          delta_color="normal", border=True)
alpha = M.weighted_alpha(a_cur)
k5.metric(f"Alpha · {M.alpha_signal(alpha)}", M.pct(alpha), border=True,
          help="AUM-weighted YTD alpha at the last month, suspect returns excluded. Alpha Signal: Outperforming at +2% or more, Lagging at -2% or less, else In line.")

left, right = st.columns([1, 1])
with left:
    tr = a_all.groupby("month", as_index=False)["aum"].sum()
    st.markdown(f"**{pick}'s AUM by month**")
    fig = go.Figure(go.Scatter(x=tr["month"], y=tr["aum"], mode="lines", line=dict(color=ACCENT, width=2.5),
                               hovertemplate="%{x|%b %Y}: $%{y:,.0f}<extra></extra>"))
    fig.add_vrect(x0=pd.Timestamp(year, 1, 1), x1=pd.Timestamp(year, 12, 1), fillcolor=ACCENT, opacity=0.07, line_width=0)
    fig = style(fig, 340)
    fig.update_yaxes(tickprefix="$", exponentformat="B", rangemode="tozero")
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

with right:
    cl = d["clients"]
    cl = cl[(cl["advisor"] == pick) & (cl["year"] == year)
            & cl["client_tier"].isin(tiers) & cl["region"].isin(regions)]
    last = cl[cl["month"] == cl["month"].max()]
    top = last.nlargest(10, "aum")
    share = top["aum"].sum() / last["aum"].sum() if last["aum"].sum() else float("nan")
    st.markdown(f"**Top 10 clients hold {M.pct(share, 0)} of {pick.split()[0]}'s book**")
    st.dataframe(
        top.assign(aum_m=top["aum"] / 1e6, alpha=top["active_alpha_ytd"] * 100)[
            ["client", "client_tier", "aum_m", "alpha"]],
        hide_index=True, width="stretch",
        column_config={
            "client": "Client", "client_tier": "Tier",
            "aum_m": st.column_config.NumberColumn("AUM ($M)", format="$%.1fM"),
            "alpha": st.column_config.NumberColumn("YTD alpha", format="%.2f%%"),
        },
    )
    st.caption(f"Balances at the last month of {year} in the selection.")
