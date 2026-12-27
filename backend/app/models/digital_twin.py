from __future__ import annotations

import enum
import uuid
from datetime import datetime

from geoalchemy2 import Geometry
from sqlalchemy import (
    Column,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    Table,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class LayerKind(str, enum.Enum):
    PHYSICAL = "physical"
    INSIGHT = "insight"


class Layer(Base):
    __tablename__ = "layers"
    __table_args__ = (UniqueConstraint("code", name="uq_layers_code"), {"schema": "digital_twin"})

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(40), nullable=False)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    kind: Mapped[LayerKind] = mapped_column(
        Enum(
            LayerKind,
            name="layer_kind",
            native_enum=False,
            length=12,
            values_callable=lambda enum_cls: [item.value for item in enum_cls],
        ),
        nullable=False,
    )
    color: Mapped[str] = mapped_column(String(9), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    installations: Mapped[list[Installation]] = relationship(
        secondary="digital_twin.installation_layers", back_populates="layers"
    )


installation_layers = Table(
    "installation_layers",
    Base.metadata,
    Column(
        "installation_id",
        UUID(as_uuid=True),
        ForeignKey("digital_twin.installations.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "layer_id",
        UUID(as_uuid=True),
        ForeignKey("digital_twin.layers.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    schema="digital_twin",
)


class Installation(Base):
    """Instalación/activo del gemelo digital. Código estable = vínculo escena 3D ↔ BD."""

    __tablename__ = "installations"
    __table_args__ = (
        UniqueConstraint("code", name="uq_installations_code"),
        {"schema": "digital_twin"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(30), nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    installation_type: Mapped[str] = mapped_column(String(50), nullable=False)
    area_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("organization.areas.id"), nullable=False, index=True
    )
    parent_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("digital_twin.installations.id"), nullable=True
    )
    # Coordenadas locales de la escena (metros de referencia) y coordenada proyectada PostGIS.
    local_x: Mapped[float] = mapped_column(Float, nullable=False)
    local_y: Mapped[float] = mapped_column(Float, nullable=False)
    local_z: Mapped[float] = mapped_column(Float, nullable=False)
    rotation_y: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    scale: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    model_key: Mapped[str] = mapped_column(String(50), nullable=False)
    geom: Mapped[object | None] = mapped_column(
        Geometry(geometry_type="POINT", srid=32718, spatial_index=False)
    )
    extra: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    dataset_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("governance.datasets.id"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    area: Mapped["Area"] = relationship()  # type: ignore[name-defined]  # noqa: F821
    layers: Mapped[list[Layer]] = relationship(
        secondary=installation_layers, back_populates="installations"
    )
