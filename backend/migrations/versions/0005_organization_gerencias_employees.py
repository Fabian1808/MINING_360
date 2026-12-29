"""Add gerencias, area-to-gerencia mapping and employee org chart (MINERA ANDES 360).

Revision ID: 0005_org_gerencias_employees
Revises: 0004_user_password_changed_at
Create Date: 2026-12-28
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0005_org_gerencias_employees"
down_revision: str | None = "0004_user_password_changed_at"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "gerencias",
        sa.Column("code", sa.String(length=20), primary_key=True, nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("short_name", sa.String(length=80), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("mission", sa.Text(), nullable=True),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.UniqueConstraint("code", name="uq_gerencias_code"),
        schema="organization",
    )

    op.add_column(
        "areas",
        sa.Column("gerencia_code", sa.String(length=20), nullable=True),
        schema="organization",
    )
    op.create_foreign_key(
        "fk_areas_gerencia_code_gerencias",
        "areas",
        "gerencias",
        ["gerencia_code"],
        ["code"],
        source_schema="organization",
        referent_schema="organization",
    )
    op.create_index(
        "ix_organization_areas_gerencia_code",
        "areas",
        ["gerencia_code"],
        schema="organization",
    )

    op.create_table(
        "employees",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("code", sa.String(length=20), nullable=False),
        sa.Column("full_name", sa.String(length=180), nullable=False),
        sa.Column("position", sa.String(length=180), nullable=False),
        sa.Column("email", sa.String(length=200), nullable=False),
        sa.Column("gerencia_code", sa.String(length=20), nullable=False),
        sa.Column("area_code", sa.String(length=30), nullable=True),
        sa.Column("manager_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="activo"),
        sa.Column("work_center", sa.String(length=120), nullable=False),
        sa.Column("hire_date", sa.Date(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["gerencia_code"], ["organization.gerencias.code"]),
        sa.ForeignKeyConstraint(["area_code"], ["organization.areas.code"]),
        sa.ForeignKeyConstraint(["manager_id"], ["organization.employees.id"]),
        sa.UniqueConstraint("code", name="uq_employees_code"),
        sa.UniqueConstraint("email", name="uq_employees_email"),
        schema="organization",
    )
    op.create_index(
        "ix_organization_employees_gerencia_code",
        "employees",
        ["gerencia_code"],
        schema="organization",
    )
    op.create_index(
        "ix_organization_employees_area_code",
        "employees",
        ["area_code"],
        schema="organization",
    )
    op.create_index(
        "ix_organization_employees_manager_id",
        "employees",
        ["manager_id"],
        schema="organization",
    )

    # Renombre de identidad demo para bases existentes; en bases nuevas la semilla inserta directo.
    op.execute(
        """
        UPDATE organization.companies
        SET name = 'MINERA ANDES 360 S.A.C. (sintética)',
            legal_name = 'MINERA ANDES 360 S.A.C. — entidad ficticia de demostración',
            description = 'Empresa minera sintética de demostración del producto MINING 360.'
        WHERE code = 'EMP-DEMO'
        """
    )
    op.execute(
        """
        UPDATE organization.mining_units
        SET code = 'UMA-ANDES-360',
            name = 'Unidad Minera Andes 360 (sintética)',
            description = 'Unidad de cobre porfídico a tajo abierto con planta concentradora de 50 000 t/d de referencia. Datos y ubicación ficticios.'
        WHERE code = 'UMA-CERRO-ANDINO'
        """
    )
    op.execute(
        """
        UPDATE digital_twin.installations
        SET name = 'Tajo Abierto Andes 360'
        WHERE code = 'INST-TAJO-01' AND name = 'Tajo Abierto Cerro Andino'
        """
    )


def downgrade() -> None:
    op.execute(
        """
        UPDATE digital_twin.installations
        SET name = 'Tajo Abierto Cerro Andino'
        WHERE code = 'INST-TAJO-01' AND name = 'Tajo Abierto Andes 360'
        """
    )
    op.execute(
        """
        UPDATE organization.mining_units
        SET code = 'UMA-CERRO-ANDINO',
            name = 'Unidad Minera Cerro Andino (sintética)',
            description = 'Unidad de cobre porfídico a tajo abierto con planta concentradora. Datos y ubicación ficticios.'
        WHERE code = 'UMA-ANDES-360'
        """
    )
    op.execute(
        """
        UPDATE organization.companies
        SET name = 'Compañía Minera Demo S.A.C. (sintética)',
            legal_name = 'Compañía Minera Demo S.A.C. — entidad ficticia de demostración',
            description = 'Empresa minera sintética para demostración del producto MINING 360.'
        WHERE code = 'EMP-DEMO'
        """
    )

    op.drop_index("ix_organization_employees_manager_id", table_name="employees", schema="organization")
    op.drop_index("ix_organization_employees_area_code", table_name="employees", schema="organization")
    op.drop_index("ix_organization_employees_gerencia_code", table_name="employees", schema="organization")
    op.drop_table("employees", schema="organization")
    op.drop_index("ix_organization_areas_gerencia_code", table_name="areas", schema="organization")
    op.drop_constraint(
        "fk_areas_gerencia_code_gerencias", "areas", type_="foreignkey", schema="organization"
    )
    op.drop_column("areas", "gerencia_code", schema="organization")
    op.drop_table("gerencias", schema="organization")
