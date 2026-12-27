from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import joinedload, selectinload

from app.api.deps import DbSession, require_permission
from app.models import (
    Asset,
    Contract,
    Dataset,
    HseIncident,
    Installation,
    Material,
    MiningUnit,
    Project,
    User,
)
from app.schemas.digital_twin import (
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
    "Unidad Minera Cerro Andino es una entidad sintética de demostración."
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


def _summaries(db: DbSession, installations: list[Installation]):
    all_kpis = evaluate_kpis(db)
    health_by_inst: dict[str, str] = {}
    for inst in installations:
        statuses = [
            k.status
            for k in all_kpis
            if k.installation_code == inst.code and k.value is not None
        ]
        health_by_inst[inst.code] = worst_status(statuses)
    return [
        org_service.installation_summary(
            inst,
            area_code=inst.area.code,
            area_name=inst.area.name,
            health=health_by_inst[inst.code],
        )
        for inst in installations
    ]


@router.get("/scene", response_model=SceneResponse)
def scene(db: DbSession, _user: DigitalTwinReader) -> SceneResponse:
    unit = db.scalar(select(MiningUnit).limit(1))
    if unit is None:
        raise HTTPException(status_code=503, detail="La unidad minera no está inicializada.")
    from app.models import Layer

    layers = db.scalars(select(Layer).order_by(Layer.sort_order)).all()
    installations = db.scalars(
        select(Installation)
        .options(joinedload(Installation.area), selectinload(Installation.layers))
        .order_by(Installation.code)
    ).unique().all()
    summaries = [InstallationSummary(**s) for s in _summaries(db, list(installations))]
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

    statuses = [k.status for k in kpis if k.value is not None]
    status = worst_status(statuses)
    summary = InstallationSummary(
        **org_service.installation_summary(
            inst, area_code=area.code, area_name=area.name, health=status
        )
    )

    has_data = bool(statuses or asset_reads or material_reads or contract_reads or project_reads or incident_reads)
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
