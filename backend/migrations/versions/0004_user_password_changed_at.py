"""Track password changes to invalidate previously issued sessions.

Revision ID: 0004_user_password_changed_at
Revises: 0003_etl_dataset_records
Create Date: 2026-12-28
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004_user_password_changed_at"
down_revision: str | None = "0003_etl_dataset_records"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("password_changed_at", sa.DateTime(timezone=True), nullable=True),
        schema="iam",
    )


def downgrade() -> None:
    op.drop_column("users", "password_changed_at", schema="iam")
