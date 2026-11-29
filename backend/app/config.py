"""Publication flags for the withdrawn sources (2026-11).

ACLED-derived content (the regime classification in `regime_weeks`, `acled_signal_context`, the
findings and their evidence) is withdrawn while CLIO's use of ACLED data is reviewed. Google
Transparency data is no longer published. Both flags are off by default; an environment variable
of the same name set to "1" turns one on (tests and a future re-review only).
"""

import os

WITHDRAWN_DETAIL = (
    "Withdrawn: ACLED-derived content (the weekly classification, the findings and their "
    "evidence) is withdrawn while CLIO's use of ACLED data is reviewed."
)
GOOGLE_WITHDRAWN_DETAIL = "Withdrawn: Google Transparency data is no longer published."

# Snapshot files and source keys behind each flag.
ACLED_FILES = ("regime_weeks.ndjson", "acled_signal_context.ndjson")
GOOGLE_FILES = ("google_transparency_requests.ndjson",)


def _flag(name: str) -> bool:
    return os.environ.get(name, "") == "1"


def acled_content_enabled() -> bool:
    return _flag("ACLED_CONTENT_ENABLED")


def google_transparency_public() -> bool:
    return _flag("GOOGLE_TRANSPARENCY_PUBLIC")


# Module-level values as named in the withdrawal plan; read once at import. Code that must
# follow a changed environment (tests) calls the functions above.
ACLED_CONTENT_ENABLED = acled_content_enabled()
GOOGLE_TRANSPARENCY_PUBLIC = google_transparency_public()


def withdrawn_files() -> frozenset[str]:
    """Snapshot files that are not verified, loaded or served while their flag is off."""
    files: set[str] = set()
    if not acled_content_enabled():
        files.update(ACLED_FILES)
    if not google_transparency_public():
        files.update(GOOGLE_FILES)
    return frozenset(files)


def published_sources() -> tuple[str, ...]:
    """Evidence sources still published, in the order of app.evidence.service.SOURCES."""
    out = []
    if acled_content_enabled():
        out.append("acled")
    out.append("ooni")
    if google_transparency_public():
        out.append("google_transparency")
    return tuple(out)
