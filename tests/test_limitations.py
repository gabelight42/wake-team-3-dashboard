"""Issue #28: data-limitation amounts (AC-41).

The reconciliation test rebuilds every figure in pandas from raw sums per
year, state, fuel and supplier kind. Acceptance tests are named after AC-41.
"""

import pandas as pd
import pytest

from dashboard import metrics
from dashboard.metrics import read_sql

FUELS = ["natural_gas", "coal", "petroleum", "petroleum_coke"]
VARIOUS = "various (natural gas spot purchases only)"


@pytest.fixture(scope="module")
def deliveries(engine):
    return read_sql(
        engine,
        """
        SELECT EXTRACT(YEAR FROM report_date)::int AS year, state,
               fuel_group_code AS fuel,
               COALESCE(LOWER(supplier_name) = :various, FALSE) AS various,
               (total_fuel_cost IS NULL) AS unpriced,
               SUM(total_fuel_cost)::float8 AS cost,
               SUM(fuel_received_units * fuel_mmbtu_per_unit)::float8 AS mmbtu
        FROM fuel_receipt
        GROUP BY 1, 2, 3, 4, 5
        """,
        {"various": VARIOUS},
    )


@pytest.fixture(scope="module")
def sales(engine):
    return read_sql(
        engine,
        """
        SELECT report_year::int AS year, state, service_type,
               SUM(sales_revenue)::float8 AS revenue
        FROM retail_sales
        WHERE sales_revenue > 0
        GROUP BY 1, 2, 3
        """,
    )


def _scope(d, year, state):
    d = d[d["year"] == year] if year else d[d["year"].between(2015, 2024)]
    return d[d["state"] == state] if state else d


def _want(deliveries, sales, year, state, fuel):
    """{line: (share, mmbtu, amount, total)}, or None where nothing can be known."""
    d = _scope(deliveries, year, state)
    if fuel:
        d = d[d["fuel"] == fuel]
    want = {}
    for f in [fuel] if fuel else FUELS:
        of_fuel = d[d["fuel"] == f]
        total = of_fuel["mmbtu"].sum()
        gap = of_fuel[of_fuel["unpriced"]]["mmbtu"].sum()
        want[f"unpriced_{f}"] = (gap / total, gap, None, total) if total else None

    total = d["mmbtu"].sum()
    various = d[d["various"]]
    gap = various["mmbtu"].sum()
    want["unattributed"] = (gap / total, gap, various["cost"].sum(), total) if total else None

    s = _scope(sales, year, state)
    total = s["revenue"].sum()
    left_out = s[s["service_type"] != "bundled"]["revenue"].sum()
    want["customer_revenue"] = (
        (left_out / total, None, left_out, total) if total and not fuel else None
    )
    return want


def _lines(engine, year=None, state=None, fuel=None):
    return metrics.limitations_note(engine, year, state, fuel).set_index("line")


SELECTIONS = [(2024, None, None), (None, None, None), (2025, None, None),
              (2024, "TX", None), (2024, "OH", None), (2024, "DC", None),
              (2024, None, "coal"), (2024, None, "petroleum")]


@pytest.mark.parametrize("year, state, fuel", SELECTIONS)
def test_limitations_reconciles_to_independent_sql(engine, deliveries, sales, year, state, fuel):
    got = _lines(engine, year, state, fuel)
    want = _want(deliveries, sales, year, state, fuel)
    assert set(got.index) == set(want)
    for line, figures in want.items():
        row = got.loc[line]
        assert bool(row["known"]) == (figures is not None), line
        if figures is None:
            continue
        for column, value in zip(["share", "mmbtu", "amount", "total"], figures):
            if value is None:
                assert pd.isna(row[column]), (line, column)
            else:
                assert row[column] == pytest.approx(value, rel=1e-9, abs=1e-9), (line, column)


