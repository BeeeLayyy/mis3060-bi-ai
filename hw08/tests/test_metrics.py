"""Tests for wildcat.metrics against the Assignment 6 verified values (and the Assignment 7 Power BI export).

Run from hw08/:  pytest -q
Sources of the expected values:
- hw06/reports/pandas_values.csv and hw06/README.md (91 of 91 rows matched Power BI)
- hw07/README.md Results table and hw07/reports/kpi_reconciliation.csv (43 of 43 matched)
- ICE 13 Checkpoint 2b: 2024 Ending AUM, Total Fees, Net Flows, Effective Fee Rate
"""

import math

import pandas as pd
import pytest

from wildcat import data, metrics as M

CENT = 0.01      # currency tolerance (same as HW6/HW7)
RATIO = 1e-4     # ratio and bps tolerance (same as HW6/HW7)


@pytest.fixture(scope="module")
def monthly():
    return data.build_monthly(data.load_tables())


@pytest.fixture(scope="module")
def y2024(monthly):
    return monthly[monthly["year"] == 2024]


def test_build_monthly_grain(monthly):
    # month x client tier x advisor: 60 x 3 x 25
    assert len(monthly) == 4500
    assert not monthly.duplicated(["month", "client_tier", "advisor_id"]).any()


# ---- Firm level, 2024 (ICE 13 Checkpoint 2b) ----------------------------------------

def test_2024_ending_aum(y2024):
    assert M.ending_aum(y2024) == pytest.approx(12_729_572_078.86, abs=CENT)


def test_2024_total_fees(y2024):
    assert M.total_fees(y2024) == pytest.approx(48_714_005.93, abs=CENT)


def test_2024_net_flows(y2024):
    assert M.net_flows(y2024) == pytest.approx(77_513_055.26, abs=CENT)


def test_2024_effective_fee_rate_bps(y2024):
    assert M.effective_fee_rate_bps(y2024) == pytest.approx(45.5323, abs=RATIO)


def test_2024_fee_yield_and_clients(y2024):
    assert M.fee_yield_bps(y2024) == pytest.approx(43.1543, abs=RATIO)
    assert M.ending_clients(y2024) == 2325


def test_2024_weighted_alpha_excludes_suspects(y2024):
    # 1.45% with suspect returns excluded; 1.67% if they were included (HW6 Part C(c))
    alpha = M.weighted_alpha(y2024)
    assert alpha == pytest.approx(0.014480, abs=1e-6)
    assert M.alpha_signal(alpha) == "In line"


# ---- Growth split, 2024 --------------------------------------------------------------

def test_2024_growth_split(monthly):
    s = M.growth_split(monthly, 2024)
    assert s["ending_aum_ly"] == pytest.approx(10_644_971_737.00, abs=CENT)
    assert s["market_change"] == pytest.approx(2_007_087_286.60, abs=CENT)
    assert s["organic_growth"] == pytest.approx(0.007282, abs=RATIO)
    assert s["aum_yoy"] == pytest.approx(0.195830, abs=RATIO)
    # the two parts add back to the change in AUM
    assert s["net_flows"] + s["market_change"] == pytest.approx(s["ending_aum"] - s["ending_aum_ly"], abs=CENT)


# ---- One segment: tier and region -----------------------------------------------------

def test_2024_segment_hnw(monthly):
    hnw = monthly[monthly["client_tier"] == "HNW"]
    s = M.growth_split(hnw, 2024)
    assert s["ending_aum"] == pytest.approx(2_548_521_154.33, abs=CENT)
    assert s["net_flows"] == pytest.approx(25_227_406.26, abs=CENT)
    assert s["market_change"] == pytest.approx(393_139_597.65, abs=CENT)
    cur = hnw[hnw["year"] == 2024]
    assert M.ending_clients(cur) == 687
    assert M.fee_yield_bps(cur) == pytest.approx(61.3857, abs=RATIO)


def test_2024_segment_west(monthly):
    s = M.growth_split(monthly[monthly["region"] == "West"], 2024)
    assert s["ending_aum"] == pytest.approx(1_014_663_659.95, abs=CENT)
    assert s["market_change"] == pytest.approx(167_274_901.02, abs=CENT)


def test_segments_add_back_to_firm(monthly):
    firm = M.growth_split(monthly, 2024)
    for col in ["client_tier", "region"]:
        parts = [M.growth_split(g, 2024) for _, g in monthly.groupby(col)]
        for k in ["ending_aum", "net_flows", "market_change"]:
            assert sum(p[k] for p in parts) == pytest.approx(firm[k], abs=1.0)


# ---- Trap and first-year tests --------------------------------------------------------

def test_trap_ending_aum_is_not_sum_of_months(y2024):
    naive = y2024["aum"].sum()                      # the AUM (naive SUM) mistake: ~$135B
    assert naive == pytest.approx(135_459_843_783.73, abs=CENT)
    assert M.ending_aum(y2024) != pytest.approx(naive, rel=0.01)
    assert naive / M.ending_aum(y2024) > 10


def test_first_year_has_no_prior_year(monthly):
    s = M.growth_split(monthly, 2020)
    assert s["ending_aum"] == pytest.approx(8_130_190_789.37, abs=CENT)
    for k in ["ending_aum_ly", "aum_yoy", "market_change", "organic_growth"]:
        assert math.isnan(s[k]), f"{k} should be NaN in 2020, not {s[k]}"


def test_2022_market_change_negative(monthly):
    s = M.growth_split(monthly, 2022)
    assert s["aum_yoy"] == pytest.approx(-0.0701, abs=RATIO)
    assert s["market_change"] < 0


# ---- Formatting and empty selections ------------------------------------------------

def test_money_formats_sign_and_nan():
    assert M.money(12_729_572_078.86) == "$12.7B"
    assert M.money(-1_234_567) == "-$1.2M"
    assert M.money(float("nan")) == "n/a"
    assert M.money(77_513_055.26) == "$77.5M"


def test_empty_selection_returns_nan(monthly):
    empty = monthly.iloc[0:0]
    assert math.isnan(M.ending_aum(empty))
    assert math.isnan(M.weighted_alpha(empty))
    assert math.isnan(M.effective_fee_rate_bps(empty))
    assert M.alpha_signal(M.weighted_alpha(empty)) == "n/a"
