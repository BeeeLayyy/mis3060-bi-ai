"""
HW7 Part A.5 - Build data/growth_extract.csv from the Wildcat Capital Clean CSVs.
MIS3060 Business Intelligence with AI

Grain: one row per year x client tier x region (5 x 3 x 5 = 75 rows).

- Tier comes from dim_client[client_tier] through client_id.
- Region comes from dim_advisor[region] through the advisor_id ON THE FACT ROW
  (fact_portfolio_snapshot.advisor_id, fact_transactions.advisor_id). That is the active
  relationship in the Power BI model. dim_client.advisor_id -> dim_advisor is inactive,
  so it is NOT used here.

Columns
- ending_aum      balance: SUM(aum) on the last snapshot date of the year that has rows
                  for that tier x region (LASTNONBLANK, same as [Ending AUM]). In this data
                  that is the December snapshot (dated 12-01).
- ending_aum_ly   balance: ending_aum of the same tier x region one year earlier.
                  Blank for the first year (2020), row kept.
- net_flows       flow: Deposit amounts minus Withdrawal amounts over the calendar year
                  (same definition as [Net Flows]).
- market_change   flow: ending_aum - ending_aum_ly - net_flows. Blank for 2020.

Run from the repo root:
    python hw07/scripts/00_make_extract.py "Wildcat Capital Clean"
With no argument it looks for "Wildcat Capital Clean/" in the repo root.
"""

import sys
from pathlib import Path

import pandas as pd

HW_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(sys.argv[1]) if len(sys.argv) > 1 else HW_DIR.parent / "Wildcat Capital Clean"
OUT_FILE = HW_DIR / "data" / "growth_extract.csv"

KEYS = ["year", "client_tier", "region"]


def load(data_dir: Path):
    snap = pd.read_csv(data_dir / "fact_portfolio_snapshot.csv",
                       usecols=["client_id", "advisor_id", "snapshot_date", "aum"],
                       parse_dates=["snapshot_date"])
    txns = pd.read_csv(data_dir / "fact_transactions.csv",
                       usecols=["client_id", "advisor_id", "txn_date", "txn_type", "amount"],
                       parse_dates=["txn_date"])
    clients = pd.read_csv(data_dir / "dim_client.csv", usecols=["client_id", "client_tier"])
    advisors = pd.read_csv(data_dir / "dim_advisor.csv", usecols=["advisor_id", "region"])

    def attach(df):
        n = len(df)
        df = df.merge(clients, on="client_id", how="left", validate="many_to_one")
        df = df.merge(advisors, on="advisor_id", how="left", validate="many_to_one")
        assert len(df) == n, "join changed the row count"
        missing = df["client_tier"].isna() | df["region"].isna()
        if missing.any():
            # Power BI would put these in a (Blank) tier/region; report them instead of dropping silently
            print(f"warning: {int(missing.sum())} rows have no tier or region and are excluded")
        return df[~missing]

    return attach(snap), attach(txns), sorted(clients["client_tier"].dropna().unique()), \
        sorted(advisors["region"].dropna().unique())


def build(snap, txns, tiers, regions):
    snap = snap.assign(year=snap["snapshot_date"].dt.year)
    txns = txns.assign(year=txns["txn_date"].dt.year)
    years = sorted(snap["year"].unique())

    # Ending AUM: last snapshot date with rows inside each year x tier x region, then sum it
    last = snap.groupby(KEYS)["snapshot_date"].transform("max")
    ending = (snap[snap["snapshot_date"] == last]
              .groupby(KEYS)["aum"].sum().rename("ending_aum"))

    # Net Flows: deposits minus withdrawals over the year
    sign = txns["txn_type"].map({"Deposit": 1, "Withdrawal": -1})
    flows = (txns.assign(signed=txns["amount"] * sign)[sign.notna()]
             .groupby(KEYS)["signed"].sum().rename("net_flows"))

    # Full 75-row grid so every combination appears even if a segment is empty
    grid = pd.MultiIndex.from_product([years, tiers, regions], names=KEYS)
    out = pd.concat([ending, flows], axis=1).reindex(grid).reset_index()
    # No deposits or withdrawals in a segment-year means net flows of 0, not unknown:
    # in DAX a blank [Net Flows] counts as 0 inside Market Change, so match that here
    out["net_flows"] = out["net_flows"].fillna(0.0)

    # Prior-year balance of the same tier x region
    prev = out[KEYS + ["ending_aum"]].assign(year=out["year"] + 1).rename(columns={"ending_aum": "ending_aum_ly"})
    out = out.merge(prev, on=KEYS, how="left")
    out["market_change"] = out["ending_aum"] - out["ending_aum_ly"] - out["net_flows"]
    # A missing prior-year balance stays blank (2020), so market_change stays blank there too

    out = out[KEYS + ["ending_aum", "ending_aum_ly", "net_flows", "market_change"]]
    return out.sort_values(KEYS).reset_index(drop=True)


def main():
    if not DATA_DIR.exists():
        sys.exit(f"Data folder not found: {DATA_DIR}")
    snap, txns, tiers, regions = load(DATA_DIR)
    out = build(snap, txns, tiers, regions)

    expected = out["year"].nunique() * len(tiers) * len(regions)
    assert len(out) == expected == 75, f"expected 75 rows, got {len(out)}"
    first = out["year"].min()
    assert out.loc[out["year"] == first, ["ending_aum_ly", "market_change"]].isna().all().all()

    OUT_FILE.parent.mkdir(exist_ok=True)
    out.to_csv(OUT_FILE, index=False, float_format="%.2f")
    print(f"Wrote {OUT_FILE.relative_to(HW_DIR.parent)}: {len(out)} rows")

    y = out[out["year"] == 2024]
    print("\n2024 firm totals from the extract")
    for c in ["ending_aum", "ending_aum_ly", "net_flows", "market_change"]:
        print(f"  {c:15s} {y[c].sum():>20,.2f}")


if __name__ == "__main__":
    main()
