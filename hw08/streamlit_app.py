"""Wildcat Capital Insights: entry point.

Page config, one cached data load, the shared sidebar filters (stored with key= so they
persist across pages), and st.navigation. Run from hw08/:  streamlit run streamlit_app.py
"""

import streamlit as st

from wildcat import data

st.set_page_config(page_title="Wildcat Capital Insights", page_icon=":material/insights:", layout="wide")


@st.cache_data(show_spinner="Loading Wildcat Capital data...")
def load_app_data():
    """Read the CSVs once per server and build the two tables the pages use."""
    t = data.load_tables()
    return {"monthly": data.build_monthly(t), "clients": data.client_snapshots(t)}


d = load_app_data()
monthly = d["monthly"]

YEARS = sorted(monthly["year"].unique().tolist())
TIERS = ["UHNW", "HNW", "Retail"]
REGIONS = sorted(monthly["region"].dropna().unique().tolist())

# Defaults go into session_state once; widgets then own the keys, so a choice made on
# one page is still there on the next page.
st.session_state.setdefault("year", 2024 if 2024 in YEARS else YEARS[-1])
st.session_state.setdefault("tiers", TIERS)
st.session_state.setdefault("regions", REGIONS)

with st.sidebar:
    st.markdown("### Filters")
    st.caption("Apply to every page.")
    st.selectbox("Year", YEARS, key="year")
    st.multiselect("Client tier", TIERS, key="tiers")
    st.multiselect("Region", REGIONS, key="regions")
    if st.button("Reset filters", width="stretch"):
        for k in ("year", "tiers", "regions"):
            del st.session_state[k]
        st.rerun()

# Pages read the cached tables from here (references to the cached objects, not copies).
st.session_state["wc_data"] = d

pages = [
    st.Page("app_pages/growth_overview.py", title="Growth Overview", icon=":material/trending_up:", default=True),
    st.Page("app_pages/advisor_explorer.py", url_path="advisor-explorer", title="Advisor Explorer", icon=":material/badge:"),
    st.Page("app_pages/client_explorer.py", url_path="client-explorer", title="Client Explorer", icon=":material/group:"),
    st.Page("app_pages/about.py", url_path="about", title="About", icon=":material/info:"),
]
st.navigation(pages).run()
