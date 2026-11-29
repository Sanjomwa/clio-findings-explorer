"""Make snapshot_meta.acled_access_date nullable.

Withdrawn 2026-11: the snapshot manifest no longer carries ACLED attribution, so a snapshot
has no ACLED access date and the seed stores NULL. Additive: the column is kept.

Downgrade restores NOT NULL and fails while a row holds NULL (reseed from a manifest with
ACLED attribution first, or delete the snapshot_meta row). No date is invented to backfill.

Revision ID: 0005
Revises: 0004
"""

import sqlalchemy as sa

from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column("snapshot_meta", "acled_access_date", existing_type=sa.Date(), nullable=True)


def downgrade() -> None:
    op.alter_column("snapshot_meta", "acled_access_date", existing_type=sa.Date(), nullable=False)
