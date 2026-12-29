from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import joinedload

from app.api.deps import DbSession, require_permission
from app.models import (
    BudgetLine,
    Contract,
    Material,
    MiningUnit,
    Project,
    User,
)
from app.schemas.executive import (
    BudgetTotalRead,
    DataBanner,
    ExecutiveOverview,
    ExecutiveSummary,
    ProjectSummary,
    UnitRead,
)
from app.schemas.control_center import ControlCenterResponse
from app.services.control_center_service import control_center_payload
from app.services.kpi_service import executive_kpis, sort_kpis_by_severity
from app.services.org_service import (
    area_basic,
    budget_line_read,
    build_domain_health,
    demo_as_of,
    evaluate_kpis,
    load_area_context,
    sum_budget,
)
from app.services.serializers import serialize_contract, serialize_material, serialize_project

ExecutiveReader = Annotated[User, Depends(require_permission("executive:read"))]

router = APIRouter(prefix="/executive", tags=["Executive Mining Control Center"])


@router.get("/overview", response_model=ExecutiveOverview)
def overview(db: DbSession, _user: ExecutiveReader) -> ExecutiveOverview:
    as_of = demo_as_of()
    domains, areas, area_by_id, domain_names = load_area_context(db)
    unit = db.scalar(select(MiningUnit).options(joinedload(MiningUnit.company)).limit(1))
    if unit is None:
        raise HTTPException(status_code=503, detail="La unidad minera no está inicializada.")

    kpis = executive_kpis(db, domain_names)
    alerts = sort_kpis_by_severity([k for k in kpis if k.status in ("critico", "alerta")])

    by_status = {"en_plan": 0, "alerta": 0, "critico": 0, "sin_datos": 0}
    for kpi in kpis:
        by_status[kpi.status] += 1

    all_kpis = evaluate_kpis(db)
    domain_health = build_domain_health(domains, all_kpis)
    domains_with_data = sum(1 for item in domain_health if item.kpi_count > 0)

    budget_rows = db.scalars(select(BudgetLine).order_by(BudgetLine.code)).all()
    area_codes = {a.id: a.code for a in areas}
    budget_lines = [budget_line_read(line, area_codes[line.area_id]) for line in budget_rows]
    totals = sum_budget(budget_lines)
    budget_totals = [
        BudgetTotalRead(category=category, **values)  # type: ignore[arg-type]
        for category, values in sorted(totals.items())
    ]

    projects = db.scalars(select(Project).order_by(Project.code)).all()
    project_reads = [serialize_project(p) for p in projects]
    total_pv = sum(float(p.budget) * float(p.planned_progress_pct) / 100.0 for p in projects)
    total_ev = sum(float(p.budget) * float(p.actual_progress_pct) / 100.0 for p in projects)
    total_cost = sum(p.actual_cost for p in project_reads)
    total_budget = sum(p.budget for p in project_reads)
    project_summary = ProjectSummary(
        total=len(projects),
        budget=total_budget,
        actual_cost=total_cost,
        weighted_spi=round(total_ev / total_pv, 3) if total_pv else None,
        weighted_cpi=round(total_ev / total_cost, 3) if total_cost else None,
        deviations_over_5pp=sum(1 for p in project_reads if p.schedule_variance_pp < -5.0),
    )

    materials = db.scalars(select(Material).order_by(Material.code)).all()
    critical_materials = [
        serialize_material(m)
        for m in materials
        if m.is_critical and float(m.stock_quantity) < float(m.reorder_point)
    ]
    contracts = [
        serialize_contract(c, as_of)
        for c in db.scalars(select(Contract).order_by(Contract.end_date)).all()
    ]
    expiring_contracts = [c for c in contracts if c.expiry_status in ("por_vencer", "vencido")]

    return ExecutiveOverview(
        as_of=as_of.isoformat(),
        unit=UnitRead(
            code=unit.code,
            name=unit.name,
            commodity=unit.primary_commodity,
            mining_method=unit.mining_method,
            country=unit.country,
            region=unit.region,
            status=unit.status,
        ),
        banner=DataBanner(
            classification="synthetic_demo",
            classification_label="Datos sintéticos de demostración",
            message=(
                "Unidad minera ficticia. Los indicadores provienen de un conjunto sintético trazable; "
                "no representan a ninguna empresa ni operación real. Los indicadores sin dato se muestran como «Sin datos»."
            ),
            as_of=as_of.isoformat(),
            period_label=kpis[0].period_label if kpis and kpis[0].period_label else "",
        ),
        summary=ExecutiveSummary(
            kpi_total=len(kpis),
            by_status=by_status,  # type: ignore[arg-type]
            domains_with_data=domains_with_data,
            domains_total=len(domains),
            areas_total=len(areas),
        ),
        kpis=kpis,
        alerts=alerts,
        budget_totals=budget_totals,
        budget_lines=budget_lines,
        domain_health=domain_health,
        project_summary=project_summary,
        projects=project_reads,
        critical_materials=critical_materials,
        expiring_contracts=expiring_contracts,
    )


@router.get("/control-center", response_model=ControlCenterResponse)
def control_center(
    db: DbSession,
    _user: ExecutiveReader,
    start: str | None = Query(default=None, description="Mes inicial YYYY-MM"),
    end: str | None = Query(default=None, description="Mes final YYYY-MM"),
    compare_start: str | None = Query(default=None, description="Mes inicial de comparación YYYY-MM"),
    compare_end: str | None = Query(default=None, description="Mes final de comparación YYYY-MM"),
) -> ControlCenterResponse:
    try:
        payload = control_center_payload(
            db,
            start=start,
            end=end,
            compare_start=compare_start,
            compare_end=compare_end,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return ControlCenterResponse(**payload)
