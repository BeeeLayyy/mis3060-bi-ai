"""Growth Overview: the Assignment 7 Page 1 (Growth Drivers) rebuilt in Streamlit."""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from wildcat import metrics as M
from wildcat.ui import ACCENT, GREY, apply_filters, filter_caption, filters, get_data, stop_if_empty, style

year, tiers, regions = filters()
df = apply_filters(get_data()["monthly"])          # all years: growth_split needs last year too
cur = df[df["year"] == year]

st.title("Growth Overview")
filter_caption()
stop_if_empty(cur)

s = M.growth_split(df, year)
first_year = pd.isna(s["ending_aum_ly"])

# ---- Insight title ---------------------------------------------------------------------
if first_year:
    headline = f"AUM ended {year} at {M.money(s['ending_aum'], 2)}; {year} is the first year, so there is no growth split"
else:
    chg = s["aum_change"]
    if chg >= 0:
        share = s["market_change"] / chg if chg else float("nan")
        driver = "markets" if s["market_change"] >= s["net_flows"] else "new money"
        headline = (f"AUM grew {M.pct(s['aum_yoy'], 1)} to {M.money(s['ending_aum'], 2)} in {year}: "
                    f"{driver} drove it, net new money was only {M.money(s['net_flows'])}"
                    if driver == "markets" else
                    f"AUM grew {M.pct(s['aum_yoy'], 1)} to {M.money(s['ending_aum'], 2)} in {year}, led by new money")
        if driver == "markets" and pd.notna(share):
            headline = (f"AUM grew {M.pct(s['aum_yoy'], 1)} to {M.money(s['ending_aum'], 2)} in {year}; "
                        f"{share:.0%} of the increase came from markets, not new money")
    else:
        headline = (f"AUM fell {M.pct(-s['aum_yoy'], 1)} to {M.money(s['ending_aum'], 2)} in {year}: "
                    f"markets {'took' if s['market_change'] < 0 else 'added'} {M.money(abs(s['market_change']))}, "
                    f"net flows {M.money(s['net_flows'])}")
st.subheader(headline)

# ---- KPI cards ---------------------------------------------------------------------------
c1, c2, c3, c4 = st.columns(4)
c1.metric("Ending AUM", M.money(s["ending_aum"], 2),
          delta=None if first_year else f"{M.pct(s['aum_yoy'], 1)} vs {year - 1}", border=True,
          help="Sum of AUM at the last month in the selection (a balance, never summed across months).")
c2.metric("Net Flows", M.money(s["net_flows"]), border=True,
          help="Deposits minus Withdrawals over the year (a flow, summed).")
c3.metric("Market Change", M.money(s["market_change"], 2), border=True,
          help="(Ending AUM - Ending AUM LY) - Net Flows. A residual: includes fees and other cash effects.")
c4.metric("Organic Growth", M.pct(s["organic_growth"]), border=True,
          help="Net Flows / Ending AUM a year earlier.")

if first_year:
    st.info(f"{year} is the first year in the data, so Ending AUM LY, Market Change and Organic Growth "
            "are n/a (no prior year), not zero. Pick 2021 or later to see the split.", icon=":material/info:")
