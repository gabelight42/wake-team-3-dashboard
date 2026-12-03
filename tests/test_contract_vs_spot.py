"""Issue #22: cost per MMBtu on contract, spot and tolling (M3 by contract kind).

The reconciliation test rebuilds the figures in pandas from raw sums per
contract code. Acceptance tests are named after AC-25 to AC-27.
"""

import pandas as pd
import pytest

from dashboard import metrics
from dashboard.metrics import read_sql

KIND = {"C": "contract", "NC": "contract", "S": "spot", "T": "tolling"}


def _raw(engine, a, b, state=None):
    d = read_sql(
        engine,
        """
        SELECT EXTRACT(YEAR FROM report_date)::int AS year, fuel_group_code AS fuel,
               contract_type_code AS code, COUNT(*)::int AS deliveries,
               COUNT(total_fuel_cost)::int AS priced_deliveries,
               SUM(total_fuel_cost)::float8 AS cost,
               SUM(CASE WHEN total_fuel_cost IS NOT NULL
                        THEN fuel_received_units * fuel_mmbtu_per_unit END)::float8 AS pm
        FROM fuel_receipt
        WHERE EXTRACT(YEAR FROM report_date) BETWEEN :a AND :b
          AND fuel_group_code IS NOT NULL
          AND (CAST(:state AS text) IS NULL OR state = :state)
        GROUP BY 1, 2, 3
        """,
        {"a": a, "b": b, "state": state},
    )
    d["kind"] = d["code"].map(KIND).fillna("unknown")
    return d.groupby(["year", "fuel", "kind"])[
        ["deliveries", "priced_deliveries", "cost", "pm"]
    ].sum()


@pytest.mark.parametrize("state", [None, "TX"])
def test_contract_vs_spot_reconciles_to_independent_sql(engine, state):
    want = _raw(engine, 2015, 2024, state)
    got = metrics.contract_vs_spot(engine, 2015, 2024, state).set_index(
        ["year", "fuel", "kind"]
    )
    assert set(got.index) == set(want.index)
    for k, r in want.iterrows():
        g = got.loc[k]
        assert g["deliveries"] == r["deliveries"]
        assert g["priced_deliveries"] == r["priced_deliveries"]
        if r["pm"] and r["pm"] > 0:
            assert g["price"] == pytest.approx(r["cost"] / r["pm"])
            assert g["priced_mmbtu"] == pytest.approx(r["pm"])
        else:
            assert pd.isna(g["price"])
    unk = metrics.tolling_unpriced_share(engine, 2015, 2024, state).iloc[0]
    t = want.xs("tolling", level="kind")
    assert unk["tolling_deliveries"] == t["deliveries"].sum()
    assert unk["unpriced_deliveries"] == t["deliveries"].sum() - t["priced_deliveries"].sum()
    assert unk["share"] == pytest.approx(unk["unpriced_deliveries"] / unk["tolling_deliveries"])


def _prices(engine, a, b):
    r = metrics.contract_vs_spot(engine, a, b)
    return r.pivot_table(index=["year", "fuel"], columns="kind", values="price")


def test_ac25_contract_vs_spot_price_by_fuel_2024(engine):
    r = metrics.contract_vs_spot(engine, 2024, 2024).set_index(["fuel", "kind"])
    p = {k: round(r.loc[k, "price"], 3) for k in r.index}
    assert p[("coal", "contract")] == 2.486 and p[("coal", "spot")] == 2.276
    assert p[("natural_gas", "contract")] == 2.778 and p[("natural_gas", "spot")] == 2.772
    assert p[("petroleum", "contract")] == 19.681 and p[("petroleum", "spot")] == 18.510
    assert p[("petroleum_coke", "contract")] == 2.963 and p[("petroleum_coke", "spot")] == 2.359
    for f in ("coal", "natural_gas", "petroleum", "petroleum_coke"):
        assert p[(f, "contract")] > p[(f, "spot")]
    assert round(p[("natural_gas", "contract")] - p[("natural_gas", "spot")], 3) < 0.01
    assert p[("natural_gas", "tolling")] == 2.697
    assert p[("coal", "tolling")] == 3.622 and p[("petroleum", "tolling")] == 21.984
    assert int(r.loc[("coal", "tolling"), "deliveries"]) == 11
    assert int(r.loc[("petroleum", "tolling"), "deliveries"]) == 53


def test_ac26_years_contract_was_cheaper_than_spot_2015_to_2024(engine):
    w = _prices(engine, 2015, 2024)
    cheaper = (w["contract"] < w["spot"]).groupby("fuel").sum().to_dict()
    assert cheaper == {"coal": 5, "natural_gas": 2, "petroleum": 1, "petroleum_coke": 9}
    gas = w.xs("natural_gas", level="fuel")
    assert len(gas) == 10
    assert int(((gas["tolling"] < gas["contract"]) & (gas["tolling"] < gas["spot"])).sum()) == 8


def test_ac27_tolling_is_third_group_and_unlabelled_is_unknown(engine):
    r = metrics.contract_vs_spot(engine, 2015, 2024)
    assert {"contract", "spot", "tolling"} <= set(r["kind"])
    assert "unknown" in set(r["kind"])  # unlabelled deliveries on their own line
    assert set(r["kind"]) <= {"contract", "spot", "tolling", "unknown"}
    t = metrics.tolling_unpriced_share(engine, 2015, 2024).iloc[0]
    assert round(t["share"] * 100, 1) == 25.5
