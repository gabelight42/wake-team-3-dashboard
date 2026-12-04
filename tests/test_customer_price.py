"""Issue #25: customer price (M10) and indexed change, 2015 = 100 (M15).

Reconciliation tests rebuild each figure by a different path (customer price
from per-class sums, fuel cost from per-fuel sums) and compare. Acceptance
tests are named after the spec criterion (AC-32, AC-33).
"""

import pytest

from dashboard import metrics
from dashboard.metrics import read_sql

START, END = 2015, 2024


def _sales_raw(engine, customer_class=None):
    """Bundled revenue and MWh per state, year and class, both above zero."""
    sql = """
        SELECT state, report_year::int AS year, customer_class,
               SUM(sales_revenue)::float8 AS revenue,
               SUM(sales_mwh)::float8 AS mwh
        FROM retail_sales
        WHERE service_type = 'bundled'
          AND sales_revenue > 0 AND sales_mwh > 0
          AND report_year BETWEEN :a AND :b
        GROUP BY 1, 2, 3
    """
    df = read_sql(engine, sql, {"a": START, "b": END})
    return df if customer_class is None else df[df["customer_class"] == customer_class]


def _fuel_raw(engine):
    """Priced cost and MMBtu per state, year and fuel, straight from the table."""
    sql = """
        SELECT state, EXTRACT(YEAR FROM report_date)::int AS year,
               fuel_group_code AS fuel,
               SUM(total_fuel_cost)::float8 AS cost,
               SUM(fuel_received_units * fuel_mmbtu_per_unit)::float8 AS mmbtu
        FROM fuel_receipt
        WHERE EXTRACT(YEAR FROM report_date) BETWEEN :a AND :b
          AND total_fuel_cost IS NOT NULL
          AND state IS NOT NULL AND fuel_group_code IS NOT NULL
        GROUP BY 1, 2, 3
    """
    return read_sql(engine, sql, {"a": START, "b": END})


def _index(series_by_year):
    """Each value / its START value x 100."""
    return series_by_year / series_by_year.loc[START] * 100


# ---------- reconciliation ----------


@pytest.mark.parametrize("customer_class", [None, "residential"])
def test_customer_price_reconciles_to_independent_sql(engine, customer_class):
    sales = _sales_raw(engine, customer_class)

    # by state and year, rebuilt from per-class sums
    g = sales.groupby(["state", "year"])[["revenue", "mwh"]].sum()
    expected = g["revenue"] / g["mwh"]
    got = metrics.customer_price(engine, START, END, customer_class).set_index(["state", "year"])
    assert set(got.index) == set(expected.index)
    for key in expected.index:
        assert got.loc[key, "price"] == pytest.approx(expected[key])
        assert got.loc[key, "revenue"] == pytest.approx(g.loc[key, "revenue"])
        assert got.loc[key, "mwh"] == pytest.approx(g.loc[key, "mwh"])

    # national, one row per year
    n = sales.groupby("year")[["revenue", "mwh"]].sum()
    got_n = metrics.customer_price(engine, START, END, customer_class,
                                   national=True).set_index("year")
    assert set(got_n.index) == set(n.index)
    for year in n.index:
        assert got_n.loc[year, "price"] == pytest.approx(n.loc[year, "revenue"] / n.loc[year, "mwh"])


