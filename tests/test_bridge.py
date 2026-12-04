"""Issue #27: total to check against Finance (M18) and bridge lines (M19).

The reconciliation test rebuilds every figure in pandas from raw sums per
year, fuel, state and delivery kind. Acceptance tests are named after AC-37
to AC-40.
"""

import pandas as pd
import pytest

from dashboard import metrics
from dashboard.metrics import read_sql

B = 1e9
VARIOUS = "various (natural gas spot purchases only)"


def _raw(engine):
    return read_sql(
        engine,
        """
        SELECT EXTRACT(YEAR FROM report_date)::int AS year,
               fuel_group_code AS fuel, state, contract_type_code AS code,
               (LOWER(supplier_name) = :various) AS various,
               CASE WHEN total_fuel_cost IS NULL THEN 'none'
                    WHEN total_fuel_cost < 0 THEN 'negative'
                    WHEN total_fuel_cost = 0 THEN 'zero'
                    ELSE 'positive' END AS cost_kind,
               COUNT(*)::int AS deliveries,
               SUM(total_fuel_cost)::float8 AS cost,
               SUM(fuel_received_units * fuel_mmbtu_per_unit)::float8 AS mmbtu
        FROM fuel_receipt
        GROUP BY 1, 2, 3, 4, 5, 6
        """,
        {"various": VARIOUS},
    )


@pytest.fixture(scope="module")
def raw(engine):
    d = _raw(engine)
    priced = d[d["cost_kind"] != "none"].groupby(["year", "fuel"])[["cost", "mmbtu"]].sum()
    price = (priced["cost"] / priced["mmbtu"]).rename("price")  # national, by year and fuel
    d = d.join(price, on=["year", "fuel"])
    d["estimate"] = (d["mmbtu"] * d["price"]).where(d["cost_kind"] == "none")
    return d


def _scope(d, year, state, fuel):
    if state:
        d = d[d["state"] == state]
    if fuel:
        d = d[d["fuel"] == fuel]
    return d[d["year"] == year] if year else d[d["year"] != 2025]


def _want_lines(raw, year, state, fuel):
    d = _scope(raw, year, state, fuel)
    parts = {
        "unpriced": (d[d["cost_kind"] == "none"], "estimate"),
        "negative_cost": (d[d["cost_kind"] == "negative"], "cost"),
        "zero_cost": (d[d["cost_kind"] == "zero"], "cost"),
        "no_contract_label": (d[~d["code"].isin(["C", "NC", "S", "T"])], "cost"),
        "tolling": (d[d["code"] == "T"], "cost"),
        "unattributed": (d[d["various"] == True], "cost"),  # noqa: E712
        "unclassified_fuel": (d[d["fuel"].isna()], "cost"),
        "part_year_2025": (_scope(raw, 2025, state, fuel), "cost"),
    }
    return {k: (p["deliveries"].sum(), p["mmbtu"].sum(), p[c].sum()) for k, (p, c) in parts.items()}


SELECTIONS = [(2024, None, None), (None, None, None), (2025, None, None),
              (2024, "TX", None), (2024, None, "petroleum"), (None, "KS", None)]


@pytest.mark.parametrize("year, state, fuel", SELECTIONS)
def test_bridge_reconciles_to_independent_sql(engine, raw, year, state, fuel):
    got = metrics.bridge_lines(engine, year, state, fuel).set_index("line")
    want = _want_lines(raw, year, state, fuel)
    assert set(got.index) == set(want)
    for line, (deliveries, mmbtu, amount) in want.items():
        assert got.loc[line, "deliveries"] == deliveries, line
        assert got.loc[line, "mmbtu"] == pytest.approx(mmbtu, abs=1), line
        assert got.loc[line, "amount"] == pytest.approx(amount, abs=1), line

    totals = metrics.total_to_check(engine, year, state, fuel)
    d = _scope(raw, year, state, fuel)
    overall = totals[totals["year"].isna()].iloc[0]
    assert overall["spend"] == pytest.approx(d["cost"].sum(), abs=1)
    assert overall["unpriced_estimate"] == pytest.approx(d["estimate"].sum(), abs=1)
    assert overall["all_in"] == pytest.approx(d["cost"].sum() + d["estimate"].sum(), abs=1)

    # One row per year, each matching that year's own sum (G3: ties out).
    by_year = totals[totals["year"].notna()].set_index("year")
    every = raw
    if state:
        every = every[every["state"] == state]
    if fuel:
        every = every[every["fuel"] == fuel]
    if year:
        every = every[every["year"] == year]
    want_years = every.groupby("year")[["cost", "estimate"]].sum()
    assert [int(y) for y in by_year.index] == [int(y) for y in want_years.index]
    assert list(by_year["spend"]) == pytest.approx(list(want_years["cost"]), abs=1)
    assert list(by_year["unpriced_estimate"]) == pytest.approx(list(want_years["estimate"]), abs=1)
    assert list(by_year["partial"]) == [int(y) == 2025 for y in by_year.index]
    tiles = metrics.spend_tiles(engine, year, state, fuel).iloc[0]
    if year:
        assert overall["spend"] == pytest.approx(float(tiles["spend"]), abs=1)


