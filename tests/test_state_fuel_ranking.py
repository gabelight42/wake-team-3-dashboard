"""Issue #16: state x fuel ranking (M11) and price above the going rate (M12).

Each reconciliation test compares the data-layer function with an independent
SQL answer computed straight from `fuel_receipt`. Each acceptance test is named
after the spec criterion it proves (AC-4 to AC-7).
"""

import pytest

from dashboard import metrics
from tests.conftest import scalar  # noqa: F401  (used by reconciliation SQL helpers)

YEAR_SQL = "EXTRACT(YEAR FROM report_date) = :year"


def _rows(engine, sql, params):
    from dashboard.metrics import read_sql

    return read_sql(engine, sql, params)


# ---------- reconciliation: figure equals an independent SQL answer ----------


@pytest.mark.parametrize("year", [2024, 2019])
def test_state_fuel_ranking_reconciles_to_independent_sql(engine, year):
    got = metrics.state_fuel_ranking(engine, year).set_index(["state", "fuel"])
    want = _rows(
        engine,
        f"""
        SELECT state, fuel_group_code AS fuel, SUM(total_fuel_cost) AS spend
        FROM fuel_receipt
        WHERE {YEAR_SQL} AND total_fuel_cost IS NOT NULL
          AND state IS NOT NULL AND fuel_group_code IS NOT NULL
        GROUP BY state, fuel_group_code
        """,
        {"year": year},
    ).set_index(["state", "fuel"])
    total = want["spend"].sum()
    assert len(got) == len(want)
    assert got["spend"].sub(want["spend"]).abs().max() < 1.0  # within a dollar
    assert (got["share"] - want["spend"] / total).abs().max() < 1e-9
    assert got["share"].sum() == pytest.approx(1.0)
    assert got["cumulative_share"].iloc[-1] == pytest.approx(1.0)
    assert got["spend"].is_monotonic_decreasing
    assert got["cumulative_share"].is_monotonic_increasing


@pytest.mark.parametrize("year", [2024, 2019])
def test_above_going_rate_reconciles_to_independent_sql(engine, year):
    got = metrics.above_going_rate(engine, year).set_index(["state", "fuel"])
    want = _rows(
        engine,
        f"""
        WITH priced AS (
            SELECT state, fuel_group_code AS fuel,
                   total_fuel_cost AS cost,
                   fuel_received_units * fuel_mmbtu_per_unit AS mmbtu
            FROM fuel_receipt
            WHERE {YEAR_SQL} AND total_fuel_cost IS NOT NULL
              AND state IS NOT NULL AND fuel_group_code IS NOT NULL
        ), combo AS (
            SELECT state, fuel, SUM(cost) AS cost, SUM(mmbtu) AS mmbtu
            FROM priced GROUP BY state, fuel
        ), rate AS (
            SELECT fuel, SUM(cost) / SUM(mmbtu) AS going_rate
            FROM priced GROUP BY fuel
        )
        SELECT c.state, c.fuel, c.cost / c.mmbtu AS price, r.going_rate,
               c.mmbtu AS priced_mmbtu,
               (c.cost / c.mmbtu - r.going_rate) * c.mmbtu AS above_amount
        FROM combo c JOIN rate r USING (fuel)
        WHERE c.mmbtu > 0 AND c.cost / c.mmbtu > r.going_rate
        """,
        {"year": year},
    ).set_index(["state", "fuel"])
    assert set(got.index) == set(want.index)
    want = want.loc[got.index]
    assert (got["above_amount"] - want["above_amount"]).abs().max() < 1.0
    assert (got["price"] - want["price"]).abs().max() < 1e-9
    assert (got["going_rate"] - want["going_rate"]).abs().max() < 1e-9
    assert (got["above_amount"] > 0).all()
    assert got["above_amount"].is_monotonic_decreasing


# ---------- acceptance: one test per spec criterion ----------

TOP10 = [
    ("TX", "natural_gas", 5479.3, 10.2),
    ("FL", "natural_gas", 5111.6, 9.5),
    ("CA", "natural_gas", 2213.8, 4.1),
    ("PA", "natural_gas", 2099.3, 3.9),
    ("NC", "natural_gas", 1990.5, 3.7),
    ("LA", "natural_gas", 1617.9, 3.0),
    ("TX", "coal", 1456.8, 2.7),
    ("OH", "natural_gas", 1419.8, 2.6),
    ("VA", "natural_gas", 1411.8, 2.6),
    ("NY", "natural_gas", 1332.0, 2.5),
]


def test_ac4_top_ten_state_fuel_combinations_2024(engine):
    top = metrics.state_fuel_ranking(engine, 2024).head(10)
    got = [
        (r.state, r.fuel, round(r.spend / 1e6, 1), round(r.share * 100, 1))
        for r in top.itertuples()
    ]
    assert got == TOP10
    assert round(top["cumulative_share"].iloc[-1] * 100, 1) == 44.8


def test_ac5_combinations_making_half_and_80_percent_2024(engine):
    r = metrics.state_fuel_ranking(engine, 2024)
    assert len(r) == 127
    assert int((r["cumulative_share"] < 0.5).sum()) + 1 == 13
    assert int((r["cumulative_share"] < 0.8).sum()) + 1 == 35


def test_ac6_biggest_above_going_rate_2024(engine):
    top = metrics.above_going_rate(engine, 2024).head(5)
    got = [
        (r.state, r.fuel, round(r.price, 2), round(r.going_rate, 2),
         round(r.above_amount / 1e6, 1))
        for r in top.itertuples()
    ]
    assert got == [
        ("FL", "natural_gas", 3.64, 2.77, 1223.2),
        ("NC", "natural_gas", 4.72, 2.77, 823.8),
        ("CA", "natural_gas", 3.99, 2.77, 678.2),
        ("NC", "coal", 4.50, 2.47, 327.3),
        ("GA", "coal", 4.14, 2.47, 278.2),
    ]


def test_ac7_total_above_going_rate_and_combination_count_2024(engine):
    r = metrics.above_going_rate(engine, 2024)
    assert len(r) == 55
    assert round(r["above_amount"].sum() / 1e6, 1) == 5599.8
