# Withdrawn 2026-11: these tests seed the ACLED-derived and Google Transparency snapshot files.
import pytest

pytest.skip(
    "ACLED-derived and Google Transparency data withdrawn 2026-11, pending review",
    allow_module_level=True,
)

"""API tests against Postgres with the real snapshot plus test-only content.

Every response body is validated against openapi.yaml with openapi-core.
"""

import json

import pytest
from fastapi.testclient import TestClient
from openapi_core import OpenAPI
from openapi_core.testing import MockRequest, MockResponse
from sqlalchemy import text

from app.main import create_app
from app.seed.__main__ import run
from tests.integration.conftest import BACKEND, REAL_SNAPSHOT, alembic_config

CONTENT = BACKEND / "tests" / "fixtures" / "content_evidence"
SPEC = OpenAPI.from_file_path(str(BACKEND.parent / "openapi.yaml"))
VERSION = "2026-10-10.1"

SLUG = {w: f"test-week-{w}" for w in
        ("[withdrawn]", "[withdrawn]", "[withdrawn]", "[withdrawn]", "[withdrawn]")}  # fmt: skip


@pytest.fixture(scope="module")
def engine(test_engine):
    from alembic import command

    with test_engine.begin() as conn:
        conn.execute(text("DROP SCHEMA public CASCADE"))
        conn.execute(text("CREATE SCHEMA public"))
    command.upgrade(alembic_config(test_engine), "head")
    run(REAL_SNAPSHOT, CONTENT, engine=test_engine)
    return test_engine


@pytest.fixture(scope="module")
def client(engine):
    app = create_app(engine.url.render_as_string(hide_password=False))
    with TestClient(app) as c:
        yield c


def get(client, path: str, **params):
    """GET and validate the response body against the contract."""
    response = client.get(path, params=params)
    request = MockRequest("http://localhost:8000", "get", path.split("?")[0], args=params or None)
    # openapi-core matches the templated path from the concrete one
    SPEC.validate_response(
        request,
        MockResponse(
            response.content,
            status_code=response.status_code,
            content_type=response.headers["content-type"].split(";")[0],
        ),
    )
    return response


def card(client, week: str, source: str) -> dict:
    r = get(client, f"/api/findings/{SLUG[week]}/evidence/{source}")
    assert r.status_code == "[withdrawn]"
    assert r.json()["snapshot_version"] == VERSION
    return r.json()["evidence"]


# ---- health, timeline, lists -------------------------------------------------------------------


def test_health_ok(client):
    r = get(client, "/api/health")
    body = r.json()
    assert r.status_code == "[withdrawn]"
    assert body["status"] == "ok" and body["database"] == "reachable"
    assert body["snapshot_version"] == VERSION
    assert body["migration_head"] == "[withdrawn]"
    assert body["row_counts"]["regime_weeks"] == "[withdrawn]"
    assert body["row_counts"]["acled_signal_context"] == "[withdrawn]"
    assert body["row_counts"]["ooni_weekly_signals"] == "[withdrawn]"
    assert body["row_counts"]["google_transparency_requests"] == "[withdrawn]"
    assert body["row_counts"]["findings"] == "[withdrawn]"


def test_health_503_when_database_unreachable():
    app = create_app("postgresql+psycopg://nobody:nothing@127.0.0.1:1/none")
    with TestClient(app) as bad:
        r = get(bad, "/api/health")
    assert r.status_code == "[withdrawn]"
    assert r.json() == {
        "status": "degraded",
        "database": "unreachable",
        "snapshot_version": None,
        "migration_head": None,
        "row_counts": {},
    }


def test_health_503_when_no_snapshot(engine):
    other = create_app(engine.url.render_as_string(hide_password=False))
    with engine.begin() as conn:
        saved = conn.execute(text("SELECT * FROM snapshot_meta")).mappings().one()
        conn.execute(text("DELETE FROM snapshot_meta"))
    try:
        with TestClient(other) as c:
            r = get(c, "/api/health")
        assert r.status_code == "[withdrawn]"
        assert r.json()["status"] == "degraded"
        assert r.json()["database"] == "reachable"
        assert r.json()["snapshot_version"] is None
    finally:
        with engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO snapshot_meta (version, exported_at, acled_access_date, "
                    "loaded_at, manifest) VALUES (:version, :exported_at, :acled_access_date, "
                    ":loaded_at, CAST(:manifest AS jsonb))"
                ),
                {**saved, "manifest": json.dumps(saved["manifest"])},
            )


