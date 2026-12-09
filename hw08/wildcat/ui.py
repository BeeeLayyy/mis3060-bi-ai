"""Shared page helpers: filters, captions, empty states, chart styling.

Streamlit code lives here and in the pages, never in metrics.py.
"""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ACCENT = "#1F5FA8"    # net flows / the thing the MD asked about
GREY = "#B8BEC6"      # everything else
DARK_GREY = "#6B7280"
NEG = "#9CA3AF"


def get_data() -> dict:
    """Cached tables loaded by streamlit_app.py."""
    return st.session_state["wc_data"]


def filters() -> tuple[int, list, list]:
    """Active shared filters: year, tiers, regions."""
    return st.session_state["year"], st.session_state["tiers"], st.session_state["regions"]


def apply_filters(df: pd.DataFrame, all_years: bool = True) -> pd.DataFrame:
    """Filter a table by tier and region (and by year unless all_years, which growth_split needs for LY)."""
    year, tiers, regions = filters()
    out = df[df["client_tier"].isin(tiers) & df["region"].isin(regions)]
    return out if all_years else out[out["year"] == year]


def filter_caption(extra: str = "") -> None:
    """Caption stating the active filters, shown under every page title."""
    year, tiers, regions = filters()
    t = "all tiers" if len(tiers) == 3 else ", ".join(tiers) or "no tier"
    r = "all regions" if len(regions) == 5 else ", ".join(regions) or "no region"
    st.caption(f"Filters: **{year}** · {t} · {r}{(' · ' + extra) if extra else ''}")


def stop_if_empty(df: pd.DataFrame, what: str = "this filter combination") -> None:
    """Show a warning and stop the page when a selection has no rows."""
    if df is None or df.empty or df["aum"].fillna(0).sum() == 0:
        st.warning(f"No data for {what}. Pick at least one client tier and region, or change the year.",
                   icon=":material/filter_alt_off:")
        st.stop()


def style(fig: go.Figure, height: int = 360) -> go.Figure:
    """Common Plotly layout: white background, light grid, no clutter."""
    fig.update_layout(
        height=height, margin=dict(l=10, r=10, t=30, b=10),
        plot_bgcolor="white", paper_bgcolor="white",
        font=dict(family="Inter, Segoe UI, sans-serif", size=13, color="#1F2937"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, title=None),
        hoverlabel=dict(bgcolor="white"),
    )
    fig.update_xaxes(showgrid=False, zeroline=True, zerolinecolor="#9CA3AF")
    fig.update_yaxes(gridcolor="#EEF0F3", zeroline=True, zerolinecolor="#9CA3AF")
    return fig
