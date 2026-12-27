from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class ProcessStage(Base):
    __tablename__ = "stages"
    __table_args__ = (UniqueConstraint("code", name="uq_stages_code"), {"schema": "processes"})

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(30), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    sequence: Mapped[int] = mapped_column(Integer, nullable=False)
    short_description: Mapped[str] = mapped_column(String(300), nullable=False)
    area_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("organization.areas.id"), nullable=False, index=True
    )
    installation_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("digital_twin.installations.id"), nullable=True
    )
    inputs: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    outputs: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    resources: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    processes: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    systems: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    dependencies: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    risks: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    cost_driver: Mapped[str | None] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class ProcessFlow(Base):
    __tablename__ = "flows"
    __table_args__ = {"schema": "processes"}

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    from_stage_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("processes.stages.id"), nullable=True, index=True
    )
    to_stage_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("processes.stages.id"), nullable=True, index=True
    )
    flow_type: Mapped[str] = mapped_column(String(24), nullable=False, default="material")
    actor_name: Mapped[str | None] = mapped_column(String(120))
    label: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    from_stage: Mapped[ProcessStage | None] = relationship(foreign_keys=[from_stage_id])
    to_stage: Mapped[ProcessStage | None] = relationship(foreign_keys=[to_stage_id])