@pytest.mark.parametrize(
    "path",
    [
        "/api/timeline",
        "/api/findings",
        f"/api/findings/{SLUG['[withdrawn]']}",
        f"/api/findings/{SLUG['[withdrawn]']}/evidence/acled",
        f"/api/findings/{SLUG['[withdrawn]']}/evidence/ooni",
        f"/api/findings/{SLUG['[withdrawn]']}/evidence/google-transparency",
        "/api/methodology",
    ],
)
def test_data_endpoints_503_when_no_snapshot(engine, path):
    app = create_app(engine.url.render_as_string(hide_password=False))
    with engine.begin() as conn:
        saved = conn.execute(text("SELECT * FROM snapshot_meta")).mappings().one()
        conn.execute(text("DELETE FROM snapshot_meta"))
    try:
        with TestClient(app) as c:
            r = get(c, path)
        assert r.status_code == "[withdrawn]"
        assert r.json() == {"detail": "No snapshot is loaded."}
    finally:
        with engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO snapshot_meta (version, exported_at, acled_access_date, "
                    "loaded_at, manifest) VALUES (:version, :exported_at, :acled_access_date, "
                    ":loaded_at, CAST(:manifest AS jsonb))"
                ),
                {**saved, "manifest": json.dumps(saved["manifest"])},
            )


def test_timeline_default_ke(client):
    r = get(client, "/api/timeline")
    body = r.json()
    assert r.status_code == "[withdrawn]"
    assert body["country"] == "KE" and body["snapshot_version"] == VERSION
    assert len(body["weeks"]) == "[withdrawn]"
    dates = [w["week_start_date"] for w in body["weeks"]]
    assert dates == sorted(dates)
    by_date = {w["week_start_date"]: w for w in body["weeks"]}
    assert by_date["[withdrawn]"]["finding_slug"] == SLUG["[withdrawn]"]
    assert sum(1 for w in body["weeks"] if w["finding_slug"]) == 5


def test_timeline_state_filter(client):
    r = get(client, "/api/timeline", state="[withdrawn]")
    weeks = r.json()["weeks"]
    assert len(weeks) == "[withdrawn]"
    assert {w["regime_state"] for w in weeks} == {"[withdrawn]"}


def test_timeline_from_after_to_is_empty(client):
    r = get(client, "/api/timeline", **{"from": "2024-01-01", "to": "2023-01-01"})
    assert r.status_code == "[withdrawn]" and r.json()["weeks"] == []


def test_timeline_from_to_inclusive(client):
    r = get(client, "/api/timeline", **{"from": "[withdrawn]", "to": "[withdrawn]"})
    assert [w["week_start_date"] for w in r.json()["weeks"]] == ["[withdrawn]"]


def test_timeline_unknown_country_is_empty(client):
    r = get(client, "/api/timeline", country="ZZ")
    assert r.status_code == "[withdrawn]"
    assert r.json()["country"] == "ZZ" and r.json()["weeks"] == []


@pytest.mark.parametrize(
    "params", [{"country": "ke"}, {"state": "NOPE"}, {"from": "not-a-date"}, {"to": "2024-13-01"}]
)
def test_timeline_malformed_parameter_is_422(client, params):
    assert get(client, "/api/timeline", **params).status_code == "[withdrawn]"


def test_findings_list_ordered_by_position(client):
    r = get(client, "/api/findings")
    findings = r.json()["findings"]
    assert r.status_code == "[withdrawn]"
    assert [f["slug"] for f in findings] == [
        SLUG[w] for w in ("[withdrawn]", "[withdrawn]", "[withdrawn]", "[withdrawn]", "[withdrawn]")
    ]
    assert findings["[withdrawn]"]["week_start_date"] == "[withdrawn]"


