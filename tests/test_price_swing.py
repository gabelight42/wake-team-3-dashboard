"""Issue #24: price swing, spot vs. contract (M6).

The reconciliation test rebuilds the swing in pandas from raw sums per
contract code and year. The acceptance test is named after AC-31.
"""

import pandas as pd
import pytest

from dashboard import metrics
from dashboard.metrics import read_sql

KIND = {"C": "contract", "NC": "contract", "S": "spot"}


def _independent_swing(engine, a, b, state=None):
    raw = read_sql(
        engine,
        """
        SELECT EXTRACT(YEAR FROM report_date)::int AS year, fuel_group_code AS fuel,
               contract_type_code AS code, SUM(total_fuel_cost)::float8 AS cost,
               SUM(fuel_received_units * fuel_mmbtu_per_unit)::float8 AS mmbtu
        FROM fuel_receipt
        WHERE EXTRACT(YEAR FROM report_date) BETWEEN :a AND :b
          AND total_fuel_cost IS NOT NULL AND fuel_group_code IS NOT NULL
          AND (CAST(:state AS text) IS NULL OR state = :state)
        GROUP BY 1, 2, 3
        """,
        {"a": a, "b": b, "state": state},
    )
    raw["kind"] = raw["code"].map(KIND)
    raw = raw.dropna(subset=["kind"])
    g = raw.groupby(["fuel", "kind", "year"])[["cost", "mmbtu"]].sum()
    price = (g["cost"] / g["mmbtu"]).unstack("year").reindex(columns=range(a, b + 1))
    change = price.pct_change(axis=1, fill_method=None)
    out = pd.DataFrame({"swing": change.std(axis=1, ddof=1),
                        "changes": change.notna().sum(axis=1)})
    return out


@pytest.mark.parametrize("state", [None, "TX"])
def test_price_swing_reconciles_to_independent_sql(engine, state):
    want = _independent_swing(engine, 2015, 2024, state)
    got = metrics.price_swing(engine, 2015, 2024, state).set_index(["fuel", "kind"])
    assert sorted(got.index) == sorted(want.index)
    for key, row in want.iterrows():
        assert int(got.loc[key, "changes"]) == int(row["changes"]), key
        if pd.isna(row["swing"]):
            assert pd.isna(got.loc[key, "swing"]), key
        else:
            assert got.loc[key, "swing"] == pytest.approx(row["swing"], rel=1e-9), key


def test_ac31_spot_swings_more_than_contract_most_clearly_for_coal(engine):
    got = metrics.price_swing(engine, 2015, 2024).set_index(["fuel", "kind"])["swing"]
    expected = {  # AC-31: contract vs. spot, in %
        "coal": (6.4, 22.9),
        "natural_gas": (48.2, 51.0),
        "petroleum": (30.7, 26.4),
        "petroleum_coke": (39.5, 43.5),
    }
    for fuel, (contract, spot) in expected.items():
        assert round(100 * got[(fuel, "contract")], 1) == contract, fuel
        assert round(100 * got[(fuel, "spot")], 1) == spot, fuel
    ratio = {f: got[(f, "spot")] / got[(f, "contract")] for f in expected}
    assert max(ratio, key=ratio.get) == "coal"
