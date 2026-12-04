"""Issue #19: supplier share, top 5 and Unattributed (M7).

The reconciliation test rebuilds each figure in pandas from raw
`fuel_receipt` energy per supplier spelling, rather than in SQL. Acceptance
tests are named after AC-17, AC-18, AC-19 and AC-24.
"""

import re

import pandas as pd
import pytest

from conftest import scalar
from dashboard import metrics

UNATTRIBUTED = "various (natural gas spot purchases only)"
FUELS = ("coal", "natural_gas", "petroleum", "petroleum_coke")


def _tidy(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", name.lower())


def _raw(engine, year, state=None, fuel=None) -> pd.DataFrame:
    """Energy per fuel and raw supplier spelling, straight from the table."""
    return metrics.read_sql(
        engine,
        """
        SELECT fuel_group_code AS fuel, supplier_name,
               SUM(fuel_received_units * fuel_mmbtu_per_unit)::float8 AS mmbtu
        FROM fuel_receipt
        WHERE EXTRACT(YEAR FROM report_date) = :y
          AND (CAST(:state AS text) IS NULL OR state = :state)
          AND (CAST(:fuel AS text) IS NULL OR fuel_group_code = :fuel)
        GROUP BY 1, 2
        """,
        {"y": year, "state": state, "fuel": fuel},
    )


def _named(raw: pd.DataFrame) -> pd.DataFrame:
    d = raw[raw["supplier_name"].notna()
            & (raw["supplier_name"].str.lower() != UNATTRIBUTED)].copy()
    d["key"] = d["supplier_name"].map(_tidy)
    return d


def _total_energy(engine, year, state=None, fuel=None) -> float:
    return float(scalar(
        engine,
        """
        SELECT SUM(fuel_received_units * fuel_mmbtu_per_unit)
        FROM fuel_receipt
        WHERE EXTRACT(YEAR FROM report_date) = :y
          AND (CAST(:state AS text) IS NULL OR state = :state)
          AND (CAST(:fuel AS text) IS NULL OR fuel_group_code = :fuel)
        """,
        {"y": year, "state": state, "fuel": fuel},
    ))


@pytest.mark.parametrize("state,fuel", [(None, None), ("TX", None), (None, "coal")])
def test_supplier_share_reconciles_to_independent_sql(engine, state, fuel):
    raw = _raw(engine, 2024, state, fuel)
    named = _named(raw)

    # Ranking: same suppliers, same energy, same shares, in order.
    by_key = named.groupby("key")["mmbtu"].sum().sort_values(ascending=False)
    got = metrics.supplier_share(engine, 2024, state, fuel)
    assert len(got) == len(by_key)
    assert list(got["rank"]) == list(range(1, len(got) + 1))
    assert got["mmbtu"].tolist() == pytest.approx(by_key.tolist(), rel=1e-9)
    assert got["share"].tolist() == pytest.approx((by_key / by_key.sum()).tolist(), rel=1e-9)

    # Unattributed line: its energy plus named energy is all energy.
    u = metrics.unattributed_energy(engine, 2024, state, fuel).iloc[0]
    want_u = raw.loc[raw["supplier_name"].str.lower() == UNATTRIBUTED, "mmbtu"].sum()
    total = _total_energy(engine, 2024, state, fuel)
    assert float(u["unattributed_mmbtu"]) == pytest.approx(want_u, rel=1e-9)
    assert float(u["named_mmbtu"]) == pytest.approx(by_key.sum(), rel=1e-9)
    assert float(u["total_mmbtu"]) == pytest.approx(total, rel=1e-9)

    # Top-5 by fuel: the five largest of each fuel's named shares.
    if fuel is None:
        g = named.groupby(["fuel", "key"])["mmbtu"].sum()
        want = {f: (x.nlargest(5).sum() / x.sum(), len(x)) for f, x in g.groupby(level=0)}
        by_fuel = metrics.top5_share_by_fuel(engine, 2024, state).set_index("fuel")
        assert set(by_fuel.index) == set(want)
        for f, (share, n) in want.items():
            assert by_fuel.loc[f, "top5_share"] == pytest.approx(share, rel=1e-9)
            assert by_fuel.loc[f, "n_suppliers"] == n


def test_ac17_unattributed_on_its_own_line(engine):
    u = metrics.unattributed_energy(engine, 2024).iloc[0]
    assert u["label"] == "Unattributed spot gas"
    assert round(float(u["unattributed_share"]) * 100, 1) == 9.3
    assert round(float(u["total_mmbtu"]) / 1e9, 3) == 20.891
    assert round(float(u["named_mmbtu"]) / 1e9, 3) == 18.951

    ranking = metrics.supplier_share(engine, 2024)
    assert round(float(ranking["mmbtu"].sum()) / 1e9, 3) == 18.951
    assert not ranking["supplier"].str.lower().isin([UNATTRIBUTED, "unattributed spot gas"]).any()


def test_ac18_top_five_named_suppliers_2024(engine):
    top = metrics.supplier_share(engine, 2024).head(5)
    got = [(r.supplier, round(r.share * 100, 2)) for r in top.itertuples()]
    assert got == [
        ("Peabody Coal Sales", 5.22),
        ("Calpine Energy", 3.04),
        ("Alliance Coal", 2.73),
        ("Florida Gas", 2.66),
        ("Kinder Morgan", 2.39),
    ]
    assert round(float(top["share"].sum()) * 100, 2) == 16.05


def test_ac19_top5_share_by_fuel_2024(engine):
    r = metrics.top5_share_by_fuel(engine, 2024).set_index("fuel")
    got = {f: round(float(r.loc[f, "top5_share"]) * 100, 1) for f in FUELS}
    assert got == {"coal": 37.5, "natural_gas": 17.8, "petroleum": 54.1,
                   "petroleum_coke": 100.0}
    assert int(r.loc["petroleum_coke", "n_suppliers"]) == 4


@pytest.mark.parametrize("state,fuel", [("TX", None), (None, "natural_gas"), ("FL", "natural_gas")])
def test_ac24_unattributed_excluded_under_any_filter(engine, state, fuel):
    ranking = metrics.supplier_share(engine, 2024, state, fuel)
    u = metrics.unattributed_energy(engine, 2024, state, fuel).iloc[0]

    # Unattributed is never ranked; the ranking's shares are of named energy only.
    assert not ranking["supplier"].str.lower().isin([UNATTRIBUTED, "unattributed spot gas"]).any()
    assert float(ranking["share"].sum()) == pytest.approx(1.0)
    assert float(ranking["mmbtu"].sum()) == pytest.approx(float(u["named_mmbtu"]), rel=1e-9)

    # It is shown on its own line, and named + Unattributed = all energy.
    assert u["label"] == "Unattributed spot gas"
    assert float(u["unattributed_mmbtu"]) > 0
    assert float(u["named_mmbtu"]) + float(u["unattributed_mmbtu"]) == pytest.approx(
        float(u["total_mmbtu"]), rel=1e-9)

    # Top-5 share and HHI both leave it out: their inputs come from named energy.
    if fuel is None:
        by_fuel = metrics.top5_share_by_fuel(engine, 2024, state)
        assert (by_fuel["top5_share"] <= 1.0).all()
        assert "natural_gas" in set(by_fuel["fuel"])
    hhi = metrics.supplier_concentration(engine, 2024, 2024, state)
    gas = hhi[hhi["fuel"] == "natural_gas"].iloc[0]
    gas_named = metrics.supplier_share(engine, 2024, state, "natural_gas")
    assert gas["n_suppliers"] == len(gas_named)
    assert gas["hhi"] == pytest.approx(float(((gas_named["share"] * 100) ** 2).sum()), rel=1e-9)