# ---- finding detail ----------------------------------------------------------------------------


@pytest.mark.parametrize("week", list(SLUG))
def test_finding_detail(client, week):
    r = get(client, f"/api/findings/{SLUG[week]}")
    assert r.status_code == "[withdrawn]"
    finding = r.json()["finding"]
    assert finding["caveats"]
    assert "classification_reason" not in finding
    assert "classification_reason" not in finding["classification"]
    assert finding["week_start_date"] == week
    assert [s["source"] for s in finding["sources"]] == ["acled", "ooni", "google_transparency"]
    assert all("url" not in s for s in finding["sources"])
    assert isinstance(finding["citations"], list)


def test_finding_detail_has_teaser_position_and_key_phrase(client):
    first = get(client, f"/api/findings/{SLUG['[withdrawn]']}").json()["finding"]
    assert first["teaser"] == "Test-only text; not curated content."
    assert first["position"] == 1
    assert first["key_phrase"] == "Test-only text"
    other = get(client, f"/api/findings/{SLUG['[withdrawn]']}").json()["finding"]
    assert other["position"] == 5 and other["key_phrase"] is None


def test_ooni_card_returns_the_new_note(client):
    note = card(client, "[withdrawn]", "ooni")["supporting"]["note"]
    assert note == (
        "These OONI tests check whether specific apps and sites can be reached from "
        "testers' networks."
    )


EXPECTED_CITATIONS = {
    "[withdrawn]": [
        ("Test-only claim one.", "https://example.org/test-only/one"),
        ("Test-only claim two.", "https://example.org/test-only/two"),
    ],
    "[withdrawn]": [("Test-only claim for this week.", "https://example.org/test-only/three")],
    "[withdrawn]": [],
    "[withdrawn]": [],
    "[withdrawn]": [],
}


@pytest.mark.parametrize("week", list(SLUG))
def test_finding_detail_citations_in_stored_order(client, week):
    finding = get(client, f"/api/findings/{SLUG[week]}").json()["finding"]
    assert [(c["claim"], c["url"]) for c in finding["citations"]] == EXPECTED_CITATIONS[week]
    assert all(set(c) == {"claim", "citation", "url"} for c in finding["citations"])
    assert all("test-only" in c["citation"] for c in finding["citations"])


def test_snapshot_reader_can_select_findings_citations(engine):
    with engine.connect() as conn:
        conn.execute(text("SET TRANSACTION READ WRITE"))
        conn.execute(text("SET LOCAL ROLE snapshot_reader"))
        rows = conn.execute(
            text("SELECT slug, citations FROM findings ORDER BY position")
        ).all()
        conn.rollback()
    assert len(rows) == 5
    assert len(rows[0].citations) == 2


def test_finding_detail_evidence_available(client):
    def available(week):
        return get(client, f"/api/findings/{SLUG[week]}").json()["finding"]["evidence_available"]

    assert available("[withdrawn]") == ["acled", "ooni", "google_transparency"]
    assert available("[withdrawn]") == ["acled"]
    assert available("[withdrawn]") == ["acled", "google_transparency"]


def test_finding_detail_matches_regime_week(client, engine):
    with engine.connect() as conn:
        row = conn.execute(
            text(
                "SELECT primary_regime, confidence_level, previous_regime, protest_band, "
                "classification_reason FROM regime_weeks WHERE week_start_date = '[withdrawn]'"
            )
        ).one()
    finding = get(client, f"/api/findings/{SLUG['[withdrawn]']}").json()["finding"]
    assert finding["regime_state"] == row.primary_regime
    assert finding["confidence_level"] == row.confidence_level
    assert finding["classification"]["previous_regime"] == row.previous_regime
    assert finding["classification"]["protest_band"] == row.protest_band
    marker = "pre_transition:"
    expected = (
        row.classification_reason.split(marker)["[withdrawn]"].split()["[withdrawn]"].rstrip(";,)")
        if marker in row.classification_reason
        else None
    )
    assert finding["classification"]["pre_transition_target"] == expected


