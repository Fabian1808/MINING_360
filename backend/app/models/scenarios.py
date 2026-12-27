from __future__ import annotations

import enum
import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Numeric, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class ScenarioStatus(str, enum.Enum):
    BORRADOR = "borrador"
    EN_REVISION = "en_revision"
    APROBADO = "aprobado"
    RECHAZADO = "rechazado"


class Scenario(Base):
    __tablename__ = "scenarios"
    __table_args__ = (
        UniqueConstraint("code", name="uq_scenarios_code"),
        {"schema": "analytics"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(40), nullable=False)
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    base_period: Mapped[str] = mapped_column(String(40), nullable=False)
    status: Mapped[ScenarioStatus] = mapped_column(
        Enum(
            ScenarioStatus,
            name="scenario_status",
            native_enum=False,
            length=24,
            values_callable=lambda enum_cls: [item.value for item in enum_cls],
        ),
        nullable=False,
        default=ScenarioStatus.BORRADOR,
    )
    assumptions: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    created_by_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("iam.users.id"), nullable=True
    )
    created_by_email: Mapped[str | None] = mapped_column(String(160))
    approved_by_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("iam.users.id"), nullable=True
    )
    approved_by_email: Mapped[str | None] = mapped_column(String(160))
    decision_note: Mapped[str | None] = mapped_column(Text)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    dataset_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("governance.datasets.id"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    kpis: Mapped[list[ScenarioKpi]] = relationship(
        back_populates="scenario", cascade="all, delete-orphan"
    )


class ScenarioKpi(Base):
    __tablename__ = "scenario_kpis"
    __table_args__ = (
        UniqueConstraint("scenario_id", "kpi_id", name="uq_scenario_kpis_pair"),
        {"schema": "analytics"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    scenario_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("analytics.scenarios.id", ondelete="CASCADE"), nullable=False, index=True
    )
    kpi_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("analytics.kpi_definitions.id"), nullable=False, index=True
    )
    baseline_value: Mapped[float | None] = mapped_column(Numeric(16, 4), nullable=True)
    simulated_value: Mapped[float] = mapped_column(Numeric(16, 4), nullable=False)
    delta_abs: Mapped[float | None] = mapped_column(Numeric(16, 4), nullable=True)
    delta_pct: Mapped[float | None] = mapped_column(Numeric(10, 4), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text)

    scenario: Mapped[Scenario] = relationship(back_populates="kpis")
