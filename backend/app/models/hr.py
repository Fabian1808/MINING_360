from __future__ import annotations

import uuid
from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, Integer, Numeric, String, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class HeadcountSnapshot(Base):
    __tablename__ = "headcount_snapshots"
    __table_args__ = (
        UniqueConstraint("code", name="uq_headcount_snapshots_code"),
        {"schema": "hr"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(30), nullable=False)
    period_label: Mapped[str] = mapped_column(String(40), nullable=False)
    period_start: Mapped[date] = mapped_column(Date, nullable=False)
    period_end: Mapped[date] = mapped_column(Date, nullable=False)
    gerencia_code: Mapped[str] = mapped_column(
        ForeignKey("organization.gerencias.code"), nullable=False, index=True
    )
    headcount: Mapped[int] = mapped_column(Integer, nullable=False)
    active_headcount: Mapped[int] = mapped_column(Integer, nullable=False)
    new_hires: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    terminations: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    absenteeism_pct: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False, default=0)
    overtime_hours: Mapped[float] = mapped_column(Numeric(12, 1), nullable=False, default=0)
    dataset_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("governance.datasets.id"), nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class Training(Base):
    __tablename__ = "trainings"
    __table_args__ = (UniqueConstraint("code", name="uq_trainings_code"), {"schema": "hr"})

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(30), nullable=False)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    training_type: Mapped[str] = mapped_column(String(60), nullable=False)
    gerencia_code: Mapped[str] = mapped_column(
        ForeignKey("organization.gerencias.code"), nullable=False, index=True
    )
    provider: Mapped[str] = mapped_column(String(140), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    hours: Mapped[int] = mapped_column(Integer, nullable=False)
    participants: Mapped[int] = mapped_column(Integer, nullable=False)
    completion_pct: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="completado")
    dataset_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("governance.datasets.id"), nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class AttendanceMetric(Base):
    __tablename__ = "attendance_metrics"
    __table_args__ = (
        UniqueConstraint("code", name="uq_attendance_metrics_code"),
        {"schema": "hr"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(30), nullable=False)
    period_label: Mapped[str] = mapped_column(String(40), nullable=False)
    period_start: Mapped[date] = mapped_column(Date, nullable=False)
    period_end: Mapped[date] = mapped_column(Date, nullable=False)
    gerencia_code: Mapped[str] = mapped_column(
        ForeignKey("organization.gerencias.code"), nullable=False, index=True
    )
    scheduled_hours: Mapped[float] = mapped_column(Numeric(12, 1), nullable=False)
    worked_hours: Mapped[float] = mapped_column(Numeric(12, 1), nullable=False)
    overtime_hours: Mapped[float] = mapped_column(Numeric(12, 1), nullable=False)
    absenteeism_pct: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    incidents: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    dataset_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("governance.datasets.id"), nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
