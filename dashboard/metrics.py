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



def state_fuel_ranking(engine: sqlalchemy.Engine, year: int) -> pd.DataFrame:
    """M11: every state-and-fuel combination ranked by spend (priced deliveries).

    Columns: state, fuel, spend (dollars), share (0-1 of total spend that year),
    cumulative_share (running total of share, biggest first).
    """
    return read_sql(
        engine,
        """
        WITH combo AS (
            SELECT state, fuel_group_code AS fuel, SUM(total_fuel_cost) AS spend
            FROM fuel_receipt
            WHERE EXTRACT(YEAR FROM report_date) = :year
              AND total_fuel_cost IS NOT NULL
              AND state IS NOT NULL AND fuel_group_code IS NOT NULL
            GROUP BY state, fuel_group_code
        )
        SELECT state, fuel, spend::float8 AS spend,
               (spend / SUM(spend) OVER ())::float8 AS share,
               (SUM(spend) OVER (ORDER BY spend DESC, state, fuel)
                / SUM(spend) OVER ())::float8 AS cumulative_share
        FROM combo
        ORDER BY spend DESC, state, fuel
        """,
        {"year": year},
    )


def above_going_rate(engine: sqlalchemy.Engine, year: int) -> pd.DataFrame:
    """M12: where a state pays more than the going rate for a fuel.

    One row per state-and-fuel combination whose cost per MMBtu is above the
    volume-weighted price of that fuel across all states that year.
    Columns: state, fuel, price, going_rate, priced_mmbtu, above_amount
    (dollars), biggest first. Only positive gaps count.
    """
    return read_sql(
        engine,
        """
        WITH combo AS (
            SELECT state, fuel_group_code AS fuel,
                   SUM(total_fuel_cost) AS cost,
                   SUM(fuel_received_units * fuel_mmbtu_per_unit) AS mmbtu
            FROM fuel_receipt
            WHERE EXTRACT(YEAR FROM report_date) = :year
              AND total_fuel_cost IS NOT NULL
              AND state IS NOT NULL AND fuel_group_code IS NOT NULL
            GROUP BY state, fuel_group_code
        ), rated AS (
            SELECT *, cost / NULLIF(mmbtu, 0) AS price,
                   SUM(cost) OVER (PARTITION BY fuel)
                   / NULLIF(SUM(mmbtu) OVER (PARTITION BY fuel), 0) AS going_rate
            FROM combo
        )
        SELECT state, fuel, price::float8 AS price, going_rate::float8 AS going_rate,
               mmbtu::float8 AS priced_mmbtu,
               ((price - going_rate) * mmbtu)::float8 AS above_amount
        FROM rated
        WHERE price > going_rate
        ORDER BY above_amount DESC, state, fuel
        """,
        {"year": year},
    )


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
