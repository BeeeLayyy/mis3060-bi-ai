"""KPI functions for Wildcat Capital. Plain pandas, no Streamlit.

Every function takes a filtered DataFrame from data.build_monthly() and returns a number,
mirroring the Assignment 6 DAX measures behind the Assignment 7 report.

Rules (unchanged from ICE 13):
- AUM is a balance: take the last month in the selection, never sum across months
- flows and fees are summed
- rates are recomputed from sums, never averaged
- net flows = Deposits - Withdrawals only
- the first year (2020) has no prior year: NaN, not zero
"""

import math

import numpy as np
import pandas as pd

NAN = float("nan")

# Alpha Signal thresholds (same as the HW6 DAX measure)
ALPHA_OUTPERFORM = 0.02
ALPHA_LAG = -0.02


def _div(a: float, b: float) -> float:
    """a / b, NaN when either side is missing or b is zero (DAX DIVIDE returns blank)."""
    if a is None or b is None or pd.isna(a) or pd.isna(b) or b == 0:
        return NAN
    return float(a) / float(b)


def _last_month(df: pd.DataFrame) -> pd.DataFrame:
    """Rows of the last month in df that holds AUM (LASTNONBLANK on the snapshot)."""
    held = df[df["aum"].notna()]
    if held.empty:
        return held
    return held[held["month"] == held["month"].max()]


def ending_aum(df: pd.DataFrame) -> float:
    """Ending AUM = sum of AUM at the last month in the selection (balance, never summed across months)."""
    last = _last_month(df)
    return float(last["aum"].sum()) if not last.empty else NAN


def ending_clients(df: pd.DataFrame) -> float:
    """Ending Clients = clients holding an account at the last month in the selection."""
    last = _last_month(df)
    return float(last["clients"].sum()) if not last.empty else NAN


def total_fees(df: pd.DataFrame) -> float:
    """Total Fees = sum of fee amounts billed in the selection (flow)."""
    return float(df["fees"].sum())


def net_flows(df: pd.DataFrame) -> float:
    """Net Flows = sum of Deposits minus sum of Withdrawals in the selection (flow)."""
    return float(df["deposits"].sum() - df["withdrawals"].sum())


def effective_fee_rate_bps(df: pd.DataFrame) -> float:
    """Effective Fee Rate (bps) = total fees x 12 x 10,000 / sum of billed aum_basis."""
    return _div(df["fees"].sum() * 12 * 10_000, df["aum_basis"].sum())


def fee_yield_bps(df: pd.DataFrame) -> float:
    """Fee Yield (bps) = total fees x 12 x 10,000 / sum of monthly AUM (includes unbilled months)."""
    return _div(df["fees"].sum() * 12 * 10_000, df["aum"].sum())


def weighted_alpha(df: pd.DataFrame) -> float:
    """AUM-weighted alpha at the last month = sum(aum x alpha) / sum(aum), suspect returns excluded."""
    last = _last_month(df)
    if last.empty:
        return NAN
    return _div(last["alpha_num"].sum(), last["alpha_den"].sum())


def alpha_signal(alpha: float) -> str:
    """Alpha Signal: Outperforming if alpha >= +2%, Lagging if <= -2%, else In line; n/a if missing."""
    if alpha is None or pd.isna(alpha):
        return "n/a"
    if alpha >= ALPHA_OUTPERFORM:
        return "Outperforming"
    if alpha <= ALPHA_LAG:
        return "Lagging"
    return "In line"


def growth_split(df: pd.DataFrame, year: int) -> dict:
    """Growth split for a year: Ending AUM, LY, YoY %, Net Flows, Market Change = (AUM - LY) - flows, Organic = flows / LY."""
    cur = df[df["year"] == year]
    prev = df[df["year"] == year - 1]
    end = ending_aum(cur)
    ly = ending_aum(prev)                  # NaN in the first year: no prior year
    flows = net_flows(cur)
    return {
        "ending_aum": end,
        "ending_aum_ly": ly,
        "aum_change": end - ly if not (pd.isna(end) or pd.isna(ly)) else NAN,
        "aum_yoy": _div(end - ly, ly) if not pd.isna(end) else NAN,
        "net_flows": flows,
        "market_change": (end - ly) - flows if not (pd.isna(end) or pd.isna(ly)) else NAN,
        "organic_growth": _div(flows, ly),
    }


def money(x: float, decimals: int = 1) -> str:
    """Format dollars as $B / $M / $K with the sign first (-$1.2M) and NaN as n/a."""
    if x is None or (isinstance(x, float) and math.isnan(x)) or pd.isna(x):
        return "n/a"
    sign = "-" if x < 0 else ""
    a = abs(float(x))
    for div, unit in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if a >= div:
            return f"{sign}${a / div:,.{decimals}f}{unit}"
    return f"{sign}${a:,.0f}"


def pct(x: float, decimals: int = 2) -> str:
    """Format a ratio as a percent (0.0073 -> 0.73%); NaN as n/a."""
    return "n/a" if x is None or pd.isna(x) else f"{x * 100:,.{decimals}f}%"


def bps(x: float, decimals: int = 1) -> str:
    """Format basis points (43.15 -> 43.2 bps); NaN as n/a."""
    return "n/a" if x is None or pd.isna(x) else f"{x:,.{decimals}f} bps"


def advisor_scorecard(df: pd.DataFrame, year: int, gap_bps: float = 2.0) -> pd.DataFrame:
    """One row per advisor: Ending AUM, clients, fee yield, gap vs firm fee yield (bps), flag, net flows, alpha."""
    firm_rate = fee_yield_bps(df[df["year"] == year])
    rows = []
    for (aid, name, region), g in df.groupby(["advisor_id", "advisor", "region"]):
        cur = g[g["year"] == year]
        if cur.empty:
            continue
        split = growth_split(g, year)
        rate = fee_yield_bps(cur)
        gap = rate - firm_rate
        flag = ("Below firm" if gap <= -gap_bps else "Above firm" if gap >= gap_bps else "In line")
        rows.append({
            "advisor_id": aid, "advisor": name, "region": region,
            "ending_aum": split["ending_aum"], "aum_yoy": split["aum_yoy"],
            "clients": ending_clients(cur), "net_flows": split["net_flows"],
            "fee_yield_bps": rate, "gap_vs_firm_bps": gap, "flag": flag,
            "alpha": weighted_alpha(cur),
        })
    out = pd.DataFrame(rows)
    return out.sort_values("ending_aum", ascending=False).reset_index(drop=True) if not out.empty else out
