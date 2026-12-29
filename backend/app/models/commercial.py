from __future__ import annotations

import uuid
from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, Numeric, String, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Customer(Base):
    __tablename__ = "customers"
    __table_args__ = (UniqueConstraint("code", name="uq_customers_code"), {"schema": "commercial"})

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(30), nullable=False)
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    segment: Mapped[str] = mapped_column(String(80), nullable=False)
    country: Mapped[str] = mapped_column(String(80), nullable=False)
    contact_name: Mapped[str | None] = mapped_column(String(160))
    contact_email: Mapped[str | None] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="activo")
    dataset_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("governance.datasets.id"), nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class Shipment(Base):
    __tablename__ = "shipments"
    __table_args__ = (UniqueConstraint("code", name="uq_shipments_code"), {"schema": "commercial"})

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(30), nullable=False)
    customer_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("commercial.customers.id"), nullable=False, index=True
    )
    product: Mapped[str] = mapped_column(String(60), nullable=False)
    quantity_dry_tonnes: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False)
    copper_grade_pct: Mapped[float] = mapped_column(Numeric(6, 3), nullable=False)
    moisture_pct: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False, default=8.5)
    destination_port: Mapped[str] = mapped_column(String(120), nullable=False)
    departure_date: Mapped[date] = mapped_column(Date, nullable=False)
    arrival_date: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="programado")
    freight_cost_usd: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False, default=0)
    dataset_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("governance.datasets.id"), nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class Sale(Base):
    __tablename__ = "sales"
    __table_args__ = (UniqueConstraint("code", name="uq_sales_code"), {"schema": "commercial"})

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(30), nullable=False)
    customer_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("commercial.customers.id"), nullable=False, index=True
    )
    shipment_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("commercial.shipments.id"), nullable=True, index=True
    )
    sale_date: Mapped[date] = mapped_column(Date, nullable=False)
    product: Mapped[str] = mapped_column(String(60), nullable=False)
    quantity_tonnes: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False)
    price_usd_per_tonne: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    revenue_usd: Mapped[float] = mapped_column(Numeric(16, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="USD")
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="facturada")
    dataset_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("governance.datasets.id"), nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
