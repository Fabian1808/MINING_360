from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import joinedload, selectinload

from app.api.deps import DbSession, require_permission
from app.models import (
    Asset,
    Contract,
    Dataset,
    Gerencia,
    HseIncident,
    Installation,
    Layer,
    Material,
    MiningUnit,
    Project,
    User,
)
from app.schemas.digital_twin import (
    BreadcrumbItem,
    GerenciaBrief,
    InstallationDetail,
    InstallationSummary,
    LayerRead,
    SceneResponse,
)
from app.seed.content_twin import CAMERA_HOME
from app.services import org_service
from app.services.kpi_service import dataset_ref
from app.services.org_service import (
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

DigitalTwinReader = Annotated[User, Depends(require_permission("digital_twin:read"))]

router = APIRouter(prefix="/digital-twin", tags=["Digital Mine 3D"])

SCENE_CODE = "DEMO-CU-OPENPIT"
SCENE_BANNER = (
    "Escena 3D de referencia de una mina de cobre a tajo abierto con planta concentradora. "
    "Unidad Minera Andes 360 es una entidad sintética de demostración."
)


def _layers(inst: Installation) -> list[LayerRead]:
    return [
        LayerRead(
            code=layer.code,
            name=layer.name,
            kind=layer.kind.value if hasattr(layer.kind, "value") else str(layer.kind),
            color=layer.color,
            description=layer.description,
            sort_order=layer.sort_order,
        )
        for layer in sorted(inst.layers, key=lambda item: item.sort_order)
    ]


def _load_all_installations(db: DbSession) -> list[Installation]:
    return list(
        db.scalars(
            select(Installation)
            .options(joinedload(Installation.area), selectinload(Installation.layers))
            .order_by(Installation.code)
        )
        .unique()
        .all()
    )


def _hierarchy(installations: list[Installation]) -> tuple[dict[str, str | None], dict[str, int]]:
    by_id = {inst.id: inst for inst in installations}
    parent_code: dict[str, str | None] = {}
    for inst in installations:
        parent = by_id.get(inst.parent_id) if inst.parent_id else None
        parent_code[inst.code] = parent.code if parent else None

    levels: dict[str, int] = {}

    def resolve(code: str, trail: set[str] | None = None) -> int:
        if code in levels:
            return levels[code]
        trail = set() if trail is None else trail
        if code in trail:
            levels[code] = 2
            return 2
        trail.add(code)
        parent = parent_code.get(code)
        level = 2 if parent is None else min(4, resolve(parent, trail) + 1)
        levels[code] = level
        return level

    for inst in installations:
        resolve(inst.code)
    return parent_code, levels


def _asset_statuses(db: DbSession) -> dict[str, list[str]]:
    grouped: dict[str, list[str]] = {}
    rows = db.execute(select(Asset.installation_id, Asset.status)).all()
    for installation_id, status in rows:
        value = status.value if hasattr(status, "value") else str(status)
        grouped.setdefault(installation_id, []).append(value)
    return grouped


def _health_from_assets(statuses: list[str]) -> str:
    if any(status == "fuera_de_servicio" for status in statuses):
        return "critico"
    if any(status == "en_mantenimiento" for status in statuses):
        return "alerta"
    return "en_plan" if statuses else "sin_datos"


def _build_summaries(
    db: DbSession,
    installations: list[Installation],
    *,
    all_installations: list[Installation] | None = None,
) -> list[InstallationSummary]:
    universe = all_installations if all_installations is not None else installations
    parent_code, levels = _hierarchy(universe)
    all_kpis = evaluate_kpis(db)
    gerencia_names = {g.code: g.name for g in db.scalars(select(Gerencia)).all()}
    asset_statuses = _asset_statuses(db)

    result: list[InstallationSummary] = []
    for inst in installations:
        kpi_statuses = [
            k.status
            for k in all_kpis
            if k.installation_code == inst.code and k.value is not None
        ]
        if kpi_statuses:
            health = worst_status(kpi_statuses)
        else:
            health = _health_from_assets(asset_statuses.get(inst.id, []))
        gerencia_code = inst.area.gerencia_code
        extra = inst.extra if isinstance(inst.extra, dict) else {}
        result.append(
            InstallationSummary(
                **org_service.installation_summary(
                    inst,
                    area_code=inst.area.code,
                    area_name=inst.area.name,
                    health=health,
                    parent_code=parent_code.get(inst.code),
                    level=levels.get(inst.code, 2),
                    gerencia_code=gerencia_code,
                    gerencia_name=gerencia_names.get(gerencia_code) if gerencia_code else None,
                    model_asset_url=extra.get("model_asset_url"),
                )
            )
        )
    return result


def _gerencia_briefs(db: DbSession, installations: list[Installation]) -> list[GerenciaBrief]:
    counts: dict[str | None, int] = {}
    for inst in installations:
        counts[inst.area.gerencia_code] = counts.get(inst.area.gerencia_code, 0) + 1
    rows = db.scalars(select(Gerencia).order_by(Gerencia.sort_order, Gerencia.code)).all()
    return [
        GerenciaBrief(
            code=g.code,
            name=g.name,
            short_name=g.short_name,
            installation_count=counts.get(g.code, 0),
        )
        for g in rows
    ]


@router.get("/scene", response_model=SceneResponse)
def scene(db: DbSession, _user: DigitalTwinReader) -> SceneResponse:
    unit = db.scalar(select(MiningUnit).limit(1))
    if unit is None:
        raise HTTPException(status_code=503, detail="La unidad minera no está inicializada.")
    layers = db.scalars(select(Layer).order_by(Layer.sort_order)).all()
    installations = _load_all_installations(db)
    summaries = _build_summaries(db, installations)
    return SceneResponse(
        scene_code=SCENE_CODE,
        scene_name=unit.name,
        unit_code=unit.code,
        unit_name=unit.name,
        commodity=unit.primary_commodity,
        mining_method=unit.mining_method,
        as_of=demo_as_of().isoformat(),
        data_banner=SCENE_BANNER,
        camera_home=CAMERA_HOME,
        layers=[
            LayerRead(
                code=layer.code,
                name=layer.name,
                kind=layer.kind.value if hasattr(layer.kind, "value") else str(layer.kind),
                color=layer.color,
                description=layer.description,
                sort_order=layer.sort_order,
            )
            for layer in layers
        ],
        gerencias=_gerencia_briefs(db, installations),
        installations=summaries,
    )


@router.get("/installations/{code}", response_model=InstallationDetail)
def installation_detail(code: str, db: DbSession, _user: DigitalTwinReader) -> InstallationDetail:
    inst = db.scalar(
        select(Installation)
        .where(Installation.code == code)
        .options(joinedload(Installation.area), selectinload(Installation.layers))
    )
    if inst is None:
        raise HTTPException(status_code=404, detail="Instalación no encontrada.")

    as_of = demo_as_of()
    area = inst.area
    domains, areas, area_by_id, domain_names = load_area_context(db)
    child_area_ids = [a.id for a in areas if a.parent_id == area.id]
    incident_area_ids = [area.id, *child_area_ids]

    all_installations = _load_all_installations(db)
    summaries = _build_summaries(db, all_installations)
    summary_by_code = {item.code: item for item in summaries}
    by_id = {item.id: item for item in all_installations}
    summary = summary_by_code[inst.code]
    children = [item for item in summaries if item.parent_code == code]
    children.sort(key=lambda item: (item.level, item.code))

    chain: list[Installation] = []
    cursor: Installation | None = inst
    while cursor is not None:
        chain.append(cursor)
        cursor = by_id.get(cursor.parent_id) if cursor.parent_id else None
    chain.reverse()
    unit = db.scalar(select(MiningUnit).limit(1))
    breadcrumb = [
        BreadcrumbItem(
            level=1,
            kind="unit",
            code=unit.code if unit else "UNIDAD",
            name=unit.name if unit else "Unidad Minera",
            installation_code=None,
            status_kind=None,
        )
    ]
    for idx, node in enumerate(chain, start=2):
        node_summary = summary_by_code[node.code]
        breadcrumb.append(
            BreadcrumbItem(
                level=idx,
                kind="installation",
                code=node.code,
                name=node.name,
                installation_code=node.code,
                status_kind=node_summary.status_kind,
            )
        )

    kpis = evaluate_kpis(db, installation_id=inst.id)
    assets = db.scalars(
        select(Asset).where(Asset.installation_id == inst.id).order_by(Asset.code)
    ).all()
    materials = db.scalars(
        select(Material).where(Material.warehouse_id == inst.id).order_by(Material.code)
    ).all()
    contracts = db.scalars(
        select(Contract).where(Contract.area_id == area.id).order_by(Contract.end_date)
    ).all()
    projects = db.scalars(
        select(Project).where(Project.area_id == area.id).order_by(Project.code)
    ).all()
    incidents = db.scalars(
        select(HseIncident).where(HseIncident.area_id.in_(incident_area_ids)).order_by(HseIncident.incident_date.desc())
    ).all()

    dataset_cache: dict = {}

    def resolve_dataset(dataset_id):
        if dataset_id not in dataset_cache:
            dataset_cache[dataset_id] = dataset_ref(db.get(Dataset, dataset_id))
        return dataset_cache[dataset_id]

    asset_reads = [serialize_asset(a, resolve_dataset) for a in assets]
    material_reads = [serialize_material(m) for m in materials]
    contract_reads = [serialize_contract(c, as_of) for c in contracts]
    project_reads = [serialize_project(p) for p in projects]
    incident_reads = [serialize_incident(i) for i in incidents]

    dataset_refs: dict[str, object] = {}
    for kpi in kpis:
        if kpi.dataset:
            dataset_refs[kpi.dataset.code] = kpi.dataset
    for asset in asset_reads:
        if asset.dataset:
            dataset_refs[asset.dataset.code] = asset.dataset
    if not dataset_refs and inst.dataset_id:
        ref = resolve_dataset(inst.dataset_id)
        if ref:
            dataset_refs[ref.code] = ref

    has_data = bool(
        kpis
        or asset_reads
        or material_reads
        or contract_reads
        or project_reads
        or incident_reads
        or children
    )
    note = (
        "La instalación tiene registros operativos, activos o indicadores trazables en el periodo de corte."
        if has_data
        else "No hay indicadores ni registros operativos cargados para esta instalación en el periodo. "
        "El panel muestra la entidad y su área responsable; no se inventan valores."
    )

    return InstallationDetail(
        installation=summary,
        area_code=area.code,
        area_name=area.name,
        area_domain_code=area.domain_code,
        breadcrumb=breadcrumb,
        children=children,
        layers=_layers(inst),
        kpis=kpis,
        assets=asset_reads,
        materials=material_reads,
        contracts=contract_reads,
        projects=project_reads,
        incidents=incident_reads,
        datasets=list(dataset_refs.values()),  # type: ignore[arg-type]
        data_available=has_data,
        availability_note=note,
    )
