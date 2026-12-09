"""Load the Wildcat Capital Clean CSVs and build the aggregated tables the app reads.

No Streamlit code here: streamlit_app.py wraps these functions in @st.cache_data,
and tests/test_metrics.py calls them directly.

Joins follow the Power BI star model (Assignment 5/6/7):
- client tier comes from dim_client through client_id
- region and advisor come from dim_advisor through the advisor_id ON THE FACT ROW
  (the active relationship); dim_client.advisor_id is not used
"""

from pathlib import Path

import numpy as np
import pandas as pd

# data.py sits in hw08/wildcat/, so the data folder is one level up: hw08/data/wildcat
DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "wildcat"

GRAIN = ["month", "client_tier", "advisor_id"]

# |active_alpha_ytd| above 50% is not believable (HW6 Part C(c): all 3,875 flagged rows)
SUSPECT_ALPHA = 0.5


def load_tables(data_dir: Path = DATA_DIR) -> dict:
    """Read the six Wildcat Capital Clean CSVs into a dict of DataFrames keyed by table name."""
    t = {
        "dim_advisor": pd.read_csv(data_dir / "dim_advisor.csv"),
        "dim_client": pd.read_csv(data_dir / "dim_client.csv", dtype={"zip_code": str}),
        "dim_benchmark": pd.read_csv(data_dir / "dim_benchmark.csv"),
        "fact_portfolio_snapshot": pd.read_csv(
            data_dir / "fact_portfolio_snapshot.csv", parse_dates=["snapshot_date"]
        ),
        "fact_fees": pd.read_csv(data_dir / "fact_fees.csv", parse_dates=["fee_date"]),
        "fact_transactions": pd.read_csv(
            data_dir / "fact_transactions.csv", parse_dates=["txn_date"],
            usecols=["txn_id", "client_id", "advisor_id", "txn_date", "txn_type", "amount"],
        ),
    }
    snap = t["fact_portfolio_snapshot"]
    # The course "Clean" extract ships is_return_suspect; the HW4 clean copy does not.
    # Rebuild it with the same rule if it is missing so both copies give identical results.
    if "is_return_suspect" not in snap.columns:
        snap["is_return_suspect"] = (snap["active_alpha_ytd"].abs() > SUSPECT_ALPHA).astype(int)
    return t


def _advisor_labels(adv: pd.DataFrame) -> pd.DataFrame:
    """Advisor id, display name and region."""
    return adv.assign(advisor=adv["first_name"] + " " + adv["last_name"])[
        ["advisor_id", "advisor", "region"]
    ]


def build_monthly(t: dict) -> pd.DataFrame:
    """Month x client tier x advisor table (4,500 rows) with balances, flows, fees and alpha parts."""
    tier = t["dim_client"][["client_id", "client_tier"]]

    snap = t["fact_portfolio_snapshot"].merge(tier, on="client_id", how="left", validate="many_to_one")
    snap["month"] = snap["snapshot_date"].dt.to_period("M").dt.to_timestamp()
    ok = snap["is_return_suspect"] == 0
    snap["alpha_num"] = np.where(ok, snap["aum"] * snap["active_alpha_ytd"], 0.0)
    snap["alpha_den"] = np.where(ok, snap["aum"], 0.0)
    bal = snap.groupby(GRAIN).agg(
        aum=("aum", "sum"),                      # balance: never sum across months
        clients=("client_id", "nunique"),        # balance: count at a month
        alpha_num=("alpha_num", "sum"),          # balance part: use at the last month only
        alpha_den=("alpha_den", "sum"),
    )

    fees = t["fact_fees"].merge(tier, on="client_id", how="left", validate="many_to_one")
    fees["month"] = fees["fee_date"].dt.to_period("M").dt.to_timestamp()
    fee = fees.groupby(GRAIN).agg(fees=("amount", "sum"), aum_basis=("aum_basis", "sum"))

    txn = t["fact_transactions"]
    txn = txn[txn["txn_type"].isin(["Deposit", "Withdrawal"])]  # net flows: deposits - withdrawals only
    txn = txn.merge(tier, on="client_id", how="left", validate="many_to_one")
    txn["month"] = txn["txn_date"].dt.to_period("M").dt.to_timestamp()
    txn["deposits"] = txn["amount"].where(txn["txn_type"] == "Deposit", 0.0)
    txn["withdrawals"] = txn["amount"].where(txn["txn_type"] == "Withdrawal", 0.0)
    flo = txn.groupby(GRAIN)[["deposits", "withdrawals"]].sum()

    m = bal.join(fee, how="outer").join(flo, how="outer").reset_index()
    flow_cols = ["fees", "aum_basis", "deposits", "withdrawals"]
    m[flow_cols] = m[flow_cols].fillna(0.0)
    m["net_flows"] = m["deposits"] - m["withdrawals"]
    m["year"] = m["month"].dt.year
    m = m.merge(_advisor_labels(t["dim_advisor"]), on="advisor_id", how="left", validate="many_to_one")
    cols = ["month", "year", "client_tier", "advisor_id", "advisor", "region",
            "aum", "clients", "alpha_num", "alpha_den",
            "fees", "aum_basis", "deposits", "withdrawals", "net_flows"]
    return m[cols].sort_values(GRAIN).reset_index(drop=True)


def client_snapshots(t: dict) -> pd.DataFrame:
    """Client-month rows with client name, tier, risk profile, advisor, region and benchmark name."""
    c = t["dim_client"].assign(client=lambda d: d["first_name"] + " " + d["last_name"])[
        ["client_id", "client", "client_tier", "risk_profile", "client_since", "is_active"]
    ]
    b = t["dim_benchmark"].rename(columns={"name": "benchmark"})[["benchmark_id", "benchmark"]]
    s = t["fact_portfolio_snapshot"][
        ["client_id", "advisor_id", "benchmark_id", "snapshot_date", "aum", "return_ytd",
         "benchmark_return_ytd", "active_alpha_ytd", "is_return_suspect"]
    ]
    out = (s.merge(c, on="client_id", how="left", validate="many_to_one")
            .merge(_advisor_labels(t["dim_advisor"]), on="advisor_id", how="left", validate="many_to_one")
            .merge(b, on="benchmark_id", how="left", validate="many_to_one"))
    out["month"] = out["snapshot_date"].dt.to_period("M").dt.to_timestamp()
    out["year"] = out["month"].dt.year
    cols = ["client_id", "client", "client_tier", "risk_profile", "advisor_id", "advisor", "region",
            "benchmark", "month", "year", "aum", "return_ytd", "benchmark_return_ytd",
            "active_alpha_ytd", "is_return_suspect"]
    return out[cols].sort_values(["client_id", "month"]).reset_index(drop=True)
