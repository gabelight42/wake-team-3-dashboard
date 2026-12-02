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
    raise NotImplementedError("Issue #15")


def spend_by_fuel(
    engine: sqlalchemy.Engine,
    year: int | None = None,
    state: str | None = None,
    fuel: str | None = None,
) -> pd.DataFrame:
    """M11 at fuel level: one row per fuel, largest spend first.

    Columns: fuel (`fuel_group_code`), spend ($, M1), spend_share (fraction
    of total M1), mmbtu (M2) and energy_share (fraction of total M2).
    Deliveries with no fuel group are left out (they have no cost).
    """
    raise NotImplementedError("Issue #15")
