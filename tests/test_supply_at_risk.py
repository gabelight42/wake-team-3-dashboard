"""Issue #21: supply at risk if the largest supplier fails (M9).

The reconciliation test rebuilds every figure in pandas from raw
`fuel_receipt` rows per plant and supplier spelling, rather than reusing the
dashboard's SQL. Acceptance tests are named after AC-22 and AC-23. The
sentence that AC-23 needs on the page (excludes Unattributed, exposure only)
is checked by the screen task; here we check its numbers.
"""

import re

import pandas as pd
import pytest

from dashboard import metrics

UNATTRIBUTED = "various (natural gas spot purchases only)"
FUELS = ("coal", "natural_gas", "petroleum", "petroleum_coke")


def _tidy(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", name.lower())


def _raw(engine, year, state=None, fuel=None) -> pd.DataFrame:
    """Named energy and spend per fuel, plant and raw supplier spelling."""
    d = metrics.read_sql(
        engine,
        """
        SELECT fuel_group_code AS fuel, plant_id, supplier_name,
               SUM(fuel_received_units * fuel_mmbtu_per_unit)::float8 AS mmbtu,
               COALESCE(SUM(total_fuel_cost), 0)::float8 AS spend
        FROM fuel_receipt
        WHERE EXTRACT(YEAR FROM report_date) = :y
          AND (CAST(:state AS text) IS NULL OR state = :state)
          AND (CAST(:fuel AS text) IS NULL OR fuel_group_code = :fuel)
          AND fuel_group_code IS NOT NULL
        GROUP BY 1, 2, 3
        """,
        {"y": year, "state": state, "fuel": fuel},
    )
    d = d[d["supplier_name"].notna()
          & (d["supplier_name"].str.lower() != UNATTRIBUTED)].copy()
    d["key"] = d["supplier_name"].map(_tidy)
    return d


def _largest(raw: pd.DataFrame) -> pd.DataFrame:
    """Per fuel: the named supplier with the most energy, its energy and spend."""
    g = raw.groupby(["fuel", "key"])[["mmbtu", "spend"]].sum().reset_index()
    g = g.sort_values(["fuel", "mmbtu", "key"], ascending=[True, False, True])
    return g.groupby("fuel").head(1).set_index("fuel")


def _plants(raw: pd.DataFrame) -> pd.DataFrame:
    """Per plant × fuel: largest named supplier's share of named energy."""
    g = raw.groupby(["fuel", "plant_id", "key"])["mmbtu"].sum()
    out = g.groupby(level=[0, 1]).agg(["max", "sum"])
    out.columns = ["supplier_mmbtu", "named_mmbtu"]
    out = out[out["named_mmbtu"] > 0]
    out["over_half"] = out["supplier_mmbtu"] / out["named_mmbtu"] > 0.5
    return out


@pytest.mark.parametrize("state,fuel", [(None, None), ("TX", None), (None, "coal")])
def test_supply_at_risk_reconciles_to_independent_sql(engine, state, fuel):
    raw = _raw(engine, 2024, state, fuel)

    # Bad-year test: same fuels, and each fuel's top supplier has the same energy and spend.
    want = _largest(raw)
    got = metrics.supply_at_risk(engine, 2024, state, fuel).set_index("fuel")
    assert set(got.index) == set(want.index)
    for f in want.index:
        assert _tidy(got.loc[f, "supplier"]) == want.loc[f, "key"]
        assert float(got.loc[f, "mmbtu"]) == pytest.approx(want.loc[f, "mmbtu"], rel=1e-9)
        assert float(got.loc[f, "spend"]) == pytest.approx(want.loc[f, "spend"], rel=1e-9)

    # Plant dependence: same plants, same shares, same over-half flags.
    want_p = _plants(raw)
    got_p = metrics.single_supplier_plants(engine, 2024, state, fuel).set_index(["fuel", "plant_id"])
    assert set(got_p.index) == set(want_p.index)
    got_p = got_p.loc[want_p.index]
    assert got_p["supplier_mmbtu"].tolist() == pytest.approx(want_p["supplier_mmbtu"].tolist(), rel=1e-9)
    assert got_p["named_mmbtu"].tolist() == pytest.approx(want_p["named_mmbtu"].tolist(), rel=1e-9)
    assert got_p["over_half"].astype(bool).tolist() == want_p["over_half"].tolist()


def test_ac22_largest_supplier_per_fuel_and_exposure_2024(engine):
    r = metrics.supply_at_risk(engine, 2024).set_index("fuel")
    got = {f: (r.loc[f, "supplier"],
               round(float(r.loc[f, "mmbtu"]) / 1e6),
               round(float(r.loc[f, "spend"]) / 1e6))
           for f in FUELS}
    assert got == {
        "coal": ("Peabody Coal Sales", 988, 1982),
        "natural_gas": ("Calpine Energy", 577, 1213),
        "petroleum": ("Tesoro", 13, 6),
        "petroleum_coke": ("Koch Carbon", 21, 63),
    }


def test_ac23_plants_dependent_on_one_supplier_2024(engine):
    p = metrics.single_supplier_plants(engine, 2024)
    counts = p.groupby("fuel")["over_half"].agg(["sum", "count"])
    got = {f: (int(counts.loc[f, "sum"]), int(counts.loc[f, "count"])) for f in FUELS}
    assert got == {
        "coal": (152, 200),
        "natural_gas": (640, 731),
        "petroleum": (250, 257),
        "petroleum_coke": (4, 4),
    }
    # Unattributed is never named as a plant's supplier.
    assert not p["supplier"].str.lower().isin([UNATTRIBUTED, "unattributed spot gas"]).any()