def test_ac41_limitations_note_states_each_gap_for_2024(engine):
    got = _lines(engine, 2024)
    shares = {f: round(100 * got.loc[f"unpriced_{f}", "share"], 1) for f in FUELS}
    assert shares == {"natural_gas": 4.4, "coal": 4.3, "petroleum": 37.0, "petroleum_coke": 0.0}
    supplier = got.loc["unattributed"]
    assert round(supplier["amount"] / 1e9, 3) == 4.963
    assert round(100 * supplier["share"], 1) == 9.3
    customer = got.loc["customer_revenue"]
    assert round(100 * customer["share"]) == 19
    assert round(customer["amount"] / 1e9, 1) == 99.7
    assert round(customer["total"] / 1e9, 1) == 520.3
    assert got["known"].all()


def test_ac41_each_line_names_the_screens_it_affects(engine):
    got = _lines(engine, 2024)
    for f in FUELS:
        assert list(got.loc[f"unpriced_{f}", "screens"]) == [1, 2, 3, 4, 5, 6]
    assert list(got.loc["unattributed", "screens"]) == [3, 6]
    assert list(got.loc["customer_revenue", "screens"]) == [5]


@pytest.mark.parametrize("year, state, fuel", [(2024, None, "coal"), (2025, None, None)])
def test_ac41_customer_line_cannot_be_known_under_fuel_filter_or_2025(engine, year, state, fuel):
    row = _lines(engine, year, state, fuel).loc["customer_revenue"]
    assert not row["known"]
    assert "cannot be known" in row["note"]
    assert row[["share", "amount", "total"]].isna().all()


def test_ac41_lines_are_recomputed_under_a_filter(engine):
    everywhere = _lines(engine, 2024)
    ohio = _lines(engine, 2024, "OH")
    for line in ["unpriced_natural_gas", "unattributed", "customer_revenue"]:
        assert ohio.loc[line, "known"]
        assert ohio.loc[line, "total"] < everywhere.loc[line, "total"]
        assert ohio.loc[line, "note"] == ""
    # DC buys no fuel in this data, so its fuel lines cannot be worked out.
    dc = _lines(engine, 2024, "DC")
    assert not dc.loc["unattributed", "known"]
    assert "cannot be known" in dc.loc["unattributed", "note"]
    assert dc.loc["customer_revenue", "known"]


def _unattributed_raw(engine, year, state):
    return read_sql(
        engine,
        """
        SELECT COUNT(total_fuel_cost)::int AS priced_deliveries,
               SUM(fuel_received_units * fuel_mmbtu_per_unit)::float8 AS mmbtu,
               COALESCE(SUM(fuel_received_units * fuel_mmbtu_per_unit)
                        FILTER (WHERE total_fuel_cost IS NULL), 0)::float8 AS unpriced_mmbtu
        FROM fuel_receipt
        WHERE LOWER(supplier_name) = :various
          AND EXTRACT(YEAR FROM report_date) = :year AND state = :state
        """,
        {"various": VARIOUS, "year": year, "state": state},
    ).iloc[0]


def test_ac41_unattributed_spend_cannot_be_known_when_nothing_is_priced(engine):
    want = _unattributed_raw(engine, 2025, "FL")
    assert want["priced_deliveries"] == 0 and want["mmbtu"] > 0
    row = _lines(engine, 2025, "FL").loc["unattributed"]
    assert row["known"]  # the share of energy is still known
    assert row["mmbtu"] == pytest.approx(want["mmbtu"])
    assert pd.isna(row["amount"])
    assert "spend cannot be known" in row["note"]


def test_ac41_unattributed_line_says_how_much_energy_has_no_cost(engine):
    want = _unattributed_raw(engine, 2024, "FL")
    assert 0 < want["unpriced_mmbtu"] < want["mmbtu"]
    row = _lines(engine, 2024, "FL").loc["unattributed"]
    assert row["unpriced_mmbtu"] == pytest.approx(want["unpriced_mmbtu"])
    assert row["amount"] > 0 and row["note"] == ""
