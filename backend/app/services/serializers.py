from __future__ import annotations

from datetime import date

from app.models import Asset, Contract, HseIncident, Material, Project
from app.schemas.digital_twin import (
    AssetRead,
    ContractRead,
    IncidentRead,
    MaterialRead,
    ProjectRead,
)
from app.seed.content_business import ASSET_STATUS_LABELS, INCIDENT_TYPE_LABELS


def _f(value: float | int | None) -> float | None:
    return float(value) if value is not None else None


def asset_status_label(value: object) -> str:
    key = value.value if hasattr(value, "value") else str(value)
    return ASSET_STATUS_LABELS.get(key, key)


def serialize_asset(asset: Asset, dataset_resolver=None) -> AssetRead:
    return AssetRead(
        code=asset.code,
        name=asset.name,
        asset_type=asset.asset_type,
        status=asset.status.value if hasattr(asset.status, "value") else str(asset.status),
        status_label=asset_status_label(asset.status),
        criticality=asset.criticality,
        availability_pct=_f(asset.availability_pct),
        operating_hours_ytd=_f(asset.operating_hours_ytd),
        maintenance_cost_ytd=_f(asset.maintenance_cost_ytd),
        mtbf_hours=_f(asset.mtbf_hours),
        mttr_hours=_f(asset.mttr_hours),
        dataset=dataset_resolver(asset.dataset_id) if dataset_resolver else None,
    )


def serialize_material(material: Material) -> MaterialRead:
    stock = float(material.stock_quantity)
    reorder = float(material.reorder_point)
    if stock < reorder:
        status, label = "bajo_minimo", "Bajo stock mínimo"
    elif stock < reorder * 1.2:
        status, label = "en_riesgo", "Cobertura ajustada"
    else:
        status, label = "normal", "Stock normal"
    cover = round(stock / reorder, 2) if reorder > 0 else None
    return MaterialRead(
        code=material.code,
        name=material.name,
        category=material.category,
        unit=material.unit,
        stock_quantity=stock,
        reorder_point=reorder,
        unit_cost=float(material.unit_cost),
        lead_time_days=material.lead_time_days,
        criticality=material.criticality,
        is_critical=bool(material.is_critical),
        stock_status=status,  # type: ignore[arg-type]
        stock_status_label=label,
        stock_cover_ratio=cover,
    )


def serialize_contract(contract: Contract, as_of: date) -> ContractRead:
    days = (contract.end_date - as_of).days
    if days < 0:
        expiry_status, label = "vencido", f"Vencido hace {abs(days)} días"
    elif days <= 30:
        expiry_status, label = "por_vencer", f"Vence en {days} días"
    else:
        expiry_status, label = "vigente", f"Vigente por {days} días"
    return ContractRead(
        code=contract.code,
        name=contract.name,
        supplier_name=contract.supplier_name,
        category=contract.category,
        amount=float(contract.amount),
        currency=contract.currency,
        start_date=contract.start_date.isoformat(),
        end_date=contract.end_date.isoformat(),
        status=contract.status,
        days_to_expiry=days,
        expiry_status=expiry_status,  # type: ignore[arg-type]
        expiry_label=label,
    )


def serialize_project(project: Project) -> ProjectRead:
    planned = float(project.planned_progress_pct)
    actual = float(project.actual_progress_pct)
    budget = float(project.budget)
    cost = float(project.actual_cost)
    spi = round(actual / planned, 3) if planned > 0 else None
    earned_value = budget * actual / 100.0
    cpi = round(earned_value / cost, 3) if cost > 0 else None
    return ProjectRead(
        code=project.code,
        name=project.name,
        description=project.description,
        status=project.status,
        budget=budget,
        actual_cost=cost,
        planned_progress_pct=planned,
        actual_progress_pct=actual,
        schedule_variance_pp=round(actual - planned, 1),
        spi=spi,
        cpi=cpi,
        planned_start=project.planned_start.isoformat(),
        planned_end=project.planned_end.isoformat(),
    )


def serialize_incident(incident: HseIncident) -> IncidentRead:
    return IncidentRead(
        code=incident.code,
        incident_date=incident.incident_date.isoformat(),
        incident_type=incident.incident_type,
        incident_type_label=INCIDENT_TYPE_LABELS.get(incident.incident_type, incident.incident_type),
        severity=incident.severity,
        description=incident.description,
        status=incident.status,
    )


def days_until(end_date: date, as_of: date) -> int:
    return (end_date - as_of).days
