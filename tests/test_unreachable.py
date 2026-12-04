"""Issue #9: a friendly message when the database cannot be reached.

A viewer of the public app should never see a stack trace. When the
connection or the first query fails, the page says so in plain words and
draws nothing else.
"""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parent.parent
SECRETS = ROOT / ".streamlit" / "secrets.toml"

FRIENDLY = "We can't reach the data right now. Try again in a minute."
TECHNICAL_WORDS = ("Traceback", "OperationalError", "psycopg", "sqlalchemy", "Error:")


@pytest.fixture(autouse=True)
def fresh_streamlit_caches():
    # Each run gets its own connection and query results, so one test's
    # (broken) connection and secrets are never reused by the next.
    import streamlit as st

    def reset():
        st.cache_data.clear()
        st.cache_resource.clear()
        st.secrets._reset()  # re-read secrets.toml from the current folder

    reset()
    yield
    reset()


def _page_text(app) -> str:
    parts = []
    for kind in ("title", "markdown", "success", "info", "warning", "error", "caption"):
        parts += [str(el.value) for el in getattr(app, kind)]
    return "\n".join(parts)


def test_unreachable_database_shows_friendly_message(tmp_path, monkeypatch):
    # A real-looking password (not the placeholder) and a host that cannot
    # exist (.invalid is reserved), in an empty folder so the team's real
    # secrets are never read.
    (tmp_path / ".streamlit").mkdir()
    (tmp_path / ".streamlit" / "secrets.toml").write_text(
        "[connections.db]\n"
        'dialect = "postgresql"\n'
        'driver = "psycopg"\n'
        'host = "example.invalid"\n'
        'database = "meridian_power"\n'
        'username = "student"\n'
        'password = "not-the-placeholder"\n'
    )
    monkeypatch.chdir(tmp_path)
    app = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=30).run()

    assert not app.exception
    assert [el.value for el in app.error] == [FRIENDLY]
    text = _page_text(app)
    for word in TECHNICAL_WORDS:
        assert word not in text, f"technical text on screen: {word!r}"
    # Nothing else is drawn after the message.
    assert not app.success
    assert not app.info


def test_reachable_database_page_unchanged():
    if not SECRETS.is_file():
        pytest.skip("No .streamlit/secrets.toml yet")
    app = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=30).run()
    assert not app.exception
    assert not app.error
    # The dashboard is drawn: its Screen menu is there (Issue #30 replaced the
    # template's "Connected to" placeholder page; change approved by Kylie Judy).
    assert [r for r in app.radio if r.key == "screen"]
