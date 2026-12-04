"""Issue #23: same-plant contract-spot gap (M4) and estimated saving (M5).

The reconciliation test rebuilds the comparisons in pandas from raw sums per
plant and contract code. Acceptance tests are named after AC-28 to AC-30.
"""

import pandas as pd
import pytest

from dashboard import metrics
from dashboard.metrics import read_sql

KEY = ["plant_id", "fuel", "year"]


def _raw(engine, start, end, state=None, fuel=None):
    """Every comparison that passes the 10% rule, built without the dashboard's SQL."""
    d = read_sql(
        engine,
        """
        SELECT plant_id, fuel_group_code AS fuel,
               EXTRACT(YEAR FROM report_date)::int AS year,
               contract_type_code AS code,
               SUM(total_fuel_cost)::float8 AS cost,
               SUM(CASE WHEN total_fuel_cost IS NOT NULL
                        THEN fuel_received_units * fuel_mmbtu_per_unit END)::float8 AS pm
        FROM fuel_receipt
        WHERE report_date >= make_date(:a, 1, 1) AND report_date < make_date(:b + 1, 1, 1)
          AND contract_type_code IN ('C', 'NC', 'S')
          AND fuel_group_code IS NOT NULL
          AND (CAST(:state AS text) IS NULL OR state = :state)
          AND (CAST(:fuel AS text) IS NULL OR fuel_group_code = :fuel)
        GROUP BY 1, 2, 3, 4
        """,
        {"a": start, "b": end, "state": state, "fuel": fuel},
    )
    d["kind"] = d["code"].map({"C": "contract", "NC": "contract", "S": "spot"})
    s = d.groupby(KEY + ["kind"])[["cost", "pm"]].sum(min_count=1).unstack("kind")
    w = pd.DataFrame(
        {
            "contract_price": s[("cost", "contract")] / s[("pm", "contract")],
            "spot_price": s[("cost", "spot")] / s[("pm", "spot")],
            "contract_mmbtu": s[("pm", "contract")],
            "spot_mmbtu": s[("pm", "spot")],
        }
    ).dropna()
    # 10% rule: priced spot energy at least a tenth of priced contract energy.
    w = w[w["spot_mmbtu"] >= 0.10 * w["contract_mmbtu"]]
    w["gap"] = w["contract_price"] - w["spot_price"]
    w["saving"] = (w["gap"] * w["contract_mmbtu"]).where(w["gap"] > 0, 0.0)
    return w.sort_index()


@pytest.mark.parametrize(
    "start, end, state, fuel",
    [(2024, 2024, None, None), (2015, 2024, None, None),
     (2015, 2024, "TX", None), (2024, 2024, None, "coal")],
)
def test_contract_spot_gap_reconciles_to_independent_sql(engine, start, end, state, fuel):
    want = _raw(engine, start, end, state, fuel)
    got = metrics.contract_spot_gap(engine, start, end, state, fuel).set_index(KEY).sort_index()
    assert list(got.index) == list(want.index)
    for column in ("contract_price", "spot_price", "gap", "contract_mmbtu", "spot_mmbtu"):
        assert list(got[column]) == pytest.approx(list(want[column]), abs=1e-6), column
    assert list(got["saving"]) == pytest.approx(list(want["saving"]), abs=0.01)

    names = read_sql(engine, "SELECT plant_id, plant_name FROM plant").set_index("plant_id")
    ids = got.index.get_level_values("plant_id")
    assert list(got["plant_name"]) == list(names.loc[ids, "plant_name"])
    for (plant, f, year), st in got["state"].head(5).items():
        found = read_sql(
            engine,
            "SELECT DISTINCT state FROM fuel_receipt WHERE plant_id = :p",
            {"p": int(plant)},
        )
        assert st in set(found["state"])

    total = metrics.estimated_saving(engine, start, end, state, fuel).iloc[0]
    costlier = want[want["gap"] > 0]
    assert total["comparisons"] == len(want)
    assert total["costlier"] == len(costlier)
    assert total["plants"] == costlier.index.get_level_values("plant_id").nunique()
    assert total["saving"] == pytest.approx(costlier["saving"].sum(), abs=0.01)


def test_contract_spot_gap_with_no_match_is_zero_saving(engine):
    total = metrics.estimated_saving(engine, 2024, 2024, state="ZZ").iloc[0]
    assert total["comparisons"] == 0 and total["costlier"] == 0
    assert total["plants"] == 0 and total["saving"] == 0
    assert metrics.contract_spot_gap(engine, 2024, 2024, state="ZZ").empty


def test_ac28_2024_has_62_comparisons_and_31_costlier_under_10_percent_rule(engine):
    r = metrics.contract_spot_gap(engine, 2024, 2024)
    assert len(r) == 62
    assert int((r["gap"] > 0).sum()) == 31
    assert metrics.SPOT_SHARE_RULE == 0.10  # the figure the page states


def test_ac29_2024_top_five_by_dollars(engine):
    top = metrics.contract_spot_gap(engine, 2024, 2024).head(5)
    got = [
        (r.plant_name.lower(), r.state, r.fuel, round(r.contract_price, 2), round(r.spot_price, 2))
        for r in top.itertuples()
    ]
    want = [
        ("spurlock", "KY", "coal", 3.11, 2.55),
        ("cumberland", "TN", "coal", 3.34, 2.20),
        ("gaston", "AL", "coal", 6.66, 5.61),
        ("williams", "SC", "coal", 4.81, 4.06),
        ("towantic", "CT", "natural_gas", 3.92, 2.87),
    ]
    for (name, *rest), (part, *expected) in zip(got, want):
        assert part in name
        assert rest == expected


def test_ac30_estimated_saving_2024_and_2015_to_2024(engine):
    r = metrics.contract_spot_gap(engine, 2024, 2024)
    assert [round(v / 1e6, 1) for v in r["saving"].head(5)] == [35.4, 22.9, 19.8, 11.2, 10.2]
    year = metrics.estimated_saving(engine, 2024, 2024).iloc[0]
    assert round(year["saving"] / 1e6, 1) == 153.6
    assert year["plants"] == 31
    decade = metrics.estimated_saving(engine, 2015, 2024).iloc[0]
    assert round(decade["saving"] / 1e6, 1) == 2310.5
    assert decade["costlier"] == 574
