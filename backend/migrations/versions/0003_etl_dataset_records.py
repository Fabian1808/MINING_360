"""Persist normalized ETL rows per ingested dataset.

Revision ID: 0003_etl_dataset_records
Revises: 0002_scenarios_approvals
Create Date: 2026-12-28
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0003_etl_dataset_records"
down_revision: str | None = "0002_scenarios_approvals"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "dataset_records",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("dataset_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("row_index", sa.Integer(), nullable=False),
        sa.Column("period", sa.String(length=40), nullable=True),
        sa.Column("payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.ForeignKeyConstraint(
            ["dataset_id"], ["governance.datasets.id"], ondelete="CASCADE"
        ),
        schema="governance",
    )
    op.create_index(
        "ix_governance_dataset_records_dataset_id",
        "dataset_records",
        ["dataset_id"],
        schema="governance",
    )


def downgrade() -> None:
    op.drop_index(
        "ix_governance_dataset_records_dataset_id",
        table_name="dataset_records",
        schema="governance",
    )
    op.drop_table("dataset_records", schema="governance")
