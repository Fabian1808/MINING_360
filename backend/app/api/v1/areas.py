from collections import defaultdict
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import or_, select
from sqlalchemy.orm import joinedload, selectinload

from app.api.deps import DbSession, require_permission
from app.models import (
    Area,
    Asset,
    BudgetLine,
    Contract,
    Dataset,
    HseIncident,
    Installation,
    Material,
    ProcessStage,
    Project,
    User,
)
from app.schemas.organization import (
    AreaDetailResponse,
    AreaInventoryResponse,
    DomainInventario,
    ProcessStageBrief,
)
from app.services.kpi_service import STATUS_LABELS, dataset_ref
from app.services.org_service import (
    area_basic,
    area_node,
    budget_line_read,
    build_status_counts,
    compute_area_health,
    demo_as_of,
    evaluate_kpis,
    load_area_context,
    worst_status,
)
from app.services.serializers import (
    serialize_asset,
    serialize_contract,
    serialize_incident,
    serialize_material,
    serialize_project,
)

AreasReader = Annotated[User, Depends(require_permission("areas:read"))]

router = APIRouter(prefix="/areas", tags=["Inventario de áreas"])


@router.get("", response_model=AreaInventoryResponse)
def inventory(db: DbSession, _user: AreasReader) -> AreaInventoryResponse:
    domains, areas, area_by_id, domain_names = load_area_context(db)
    all_kpis = evaluate_kpis(db)
    health = compute_area_health(areas, all_kpis)

    children_map: dict = defaultdict(list)
    for area in areas:
        children_map[area.parent_id].append(area)

    result_domains: list[DomainInventario] = []
    for domain in domains:
        domain_areas = [a for a in areas if a.domain_code == domain.code]
        roots = [a for a in domain_areas if a.parent_id is None]
        nodes = [area_node(root, children_map, health, domain_names, area_by_id) for root in roots]
        observed = [health[a.code]["status"] for a in domain_areas if health[a.code]["has_data"]]
        status = worst_status(observed)
        result_domains.append(
            DomainInventario(
                code=domain.code,
                name=domain.name,
                description=domain.description,
                status=status,
                status_label=STATUS_LABELS[status] if observed else "Sin indicadores cargados",
                area_count=len(domain_areas),
                areas=nodes,
            )
        )

    return AreaInventoryResponse(
        total_areas=len(areas),
        total_domains=len(domains),
        domains=result_domains,
    )


@router.get("/{code}", response_model=AreaDetailResponse)
def detail(code: str, db: DbSession, _user: AreasReader) -> AreaDetailResponse:
    domains, areas, area_by_id, domain_names = load_area_context(db)
    area = next((a for a in areas if a.code == code), None)
    if area is None:
        raise HTTPException(status_code=404, detail="Área no encontrada.")

    all_kpis = evaluate_kpis(db)
    health = compute_area_health(areas, all_kpis)
    children_map: dict = defaultdict(list)
    for item in areas:
        children_map[item.parent_id].append(item)

    path: list[Area] = []
    cursor: Area | None = area
    while cursor is not None:
        path.append(cursor)
        cursor = area_by_id.get(cursor.parent_id) if cursor.parent_id else None
    path.reverse()

    installations = db.scalars(
        select(Installation)
        .where(Installation.area_id == area.id)
        .options(joinedload(Installation.area), selectinload(Installation.layers))
        .order_by(Installation.code)
    ).unique().all()
    installation_ids = [inst.id for inst in installations]

    kpis = evaluate_kpis(db, area_id=area.id, installation_ids=installation_ids)

    budget_lines_db = db.scalars(
        select(BudgetLine).where(BudgetLine.area_id == area.id).order_by(BudgetLine.code)
    ).all()
    budget_lines = [budget_line_read(line, area.code) for line in budget_lines_db]

    asset_condition = Asset.area_id == area.id
    if installation_ids:
        asset_condition = or_(asset_condition, Asset.installation_id.in_(installation_ids))
    assets = db.scalars(select(Asset).where(asset_condition).order_by(Asset.code)).all()
    materials = db.scalars(
        select(Material).where(Material.area_id == area.id).order_by(Material.code)
    ).all()
    contracts = db.scalars(
        select(Contract).where(Contract.area_id == area.id).order_by(Contract.end_date)
    ).all()
    projects = db.scalars(
        select(Project).where(Project.area_id == area.id).order_by(Project.code)
    ).all()
    incidents = db.scalars(
        select(HseIncident).where(HseIncident.area_id == area.id).order_by(HseIncident.incident_date.desc())
    ).all()
    stages = db.scalars(
        select(ProcessStage).where(ProcessStage.area_id == area.id).order_by(ProcessStage.sequence)
    ).all()

    # Trazabilidad: recolectar datasets usados por todos los registros del área.
    dataset_refs = {kpi.dataset.code: kpi.dataset for kpi in kpis if kpi.dataset}
    dataset_ids: set = set()
    for line in budget_lines_db:
        dataset_ids.add(line.dataset_id)
    for coll in (assets, materials, contracts, projects, incidents, stages, installations):
        for item in coll:
            ds_id = getattr(item, "dataset_id", None)
            if ds_id:
                dataset_ids.add(ds_id)

    loaded_datasets = (
        db.scalars(
            select(Dataset)
            .options(joinedload(Dataset.source))
            .where(Dataset.id.in_(dataset_ids))
        )
        .unique()
        .all()
        if dataset_ids
        else []
    )
    for ds in loaded_datasets:
        dataset_refs[ds.code] = dataset_ref(ds)

    def resolve_dataset(dataset_id):
        for ds in loaded_datasets:
            if ds.id == dataset_id:
                return dataset_ref(ds)
        return None

    as_of = demo_as_of()
    health_entry = health.get(area.code, {"status": "sin_datos", "has_data": False})
    status = health_entry["status"]
    status_label = STATUS_LABELS[status] if health_entry.get("has_data") else "Sin datos"

    children = [
        area_node(child, children_map, health, domain_names, area_by_id)
        for child in children_map.get(area.id, [])
    ]

    return AreaDetailResponse(
        area=area_basic(area, domain_names, area_by_id),
        path=[area_basic(item, domain_names, area_by_id) for item in path],
        status=status,
        status_label=status_label,
        children=children,
        kpis=kpis,
        budget_lines=budget_lines,
        installations=[
            _installation(
                inst,
                worst_status(
                    [
                        k.status
                        for k in all_kpis
                        if k.installation_code == inst.code and k.value is not None
                    ]
                ),
            )
            for inst in installations
        ],
        assets=[serialize_asset(a, resolve_dataset) for a in assets],
        materials=[serialize_material(m) for m in materials],
        contracts=[serialize_contract(c, as_of) for c in contracts],
        projects=[serialize_project(p) for p in projects],
        incidents=[serialize_incident(i) for i in incidents],
        process_stages=[
            ProcessStageBrief(code=s.code, name=s.name, sequence=s.sequence) for s in stages
        ],
        datasets=list(dataset_refs.values()),  # type: ignore[arg-type]
    )


def _installation(inst: Installation, health: str):
    from app.schemas.digital_twin import InstallationSummary
    from app.services.org_service import installation_summary

    # El estado de la instalación se calcula con sus propios KPI; si no tiene, queda «Sin datos».
    return InstallationSummary(
        **installation_summary(
            inst, area_code=inst.area.code, area_name=inst.area.name, health=health
        )
    )