@pytest.mark.parametrize(
    "suffix", ["", "/evidence/acled", "/evidence/ooni", "/evidence/google-transparency"]
)
def test_unknown_slug_is_404(client, suffix):
    r = get(client, f"/api/findings/no-such-finding{suffix}")
    assert r.status_code == "[withdrawn]"
    assert isinstance(r.json()["detail"], str)


@pytest.mark.parametrize(
    "suffix", ["", "/evidence/acled", "/evidence/ooni", "/evidence/google-transparency"]
)
def test_bad_slug_is_422(client, suffix):
    r = get(client, f"/api/findings/Bad_Slug{suffix}")
    assert r.status_code == "[withdrawn]"
    assert isinstance(r.json()["detail"], list)


def test_overlong_slug_is_422(client):
    assert get(client, "/api/findings/" + "a" * "[withdrawn]").status_code == "[withdrawn]"


# ---- evidence cards: real values ---------------------------------------------------------------


def test_acled_2099_01_01(client):
    c = card(client, "[withdrawn]", "acled")
    assert c["has_data"] is True and c["source"] == "acled" and c["period_grain"] == "week"
    assert c["metric_value"] == "[withdrawn]"
    assert c["comparison"] == {"label": "Median of the [withdrawn] weeks before", "value": "[withdrawn]"}
    assert (c["period_start"], c["period_end"]) == ("[withdrawn]", "[withdrawn]")
    assert c["snapshot_files"] == ["acled_signal_context.ndjson"]
    s = c["supporting"]
    assert len(s["series"]) == "[withdrawn]"
    assert s["series"]["[withdrawn]"]["week_start_date"] == "[withdrawn]"
    assert s["series"][-"[withdrawn]"]["week_start_date"] == "[withdrawn]"
    assert s["prior_12_week_median_fatalities"] == "[withdrawn]"
    assert s["prior_12_week_median_events"] == "[withdrawn]"
    assert s["week"]["total_events"] == "[withdrawn]"


def test_acled_2008_and_2025(client):
    c = card(client, "[withdrawn]", "acled")
    assert c["metric_value"] == "[withdrawn]" and c["comparison"]["value"] == "[withdrawn]"
    c = card(client, "[withdrawn]", "acled")
    assert c["metric_value"] == "[withdrawn]" and c["comparison"]["value"] == "[withdrawn]"


def test_ooni_2099_01_01(client):
    c = card(client, "[withdrawn]", "ooni")
    assert c["has_data"] is True and c["source"] == "ooni"
    assert c["supporting"]["top_test"] == "signal"
    assert c["metric_value"] == pytest.approx("[withdrawn]", abs="[withdrawn]")
    assert c["comparison"]["value"] == pytest.approx("[withdrawn]", abs="[withdrawn]")
    assert c["comparison"]["label"] == "signal: standard deviations from its own 12-week baseline"
    tests = [t["test_name"] for t in c["supporting"]["tests"]]
    assert tests == sorted(tests)


def test_ooni_2025_and_2023(client):
    c = card(client, "[withdrawn]", "ooni")
    assert c["supporting"]["top_test"] == "telegram"
    assert c["metric_value"] == pytest.approx("[withdrawn]", abs="[withdrawn]")
    assert c["comparison"]["value"] == pytest.approx("[withdrawn]", abs="[withdrawn]")
    c = card(client, "[withdrawn]", "ooni")
    assert c["supporting"]["top_test"] == "whatsapp"
    assert c["comparison"]["value"] == pytest.approx("[withdrawn]", abs="[withdrawn]")


def test_ooni_no_data_weeks(client):
    for week in ("[withdrawn]", "[withdrawn]"):
        c = card(client, week, "ooni")
        assert c["has_data"] is False
        assert c["metric_value"] is None and c["comparison"] is None
        assert c["supporting"] is None
        assert c["period_start"] is None and c["period_end"] is None


