"""Issue #29: same months, same plants (M20), the data layer.

Expected values are the acceptance criteria in spec.md (AC-43, AC-44).
"""

import pytest

from conftest import scalar
from dashboard.metrics import read_sql, same_months_left_out, same_months_plants, same_months_tiles

B = 1e9  # billions


# Independent route: explicit date ranges (1 January up to, not including,
# 1 December) and plant sets built with INTERSECT / EXCEPT.
def _window(year_param):
    return f"""
        report_date >= make_date(:{year_param}, 1, 1)
        AND report_date < make_date(:{year_param}, 12, 1)
        AND (CAST(:state AS text) IS NULL OR state = :state)
        AND (CAST(:fuel AS text) IS NULL OR fuel_group_code = :fuel)
    """


def _plants(year_param):
    return f"SELECT plant_id FROM fuel_receipt WHERE {_window(year_param)}"


BOTH = f"{_plants('base_year')} INTERSECT {_plants('year')}"
LEFT_OUT = f"{_plants('base_year')} EXCEPT {_plants('year')}"
NEW = f"{_plants('year')} EXCEPT {_plants('base_year')}"


def _count(engine, plant_set, p):
    return int(scalar(engine, f"SELECT COUNT(*) FROM ({plant_set}) AS s", p))


def _totals(engine, year_param, p, plant_set=None):
    """spend, energy and priced energy for one year's window."""
    where = _window(year_param)
    if plant_set:
        where += f" AND plant_id IN ({plant_set})"
    spend = scalar(engine, f"SELECT SUM(total_fuel_cost) FROM fuel_receipt WHERE {where}", p)
    energy = "SELECT COALESCE(SUM(fuel_received_units * fuel_mmbtu_per_unit), 0) FROM fuel_receipt"
    priced = scalar(engine, f"{energy} WHERE total_fuel_cost IS NOT NULL AND {where}", p)
    unpriced = scalar(engine, f"{energy} WHERE total_fuel_cost IS NULL AND {where}", p)
    return float(spend), float(priced) + float(unpriced), float(priced)


@pytest.mark.parametrize("state, fuel", [(None, None), ("TX", None), (None, "coal")])
def test_same_months_same_plants_reconciles_to_independent_sql(engine, state, fuel):
    p = {"year": 2025, "base_year": 2024, "state": state, "fuel": fuel}
    args = {"year": 2025, "base_year": 2024, "state": state, "fuel": fuel}

    # Tiles, switch on and off.
    for same_plants, plant_set in ((True, BOTH), (False, None)):
        tiles = same_months_tiles(engine, same_plants=same_plants, **args).iloc[0]
        old = _totals(engine, "base_year", p, plant_set)
        new = _totals(engine, "year", p, plant_set)
        for prefix, year_param, (spend, mmbtu, priced) in (("base_", "base_year", old), ("", "year", new)):
            if plant_set:
                plants = _count(engine, plant_set, p)
            else:
                plants = int(scalar(engine, f"SELECT COUNT(DISTINCT plant_id) FROM fuel_receipt WHERE {_window(year_param)}", p))
            assert int(tiles[f"{prefix}plants"]) == plants
            assert round(float(tiles[f"{prefix}spend"]), 2) == round(spend, 2)
            assert round(float(tiles[f"{prefix}mmbtu"])) == round(mmbtu)
            assert round(float(tiles[f"{prefix}cost_per_mmbtu"]), 6) == round(spend / priced, 6)
        assert round(float(tiles["spend_change"]), 9) == round(new[0] / old[0] - 1, 9)
        assert round(float(tiles["mmbtu_change"]), 9) == round(new[1] / old[1] - 1, 9)
        assert round(float(tiles["cost_change"]), 9) == round((new[0] / new[2]) / (old[0] / old[2]) - 1, 9)

    # Plant list: who is in each group, and the amounts beside them.
    listed = same_months_plants(engine, **args)
    assert listed["plant_id"].is_unique
    by_status = listed["status"].value_counts()
    for status, plant_set in (("included", BOTH), ("not_yet_reported", LEFT_OUT), ("new", NEW)):
        assert int(by_status.get(status, 0)) == _count(engine, plant_set, p), status
    for prefix, year_param in (("base_", "base_year"), ("", "year")):
        spend, mmbtu, _ = _totals(engine, year_param, p)
        assert round(float(listed[f"{prefix}spend"].sum()), 2) == round(spend, 2)
        assert round(float(listed[f"{prefix}mmbtu"].sum())) == round(mmbtu)

    # Left-out summary.
    left = same_months_left_out(engine, **args).iloc[0]
    left_spend, left_mmbtu, _ = _totals(engine, "base_year", p, LEFT_OUT)
    all_mmbtu = _totals(engine, "base_year", p)[1]
    assert int(left["left_out_plants"]) == _count(engine, LEFT_OUT, p)
    assert int(left["new_plants"]) == _count(engine, NEW, p)
    assert round(float(left["left_out_spend"]), 2) == round(left_spend, 2)
    assert round(float(left["left_out_energy_share"]), 9) == round(left_mmbtu / all_mmbtu, 9)


