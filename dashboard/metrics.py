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



def supplier_concentration(engine: sqlalchemy.Engine, start_year: int, end_year: int,
                           state: str | None = None) -> pd.DataFrame:
    """M8: supplier concentration score (HHI) for each fuel and year.

    HHI = sum over named suppliers of (share of that fuel's named energy, in
    percent) squared, from 0 to 10,000. Supplier names are matched ignoring
    case, spacing and punctuation. "Various (natural gas spot purchases only)"
    is Unattributed and left out. Columns: year, fuel, hhi, n_suppliers.
    """
    return read_sql(
        engine,
        """
        WITH named AS (
            SELECT EXTRACT(YEAR FROM report_date)::int AS year,
                   fuel_group_code AS fuel,
                   REGEXP_REPLACE(LOWER(supplier_name), '[^a-z0-9]', '', 'g') AS supplier,
                   SUM(fuel_received_units * fuel_mmbtu_per_unit) AS mmbtu
            FROM fuel_receipt
            WHERE EXTRACT(YEAR FROM report_date) BETWEEN :a AND :b
              AND fuel_group_code IS NOT NULL AND supplier_name IS NOT NULL
              AND LOWER(supplier_name) <> 'various (natural gas spot purchases only)'
              AND (CAST(:state AS text) IS NULL OR state = :state)
            GROUP BY 1, 2, 3
        )
        , shares AS (
            SELECT year, fuel,
                   mmbtu / SUM(mmbtu) OVER (PARTITION BY year, fuel) * 100 AS pct
            FROM named
        )
        SELECT year, fuel, SUM(pct * pct)::float8 AS hhi, COUNT(*)::int AS n_suppliers
        FROM shares
        GROUP BY year, fuel
        ORDER BY year, fuel
        """,
        {"a": start_year, "b": end_year, "state": state},
    )
