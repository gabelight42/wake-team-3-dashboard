"""Issue #17: fuel share of energy by year and state (M13).

Reconciliation tests rebuild each figure from raw `fuel_receipt` sums, with the
yearly total taken without grouping by fuel (a different road to the same
denominator). Acceptance tests are named after the spec criterion (AC-10, 11,
12, 16).
"""

import pandas as pd
import pytest

from conftest import scalar
from dashboard import metrics
from dashboard.metrics import read_sql

MMBTU = "fuel_received_units * fuel_mmbtu_per_unit"


def _raw_by_fuel(engine, by_state=False):
    """M2 per year (and state) and fuel, no-group deliveries as 'unclassified'."""
    st = "state," if by_state else ""
    sql = f"""
        SELECT EXTRACT(YEAR FROM report_date)::int AS year, {st}
               COALESCE(fuel_group_code, 'unclassified') AS fuel,
               SUM({MMBTU})::float8 AS mmbtu
        FROM fuel_receipt
        WHERE EXTRACT(YEAR FROM report_date) BETWEEN 2015 AND 2024
        GROUP BY {"1, 2, 3" if by_state else "1, 2"}
    """
    return read_sql(engine, sql)


def _year_total(engine, year, state=None):
    """Total M2 in one year (and state), summed with no fuel grouping at all."""
    return scalar(
        engine,
        f"""SELECT SUM({MMBTU})::float8 FROM fuel_receipt
            WHERE EXTRACT(YEAR FROM report_date) = :y
              AND (CAST(:s AS text) IS NULL OR state = :s)""",
        {"y": year, "s": state},
    )


def _pct(x):
    return round(100 * float(x), 1)


# ---------- reconciliation ----------


@pytest.mark.parametrize("state", [None, "TX", "KS"])
def test_fuel_share_reconciles_to_independent_sql(engine, state):
    raw = _raw_by_fuel(engine, by_state=True)
    if state is not None:
        raw = raw[raw["state"] == state]
    raw = raw.groupby(["year", "fuel"])["mmbtu"].sum()

    got = metrics.fuel_share_by_year(engine, 2015, 2024, state).set_index(["year", "fuel"])
    assert set(got.index) == set(raw.index)
    for (year, fuel), mmbtu in raw.items():
        total = _year_total(engine, year, state)
        assert got.loc[(year, fuel), "mmbtu"] == pytest.approx(mmbtu)
        assert got.loc[(year, fuel), "share"] == pytest.approx(mmbtu / total)


@pytest.mark.parametrize("year", [2015, 2022, 2024])
def test_fuel_share_by_state_reconciles_to_independent_sql(engine, year):
    raw = _raw_by_fuel(engine, by_state=True)
    raw = raw[raw["year"] == year].set_index(["state", "fuel"])["mmbtu"]
    totals = read_sql(
        engine,
        f"""SELECT state, SUM({MMBTU})::float8 AS total FROM fuel_receipt
            WHERE EXTRACT(YEAR FROM report_date) = :y GROUP BY state""",
        {"y": year},
    ).set_index("state")["total"]

    got = metrics.fuel_share_by_state(engine, year).set_index(["state", "fuel"])
    assert set(got.index) == set(raw.index)
    for (st, fuel), mmbtu in raw.items():
        assert got.loc[(st, fuel), "mmbtu"] == pytest.approx(mmbtu)
        assert got.loc[(st, fuel), "share"] == pytest.approx(mmbtu / totals[st])


@pytest.mark.parametrize("year", [2015, 2024])
def test_gas_coal_lead_reconciles_to_independent_sql(engine, year):
    want = read_sql(
        engine,
        f"""
        WITH s AS (
            SELECT state,
                   COALESCE(SUM({MMBTU}) FILTER (WHERE fuel_group_code = 'natural_gas'), 0) AS g,
                   COALESCE(SUM({MMBTU}) FILTER (WHERE fuel_group_code = 'coal'), 0) AS c
            FROM fuel_receipt WHERE EXTRACT(YEAR FROM report_date) = :y GROUP BY state
        )
        SELECT COUNT(*) AS states, COUNT(*) FILTER (WHERE g > c) AS gas_leads,
               COUNT(*) FILTER (WHERE c > g) AS coal_leads,
               COUNT(*) FILTER (WHERE g = c) AS neither
        FROM s
        """,
        {"y": year},
    ).iloc[0]
    got = metrics.gas_coal_lead_by_state(engine, year).iloc[0]
    for col in ["states", "gas_leads", "coal_leads", "neither"]:
        assert int(got[col]) == int(want[col])