def test_ac43_same_plants_on_and_off_2025_vs_2024(engine):
    on = same_months_tiles(engine, year=2025, base_year=2024).iloc[0]
    assert int(on["base_plants"]) == int(on["plants"]) == 704
    assert round(float(on["base_spend"]) / B, 2) == 45.29
    assert round(float(on["spend"]) / B, 2) == 56.37
    assert round(float(on["spend_change"]) * 100, 1) == 24.5
    assert round(float(on["base_mmbtu"]) / B, 3) == 17.975
    assert round(float(on["mmbtu"]) / B, 3) == 18.031
    assert round(float(on["mmbtu_change"]) * 100, 1) == 0.3
    assert round(float(on["base_cost_per_mmbtu"]), 3) == 2.630
    assert round(float(on["cost_per_mmbtu"]), 3) == 3.295
    assert round(float(on["cost_change"]) * 100, 1) == 25.3
    assert on["note"] == ""

    off = same_months_tiles(engine, year=2025, base_year=2024, same_plants=False).iloc[0]
    assert round(float(off["base_spend"]) / B, 2) == 48.45
    assert round(float(off["spend"]) / B, 2) == 56.38
    assert off["note"] == "plants differ between years"


def test_ac44_plant_list_shows_left_out_and_new_plants(engine):
    listed = same_months_plants(engine, year=2025, base_year=2024)
    missing = listed[listed["status"] == "not_yet_reported"]
    assert len(missing) == 249
    assert int((listed["status"] == "new").sum()) == 3
    assert round(float(missing["base_spend"].sum()) / B, 2) == 3.17

    left = same_months_left_out(engine, year=2025, base_year=2024).iloc[0]
    assert int(left["left_out_plants"]) == 249
    assert round(float(left["left_out_energy_share"]) * 100, 1) == 6.4
    assert round(float(left["left_out_spend"]) / B, 2) == 3.17
    assert int(left["new_plants"]) == 3


# --- Review fixes on pull request #53 ---------------------------------------


@pytest.mark.parametrize("state, fuel", [(None, None), ("TX", None), (None, "coal")])
def test_same_months_unpriced_energy_reconciles_to_independent_sql(engine, state, fuel):
    """G4: the tiles say how much energy has no cost reported."""
    p = {"year": 2025, "base_year": 2024, "state": state, "fuel": fuel}
    for same_plants, plant_set in ((True, BOTH), (False, None)):
        tiles = same_months_tiles(engine, same_plants=same_plants, **p).iloc[0]
        for prefix, year_param in (("base_", "base_year"), ("", "year")):
            _, mmbtu, priced = _totals(engine, year_param, p, plant_set)
            assert round(float(tiles[f"{prefix}unpriced_mmbtu"])) == round(mmbtu - priced)
            assert round(float(tiles[f"{prefix}unpriced_share"]), 9) == round((mmbtu - priced) / mmbtu, 9)


def _per_plant(year_param, prefix):
    """One year's figures for each plant, by explicit date range."""
    inside = (f"report_date >= make_date(:{year_param}, 1, 1) "
              f"AND report_date < make_date(:{year_param}, 12, 1)")
    energy = "fuel_received_units * fuel_mmbtu_per_unit"
    return f"""
        COUNT(*) FILTER (WHERE {inside}) AS {prefix}deliveries,
        CASE WHEN COUNT(*) FILTER (WHERE {inside}) = 0 THEN 0
             ELSE SUM(total_fuel_cost) FILTER (WHERE {inside}) END AS {prefix}spend,
        COALESCE(SUM({energy}) FILTER (WHERE {inside}), 0) AS {prefix}mmbtu,
        COALESCE(SUM({energy}) FILTER (WHERE {inside} AND total_fuel_cost IS NULL), 0)
            AS {prefix}unpriced_mmbtu,
        SUM(total_fuel_cost) FILTER (WHERE {inside})
            / NULLIF(SUM({energy}) FILTER (WHERE {inside} AND total_fuel_cost IS NOT NULL), 0)
            AS {prefix}cost_per_mmbtu
    """


@pytest.mark.parametrize("state, fuel", [(None, None), ("TX", None), (None, "coal")])
def test_same_months_plant_list_reconciles_plant_by_plant(engine, state, fuel):
    """Each plant's name, state, status and figures; no cost reported is blank, not $0."""
    p = {"year": 2025, "base_year": 2024, "state": state, "fuel": fuel}
    sql = f"""
        SELECT plant_id,
               (SELECT plant_name FROM plant WHERE plant.plant_id = r.plant_id) AS plant_name,
               MIN(state) AS state,
               {_per_plant('base_year', 'base_')},
               {_per_plant('year', '')}
        FROM fuel_receipt AS r
        WHERE ({_window('base_year')}) OR ({_window('year')})
        GROUP BY plant_id
    """
    expected = read_sql(engine, sql, p).set_index("plant_id").sort_index()
    listed = same_months_plants(engine, **p).set_index("plant_id").sort_index()
    assert list(listed.index) == list(expected.index)

    status = [
        "included" if b and n else "not_yet_reported" if b else "new"
        for b, n in zip(expected["base_deliveries"], expected["deliveries"])
    ]
    assert list(listed["status"]) == status
    for column in ("plant_name", "state"):
        assert list(listed[column]) == list(expected[column]), column
    for prefix in ("base_", ""):
        for name, places in (("spend", 2), ("mmbtu", 0), ("unpriced_mmbtu", 0), ("cost_per_mmbtu", 6)):
            column = prefix + name
            got = listed[column].astype(float)
            want = expected[column].astype(float)
            assert list(got.isna()) == list(want.isna()), column
            assert list(got.dropna().round(places)) == pytest.approx(
                list(want.dropna().round(places)), abs=10 ** -places
            ), column
