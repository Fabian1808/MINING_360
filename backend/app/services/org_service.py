from __future__ import annotations

from collections import defaultdict
from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Area,
    BudgetLine,
    Domain,
    Installation,
    KpiDefinition,
    KpiObservation,
)
from app.schemas.executive import BudgetLineRead, DomainHealth, StatusCounts
from app.schemas.kpi import KpiRead, KpiStatus
from app.schemas.organization import AreaBasic, AreaNode
from app.services.kpi_service import (
    STATUS_LABELS,
    build_kpi_read,
    get_latest_observations,
    sort_kpis_by_severity,
)

STATUS_SEVERITY: dict[KpiStatus, int] = {"critico": 0, "alerta": 1, "sin_datos": 2, "en_plan": 3}


def worst_status(statuses: list[KpiStatus]) -> KpiStatus:
    if not statuses:
        return "sin_datos"
    return min(statuses, key=lambda item: STATUS_SEVERITY[item])


def evaluate_kpis(
    db: Session,
    *,
    area_id: UUID | None = None,
    installation_ids: list[UUID] | None = None,
    installation_id: UUID | None = None,
) -> list[KpiRead]:
    definitions = db.scalars(
        select(KpiDefinition).order_by(KpiDefinition.sort_order, KpiDefinition.code)
    ).all()
    domain_names = {d.code: d.name for d in db.scalars(select(Domain)).all()}
    if area_id is not None or installation_id is not None:
        latest = get_latest_observations(
            db,
            area_id=area_id,
            installation_ids=installation_ids,
            installation_id=installation_id,
        )
        return [
            build_kpi_read(
                definition,
                latest.get(str(definition.id)),
                domain_name=domain_names.get(definition.domain_code),
            )
            for definition in definitions
            if str(definition.id) in latest
        ]
    latest = get_latest_observations(db)
    return [
        build_kpi_read(
            definition,
            latest.get(str(definition.id)),
            domain_name=domain_names.get(definition.domain_code),
        )
        for definition in definitions
    ]


def build_status_counts(kpis: list[KpiRead]) -> StatusCounts:
    counts = StatusCounts()
    for kpi in kpis:
        setattr(counts, kpi.status, getattr(counts, kpi.status) + 1)
    return counts


def load_area_context(db: Session):
    domains = db.scalars(select(Domain).order_by(Domain.sort_order)).all()
    areas = db.scalars(select(Area).order_by(Area.sort_order, Area.code)).all()
    area_by_id = {a.id: a for a in areas}
    domain_names = {d.code: d.name for d in domains}
    return domains, areas, area_by_id, domain_names


def compute_area_health(areas: list[Area], all_kpis: list[KpiRead]) -> dict[str, dict]:
    """Salud por área: peor estado entre sus KPI directos y los de sus descendientes."""
    direct: dict[str, list[KpiRead]] = defaultdict(list)
    for kpi in all_kpis:
        if kpi.area_code and kpi.value is not None:
            direct[kpi.area_code].append(kpi)

    children: dict[UUID | None, list[Area]] = defaultdict(list)
    for area in areas:
        children[area.parent_id].append(area)

    memo: dict[str, dict] = {}

    def visit(area: Area) -> dict:
        own = direct.get(area.code, [])
        own_statuses: list[KpiStatus] = [k.status for k in own]
        descendant_statuses: list[KpiStatus] = list(own_statuses)
        for child in children.get(area.id, []):
            descendant_statuses.extend(visit(child)["_descendant_statuses"])
        status = worst_status(descendant_statuses)
        result = {
            "status": status,
            "status_label": STATUS_LABELS[status],
            "kpi_count": len(own),
            "total_kpi_count": len(descendant_statuses),
            "has_data": bool(descendant_statuses),
            "_own_statuses": own_statuses,
            "_descendant_statuses": descendant_statuses,
        }
        memo[area.code] = result
        return result

    for area in areas:
        if area.parent_id is None:
            visit(area)
    return memo


def build_domain_health(domains: list[Domain], all_kpis: list[KpiRead]) -> list[DomainHealth]:
    result: list[DomainHealth] = []
    observed = [k for k in all_kpis if k.value is not None]
    for domain in domains:
        kpis = [k for k in observed if k.domain_code == domain.code]
        counts = build_status_counts(kpis)
        if not kpis:
            status: KpiStatus = "sin_datos"
        else:
            status = worst_status([k.status for k in kpis])
        issues = sort_kpis_by_severity([k for k in kpis if k.status in ("critico", "alerta")])[:4]
        result.append(
            DomainHealth(
                code=domain.code,
                name=domain.name,
                status=status,
                status_label=(
                    STATUS_LABELS[status] if kpis else "Sin indicadores cargados"
                ),
                kpi_count=len(kpis),
                counts=counts,
                top_issues=issues,
            )
        )
    return result


