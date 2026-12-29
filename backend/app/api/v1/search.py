from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_, select

from app.api.deps import DbSession, require_permission
from app.core.permissions import EXECUTIVE_READ, has_permission
from app.models import (
    Area,
    Asset,
    Contract,
    Employee,
    Installation,
    KpiDefinition,
    KpiObservation,
    ProcessStage,
    Project,
    User,
)
from app.schemas.search import SearchResponse, SearchResult

SearchReader = Annotated[User, Depends(require_permission("search:read"))]

router = APIRouter(prefix="/search", tags=["Búsqueda global"])


@router.get("", response_model=SearchResponse)
def search(
    db: DbSession,
    user: SearchReader,
    q: str = Query(min_length=2, max_length=80),
) -> SearchResponse:
    term = q.strip()
    if len(term) < 2:
        return SearchResponse(query=term, results=[])
    fallback_href = "/" if has_permission(user, EXECUTIVE_READ) else "/areas"
    pattern = f"%{term}%"
    results: list[SearchResult] = []

    areas = db.scalars(
        select(Area)
        .where(or_(Area.code.ilike(pattern), Area.name.ilike(pattern)))
        .order_by(Area.sort_order)
        .limit(6)
    ).all()
    for area in areas:
        results.append(
            SearchResult(
                type="area", code=area.code, title=area.name,
                subtitle=f"Área · {area.domain_code}", href=f"/areas/{area.code}",
            )
        )

    installs = db.scalars(
        select(Installation)
        .where(or_(Installation.code.ilike(pattern), Installation.name.ilike(pattern)))
        .order_by(Installation.code)
        .limit(6)
    ).all()
    for inst in installs:
        results.append(
            SearchResult(
                type="installation", code=inst.code, title=inst.name,
                subtitle="Instalación · Gemelo digital", href=f"/digital-twin?installation={inst.code}",
            )
        )

    kpis = db.scalars(
        select(KpiDefinition)
        .where(or_(KpiDefinition.code.ilike(pattern), KpiDefinition.name.ilike(pattern)))
        .order_by(KpiDefinition.sort_order)
        .limit(6)
    ).all()
    for kpi in kpis:
        obs = db.scalar(
            select(KpiObservation)
            .where(KpiObservation.kpi_id == kpi.id)
            .order_by(KpiObservation.period_end.desc())
            .limit(1)
        )
        area = db.get(Area, obs.area_id) if obs and obs.area_id else None
        results.append(
            SearchResult(
                type="kpi", code=kpi.code, title=kpi.name,
                subtitle=f"Indicador · {kpi.domain_code}",
                href=f"/areas/{area.code}" if area else fallback_href,
            )
        )

    assets = db.scalars(
        select(Asset)
        .where(or_(Asset.code.ilike(pattern), Asset.name.ilike(pattern)))
        .order_by(Asset.code)
        .limit(5)
    ).all()
    for asset in assets:
        inst = db.get(Installation, asset.installation_id)
        results.append(
            SearchResult(
                type="asset", code=asset.code, title=asset.name,
                subtitle=f"Activo · {asset.asset_type}",
                href=f"/digital-twin?installation={inst.code}" if inst else "/digital-twin",
            )
        )

    projects = db.scalars(
        select(Project)
        .where(or_(Project.code.ilike(pattern), Project.name.ilike(pattern)))
        .order_by(Project.code)
        .limit(5)
    ).all()
    for project in projects:
        area = db.get(Area, project.area_id)
        results.append(
            SearchResult(
                type="project", code=project.code, title=project.name,
                subtitle="Proyecto · Portafolio CAPEX",
                href=f"/areas/{area.code}" if area else fallback_href,
            )
        )

    contracts = db.scalars(
        select(Contract)
        .where(
            or_(
                Contract.code.ilike(pattern),
                Contract.name.ilike(pattern),
                Contract.supplier_name.ilike(pattern),
            )
        )
        .order_by(Contract.code)
        .limit(5)
    ).all()
    for contract in contracts:
        area = db.get(Area, contract.area_id)
        results.append(
            SearchResult(
                type="contract", code=contract.code, title=contract.name,
                subtitle=f"Contrato · {contract.supplier_name}",
                href=f"/areas/{area.code}" if area else fallback_href,
            )
        )


    employees = db.scalars(
        select(Employee)
        .where(
            or_(
                Employee.code.ilike(pattern),
                Employee.full_name.ilike(pattern),
                Employee.position.ilike(pattern),
                Employee.email.ilike(pattern),
            )
        )
        .order_by(Employee.code)
        .limit(5)
    ).all()
    for employee in employees:
        results.append(
            SearchResult(
                type="employee",
                code=employee.code,
                title=employee.full_name,
                subtitle=f"Colaborador · {employee.position}",
                href=f"/organization?employee={employee.code}",
            )
        )

    stages = db.scalars(
        select(ProcessStage)
        .where(or_(ProcessStage.code.ilike(pattern), ProcessStage.name.ilike(pattern)))
        .order_by(ProcessStage.sequence)
        .limit(5)
    ).all()
    for stage in stages:
        results.append(
            SearchResult(
                type="process",
                code=stage.code,
                title=stage.name,
                subtitle=f"Proceso · Etapa {stage.sequence:02d} de la cadena de valor",
                href=f"/processes?stage={stage.code}",
            )
        )

    return SearchResponse(query=term, results=results[:30])
