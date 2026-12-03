"""Issue #18: price by fuel and state (M3 trend) and price vs. fuel-mix effect (M14).

Reconciliation tests rebuild the figures in pandas from raw `fuel_receipt` sums
and compare. Acceptance tests are named after the spec criterion (AC-13 to AC-15).
"""

import pandas as pd
import pytest

from dashboard import metrics
from dashboard.metrics import read_sql


def _raw(engine, years, state=None):
    """Priced cost and MMBtu per year, state, fuel straight from the table."""
    sql = """
        SELECT EXTRACT(YEAR FROM report_date)::int AS year, state,
               fuel_group_code AS fuel, SUM(total_fuel_cost)::float8 AS cost,
               SUM(fuel_received_units * fuel_mmbtu_per_unit)::float8 AS mmbtu
        FROM fuel_receipt
        WHERE EXTRACT(YEAR FROM report_date) IN (:a, :b)
          AND total_fuel_cost IS NOT NULL
          AND state IS NOT NULL AND fuel_group_code IS NOT NULL
        GROUP BY 1, 2, 3
    """
    df = read_sql(engine, sql, {"a": years[0], "b": years[1]})
    return df if state is None else df[df["state"] == state]


# ---------- reconciliation ----------


@pytest.mark.parametrize("state", [None, "TX"])
def test_price_trends_reconciles_to_independent_sql(engine, state):
    raw = _raw(engine, (2015, 2024), state)

    # price by fuel
    g = raw.groupby(["fuel", "year"])[["cost", "mmbtu"]].sum()
    p = (g["cost"] / g["mmbtu"]).unstack("year")
    got = metrics.price_by_fuel(engine, 2015, 2024, state).set_index("fuel")
    assert set(got.index) == set(p.dropna().index)
    for fuel in got.index:
        assert got.loc[fuel, "price_start"] == pytest.approx(p.loc[fuel, 2015])
        assert got.loc[fuel, "price_end"] == pytest.approx(p.loc[fuel, 2024])
        assert got.loc[fuel, "change"] == pytest.approx(p.loc[fuel, 2024] - p.loc[fuel, 2015])

    # price vs. mix effect, rebuilt from shares and prices
    share = g["mmbtu"] / g["mmbtu"].groupby("year").transform("sum")
    s = share.unstack("year").fillna(0.0)
    price = p.copy()
    price[2015] = price[2015].fillna(price[2024])
    price[2024] = price[2024].fillna(price[2015])
    eff = metrics.price_mix_effect(engine, 2015, 2024, state).set_index("fuel")
    fuels = [f for f in eff.index if f != "total"]
    assert set(fuels) == set(s.index)
    for fuel in fuels:
        pe = s.loc[fuel, 2015] * (price.loc[fuel, 2024] - price.loc[fuel, 2015])
        me = (s.loc[fuel, 2024] - s.loc[fuel, 2015]) * price.loc[fuel, 2024]
        assert eff.loc[fuel, "price_effect"] == pytest.approx(pe, abs=1e-9)
        assert eff.loc[fuel, "mix_effect"] == pytest.approx(me, abs=1e-9)
    tot = g.groupby("year").sum()
    blended = tot["cost"] / tot["mmbtu"]
    t = eff.loc["total"]
    assert t["price_start"] == pytest.approx(blended[2015])
    assert t["price_end"] == pytest.approx(blended[2024])
    assert t["price_effect"] + t["mix_effect"] == pytest.approx(
        blended[2024] - blended[2015], abs=1e-9
    )


def test_price_by_state_reconciles_to_independent_sql(engine):
    raw = _raw(engine, (2015, 2024))
    raw = raw[raw["fuel"] == "natural_gas"]
    g = raw.groupby(["state", "year"])[["cost", "mmbtu"]].sum()
    p = (g["cost"] / g["mmbtu"]).unstack("year").dropna()
    got = metrics.price_by_state(engine, "natural_gas", 2015, 2024).set_index("state")
    assert set(got.index) == set(p.index)
    assert (got["price_start"] - p[2015]).abs().max() < 1e-9
    assert (got["price_end"] - p[2024]).abs().max() < 1e-9


# ---------- acceptance ----------


def test_ac13_price_per_mmbtu_by_fuel_2015_to_2024(engine):
    r = metrics.price_by_fuel(engine, 2015, 2024).set_index("fuel")
    got = {f: (round(r.loc[f, "price_start"], 3), round(r.loc[f, "price_end"], 3))
           for f in r.index}
    assert got == {
        "coal": (2.222, 2.467),
        "natural_gas": (3.264, 2.769),
        "petroleum": (12.242, 19.239),
        "petroleum_coke": (1.836, 2.961),
    }
    assert r.loc["coal", "change"] > 0 and r.loc["natural_gas", "change"] < 0


def test_ac14_states_where_gas_and_coal_price_moved(engine):
    gas = metrics.price_by_state(engine, "natural_gas", 2015, 2024)
    coal = metrics.price_by_state(engine, "coal", 2015, 2024)
    assert len(gas) == 47
    assert (int((gas["change"] < 0).sum()), int((gas["change"] > 0).sum())) == (38, 8)
    assert len(coal) == 35
    assert (int((coal["change"] > 0).sum()), int((coal["change"] < 0).sum())) == (25, 9)


def test_ac15_blended_price_split_into_price_and_mix_effect(engine):
    t = metrics.price_mix_effect(engine, 2015, 2024).set_index("fuel").loc["total"]
    assert (round(t["price_start"], 3), round(t["price_end"], 3)) == (2.669, 2.699)
    assert round(t["price_end"] - t["price_start"], 3) == 0.030
    assert round(t["price_effect"], 3) == -0.023
    assert round(t["mix_effect"], 3) == 0.053
    assert t["price_effect"] + t["mix_effect"] == pytest.approx(
        t["price_end"] - t["price_start"], abs=1e-9
    )
