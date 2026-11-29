from typing import Annotated

from fastapi import HTTPException, Path
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import (
    GOOGLE_WITHDRAWN_DETAIL,
    WITHDRAWN_DETAIL,
    acled_content_enabled,
    google_transparency_public,
)
from app.db.models import Finding, RegimeWeek
from app.schemas import Error

NO_SNAPSHOT = {503: {"model": Error, "description": "No snapshot is loaded."}}
WITHDRAWN = {410: {"model": Error, "description": "The data behind this operation is withdrawn."}}
GATED = {**NO_SNAPSHOT, **WITHDRAWN}  # routes withdrawn 2026-11 (openapi.yaml v0.8.0)


def require_acled_content() -> None:
    """410 while ACLED-derived content is withdrawn (app.config)."""
    if not acled_content_enabled():
        raise HTTPException(status_code=410, detail=WITHDRAWN_DETAIL)


def require_google_transparency() -> None:
    """410 while Google Transparency data is withdrawn (app.config)."""
    if not google_transparency_public():
        raise HTTPException(status_code=410, detail=GOOGLE_WITHDRAWN_DETAIL)

SlugPath = Annotated[str, Path(pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$", max_length=80)]


def get_finding_or_404(session: Session, slug: str) -> tuple[Finding, RegimeWeek]:
    row = session.execute(
        select(Finding, RegimeWeek)
        .join(
            RegimeWeek,
            (RegimeWeek.iso2 == Finding.iso2)
            & (RegimeWeek.week_start_date == Finding.week_start_date),
        )
        .where(Finding.slug == slug)
    ).first()
    if row is None:
        raise HTTPException(status_code=404, detail=f"No finding with slug '{slug}'.")
    return row[0], row[1]
