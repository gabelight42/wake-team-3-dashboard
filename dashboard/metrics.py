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


def contract_vs_spot(engine: sqlalchemy.Engine, start_year: int, end_year: int,
                     state: str | None = None) -> pd.DataFrame:
    """M3 by contract kind: cost per MMBtu on contract, spot and tolling, by fuel and year.

    Contract = codes C and NC, spot = S, tolling = T, anything else 'unknown'.
    Columns: year, fuel, kind, price, priced_mmbtu, deliveries (all),
    priced_deliveries. Price is empty when a group has no priced energy.
    """
    return read_sql(
        engine,
        """
        SELECT EXTRACT(YEAR FROM report_date)::int AS year,
               fuel_group_code AS fuel,
               CASE WHEN contract_type_code IN ('C', 'NC') THEN 'contract'
                    WHEN contract_type_code = 'S' THEN 'spot'
                    WHEN contract_type_code = 'T' THEN 'tolling'
                    ELSE 'unknown' END AS kind,
               (SUM(total_fuel_cost) / NULLIF(SUM(CASE WHEN total_fuel_cost IS NOT NULL
                    THEN fuel_received_units * fuel_mmbtu_per_unit END), 0))::float8 AS price,
               COALESCE(SUM(CASE WHEN total_fuel_cost IS NOT NULL
                    THEN fuel_received_units * fuel_mmbtu_per_unit END), 0)::float8 AS priced_mmbtu,
               COUNT(*)::int AS deliveries,
               COUNT(total_fuel_cost)::int AS priced_deliveries
        FROM fuel_receipt
        WHERE EXTRACT(YEAR FROM report_date) BETWEEN :a AND :b
          AND fuel_group_code IS NOT NULL
          AND (CAST(:state AS text) IS NULL OR state = :state)
        GROUP BY 1, 2, 3
        ORDER BY 1, 2, 3
        """,
        {"a": start_year, "b": end_year, "state": state},
    )


def tolling_unpriced_share(engine: sqlalchemy.Engine, start_year: int, end_year: int,
                           state: str | None = None) -> pd.DataFrame:
    """One row: tolling deliveries, how many have no cost, and that share (0-1)."""
    return read_sql(
        engine,
        """
        SELECT COUNT(*)::int AS tolling_deliveries,
               (COUNT(*) - COUNT(total_fuel_cost))::int AS unpriced_deliveries,
               ((COUNT(*) - COUNT(total_fuel_cost))::float8 / NULLIF(COUNT(*), 0)) AS share
        FROM fuel_receipt
        WHERE EXTRACT(YEAR FROM report_date) BETWEEN :a AND :b
          AND fuel_group_code IS NOT NULL AND contract_type_code = 'T'
          AND (CAST(:state AS text) IS NULL OR state = :state)
        """,
        {"a": start_year, "b": end_year, "state": state},
    )
