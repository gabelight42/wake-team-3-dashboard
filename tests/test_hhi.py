"""Issue #20: supplier concentration score, HHI (M8).

The reconciliation test rebuilds the score in pandas from raw `fuel_receipt`
energy per supplier name. Acceptance tests are named after AC-20 and AC-21.
"""

import re

import pytest

from dashboard import metrics
from dashboard.metrics import read_sql

UNATTRIBUTED = "various (natural gas spot purchases only)"


def _tidy(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", name.lower())


def _expected(engine, a, b, state=None):
    d = read_sql(
        engine,
        """
        SELECT EXTRACT(YEAR FROM report_date)::int AS year,
               fuel_group_code AS fuel, supplier_name,
               SUM(fuel_received_units * fuel_mmbtu_per_unit)::float8 AS mmbtu
        FROM fuel_receipt
        WHERE EXTRACT(YEAR FROM report_date) BETWEEN :a AND :b
          AND fuel_group_code IS NOT NULL AND supplier_name IS NOT NULL
          AND (CAST(:state AS text) IS NULL OR state = :state)
        GROUP BY 1, 2, 3
        """,
        {"a": a, "b": b, "state": state},
    )
    d = d[d["supplier_name"].str.lower() != UNATTRIBUTED].copy()
    d["key"] = d["supplier_name"].map(_tidy)
    g = d.groupby(["year", "fuel", "key"])["mmbtu"].sum().reset_index()
    rows = {}
    for (y, f), x in g.groupby(["year", "fuel"]):
        share = x["mmbtu"] / x["mmbtu"].sum() * 100
        rows[(y, f)] = ((share**2).sum(), len(x))
    return rows


@pytest.mark.parametrize("state", [None, "TX"])
def test_hhi_reconciles_to_independent_sql(engine, state):
    want = _expected(engine, 2015, 2024, state)
    got = metrics.supplier_concentration(engine, 2015, 2024, state)
    assert {(r.year, r.fuel) for r in got.itertuples()} == set(want)
    for r in got.itertuples():
        hhi, n = want[(r.year, r.fuel)]
        assert r.hhi == pytest.approx(hhi, abs=1e-6)
        assert r.n_suppliers == n
        assert 0 <= r.hhi <= 10000


def _by(engine):
    r = metrics.supplier_concentration(engine, 2015, 2024)
    return r.set_index(["year", "fuel"])


def test_ac20_concentration_score_by_fuel_2024_and_2015(engine):
    r = _by(engine)
    got = {k: round(r.loc[k, "hhi"]) for k in r.index if k[0] in (2015, 2024)}
    assert got == {
        (2024, "coal"): 443, (2024, "natural_gas"): 141,
        (2024, "petroleum"): 998, (2024, "petroleum_coke"): 6688,
        (2015, "coal"): 391, (2015, "natural_gas"): 129,
        (2015, "petroleum"): 419, (2015, "petroleum_coke"): 1149,
    }


def test_ac21_concentration_up_and_named_suppliers_down(engine):
    r = _by(engine)
    for fuel in ("coal", "natural_gas", "petroleum", "petroleum_coke"):
        assert r.loc[(2024, fuel), "hhi"] > r.loc[(2015, fuel), "hhi"]
    counts = {f: (int(r.loc[(2015, f), "n_suppliers"]), int(r.loc[(2024, f), "n_suppliers"]))
              for f in ("coal", "petroleum", "petroleum_coke")}
    assert counts == {"coal": (362, 178), "petroleum": (212, 152), "petroleum_coke": (12, 4)}