def area_basic(area: Area, domain_names: dict[str, str], area_by_id: dict[UUID, Area]) -> AreaBasic:
    parent = area_by_id.get(area.parent_id) if area.parent_id else None
    return AreaBasic(
        code=area.code,
        name=area.name,
        domain_code=area.domain_code,
        domain_name=domain_names.get(area.domain_code, area.domain_code),
        parent_code=parent.code if parent else None,
        owner_role=area.owner_role,
        description=area.description,
    )


def area_node(
    area: Area,
    children_map: dict[UUID | None, list[Area]],
    health: dict[str, dict],
    domain_names: dict[str, str],
    area_by_id: dict[UUID, Area],
) -> AreaNode:
    h = health.get(area.code, {})
    status: KpiStatus = h.get("status", "sin_datos")
    nodes = [
        area_node(child, children_map, health, domain_names, area_by_id)
        for child in children_map.get(area.id, [])
    ]
    basic = area_basic(area, domain_names, area_by_id)
    return AreaNode(
        **basic.model_dump(),
        status=status,
        status_label=STATUS_LABELS[status],
        kpi_count=h.get("total_kpi_count", 0),
        has_data=bool(h.get("has_data", False)),
        children=nodes,
    )


def budget_line_read(line: BudgetLine, area_code: str) -> BudgetLineRead:
    approved = float(line.approved_amount)
    committed = float(line.committed_amount)
    executed = float(line.executed_amount)
    category = line.category.value if hasattr(line.category, "value") else str(line.category)
    return BudgetLineRead(
        code=line.code,
        name=line.name,
        area_code=area_code,
        category=category,  # type: ignore[arg-type]
        approved=approved,
        committed=committed,
        executed=executed,
        available=round(approved - committed, 2),
        execution_pct=round(executed / approved * 100, 2) if approved else 0.0,
        committed_pct=round(committed / approved * 100, 2) if approved else 0.0,
        currency=line.currency,
    )


def sum_budget(lines: list[BudgetLineRead]) -> dict:
    by_category: dict[str, dict[str, float]] = {}
    for line in lines:
        bucket = by_category.setdefault(
            line.category, {"approved": 0.0, "committed": 0.0, "executed": 0.0}
        )
        bucket["approved"] += line.approved
        bucket["committed"] += line.committed
        bucket["executed"] += line.executed
    result = {}
    for category, values in by_category.items():
        approved = values["approved"]
        result[category] = {
            **values,
            "available": approved - values["committed"],
            "execution_pct": round(values["executed"] / approved * 100, 2) if approved else 0.0,
            "committed_pct": round(values["committed"] / approved * 100, 2) if approved else 0.0,
        }
    return result


def installation_summary(
    install: Installation,
    *,
    area_code: str,
    area_name: str,
    health: str,
    parent_code: str | None = None,
    level: int = 2,
    gerencia_code: str | None = None,
    gerencia_name: str | None = None,
    model_asset_url: str | None = None,
) -> dict:
    layer_codes = sorted(layer.code for layer in install.layers)
    labels = {
        "en_plan": "En plan",
        "alerta": "Desviación moderada",
        "critico": "Desviación crítica",
        "sin_datos": "Sin datos",
    }
    return {
        "code": install.code,
        "name": install.name,
        "description": install.description,
        "installation_type": install.installation_type,
        "model_key": install.model_key,
        "area_code": area_code,
        "area_name": area_name,
        "parent_code": parent_code,
        "level": level,
        "gerencia_code": gerencia_code,
        "gerencia_name": gerencia_name,
        "model_asset_url": model_asset_url,
        "local_x": install.local_x,
        "local_y": install.local_y,
        "local_z": install.local_z,
        "rotation_y": install.rotation_y,
        "scale": install.scale,
        "layers": layer_codes,
        "status": health,
        "status_label": labels[health],
        "status_kind": health,
    }


def as_float(value: Decimal | float | int | None) -> float | None:
    return float(value) if value is not None else None


def demo_as_of() -> date:
    from app.core.config import get_settings

    return date.fromisoformat(get_settings().demo_as_of)
