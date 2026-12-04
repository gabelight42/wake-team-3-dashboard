"""Shared test setup: one database connection for the whole test run.

Tests that need the database ask for the `engine` fixture. When
.streamlit/secrets.toml does not exist yet, those tests are skipped with a
note saying so, and the offline tests still run.
"""

from pathlib import Path

import pytest
from sqlalchemy import text

from dashboard import db

SECRETS = Path(__file__).resolve().parent.parent / ".streamlit" / "secrets.toml"


@pytest.fixture(autouse=True)
def fresh_streamlit_state():
    """Each test starts with Streamlit's secrets and caches cleared.

    Streamlit reads secrets.toml once per process and keeps cached results,
    so a test that runs the app with dummy secrets (test_db_settings.py,
    test_unreachable.py) would otherwise leak them into every later app test.
    """
    import streamlit as st

    def reset():
        st.cache_data.clear()
        st.cache_resource.clear()
        st.secrets._reset()  # re-read secrets.toml from the current folder

    reset()
    yield
    reset()


@pytest.fixture(scope="session")
def engine():
    if not SECRETS.is_file():
        pytest.skip(
            "No .streamlit/secrets.toml yet: copy secrets.toml.example and fill it in"
        )
    eng = db.engine_from_secrets(SECRETS)
    yield eng
    eng.dispose()


def scalar(engine, sql: str, params: dict | None = None):
    """The single value an independent SQL query returns."""
    with engine.connect() as conn:
        return conn.execute(text(sql), params or {}).scalar_one()
