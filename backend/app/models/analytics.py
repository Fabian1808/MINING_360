from __future__ import annotations

import enum
import uuid
from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class AssessmentMode(str, enum.Enum):
    HIGHER_IS_BETTER = "higher_is_better"
    LOWER_IS_BETTER = "lower_is_better"
    ABSOLUTE_UPPER = "absolute_upper"


class KpiDefinition(Base):
    __tablename__ = "kpi_definitions"
    __table_args__ = (
        UniqueConstraint("code", name="uq_kpi_definitions_code"),
        {"schema": "analytics"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(40), nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    domain_code: Mapped[str] = mapped_column(
        ForeignKey("organization.domains.code"), nullable=False, index=True
    )
    unit: Mapped[str | None] = mapped_column(String(40))
    assessment_mode: Mapped[AssessmentMode] = mapped_column(
        Enum(
            AssessmentMode,
            name="assessment_mode",
            native_enum=False,
            length=24,
            values_callable=lambda enum_cls: [item.value for item in enum_cls],
        ),
        nullable=False,
    )
    target_value: Mapped[float | None] = mapped_column(Numeric(14, 4))
    warning_threshold: Mapped[float | None] = mapped_column(Numeric(8, 4))
    critical_threshold: Mapped[float | None] = mapped_column(Numeric(8, 4))
    warning_max: Mapped[float | None] = mapped_column(Numeric(14, 4))
    critical_max: Mapped[float | None] = mapped_column(Numeric(14, 4))
    is_executive: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    observations: Mapped[list[KpiObservation]] = relationship(back_populates="kpi")


class KpiObservation(Base):
    __tablename__ = "kpi_observations"
    __table_args__ = {"schema": "analytics"}

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    kpi_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("analytics.kpi_definitions.id"), nullable=False, index=True
    )
    area_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("organization.areas.id"), nullable=True, index=True
    )
    installation_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("digital_twin.installations.id"), nullable=True, index=True
    )
    period_label: Mapped[str] = mapped_column(String(40), nullable=False)
    period_start: Mapped[date] = mapped_column(Date, nullable=False)
    period_end: Mapped[date] = mapped_column(Date, nullable=False)
    value: Mapped[float | None] = mapped_column(Numeric(16, 4), nullable=True)
    target_value: Mapped[float | None] = mapped_column(Numeric(16, 4), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text)
    dataset_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("governance.datasets.id"), nullable=False, index=True
    )
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    kpi: Mapped[KpiDefinition] = relationship(back_populates="observations")
    dataset: Mapped[Dataset] = relationship("Dataset")
    area: Mapped[Area | None] = relationship("Area")
    installation: Mapped[Installation | None] = relationship("Installation")


class ProductionDaily(Base):
    __tablename__ = "production_daily"
    __table_args__ = (
        UniqueConstraint("record_date", name="uq_production_daily_date"),
        {"schema": "analytics"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    record_date: Mapped[date] = mapped_column(Date, nullable=False)
    mined_tonnes: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False)
    processed_tonnes: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False)
    head_grade_pct: Mapped[float] = mapped_column(Numeric(6, 3), nullable=False)
    recovery_pct: Mapped[float] = mapped_column(Numeric(6, 2), nullable=False)
    concentrate_tonnes: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False)
    copper_fine_tonnes: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False)
    energy_kwh: Mapped[float] = mapped_column(Numeric(16, 2), nullable=False)
    water_m3: Mapped[float] = mapped_column(Numeric(16, 2), nullable=False)
    unit_cost_usd_lb: Mapped[float] = mapped_column(Numeric(8, 4), nullable=False)
    area_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("organization.areas.id"), nullable=True, index=True
    )
    dataset_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("governance.datasets.id"), nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
