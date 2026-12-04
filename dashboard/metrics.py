"""The data layer: one function for each figure the dashboard shows.

Each function takes the database engine and returns a small DataFrame. The
heavy work (joining, filtering, adding up) happens in SQL on the server, so
only the finished numbers travel to the app. Queries on the course server
stop after 30 seconds; aggregating in SQL keeps them well under that.

The screens in streamlit_app.py call these functions; the tests in tests/
call the same functions and check their answers against the database.

Add one function here for each figure your spec defines.
"""

import pandas as pd
import sqlalchemy
from sqlalchemy import text


def read_sql(engine: sqlalchemy.Engine, sql: str, params: dict | None = None) -> pd.DataFrame:
    """Run one read-only query and hand back the rows.

    Values from filters go in `params` (written `:name` in the SQL), never
    pasted into the SQL text.
    """
    with engine.connect() as conn:
        return pd.read_sql(text(sql), conn, params=params)


def about(engine: sqlalchemy.Engine) -> pd.DataFrame:
    """What this database is, in one row. Every course database has it."""
    return read_sql(engine, "SELECT display_name, description, granularity FROM meta.about")



# --- Screen 1: Where the money goes (Issue #15) ---------------------------
# Filters: `year` is the calendar year of `report_date`; `state` is a
# two-letter code; `fuel` is a `fuel_group_code` ("natural_gas", "coal",
# "petroleum", "petroleum_coke"). None means "all".

# Energy in one delivery (MMBtu): physical units × heat content per unit.
MMBTU = "fuel_received_units * fuel_mmbtu_per_unit"

# The year / state / fuel filters; a filter left as None matches every row.
FILTERS = """
    (CAST(:year AS integer) IS NULL OR EXTRACT(YEAR FROM report_date) = :year)
    AND (CAST(:state AS text) IS NULL OR state = :state)
    AND (CAST(:fuel AS text) IS NULL OR fuel_group_code = :fuel)
"""


def _filter_params(year, state, fuel) -> dict:
    return {"year": year, "state": state, "fuel": fuel}


def spend_tiles(
    engine: sqlalchemy.Engine,
    year: int | None = None,
    state: str | None = None,
    fuel: str | None = None,
) -> pd.DataFrame:
    """M1–M3 and the unpriced-energy note (G4), as one row.

    Columns: spend ($, M1, priced deliveries), mmbtu (M2, all deliveries),
    priced_mmbtu (MMBtu of priced deliveries), cost_per_mmbtu (M3 =
    spend ÷ priced_mmbtu), unpriced_mmbtu (MMBtu with no cost reported) and
    unpriced_share (unpriced_mmbtu ÷ mmbtu, a fraction).
    """
    sql = f"""
        WITH totals AS (
            SELECT
                SUM(total_fuel_cost) AS spend,
                SUM({MMBTU}) AS mmbtu,
                SUM(CASE WHEN total_fuel_cost IS NOT NULL THEN {MMBTU} END) AS priced_mmbtu,
                COALESCE(SUM(CASE WHEN total_fuel_cost IS NULL THEN {MMBTU} END), 0) AS unpriced_mmbtu
            FROM fuel_receipt
            WHERE {FILTERS}
        )
        SELECT spend, mmbtu, priced_mmbtu,
               spend / NULLIF(priced_mmbtu, 0) AS cost_per_mmbtu,
               unpriced_mmbtu,
               unpriced_mmbtu / NULLIF(mmbtu, 0) AS unpriced_share
        FROM totals
    """
    return read_sql(engine, sql, _filter_params(year, state, fuel))


def spend_by_fuel(
    engine: sqlalchemy.Engine,
    year: int | None = None,
    state: str | None = None,
    fuel: str | None = None,
) -> pd.DataFrame:
    """M11 at fuel level: one row per fuel, largest spend first.

    Columns: fuel (`fuel_group_code`), spend ($, M1), spend_share (fraction
    of total M1), mmbtu (M2) and energy_share (fraction of total M2).
    Deliveries with no fuel group form their own "unclassified" row, so the
    fuel amounts add up to the spend tile (one of them, KS 2022-09-01, has
    a cost of $1.06M).
    """
    sql = f"""
        WITH by_fuel AS (
            SELECT COALESCE(fuel_group_code, 'unclassified') AS fuel,
                   SUM(total_fuel_cost) AS spend,
                   SUM({MMBTU}) AS mmbtu
            FROM fuel_receipt
            WHERE {FILTERS}
            GROUP BY 1
        )
        SELECT fuel,
               spend,
               spend / NULLIF(SUM(spend) OVER (), 0) AS spend_share,
               mmbtu,
               mmbtu / NULLIF(SUM(mmbtu) OVER (), 0) AS energy_share
        FROM by_fuel
        ORDER BY spend DESC NULLS LAST, fuel
    """
    return read_sql(engine, sql, _filter_params(year, state, fuel))
