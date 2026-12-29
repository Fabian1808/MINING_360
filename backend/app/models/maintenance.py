from __future__ import annotations

import enum
import uuid
from datetime import datetime

from datetime import date

from sqlalchemy import Date, DateTime, Enum, ForeignKey, Numeric, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class AssetStatus(str, enum.Enum):
    OPERATIVO = "operativo"
    EN_MANTENIMIENTO = "en_mantenimiento"
    FUERA_DE_SERVICIO = "fuera_de_servicio"


class Asset(Base):
    __tablename__ = "assets"
    __table_args__ = (UniqueConstraint("code", name="uq_assets_code"), {"schema": "maintenance"})

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(30), nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    asset_type: Mapped[str] = mapped_column(String(60), nullable=False)
    installation_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("digital_twin.installations.id"), nullable=False, index=True
    )
    area_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("organization.areas.id"), nullable=False, index=True
    )
    status: Mapped[AssetStatus] = mapped_column(
        Enum(
            AssetStatus,
            name="asset_status",
            native_enum=False,
            length=24,
            values_callable=lambda enum_cls: [item.value for item in enum_cls],
        ),
        nullable=False,
    )
    criticality: Mapped[str] = mapped_column(String(10), nullable=False, default="media")
    availability_pct: Mapped[float | None] = mapped_column(Numeric(6, 2))
    operating_hours_ytd: Mapped[float | None] = mapped_column(Numeric(10, 1))
    maintenance_cost_ytd: Mapped[float | None] = mapped_column(Numeric(14, 2))
    mtbf_hours: Mapped[float | None] = mapped_column(Numeric(8, 1))
    mttr_hours: Mapped[float | None] = mapped_column(Numeric(8, 1))
    dataset_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("governance.datasets.id"), nullable=False, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


class WorkOrder(Base):
    __tablename__ = "work_orders"
    __table_args__ = (UniqueConstraint("code", name="uq_work_orders_code"), {"schema": "maintenance"})

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(30), nullable=False)
    asset_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("maintenance.assets.id"), nullable=False, index=True
    )
    area_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("organization.areas.id"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    work_type: Mapped[str] = mapped_column(String(24), nullable=False)
    priority: Mapped[str] = mapped_column(String(12), nullable=False, default="media")
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="abierta")
    scheduled_date: Mapped[date] = mapped_column(Date, nullable=False)
    started_date: Mapped[date | None] = mapped_column(Date)
    completed_date: Mapped[date | None] = mapped_column(Date)
    estimated_hours: Mapped[float] = mapped_column(Numeric(8, 1), nullable=False, default=0)
    actual_hours: Mapped[float | None] = mapped_column(Numeric(8, 1))
    cost_usd: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False, default=0)
    dataset_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("governance.datasets.id"), nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