else:
    # ---- Waterfall: flows vs market ----------------------------------------------------
    left, right = st.columns([1, 1])
    with left:
        st.markdown(f"**Markets added {M.money(s['market_change'], 2)}, new money only {M.money(s['net_flows'])}**")
        # Waterfall drawn as floating bars (base + height) so each step can have its own colour:
        # net flows in the accent, market change grey, the two balances dark grey.
        ly, nf, mc, end = s["ending_aum_ly"], s["net_flows"], s["market_change"], s["ending_aum"]
        steps = [(f"Ending AUM {year - 1}", 0, ly, "#4B5563"), ("Net flows", ly, nf, ACCENT),
                 ("Market change", ly + nf, mc, GREY), (f"Ending AUM {year}", 0, end, "#4B5563")]
        wf = go.Figure(go.Bar(
            x=[a for a, *_ in steps], base=[b for _, b, _, _ in steps], y=[h for *_, h, _ in steps],
            marker_color=[c for *_, c in steps], text=[M.money(h, 2) for *_, h, _ in steps],
            textposition="outside", cliponaxis=False,
            hovertemplate="%{x}: %{text}<extra></extra>"))
        fig = style(wf, 380)
        fig.update_layout(showlegend=False)
        fig.update_yaxes(tickprefix="$", exponentformat="B", rangemode="tozero")
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
        st.caption("Net flows are tiny next to market change, so they barely move the bar. "
                   "Market change is a residual: it includes fees and other cash effects.")

    # ---- AUM trend -----------------------------------------------------------------------
    with right:
        trend = df.groupby("month", as_index=False)["aum"].sum()      # one balance per month
        peak = trend.loc[trend["aum"].idxmax()]
        st.markdown(f"**AUM by month: highest at {M.money(peak['aum'], 2)} in {peak['month']:%b %Y}**")
        fig = go.Figure()
        fig.add_vrect(x0=pd.Timestamp(year, 1, 1), x1=pd.Timestamp(year, 12, 1),
                      fillcolor=ACCENT, opacity=0.07, line_width=0)
        fig.add_trace(go.Scatter(x=trend["month"], y=trend["aum"], mode="lines",
                                 line=dict(color=ACCENT, width=2.5), name="AUM",
                                 hovertemplate="%{x|%b %Y}: $%{y:,.0f}<extra></extra>"))
        fig = style(fig, 380)
        fig.update_layout(showlegend=False)
        fig.update_yaxes(tickprefix="$", exponentformat="B", rangemode="tozero")
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
        st.caption(f"Shaded band = {year}. Each point is the month-end balance, not a sum of months.")

    # ---- Split by tier and by region -----------------------------------------------------
    def split_by(col: str) -> pd.DataFrame:
        rows = []
        for key, g in df.groupby(col):
            if g[g["year"] == year].empty:
                continue
            x = M.growth_split(g, year)
            rows.append({col: key, "Net flows": x["net_flows"], "Market change": x["market_change"],
                         "change": x["aum_change"], "organic": x["organic_growth"]})
        return pd.DataFrame(rows).sort_values("change")      # largest on top in a horizontal bar

    def split_chart(t: pd.DataFrame, col: str) -> go.Figure:
        fig = go.Figure()
        for name, color in (("Net flows", ACCENT), ("Market change", GREY)):
            fig.add_trace(go.Bar(
                y=t[col], x=t[name], name=name, orientation="h", marker_color=color,
                customdata=[M.money(v) for v in t[name]],
                hovertemplate="%{y}: %{customdata}<extra>" + name + "</extra>"))
        fig.add_trace(go.Scatter(
            y=t[col], x=t["change"], mode="text", text=[M.money(v, 2 if abs(v) >= 1e9 else 1) for v in t["change"]],
            textposition=["middle right" if v >= 0 else "middle left" for v in t["change"]],
            showlegend=False, hoverinfo="skip"))
        fig = style(fig, 90 + 55 * len(t))
        fig.update_layout(barmode="relative")
        lo = min(0.0, t[["Net flows", "Market change"]].clip(upper=0).sum(axis=1).min())
        hi = max(0.0, t[["Net flows", "Market change"]].clip(lower=0).sum(axis=1).max())
        pad = (hi - lo) * 0.22                       # room for the end-of-bar labels
        fig.update_xaxes(tickprefix="$", exponentformat="B",
                         range=[lo - (pad if lo < 0 else 0), hi + pad])
        return fig

    tl, rl = st.columns(2)
    with tl:
        t = split_by("client_tier")
        best = t.sort_values("organic", ascending=False).iloc[0]
        st.markdown(f"**By tier: {t.iloc[-1]['client_tier']} added the most; "
                    f"{best['client_tier']} grew most on new money ({M.pct(best['organic'])} organic)**")
        st.plotly_chart(split_chart(t, "client_tier"), width="stretch", config={"displayModeBar": False})
    with rl:
        r = split_by("region")
        market_led = int(((r["Market change"] > 0) & (r["Market change"] > r["Net flows"])).sum())
        lead = r.iloc[-1]
        verb = "added the most" if lead["change"] >= 0 else "had the smallest loss"
        tail = "every region" if market_led == len(r) else f"{market_led} of {len(r)} regions"
        st.markdown(f"**By region: {lead['region']} {verb} ({M.money(abs(lead['change']))}); "
                    f"market gains drove {tail}**")
        st.plotly_chart(split_chart(r, "region"), width="stretch", config={"displayModeBar": False})

    st.caption("Bars are sorted by total AUM change (label at the bar end) and start from zero; "
               "a negative market change (e.g. 2022) is drawn left of zero.")

    # ---- Organic growth by tier (Power BI "Organic Leader Color" chart) ------------------------
    ol, orr = st.columns(2)
    with ol:
        o = t.sort_values("organic")
        lead_tier = o.iloc[-1]["client_tier"]
        st.markdown(f"**{lead_tier} grows on new money: organic growth rate by tier**")
        fig = go.Figure(go.Bar(
            y=o["client_tier"], x=o["organic"], orientation="h",
            marker_color=[ACCENT if k == lead_tier else GREY for k in o["client_tier"]],
            text=[M.pct(v) for v in o["organic"]], textposition="outside", cliponaxis=False,
            hovertemplate="%{y}: %{text}<extra></extra>"))
        fig = style(fig, 90 + 55 * len(o))
        fig.update_layout(showlegend=False)
        top_rate = max(0.0, float(o["organic"].max()))
        fig.update_xaxes(tickformat=".0%", range=[min(0.0, float(o["organic"].min()) * 1.2), top_rate * 1.2 + 1e-9])
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    with orr:
        st.markdown("**How to read this page**")
        st.markdown(
            "- **Market Change** = (Ending AUM - Ending AUM LY) - Net Flows. It is the part of the year's change "
            "not explained by new money: investment performance plus fees and other cash effects, so it is "
            "not a pure market return.\n"
            "- **Organic growth** = Net Flows / Ending AUM a year earlier.\n"
            "- Use the sidebar to change the year or focus on a tier or region; the Advisor and Client "
            "Explorers drill further with the same filters.")
