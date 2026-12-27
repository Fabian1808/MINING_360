"""Add simulated scenarios and management change requests.

Revision ID: 0002_scenarios_approvals
Revises: 9ab4c0894b16
Create Date: 2026-12-27
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0002_scenarios_approvals"
down_revision: str | None = "9ab4c0894b16"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "scenarios",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("code", sa.String(length=40), nullable=False),
        sa.Column("name", sa.String(length=180), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("base_period", sa.String(length=40), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("assumptions", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_by_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("created_by_email", sa.String(length=160), nullable=True),
        sa.Column("approved_by_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("approved_by_email", sa.String(length=160), nullable=True),
        sa.Column("decision_note", sa.Text(), nullable=True),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("dataset_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.ForeignKeyConstraint(["created_by_id"], ["iam.users.id"]),
        sa.ForeignKeyConstraint(["approved_by_id"], ["iam.users.id"]),
        sa.ForeignKeyConstraint(["dataset_id"], ["governance.datasets.id"]),
        sa.UniqueConstraint("code", name="uq_scenarios_code"),
        schema="analytics",
    )

    op.create_table(
        "scenario_kpis",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("scenario_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("kpi_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("baseline_value", sa.Numeric(precision=16, scale=4), nullable=True),
        sa.Column("simulated_value", sa.Numeric(precision=16, scale=4), nullable=False),
        sa.Column("delta_abs", sa.Numeric(precision=16, scale=4), nullable=True),
        sa.Column("delta_pct", sa.Numeric(precision=10, scale=4), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["scenario_id"], ["analytics.scenarios.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["kpi_id"], ["analytics.kpi_definitions.id"]),
        sa.UniqueConstraint("scenario_id", "kpi_id", name="uq_scenario_kpis_pair"),
        schema="analytics",
    )
    op.create_index(
        "ix_analytics_scenario_kpis_scenario_id",
        "scenario_kpis",
        ["scenario_id"],
        schema="analytics",
    )
    op.create_index(
        "ix_analytics_scenario_kpis_kpi_id",
        "scenario_kpis",
        ["kpi_id"],
        schema="analytics",
    )

    op.create_table(
        "change_requests",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("code", sa.String(length=40), nullable=False),
        sa.Column("entity_type", sa.String(length=40), nullable=False),
        sa.Column("entity_code", sa.String(length=60), nullable=False),
        sa.Column("title", sa.String(length=180), nullable=False),
        sa.Column("justification", sa.Text(), nullable=False),
        sa.Column("current_snapshot", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("proposed_changes", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("requested_by_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("requested_by_email", sa.String(length=160), nullable=True),
        sa.Column("reviewed_by_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("reviewed_by_email", sa.String(length=160), nullable=True),
        sa.Column("review_note", sa.Text(), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["requested_by_id"], ["iam.users.id"]),
        sa.ForeignKeyConstraint(["reviewed_by_id"], ["iam.users.id"]),
        sa.UniqueConstraint("code", name="uq_change_requests_code"),
        schema="governance",
    )
    op.create_index(
        "ix_governance_change_requests_entity_type",
        "change_requests",
        ["entity_type"],
        schema="governance",
    )
    op.create_index(
        "ix_governance_change_requests_entity_code",
        "change_requests",
        ["entity_code"],
        schema="governance",
    )
    op.create_index(
        "ix_governance_change_requests_status",
        "change_requests",
        ["status"],
        schema="governance",
    )


def downgrade() -> None:
    op.drop_index(
        "ix_governance_change_requests_status",
        table_name="change_requests",
        schema="governance",
    )
    op.drop_index(
        "ix_governance_change_requests_entity_code",
        table_name="change_requests",
        schema="governance",
    )
    op.drop_index(
        "ix_governance_change_requests_entity_type",
        table_name="change_requests",
        schema="governance",
    )
    op.drop_table("change_requests", schema="governance")

    op.drop_index(
        "ix_analytics_scenario_kpis_kpi_id",
        table_name="scenario_kpis",
        schema="analytics",
    )
    op.drop_index(
        "ix_analytics_scenario_kpis_scenario_id",
        table_name="scenario_kpis",
        schema="analytics",
    )
    op.drop_table("scenario_kpis", schema="analytics")
    op.drop_table("scenarios", schema="analytics")
