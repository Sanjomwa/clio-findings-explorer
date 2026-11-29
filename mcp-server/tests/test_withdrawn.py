"""query_snapshot is withdrawn (2026-11): every call is refused before parsing or connecting."""

import pytest
import server
import snapshot_query as sq

# An unreachable address: a refusal must come back without any connection attempt.
NOWHERE = "postgresql://nobody@127.0.0.1:1/none"


@pytest.fixture(autouse=True)
def withdrawn(monkeypatch):
    monkeypatch.delenv("ACLED_CONTENT_ENABLED", raising=False)


@pytest.mark.parametrize(
    "sql",
    ["SELECT 1", "SELECT * FROM ooni_weekly_signals", "DELETE FROM findings", "not sql at all"],
)
def test_every_query_is_refused_as_withdrawn(sql):
    r = sq.run(sql, db_url=NOWHERE)
    assert list(r) == ["error"]
    assert r["error"].startswith("withdrawn:")


def test_refused_before_reading_the_database_url(monkeypatch):
    monkeypatch.delenv("FINDINGS_DB_URL", raising=False)
    assert sq.run("SELECT 1")["error"] == sq.WITHDRAWN_MESSAGE


def test_the_mcp_tool_returns_the_refusal():
    assert server.query_snapshot("SELECT 1") == {"error": sq.WITHDRAWN_MESSAGE}


def test_default_is_withdrawn():
    assert sq.acled_content_enabled() is False