def test_gas_overtake_reconciles_to_independent_sql(engine):
    raw = _raw_by_fuel(engine).set_index(["year", "fuel"])["mmbtu"]
    years = list(range(2015, 2025))
    share = {
        y: (raw.get((y, "natural_gas"), 0.0) / _year_total(engine, y),
            raw.get((y, "coal"), 0.0) / _year_total(engine, y))
        for y in years
    }
    want = next(y for y in years if all(share[z][0] > share[z][1] for z in years if z >= y))

    got = metrics.gas_overtake_year(engine, 2015, 2024)
    assert len(got) == 1
    assert int(got.iloc[0]["year"]) == want
    assert got.iloc[0]["gas_share"] == pytest.approx(share[want][0])
    assert got.iloc[0]["coal_share"] == pytest.approx(share[want][1])


# ---------- acceptance ----------


def test_ac10_gas_rises_and_coal_falls_2015_to_2024(engine):
    df = metrics.fuel_share_by_year(engine, 2015, 2024).set_index(["year", "fuel"])["share"]
    assert _pct(df[(2015, "natural_gas")]) == 41.1
    assert _pct(df[(2024, "natural_gas")]) == 67.9
    assert _pct(df[(2015, "coal")]) == 57.9
    assert _pct(df[(2024, "coal")]) == 31.8


def test_ac11_gas_overtook_coal_in_2018_and_stays_ahead(engine):
    got = metrics.gas_overtake_year(engine, 2015, 2024).iloc[0]
    assert int(got["year"]) == 2018
    assert _pct(got["gas_share"]) == 50.7
    assert _pct(got["coal_share"]) == 48.5

    df = metrics.fuel_share_by_year(engine, 2015, 2024)
    wide = df.pivot(index="year", columns="fuel", values="share")
    after = wide.loc[2018:2024]
    assert (after["natural_gas"] > after["coal"]).all()
    assert not (wide.loc[2017, "natural_gas"] > wide.loc[2017, "coal"])


def test_ac12_gas_leads_in_19_states_2015_and_33_in_2024(engine):
    y15 = metrics.gas_coal_lead_by_state(engine, 2015).iloc[0]
    y24 = metrics.gas_coal_lead_by_state(engine, 2024).iloc[0]
    assert int(y15["states"]) == 49 and int(y15["gas_leads"]) == 19
    assert int(y24["states"]) == 49 and int(y24["gas_leads"]) == 33
    assert int(y24["coal_leads"]) == 15
    assert int(y24["neither"]) == 1


def test_ac16_trend_runs_2015_to_2024_only(engine):
    asked_for_2025 = metrics.fuel_share_by_year(engine, 2015, 2025)
    assert set(asked_for_2025["year"]) == set(range(2015, 2025))

    default = metrics.fuel_share_by_year(engine)
    assert set(default["year"]) == set(range(2015, 2025))


@pytest.mark.parametrize("year", range(2015, 2025))
def test_ac16_each_years_fuel_shares_add_to_100_for_every_state(engine, year):
    df = metrics.fuel_share_by_state(engine, year)
    sums = df.groupby("state")["share"].sum()
    assert len(sums) > 0
    assert sums.to_numpy() == pytest.approx(1.0)


@pytest.mark.parametrize("state", [None, "KS", "HI"])
def test_ac16_trend_shares_add_to_100_each_year(engine, state):
    df = metrics.fuel_share_by_year(engine, 2015, 2024, state)
    sums = df.groupby("year")["share"].sum()
    assert len(sums) > 0
    assert sums.to_numpy() == pytest.approx(1.0)