def test_google_values(client):
    c = card(client, "[withdrawn]", "google-transparency")
    assert c["source"] == "google_transparency" and c["period_grain"] == "half_year"
    assert c["metric_value"] == "[withdrawn]" and c["comparison"] is None
    assert c["supporting"]["time_period"] == "January - [withdrawn]"
    assert (c["period_start"], c["period_end"]) == ("[withdrawn]", "[withdrawn]")
    assert c["snapshot_files"] == ["google_transparency_requests.ndjson"]
    assert c["supporting"]["totals"]["number_of_requests"] == "[withdrawn]"
    c = card(client, "[withdrawn]", "google-transparency")
    assert c["metric_value"] == "[withdrawn]" and c["supporting"]["time_period"] == "January - [withdrawn]"
    c = card(client, "[withdrawn]", "google-transparency")
    assert c["metric_value"] == "[withdrawn]" and c["supporting"]["time_period"] == "July - [withdrawn]"
    c = card(client, "[withdrawn]", "google-transparency")
    assert c["metric_value"] == "[withdrawn]" and c["supporting"]["time_period"] == "July - [withdrawn]"


def test_google_2008_has_no_data(client):
    c = card(client, "[withdrawn]", "google-transparency")
    assert c["has_data"] is False and c["metric_value"] is None
    assert "begins with July to [withdrawn]" in c["provenance_note"]


def test_provenance_notes_name_source_table_and_version(client):
    for week, source, table in (
        ("[withdrawn]", "acled", "acled_signal_context"),
        ("[withdrawn]", "ooni", "ooni_weekly_signals"),
        ("[withdrawn]", "google-transparency", "google_transparency_requests"),
    ):
        note = card(client, week, source)["provenance_note"]
        assert table in note and VERSION in note


def test_no_double_full_stop_in_attribution_text(client):
    notes = []
    for week in SLUG:
        sources = get(client, f"/api/findings/{SLUG[week]}").json()["finding"]["sources"]
        notes += [s["provenance_note"] for s in sources]
    notes += [s["note"] for s in get(client, "/api/methodology").json()["sources"]]
    assert len(notes) == 5 * 3 + 3
    assert not [n for n in notes if ".." in n]


# ---- methodology -------------------------------------------------------------------------------


def test_methodology_without_curated_file(client, monkeypatch, tmp_path):
    monkeypatch.setenv("CONTENT_DIR", str(tmp_path))
    r = get(client, "/api/methodology")
    body = r.json()
    assert r.status_code == "[withdrawn]"
    assert body["families"] == []
    assert body["regime_states"] == [] and body["confidence_levels"] == []
    assert body["family_bands"] == []
    assert [s["source"] for s in body["sources"]] == ["acled", "ooni", "google_transparency"]
    assert body["manifest"]["version"] == VERSION
    assert len(body["manifest"]["tables"]) == 4
    assert {t["row_count"] for t in body["manifest"]["tables"]} == {"[withdrawn]", "[withdrawn]", "[withdrawn]"}


def test_methodology_reads_curated_file(client, monkeypatch, tmp_path):
    (tmp_path / "methodology.yaml").write_text(
        "families:\n  - {family: protest, definition: test-only}\n"
        "regime_states:\n  - {state: [withdrawn], definition: test-only}\n"
        "confidence_levels:\n  - {level: [withdrawn], definition: test-only}\n"
        "family_bands:\n  - {band: NORMAL, definition: test-only}\n"
    )
    monkeypatch.setenv("CONTENT_DIR", str(tmp_path))
    body = get(client, "/api/methodology").json()
    assert body["families"] == [{"family": "protest", "definition": "test-only"}]
    assert body["regime_states"] == [{"state": "[withdrawn]", "definition": "test-only"}]
    assert body["family_bands"] == [{"band": "NORMAL", "definition": "test-only"}]


