"""Issue #26: co-movement (M16) and fall-together rate (M17).

Both figures compare a state's yearly fuel cost (M3, all fuels blended) with
its yearly customer price (M10, bundled service only). A state is scored only
when both measures exist in every year of the range, so 2015-2024 gives nine
yearly changes per state ("indicative"). States with fuel data but an
incomplete record are listed as unscored.

The reconciliation tests rebuild both figures in pandas from raw sums per
state and year. The acceptance tests are named after AC-34 and AC-35.
"""

import pandas as pd
import pytest

from dashboard import metrics
from dashboard.metrics import read_sql


def _independent_yearly(engine, a, b, customer_class=None):
    """Fuel cost (M3) and customer price (M10) per state x year, as two wide tables."""
    fuel = read_sql(
        engine,
        """
        SELECT state, EXTRACT(YEAR FROM report_date)::int AS year,
               SUM(total_fuel_cost)::float8 AS cost,
               SUM(fuel_received_units * fuel_mmbtu_per_unit)::float8 AS mmbtu
        FROM fuel_receipt
        WHERE EXTRACT(YEAR FROM report_date) BETWEEN :a AND :b
          AND total_fuel_cost IS NOT NULL AND state IS NOT NULL
          AND fuel_group_code IS NOT NULL  -- as M15; approved by Spec Lead
        GROUP BY 1, 2
        """,
        {"a": a, "b": b},
    )
    cust = read_sql(
        engine,
        """
        SELECT state, report_year AS year,
               SUM(sales_revenue)::float8 AS revenue, SUM(sales_mwh)::float8 AS mwh
        FROM retail_sales
        WHERE service_type = 'bundled' AND sales_revenue > 0 AND sales_mwh > 0
          AND report_year BETWEEN :a AND :b
          AND (CAST(:cls AS text) IS NULL OR customer_class = :cls)
        GROUP BY 1, 2
        """,
        {"a": a, "b": b, "cls": customer_class},
    )
    years = range(a, b + 1)
    fuel["m3"] = fuel["cost"] / fuel["mmbtu"].where(fuel["mmbtu"] != 0)
    cust["m10"] = cust["revenue"] / cust["mwh"]
    f = fuel.pivot(index="state", columns="year", values="m3").reindex(columns=years)
    c = (cust.pivot(index="state", columns="year", values="m10")
         .reindex(index=f.index, columns=years))
    return f, c


def _independent(engine, a, b, customer_class=None):
    f, c = _independent_yearly(engine, a, b, customer_class)
    fc = f.pct_change(axis=1, fill_method=None).iloc[:, 1:]
    cc = c.pct_change(axis=1, fill_method=None).iloc[:, 1:]
    rows = []
    for s in f.index:
        pair = pd.DataFrame({"f": fc.loc[s], "c": cc.loc[s]}).dropna()
        complete = len(pair) == b - a
        rows.append({
            "state": s,
            "changes": len(pair),
            "correlation": pair["f"].corr(pair["c"]) if complete else float("nan"),
            "fuel_falls": int((pair["f"] < 0).sum()),
            "both_fall": int(((pair["f"] < 0) & (pair["c"] < 0)).sum()),
            "fuel_lower": bool(f.loc[s, b] < f.loc[s, a]) if complete else None,
            "price_higher": bool(c.loc[s, b] > c.loc[s, a]) if complete else None,
            "complete": complete,
        })
    return pd.DataFrame(rows).set_index("state")


@pytest.mark.parametrize("customer_class", [None, "residential"])
def test_co_movement_reconciles_to_independent_sql(engine, customer_class):
    want = _independent(engine, 2015, 2024, customer_class)
    got = metrics.co_movement(engine, 2015, 2024, customer_class).set_index("state")
    # One row per state with fuel data, scored or not.
    assert sorted(got.index) == sorted(want.index)
    for s, row in want.iterrows():
        assert int(got.loc[s, "changes"]) == row["changes"], s
        if pd.isna(row["correlation"]):
            assert pd.isna(got.loc[s, "correlation"]), s
        else:
            assert got.loc[s, "correlation"] == pytest.approx(row["correlation"], rel=1e-9), s


@pytest.mark.parametrize("customer_class", [None, "residential"])
def test_fall_together_reconciles_to_independent_sql(engine, customer_class):
    want = _independent(engine, 2015, 2024, customer_class)
    want = want[want["complete"]]
    got = metrics.fall_together(engine, 2015, 2024, customer_class).set_index("state")
    # One row per scored state (complete record only).
    assert sorted(got.index) == sorted(want.index)
    for s, row in want.iterrows():
        assert int(got.loc[s, "fuel_falls"]) == row["fuel_falls"], s
        assert int(got.loc[s, "both_fall"]) == row["both_fall"], s
        if row["fuel_falls"]:
            assert got.loc[s, "rate"] == pytest.approx(row["both_fall"] / row["fuel_falls"]), s
        else:
            assert pd.isna(got.loc[s, "rate"]), s
        assert bool(got.loc[s, "fuel_lower"]) == row["fuel_lower"], s
        assert bool(got.loc[s, "price_higher"]) == row["price_higher"], s


def test_ac34_states_ranked_by_how_closely_fuel_cost_and_customer_price_move(engine):
    got = metrics.co_movement(engine, 2015, 2024).set_index("state")
    scored = got["correlation"].dropna()
    assert len(scored) == 46
    assert (scored > 0).sum() == 33
    assert (scored >= 0.5).sum() == 18
    assert (scored < 0).sum() == 13
    top = scored.sort_values(ascending=False).head(3).round(2)
    assert list(top.items()) == [("KY", 0.97), ("HI", 0.96), ("TN", 0.92)]
    bottom = scored.sort_values().head(3).round(2)
    assert list(bottom.items()) == [("WY", -0.59), ("NE", -0.58), ("OH", -0.55)]
    # Every scored state has all nine yearly changes ("indicative").
    assert (got.loc[scored.index, "changes"] == 9).all()
    # The states that can't be scored are listed.
    assert sorted(got.index[got["correlation"].isna()]) == ["DE", "ME", "NH"]


def test_ac35_fall_together_rate(engine):
    got = metrics.fall_together(engine, 2015, 2024)
    assert got["fuel_falls"].sum() == 223
    assert got["both_fall"].sum() == 100
    assert round(100 * got["both_fall"].sum() / got["fuel_falls"].sum(), 1) == 44.8
    lower = got[got["fuel_lower"]]
    assert len(lower) == 20
    assert lower["price_higher"].sum() == 19