def test_bridge_with_no_match_is_zero(engine):
    totals = metrics.total_to_check(engine, 2024, state="ZZ")
    assert len(totals) == 1
    assert totals.iloc[0]["spend"] == 0 and totals.iloc[0]["all_in"] == 0
    lines = metrics.bridge_lines(engine, 2024, state="ZZ")
    assert len(lines) == 8 and (lines[["deliveries", "mmbtu", "amount"]] == 0).all().all()


def _overall(engine, *args):
    t = metrics.total_to_check(engine, *args)
    return t[t["year"].isna()].iloc[0]


def test_ac37_2024_total_all_in_and_finance_note(engine):
    t = _overall(engine, 2024)
    assert round(t["spend"] / B, 3) == 53.889
    assert round(t["all_in"] / B, 3) == 56.658
    assert metrics.FINANCE_NOTE == (
        "Compare this total with Finance's figure for the same years and scope "
        "before the review. Finance's number is not available to this dashboard."
    )
    lines = metrics.bridge_lines(engine, 2024).set_index("line")
    assert "estimate" in lines.loc["unpriced", "label"].lower()


@pytest.mark.parametrize("state, fuel", [("TX", None), (None, "coal")])
def test_ac38_filters_recompute_total_and_every_line(engine, state, fuel):
    everything = _overall(engine, 2024)
    filtered = _overall(engine, 2024, state, fuel)
    assert 0 < filtered["spend"] < everything["spend"]
    all_lines = metrics.bridge_lines(engine, 2024).set_index("line")
    lines = metrics.bridge_lines(engine, 2024, state, fuel).set_index("line")
    assert list(lines.index) == list(all_lines.index)
    assert (lines["deliveries"] <= all_lines["deliveries"]).all()
    assert lines.loc["part_year_2025", "deliveries"] < all_lines.loc["part_year_2025", "deliveries"]


def test_ac39_2024_bridge_lines(engine):
    r = metrics.bridge_lines(engine, 2024).set_index("line")
    assert r.loc["unpriced", "deliveries"] == 1625
    assert round(r.loc["unpriced", "mmbtu"] / 1e6) == 924
    assert round(r.loc["unpriced", "amount"] / 1e6) == 2769
    assert not r.loc["unpriced", "in_total"]
    assert r.loc["negative_cost", "deliveries"] == 66
    assert round(r.loc["negative_cost", "amount"] / 1e6, 1) == -23.7
    assert r.loc["zero_cost", "deliveries"] == 74
    assert r.loc["negative_cost", "in_total"] and r.loc["zero_cost", "in_total"]
    assert r.loc["no_contract_label", "deliveries"] == 2
    assert round(r.loc["no_contract_label", "mmbtu"] / 1e6, 1) == 0.8
    assert r.loc["unclassified_fuel", "deliveries"] == 0


def test_ac40_2024_scope_differences(engine):
    r = metrics.bridge_lines(engine, 2024).set_index("line")
    part = r.loc["part_year_2025"]
    assert part["deliveries"] == 19691
    assert round(part["amount"] / B, 3) == 56.384
    assert not part["in_total"]
    assert "Partial: Jan–Nov, preliminary" in part["label"]
    assert round(r.loc["tolling", "amount"] / B, 3) == 2.463
    assert r.loc["tolling", "deliveries"] == 1420
    assert r.loc["tolling", "in_total"]
    # 2025 is kept out of the all-years total.
    every = metrics.total_to_check(engine)
    full = every[every["year"].notna() & ~every["partial"].astype(bool)]
    assert _overall(engine)["spend"] == pytest.approx(full["spend"].sum(), abs=1)
