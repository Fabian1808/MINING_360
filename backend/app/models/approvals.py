from __future__ import annotations

import enum
import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ChangeRequestStatus(str, enum.Enum):
    PENDIENTE = "pendiente"
    APROBADO = "aprobado"
    RECHAZADO = "rechazado"


class ChangeRequest(Base):
    __tablename__ = "change_requests"
    __table_args__ = (
        UniqueConstraint("code", name="uq_change_requests_code"),
        {"schema": "governance"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(40), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    entity_code: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    justification: Mapped[str] = mapped_column(Text, nullable=False)
    current_snapshot: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    proposed_changes: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    status: Mapped[ChangeRequestStatus] = mapped_column(
        Enum(
            ChangeRequestStatus,
            name="change_request_status",
            native_enum=False,
            length=20,
            values_callable=lambda enum_cls: [item.value for item in enum_cls],
        ),
        nullable=False,
        default=ChangeRequestStatus.PENDIENTE,
        index=True,
    )
    requested_by_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("iam.users.id"), nullable=True
    )
    requested_by_email: Mapped[str | None] = mapped_column(String(160))
    reviewed_by_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("iam.users.id"), nullable=True
    )
    reviewed_by_email: Mapped[str | None] = mapped_column(String(160))
    review_note: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
