"""Issue #32, review finding 2: the single-supplier count, added up in SQL.

metrics.single_supplier_by_fuel gives, per fuel, the plants where one named
supplier delivers more than half of that plant's named energy (over_half),
out of all plants with named energy (pairs). It feeds Screen 3's tile and
bad-year table. Here it must equal a count rebuilt in pandas from raw
deliveries (test_supply_at_risk's independent helpers), under three filters.
"""

import pytest

from dashboard import metrics
from test_supply_at_risk import _plants, _raw


@pytest.mark.parametrize("year,state,fuel", [(2024, None, None), (2024, "TX", None),
                                             (2015, None, "coal")])
def test_single_supplier_by_fuel_reconciles_to_independent_count(engine, year, state, fuel):
    want = _plants(_raw(engine, year, state, fuel)).groupby(level="fuel")["over_half"].agg(
        ["sum", "size"])
    got = metrics.single_supplier_by_fuel(engine, year, state, fuel).set_index("fuel")
    assert set(got.index) == set(want.index)
    for f in want.index:
        assert int(got.loc[f, "over_half"]) == int(want.loc[f, "sum"]), f
        assert int(got.loc[f, "pairs"]) == int(want.loc[f, "size"]), f


def test_single_supplier_by_fuel_2024_matches_ac23(engine):
    """AC-23's figures: coal 152 of 200, gas 640 of 731, petroleum 250 of 257, coke 4 of 4."""
    got = metrics.single_supplier_by_fuel(engine, 2024).set_index("fuel")
    assert {f: (int(r.over_half), int(r.pairs)) for f, r in got.iterrows()} == {
        "coal": (152, 200), "natural_gas": (640, 731),
        "petroleum": (250, 257), "petroleum_coke": (4, 4)}
