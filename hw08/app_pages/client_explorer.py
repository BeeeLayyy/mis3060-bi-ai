"""Client Explorer: filter clients, download the list, and see one client's return vs benchmark (new beyond Power BI)."""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from wildcat import metrics as M
from wildcat.ui import ACCENT, GREY, apply_filters, filter_caption, filters, get_data, stop_if_empty, style

year, tiers, regions = filters()
snaps = apply_filters(get_data()["clients"], all_years=False)

st.title("Client Explorer")
if snaps.empty:
    filter_caption()
stop_if_empty(snaps)

# One row per client: their balance at the last month of the selection
last_month = snaps["month"].max()
book = snaps[snaps["month"] == last_month].copy()

# ---- Page filters ------------------------------------------------------------------------
st.session_state.setdefault("ce_suspect", True)
with st.container(border=True):
    f1, f2, f3 = st.columns([2, 2, 1])
    risks = sorted(book["risk_profile"].dropna().unique())
    top_m = float(round(book["aum"].max() / 1e6 + 0.5, 1))
    # Page-filter state can go stale when the shared filters change (new options or a new max): reset it then
    if not set(st.session_state.get("ce_risk", [])) <= set(risks):
        st.session_state.pop("ce_risk", None)
    if st.session_state.get("ce_aum", (0.0, top_m))[1] > top_m:
        st.session_state.pop("ce_aum", None)
    st.session_state.setdefault("ce_risk", risks)
    st.session_state.setdefault("ce_aum", (0.0, top_m))
    risk = f1.multiselect("Risk profile", risks, key="ce_risk")
    lo_m, hi_m = f2.slider("AUM range ($M)", 0.0, top_m, step=0.5, key="ce_aum")
    excl = f3.toggle("Hide suspect returns", key="ce_suspect",
                     help="Drops clients whose return at this month is flagged is_return_suspect = 1 (|alpha| > 50%).")

filter_caption(f"risk: {'all' if len(risk) == len(risks) else len(risk)} · AUM ${lo_m:,.1f}M to ${hi_m:,.1f}M"
               + (" · suspect returns excluded" if excl else ""))

sel = book[book["risk_profile"].isin(risk) & book["aum"].between(lo_m * 1e6, hi_m * 1e6)]
if excl:
    sel = sel[sel["is_return_suspect"] == 0]
if sel.empty:
    st.warning("No clients match these filters. Widen the AUM range or add a risk profile.", icon=":material/filter_alt_off:")
    st.stop()

beat = (sel["active_alpha_ytd"] > 0).mean()
st.subheader(f"{len(sel):,} clients hold {M.money(sel['aum'].sum(), 2)} at {last_month:%b %Y}; "
             f"{beat:.0%} beat their benchmark year to date")

# ---- Client list + download ----------------------------------------------------------------
listing = (sel.sort_values("aum", ascending=False)
              .assign(aum_m=lambda x: x["aum"] / 1e6,
                      ret=lambda x: x["return_ytd"] * 100,
                      bench=lambda x: x["benchmark_return_ytd"] * 100,
                      alpha=lambda x: x["active_alpha_ytd"] * 100)
              [["client_id", "client", "client_tier", "risk_profile", "advisor", "region", "benchmark",
                "aum_m", "ret", "bench", "alpha"]])
st.dataframe(
    listing, hide_index=True, width="stretch", height=380,
    column_config={
        "client_id": st.column_config.NumberColumn("ID", format="%d"),
        "client": "Client", "client_tier": "Tier", "risk_profile": "Risk profile",
        "advisor": "Advisor", "region": "Region", "benchmark": "Benchmark",
        "aum_m": st.column_config.NumberColumn("AUM ($M)", format="$%.2fM"),
        "ret": st.column_config.NumberColumn("Return YTD", format="%.2f%%"),
        "bench": st.column_config.NumberColumn("Benchmark YTD", format="%.2f%%"),
        "alpha": st.column_config.NumberColumn("Alpha YTD", format="%.2f%%"),
    },
)
csv = sel[["client_id", "client", "client_tier", "risk_profile", "advisor", "region", "benchmark",
           "month", "aum", "return_ytd", "benchmark_return_ytd", "active_alpha_ytd", "is_return_suspect"]]
st.download_button("Download client list (CSV)", csv.to_csv(index=False).encode("utf-8"),
                   file_name=f"wildcat_clients_{year}.csv", mime="text/csv", icon=":material/download:")

# ---- One client: return vs benchmark -----------------------------------------------------
st.divider()
options = listing["client_id"].tolist()
labels = dict(zip(listing["client_id"], listing["client"] + " (#" + listing["client_id"].astype(str) + ")"))
if st.session_state.get("ce_client") not in options:
    st.session_state.pop("ce_client", None)
cid = st.selectbox("Client detail", options, format_func=labels.get, key="ce_client")
hist = snaps[snaps["client_id"] == cid].sort_values("month")
info = hist.iloc[-1]
a = info["active_alpha_ytd"]
verdict = "beat" if a > 0 else "trailed"
st.subheader(f"{info['client']} {verdict} the {info['benchmark']} by {abs(a) * 100:.2f} pts in {year}")
if info["is_return_suspect"] == 1:
    st.warning("This client's return is flagged as suspect (|alpha| > 50%); treat it with care.", icon=":material/warning:")

m1, m2, m3, m4 = st.columns(4)
m1.metric("AUM", M.money(info["aum"], 2), border=True)
m2.metric("Return YTD", M.pct(info["return_ytd"]), border=True)
m3.metric(f"{info['benchmark']} YTD", M.pct(info["benchmark_return_ytd"]), border=True)
m4.metric("Alpha YTD", M.pct(a), border=True)
st.caption(f"{info['client_tier']} · {info['risk_profile']} · advisor {info['advisor']} ({info['region']})")

fig = go.Figure()
fig.add_trace(go.Scatter(x=hist["month"], y=hist["return_ytd"], name="Client return YTD", mode="lines+markers",
                         line=dict(color=ACCENT, width=2.5), hovertemplate="%{x|%b}: %{y:.2%}<extra>Client</extra>"))
fig.add_trace(go.Scatter(x=hist["month"], y=hist["benchmark_return_ytd"], name=f"{info['benchmark']} YTD",
                         mode="lines", line=dict(color=GREY, width=2.5, dash="dot"),
                         hovertemplate="%{x|%b}: %{y:.2%}<extra>Benchmark</extra>"))
fig = style(fig, 340)
fig.update_yaxes(tickformat=".0%")
st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
st.caption("Year-to-date returns reset each January; the December point is the full-year reading.")
