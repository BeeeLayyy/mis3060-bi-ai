"""
HW7 Part D - Reconcile the dashboard KPIs to pandas, then check the extract.
MIS3060 Business Intelligence with AI

Extends hw06/scripts/01_reconcile_measures.py:
- adds Market Change and a region filter (dim_advisor[region] through the fact row's advisor_id)
- reconciles, for 2024:
    * every Page 1 card at the firm level   (slice "year=2024")
    * the flows / market split per tier      (slice "tier=<tier>|year=2024")
    * the flows / market split per region    (slice "region=<region>|year=2024")
    * the Page 2 cards for one tier          (slice "tier=<PAGE2_TIER>|year=2024")
- Part D.3 extract check: sums the 2024 rows of data/growth_extract.csv to tier and to region
  and compares them with the tier and region rows of kpi_reconciliation.csv.

Inputs : reports/powerbi_values.csv (measure, slice, value), exported with
         powerbi/export_values.dax in DAX query view. Same format as HW6.
Outputs: reports/kpi_reconciliation.csv (measure, slice, powerbi_value, pandas_value, abs_diff, match)
         reports/extract_check.csv
         reports/pandas_values.csv (always written, pandas side alone)
Tolerance (same as HW6): 0.01 for currency and counts, 0.0001 for ratios and bps, exact for text.

Run from the repo root:
    python hw07/scripts/01_reconcile_kpis.py "Wildcat Capital Clean"
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HW_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(sys.argv[1]) if len(sys.argv) > 1 else HW_DIR.parent / "Wildcat Capital Clean"
REPORTS = HW_DIR / "reports"
PBI_FILE = REPORTS / "powerbi_values.csv"
OUT_FILE = REPORTS / "kpi_reconciliation.csv"
EXTRACT_FILE = HW_DIR / "data" / "growth_extract.csv"
EXTRACT_OUT = REPORTS / "extract_check.csv"

YEAR = 2024
PAGE2_TIER = "HNW"          # the tier reconciled for the Page 2 cards

CURRENCY_TOL = 0.01
RATIO_TOL = 0.0001

MEASURES = {
    "Ending AUM": "currency",
    "Ending AUM LY": "currency",
    "AUM YoY %": "ratio",
    "Net Flows": "currency",
    "Market Change": "currency",
    "Organic Growth Rate": "ratio",
    "Ending Clients": "count",
    "Avg AUM per Client": "currency",
    "Fee Yield (bps)": "ratio",
    "AUM-Weighted Alpha": "ratio",
    "Alpha Signal": "text",
}

PAGE1_FIRM = ["Ending AUM", "Ending AUM LY", "AUM YoY %", "Net Flows", "Market Change", "Organic Growth Rate"]
SPLIT = ["Ending AUM", "Ending AUM LY", "Net Flows", "Market Change"]
PAGE2 = ["Ending Clients", "Avg AUM per Client", "Fee Yield (bps)", "AUM-Weighted Alpha", "Alpha Signal"]


# ---------------------------------------------------------------- load
def load(data_dir: Path):
    snap = pd.read_csv(data_dir / "fact_portfolio_snapshot.csv", parse_dates=["snapshot_date"])
    fees = pd.read_csv(data_dir / "fact_fees.csv", parse_dates=["fee_date"])
    txns = pd.read_csv(data_dir / "fact_transactions.csv", parse_dates=["txn_date"])
    clients = pd.read_csv(data_dir / "dim_client.csv", usecols=["client_id", "client_tier"])
    advisors = pd.read_csv(data_dir / "dim_advisor.csv", usecols=["advisor_id", "region"])

    def attach(df):
        # tier through client_id, region through the advisor on the fact row (active relationships)
        n = len(df)
        df = df.merge(clients, on="client_id", how="left", validate="many_to_one")
        df = df.merge(advisors, on="advisor_id", how="left", validate="many_to_one")
        assert len(df) == n
        return df

    return attach(snap), attach(fees), attach(txns), sorted(clients["client_tier"].dropna().unique()), \
        sorted(advisors["region"].dropna().unique())


# ---------------------------------------------------------------- slices
class Slice:
    def __init__(self, label, year, tier=None, region=None):
        self.label, self.year, self.tier, self.region = label, year, tier, region

    def last_year(self):
        # SAMEPERIODLASTYEAR on a full calendar year = the previous calendar year
        return Slice(self.label, self.year - 1, self.tier, self.region)


def rows(df, date_col, s: Slice):
    m = df[date_col].dt.year == s.year
    if s.tier is not None:
        m &= df["client_tier"] == s.tier
    if s.region is not None:
        m &= df["region"] == s.region
    return df[m]


# ---------------------------------------------------------------- measures in pandas
def div(a, b):
    if a is None or b is None or pd.isna(a) or pd.isna(b) or b == 0:
        return None
    return a / b


def last_snapshot(snap, s):
    r = rows(snap, "snapshot_date", s)
    if r.empty:
        return None, r
    last = r["snapshot_date"].max()           # LASTNONBLANK over dim_date[date] in this filter
    return last, r[r["snapshot_date"] == last]


def ending_aum(snap, s):
    last, r = last_snapshot(snap, s)
    return None if last is None else r["aum"].sum()


def compute(snap, fees, txns, s: Slice):
    out = {}
    r = rows(snap, "snapshot_date", s)
    last, at_last = last_snapshot(snap, s)

    out["Ending AUM"] = ending_aum(snap, s)
    out["Ending AUM LY"] = ending_aum(snap, s.last_year())
    out["AUM YoY %"] = None if out["Ending AUM LY"] is None else div((out["Ending AUM"] or 0) - out["Ending AUM LY"], out["Ending AUM LY"])

    t = rows(txns, "txn_date", s)
    dep = t.loc[t["txn_type"] == "Deposit", "amount"]
    wd = t.loc[t["txn_type"] == "Withdrawal", "amount"]
    out["Net Flows"] = None if dep.empty and wd.empty else dep.sum() - wd.sum()

    # Market Change = ( [Ending AUM] - [Ending AUM LY] ) - [Net Flows]; DAX treats a blank operand as 0
    # but the whole expression is blank only when every operand is blank
    parts = [out["Ending AUM"], out["Ending AUM LY"], out["Net Flows"]]
    out["Market Change"] = None if all(p is None for p in parts) else \
        (out["Ending AUM"] or 0) - (out["Ending AUM LY"] or 0) - (out["Net Flows"] or 0)
    out["Organic Growth Rate"] = div(out["Net Flows"], out["Ending AUM LY"])

    out["Ending Clients"] = at_last["client_id"].nunique() if last is not None else None
    out["Avg AUM per Client"] = div(out["Ending AUM"], out["Ending Clients"])
    f = rows(fees, "fee_date", s)
    total_fees = f["amount"].sum() if not f.empty else None
    out["Fee Yield (bps)"] = div(total_fees * 12 * 10000, r["aum"].sum()) if total_fees is not None and not r.empty else None

    if last is None:
        out["AUM-Weighted Alpha"] = None
    else:
        ok = at_last[at_last["is_return_suspect"] != 1]
        out["AUM-Weighted Alpha"] = div((ok["aum"] * ok["active_alpha_ytd"]).sum(), ok["aum"].sum()) if not ok.empty else None
    a = out["AUM-Weighted Alpha"]
    out["Alpha Signal"] = None if a is None else ("Outperforming" if a >= 0.02 else "Lagging" if a <= -0.02 else "In line")
    return out


def pandas_values(snap, fees, txns, tiers, regions):
    recs = []

    def add(s, names):
        vals = compute(snap, fees, txns, s)
        for n in names:
            recs.append({"measure": n, "slice": s.label, "pandas_value": vals[n]})

    add(Slice(f"year={YEAR}", YEAR), PAGE1_FIRM)
    for t in tiers:
        names = SPLIT + (PAGE2 if t == PAGE2_TIER else [])
        add(Slice(f"tier={t}|year={YEAR}", YEAR, tier=t), names)
    for g in regions:
        add(Slice(f"region={g}|year={YEAR}", YEAR, region=g), SPLIT)
    return pd.DataFrame(recs)


# ---------------------------------------------------------------- compare (same rules as HW6)
def to_number(v):
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return None
    s = str(v).strip().replace(",", "").replace("$", "")
    if s == "":
        return None
    pct = s.endswith("%")
    s = s.rstrip("%")
    try:
        x = float(s)
    except ValueError:
        return None
    return x / 100 if pct else x


def compare(row):
    kind = MEASURES[row["measure"]]
    pbi, pdv = row["powerbi_value"], row["pandas_value"]
    if kind == "text":
        p = None if pd.isna(pbi) or str(pbi).strip() == "" else str(pbi).strip()
        q = None if pdv is None or (isinstance(pdv, float) and np.isnan(pdv)) else str(pdv)
        return pd.Series({"abs_diff": None, "match": p == q})
    p, q = to_number(pbi), to_number(pdv)
    if p is None and q is None:
        return pd.Series({"abs_diff": None, "match": True})
    if p is None or q is None:
        return pd.Series({"abs_diff": None, "match": False})
    tol = RATIO_TOL if kind == "ratio" else CURRENCY_TOL      # exactly the HW6 tolerance
    d = abs(p - q)
    return pd.Series({"abs_diff": d, "match": d <= tol})


# ---------------------------------------------------------------- Part D.3 extract check
def extract_check(rec: pd.DataFrame):
    """2024 rows of the extract, summed to tier and to region, vs the reconciliation rows."""
    if not EXTRACT_FILE.exists():
        print(f"{EXTRACT_FILE.name} not found; run 00_make_extract.py first. Extract check skipped.")
        return None
    ex = pd.read_csv(EXTRACT_FILE)
    ex = ex[ex["year"] == YEAR]
    col = {"Ending AUM": "ending_aum", "Ending AUM LY": "ending_aum_ly",
           "Net Flows": "net_flows", "Market Change": "market_change"}
    recs = []
    has_pbi = "powerbi_value" in rec and rec["powerbi_value"].notna().any()
    for dim, prefix in [("client_tier", "tier"), ("region", "region")]:
        sums = ex.groupby(dim)[list(col.values())].sum(min_count=1)
        for key, vals in sums.iterrows():
            label = f"{prefix}={key}|year={YEAR}"
            for measure, c in col.items():
                hit = rec[(rec["measure"] == measure) & (rec["slice"] == label)]
                pdv = hit["pandas_value"].iloc[0] if not hit.empty else None
                pbi = to_number(hit["powerbi_value"].iloc[0]) if not hit.empty and "powerbi_value" in hit else None
                e = vals[c]
                d_pd = None if pdv is None else abs(e - pdv)
                d_pbi = None if pbi is None else abs(e - pbi)
                recs.append({"measure": measure, "slice": label, "extract_value": e,
                             "pandas_value": pdv, "powerbi_value": pbi,
                             "diff_vs_pandas": d_pd, "diff_vs_powerbi": d_pbi,
                             # once Power BI values exist, a missing Power BI row is a failure, not a pass
                             "match": (d_pd is not None and d_pd <= CURRENCY_TOL) and
                                      ((pbi is None and not has_pbi) or (d_pbi is not None and d_pbi <= CURRENCY_TOL))})
    out = pd.DataFrame(recs)
    out.to_csv(EXTRACT_OUT, index=False)
    print(f"Wrote {EXTRACT_OUT.relative_to(HW_DIR.parent)}: {int(out['match'].sum())} of {len(out)} rows match"
          + ("" if out["powerbi_value"].notna().any() else " (pandas only; no Power BI values yet)"))
    return out


def main():
    if not DATA_DIR.exists():
        sys.exit(f"Data folder not found: {DATA_DIR}")
    REPORTS.mkdir(exist_ok=True)
    snap, fees, txns, tiers, regions = load(DATA_DIR)
    pdv = pandas_values(snap, fees, txns, tiers, regions)
    pdv.to_csv(REPORTS / "pandas_values.csv", index=False)

    if not PBI_FILE.exists():
        print(f"{PBI_FILE.name} not found. Wrote pandas side only: reports/pandas_values.csv ({len(pdv)} rows)")
        extract_check(pdv.assign(powerbi_value=None))
        return

    pbi = pd.read_csv(PBI_FILE, sep=None, engine="python", dtype=str, keep_default_na=False)
    pbi.columns = [c.strip().strip("[]") for c in pbi.columns]
    pbi = pbi.rename(columns={"value": "powerbi_value"})
    pbi["measure"] = pbi["measure"].str.strip()
    pbi["slice"] = pbi["slice"].str.strip()

    rec = pdv.merge(pbi[["measure", "slice", "powerbi_value"]], on=["measure", "slice"], how="outer", indicator=True)
    extra = rec[rec["_merge"] == "right_only"]
    rec = rec[rec["_merge"] != "right_only"].copy()
    missing = rec[rec["_merge"] == "left_only"]
    rec[["abs_diff", "match"]] = rec.apply(compare, axis=1)
    rec.loc[rec["_merge"] == "left_only", "match"] = False
    rec = rec.drop(columns="_merge")[["measure", "slice", "powerbi_value", "pandas_value", "abs_diff", "match"]]
    rec.to_csv(OUT_FILE, index=False)

    n_ok = int(rec["match"].astype(bool).sum())
    print(f"Wrote {OUT_FILE.relative_to(HW_DIR.parent)}: {n_ok} of {len(rec)} rows match")
    if not missing.empty:
        print(f"{len(missing)} required rows are missing from powerbi_values.csv:")
        print(missing[["measure", "slice"]].to_string(index=False))
    if not extra.empty:
        print(f"{len(extra)} rows in powerbi_values.csv match no expected measure/slice (check labels):")
        print(extra[["measure", "slice"]].to_string(index=False))
    bad = rec[~rec["match"].astype(bool)]
    if not bad.empty:
        print("Mismatches:")
        print(bad.to_string(index=False))

    extract_check(rec)


if __name__ == "__main__":
    main()