@pytest.mark.parametrize("customer_class", [None, "residential"])
def test_indexed_change_reconciles_to_independent_sql(engine, customer_class):
    sales = _sales_raw(engine, customer_class)
    fuel = _fuel_raw(engine)
    years = set(range(START, END + 1))

    # by state: fuel cost from per-fuel sums, customer price from per-class sums
    f = fuel.groupby(["state", "year"])[["cost", "mmbtu"]].sum()
    fuel_cost = (f["cost"] / f["mmbtu"]).unstack("year")
    s = sales.groupby(["state", "year"])[["revenue", "mwh"]].sum()
    cust = (s["revenue"] / s["mwh"]).unstack("year")
    complete = [st for st in fuel_cost.index.intersection(cust.index)
                if set(fuel_cost.loc[st].dropna().index) >= years
                and set(cust.loc[st].dropna().index) >= years]

    got = metrics.indexed_change(engine, START, END, customer_class).set_index(["state", "year"])
    assert set(got.index.get_level_values("state")) == set(complete)
    assert len(got) == len(complete) * len(years)
    for st in complete:
        fi = _index(fuel_cost.loc[st])
        pi = _index(cust.loc[st])
        for year in years:
            row = got.loc[(st, year)]
            assert row["fuel_cost"] == pytest.approx(fuel_cost.loc[st, year])
            assert row["customer_price"] == pytest.approx(cust.loc[st, year])
            assert row["fuel_index"] == pytest.approx(fi[year], nan_ok=True)  # DE: $0 fuel cost every year
            assert row["price_index"] == pytest.approx(pi[year])

    # national
    fn = fuel.groupby("year")[["cost", "mmbtu"]].sum()
    sn = sales.groupby("year")[["revenue", "mwh"]].sum()
    fuel_n = fn["cost"] / fn["mmbtu"]
    cust_n = sn["revenue"] / sn["mwh"]
    got_n = metrics.indexed_change(engine, START, END, customer_class,
                                   national=True).set_index("year")
    assert set(got_n.index) == years
    for year in years:
        assert got_n.loc[year, "fuel_cost"] == pytest.approx(fuel_n[year])
        assert got_n.loc[year, "customer_price"] == pytest.approx(cust_n[year])
        assert got_n.loc[year, "fuel_index"] == pytest.approx(_index(fuel_n)[year])
        assert got_n.loc[year, "price_index"] == pytest.approx(_index(cust_n)[year])


# ---------- acceptance ----------


def test_ac32_national_customer_price_and_fuel_cost_2015_to_2024(engine):
    # average customer price $103.47 -> $124.58 per MWh (+20.4%)
    cp = metrics.customer_price(engine, START, END, national=True).set_index("year")["price"]
    assert (round(cp[START], 2), round(cp[END], 2)) == (103.47, 124.58)
    assert round((cp[END] / cp[START] - 1) * 100, 1) == 20.4

    # blended fuel cost $2.669 -> $2.699 per MMBtu (+1.1%), same figures in the index view
    n = metrics.indexed_change(engine, START, END, national=True).set_index("year")
    assert (round(n.loc[START, "customer_price"], 2), round(n.loc[END, "customer_price"], 2)) == (103.47, 124.58)
    assert (round(n.loc[START, "fuel_cost"], 3), round(n.loc[END, "fuel_cost"], 3)) == (2.669, 2.699)
    assert round((n.loc[END, "fuel_cost"] / n.loc[START, "fuel_cost"] - 1) * 100, 1) == 1.1

    # 47 states with both measures in all ten years; middle state's 2024 index
    s = metrics.indexed_change(engine, START, END)
    assert s["state"].nunique() == 47
    s24 = s[s["year"] == END]
    assert len(s24) == 47
    assert round(s24["fuel_index"].median(), 1) == 104.2
    assert round(s24["price_index"].median(), 1) == 121.4


def test_ac33_texas_and_florida_2024_index(engine):
    s = metrics.indexed_change(engine, START, END).set_index(["state", "year"])
    tx, fl = s.loc[("TX", END)], s.loc[("FL", END)]
    assert (round(tx["fuel_index"], 1), round(tx["price_index"], 1)) == (85.1, 112.1)
    assert (round(fl["fuel_index"], 1), round(fl["price_index"], 1)) == (89.3, 119.4)
    # 2015 is the base year: every index is exactly 100 there
    assert s.loc[("TX", START), "fuel_index"] == pytest.approx(100)
    assert s.loc[("FL", START), "price_index"] == pytest.approx(100)
