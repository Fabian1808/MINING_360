from __future__ import annotations

import uuid
from datetime import date, datetime

from geoalchemy2 import Geometry
from sqlalchemy import Date, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Domain(Base):
    """Dominio funcional de la empresa minera (nivel 1 del inventario de áreas)."""

    __tablename__ = "domains"
    __table_args__ = (UniqueConstraint("code", name="uq_domains_code"), {"schema": "organization"})

    code: Mapped[str] = mapped_column(String(40), primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    areas: Mapped[list[Area]] = relationship(back_populates="domain")


class Gerencia(Base):
    """Gerencia de primer nivel (11 gerencias) para organigrama y filtros por ámbito."""

    __tablename__ = "gerencias"
    __table_args__ = (UniqueConstraint("code", name="uq_gerencias_code"), {"schema": "organization"})

    code: Mapped[str] = mapped_column(String(20), primary_key=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    short_name: Mapped[str] = mapped_column(String(80), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    mission: Mapped[str | None] = mapped_column(Text)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    areas: Mapped[list[Area]] = relationship(back_populates="gerencia")
    employees: Mapped[list[Employee]] = relationship(back_populates="gerencia")


class Company(Base):
    __tablename__ = "companies"
    __table_args__ = (UniqueConstraint("code", name="uq_companies_code"), {"schema": "organization"})

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(40), nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    legal_name: Mapped[str | None] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    units: Mapped[list[MiningUnit]] = relationship(back_populates="company")


class MiningUnit(Base):
    __tablename__ = "mining_units"
    __table_args__ = (UniqueConstraint("code", name="uq_mining_units_code"), {"schema": "organization"})

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(40), nullable=False)
    company_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("organization.companies.id"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    mining_method: Mapped[str] = mapped_column(String(40), nullable=False)  # open_pit | underground
    primary_commodity: Mapped[str] = mapped_column(String(60), nullable=False)
    secondary_commodities: Mapped[list[str]] = mapped_column(
        ARRAY(String(40)), nullable=False, default=list
    )
    country: Mapped[str] = mapped_column(String(60), nullable=False, default="Perú")
    region: Mapped[str | None] = mapped_column(String(80))
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="operacion_demo")
    boundary: Mapped[object | None] = mapped_column(
        Geometry(geometry_type="POLYGON", srid=4326, spatial_index=False)
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    company: Mapped[Company] = relationship(back_populates="units")


class Area(Base):
    """Inventario jerárquico de áreas. Código estable = identificador de negocio."""

    __tablename__ = "areas"
    __table_args__ = (UniqueConstraint("code", name="uq_areas_code"), {"schema": "organization"})

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(30), nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    domain_code: Mapped[str] = mapped_column(
        ForeignKey("organization.domains.code"), nullable=False, index=True
    )
    parent_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("organization.areas.id"), nullable=True
    )
    gerencia_code: Mapped[str | None] = mapped_column(
        ForeignKey("organization.gerencias.code"), nullable=True, index=True
    )
    description: Mapped[str | None] = mapped_column(Text)
    owner_role: Mapped[str | None] = mapped_column(String(120))
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    domain: Mapped[Domain] = relationship(back_populates="areas")
    gerencia: Mapped[Gerencia | None] = relationship(back_populates="areas")
    parent: Mapped[Area | None] = relationship(remote_side="Area.id", back_populates="children")
    children: Mapped[list[Area]] = relationship(back_populates="parent", order_by="Area.sort_order")
    employees: Mapped[list[Employee]] = relationship(back_populates="area")


class Employee(Base):
    """Trabajador sintético de demostración con jefatura directa y gerencia explícita.

    El código (`EMP-####`) es la clave de negocio estable para org chart, búsqueda y
    futuros enlaces con activos, órdenes de trabajo y centro de datos.
    """

    __tablename__ = "employees"
    __table_args__ = (
        UniqueConstraint("code", name="uq_employees_code"),
        UniqueConstraint("email", name="uq_employees_email"),
        {"schema": "organization"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(20), nullable=False)
    full_name: Mapped[str] = mapped_column(String(180), nullable=False)
    position: Mapped[str] = mapped_column(String(180), nullable=False)
    email: Mapped[str] = mapped_column(String(200), nullable=False)
    gerencia_code: Mapped[str] = mapped_column(
        ForeignKey("organization.gerencias.code"), nullable=False, index=True
    )
    area_code: Mapped[str | None] = mapped_column(
        ForeignKey("organization.areas.code"), nullable=True, index=True
    )
    manager_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("organization.employees.id"), nullable=True, index=True
    )
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="activo")
    work_center: Mapped[str] = mapped_column(String(120), nullable=False)
    hire_date: Mapped[date | None] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    gerencia: Mapped[Gerencia] = relationship(back_populates="employees")
    area: Mapped[Area | None] = relationship(back_populates="employees")
    manager: Mapped[Employee | None] = relationship(
        remote_side="Employee.id", back_populates="direct_reports"
    )
    direct_reports: Mapped[list[Employee]] = relationship(
        back_populates="manager", order_by="Employee.code"
    )
