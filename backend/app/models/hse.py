from __future__ import annotations

import uuid
from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class HseIncident(Base):
    __tablename__ = "hse_incidents"
    __table_args__ = (
        UniqueConstraint("code", name="uq_hse_incidents_code"),
        {"schema": "hse"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(30), nullable=False)
    incident_date: Mapped[date] = mapped_column(Date, nullable=False)
    area_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("organization.areas.id"), nullable=False, index=True
    )
    incident_type: Mapped[str] = mapped_column(String(50), nullable=False)
    severity: Mapped[str] = mapped_column(String(20), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="cerrado")
    dataset_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("governance.datasets.id"), nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
