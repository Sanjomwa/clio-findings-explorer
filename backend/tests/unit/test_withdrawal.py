"""The 2026-11 withdrawal: ACLED-derived content and Google Transparency data (no database).

The snapshot used here is synthetic, written by the test: it contains no CLIO or ACLED data.
"""

import hashlib
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import config
from app.deps import get_session
from app.main import create_app
from app.seed import SeedError
from app.seed.snapshot import load_manifest, verify_snapshot

OONI = "ooni_weekly_signals.ndjson"
WITHDRAWN = (
    "regime_weeks.ndjson",
    "acled_signal_context.ndjson",
    "google_transparency_requests.ndjson",
)


@pytest.fixture(autouse=True)
def flags_off(monkeypatch):
    monkeypatch.delenv("ACLED_CONTENT_ENABLED", raising=False)
    monkeypatch.delenv("GOOGLE_TRANSPARENCY_PUBLIC", raising=False)


def _entry(name: str, raw: bytes) -> dict:
    return {
        "file": name,
        "source_table": f"synthetic.{name.removesuffix('.ndjson')}",
        "sql": "SELECT 1",
        "row_count": sum(1 for line in raw.split(b"\n") if line.strip()),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "exported_at": "2000-01-01T00:00:00+00:00",
    }


def synthetic_snapshot(root: Path, *, write_withdrawn: bool) -> Path:
    """A manifest listing all four files; only the OONI file (and optionally junk) on disk."""
    root.mkdir()
    ooni = b'{"synthetic": true}\n'
    (root / OONI).write_bytes(ooni)
    tables = [_entry(OONI, ooni)]
    for name in WITHDRAWN:
        tables.append(_entry(name, b'{"listed": true}\n'))
        if write_withdrawn:  # deliberately not matching the manifest: it must not be checked
            (root / name).write_bytes(b"not the listed content\n\n\n")
    attribution = {
        source: {"name": source, "licence": "x", "filter": "x", "manipulation": "x"}
        for source in ("acled", "ooni", "google_transparency")
    }
    attribution["acled"]["access_date"] = "2000-01-01"
    manifest = {
        "version": "0000-00-00.0",
        "exported_at": "2000-01-01T00:00:00+00:00",
        "tables": tables,
        "attribution": attribution,
        "finding_anchors": ["synthetic"],
        "synthetic_audit": {},
    }
    (root / "MANIFEST.json").write_text(json.dumps(manifest), encoding="utf-8")
    return root


def test_flags_are_off_by_default():
    assert config.acled_content_enabled() is False
    assert config.google_transparency_public() is False
    assert config.withdrawn_files() == frozenset(WITHDRAWN)
    assert config.published_sources() == ("ooni",)


def test_flags_can_be_turned_on(monkeypatch):
    monkeypatch.setenv("ACLED_CONTENT_ENABLED", "1")
    monkeypatch.setenv("GOOGLE_TRANSPARENCY_PUBLIC", "1")
    assert config.withdrawn_files() == frozenset()
    assert config.published_sources() == ("acled", "ooni", "google_transparency")


@pytest.mark.parametrize("write_withdrawn", [False, True], ids=["absent", "present"])
def test_verify_skips_withdrawn_files_whether_absent_or_present(tmp_path, write_withdrawn):
    snap = synthetic_snapshot(tmp_path / "snap", write_withdrawn=write_withdrawn)
    verify_snapshot(snap, load_manifest(snap))  # raises SeedError on any problem


def test_published_manifest_drops_withdrawn_tables_attribution_and_anchors(tmp_path):
    snap = synthetic_snapshot(tmp_path / "snap", write_withdrawn=False)
    manifest = load_manifest(snap)
    assert [t["file"] for t in manifest.published_tables] == [OONI]
    stored = manifest.published_data()
    assert [t["file"] for t in stored["tables"]] == [OONI]
    assert set(stored["attribution"]) == {"ooni"}
    assert "finding_anchors" not in stored
    assert stored["version"] == manifest.version


def test_manifest_without_acled_attribution_or_anchors_loads(tmp_path):
    """The stripped manifest (2026-11): OONI attribution only, no finding_anchors."""
    snap = synthetic_snapshot(tmp_path / "snap", write_withdrawn=False)
    path = snap / "MANIFEST.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    del data["attribution"]["acled"], data["attribution"]["google_transparency"]
    del data["finding_anchors"]
    path.write_text(json.dumps(data), encoding="utf-8")
    manifest = load_manifest(snap)
    verify_snapshot(snap, manifest)
    assert manifest.acled_access_date is None
    stored = manifest.published_data()
    assert set(stored["attribution"]) == {"ooni"}
    assert "finding_anchors" not in stored


def test_acled_attribution_when_present_still_needs_its_access_date(tmp_path):
    snap = synthetic_snapshot(tmp_path / "snap", write_withdrawn=False)
    path = snap / "MANIFEST.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    del data["attribution"]["acled"]["access_date"]
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(SeedError, match="not a valid manifest"):
        load_manifest(snap)


def test_with_flags_on_nothing_is_skipped(tmp_path, monkeypatch):
    monkeypatch.setenv("ACLED_CONTENT_ENABLED", "1")
    monkeypatch.setenv("GOOGLE_TRANSPARENCY_PUBLIC", "1")
    snap = synthetic_snapshot(tmp_path / "snap", write_withdrawn=False)
    manifest = load_manifest(snap)
    assert len(manifest.published_tables) == 4
    assert "finding_anchors" in manifest.published_data()


@pytest.fixture
def client():
    app = create_app("postgresql+psycopg://nobody@127.0.0.1:1/none")

    def no_database():  # the withdrawal check runs before any query
        yield None

    app.dependency_overrides[get_session] = no_database
    with TestClient(app) as c:
        yield c


WITHDRAWN_PATHS = [
    "/api/timeline",
    "/api/findings",
    "/api/findings/some-finding",
    "/api/findings/some-finding/evidence/acled",
    "/api/findings/some-finding/evidence/ooni",
    "/api/findings/some-finding/evidence/google-transparency",
]


@pytest.mark.parametrize("path", WITHDRAWN_PATHS)
def test_withdrawn_routes_answer_410(client, path):
    r = client.get(path)
    assert r.status_code == 410
    assert r.json()["detail"].startswith("Withdrawn")


def test_google_card_is_withdrawn_even_with_acled_on(client, monkeypatch):
    monkeypatch.setenv("ACLED_CONTENT_ENABLED", "1")
    r = client.get("/api/findings/some-finding/evidence/google-transparency")
    assert r.status_code == 410
    assert r.json()["detail"] == config.GOOGLE_WITHDRAWN_DETAIL


def test_malformed_slug_is_still_422(client):
    assert client.get("/api/findings/NOT_A_SLUG").status_code == 422