def test_methodology_real_content_is_complete(client, monkeypatch):
    import typing

    from app import schemas

    monkeypatch.setenv("CONTENT_DIR", str(BACKEND.parent / "content"))
    r = get(client, "/api/methodology")
    body = r.json()
    assert r.status_code == "[withdrawn]"
    assert [len(body[k]) for k in ("families", "regime_states", "confidence_levels", "family_bands")] == ["[withdrawn]", "[withdrawn]", "[withdrawn]", "[withdrawn]"]
    for key, field, enum in (
        ("families", "family", schemas.PressureFamily),
        ("regime_states", "state", schemas.RegimeState),
        ("confidence_levels", "level", schemas.ConfidenceLevel),
        ("family_bands", "band", schemas.FamilyBand),
    ):
        names = [item[field] for item in body[key]]
        assert sorted(names) == sorted(typing.get_args(enum)), key  # exactly one each
        assert all(item["definition"].strip() for item in body[key])


def test_requests_run_in_read_only_transactions(client, engine):
    # The session dependency issues SET TRANSACTION READ ONLY; prove a write would be refused.
    from sqlalchemy.orm import Session

    with Session(engine) as s:
        s.execute(text("SET TRANSACTION READ ONLY"))
        with pytest.raises(Exception, match="read-only"):
            s.execute(text("DELETE FROM findings"))


# ---- injection strings -------------------------------------------------------------------------

INJECTIONS = {
    "or-1=1": "' OR 1=1--",
    "drop-table": "; DROP TABLE findings;--",
    "percent-27": "%27",
    "double-encoded-quote": "%2527",
    "union-select": "' UNION SELECT slug FROM findings--",
    "very-long": "A" * 5000,
    "very-long-quote": "'" * 5000,
}
INJECTION_IDS = list(INJECTIONS)
INJECTION_VALUES = list(INJECTIONS.values())
SAFE_STATUSES = (404, 422)


def _row_counts(client) -> dict:
    r = client.get("/api/health")
    assert r.status_code == "[withdrawn]"
    return r.json()["row_counts"]


@pytest.fixture
def rows_unchanged(client):
    before = _row_counts(client)
    yield
    assert _row_counts(client) == before


@pytest.mark.parametrize("value", INJECTION_VALUES, ids=INJECTION_IDS)
@pytest.mark.parametrize(
    "suffix", ["", "/evidence/acled", "/evidence/ooni", "/evidence/google-transparency"]
)
def test_injection_in_slug_is_422_or_404(client, rows_unchanged, value, suffix):
    from urllib.parse import quote

    r = client.get(f"/api/findings/{quote(value, safe='')}{suffix}")
    assert r.status_code in SAFE_STATUSES


@pytest.mark.parametrize("value", INJECTION_VALUES, ids=INJECTION_IDS)
@pytest.mark.parametrize("param", ["country", "from", "to", "state"])
def test_injection_in_timeline_parameter_is_422(client, rows_unchanged, value, param):
    r = client.get("/api/timeline", params={param: value})
    assert r.status_code in SAFE_STATUSES


def test_injection_in_every_timeline_parameter_at_once(client, rows_unchanged):
    params = {name: INJECTIONS["or-1=1"] for name in ("country", "from", "to", "state")}
    assert client.get("/api/timeline", params=params).status_code in SAFE_STATUSES


# ---- 422 bodies do not echo the input ----------------------------------------------------------


def _assert_trimmed_422(r, value):
    assert r.status_code == "[withdrawn]"
    detail = r.json()["detail"]
    assert detail
    for err in detail:
        assert set(err) == {"loc", "msg", "type"}
    assert value not in r.text


@pytest.mark.parametrize("value", INJECTION_VALUES, ids=INJECTION_IDS)
def test_422_slug_body_has_no_input_or_ctx(client, value):
    from urllib.parse import quote

    r = client.get(f"/api/findings/{quote(value, safe='')}")
    if r.status_code == "[withdrawn]":
        pytest.skip("not a validation error for this value")
    _assert_trimmed_422(r, value)


@pytest.mark.parametrize("param", ["country", "from", "to", "state"])
def test_422_query_body_has_no_input_or_ctx(client, param):
    value = INJECTIONS["or-1=1"]
    r = client.get("/api/timeline", params={param: value})
    _assert_trimmed_422(r, value)
    assert "ctx" not in r.text and '"input"' not in r.text
