from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import or_, select
from sqlalchemy.orm import joinedload, selectinload

from app.api.deps import DbSession, require_permission
from app.models import (
    Asset,
    Contract,
    Dataset,
    Employee,
    Gerencia,
    HseIncident,
    Installation,
    Layer,
    Material,
    MiningUnit,
    ProcessStage,
    Project,
    PurchaseOrder,
    PurchaseRequest,
    Supplier,
    User,
    WorkOrder,
)
from app.schemas.digital_twin import (
    BreadcrumbItem,
    GerenciaBrief,
    InstallationDetail,
    InstallationSummary,
    LayerRead,
    MaintenanceSummary,
    ProcessStageLink,
    PurchaseOrderRead,
    SceneResponse,
    SupplySummary,
    WorkOrderRead,
)
from app.seed.content_twin import CAMERA_HOME
from app.services import org_chart_service, org_service
from app.services.gerencias_service import (
    PURCHASE_STATUS_LABELS,
    WO_STATUS_LABELS,
    WO_TYPE_LABELS,
)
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
OPEN_WO_STATUSES = {"abierta", "programada", "en_ejecucion", "vencida"}
PENDING_PO_STATUSES = ("emitida", "aprobada", "en_transito")
MISSING = "Sin datos"


def _label(mapping: dict[str, str], value: str | None) -> str:
    if not value:
        return MISSING
    return mapping.get(value, value.replace("_", " ").capitalize())


def _ancestor_areas(area, area_by_id):
    chain = []
    seen = set()
    cursor = area
    while cursor is not None and cursor.id not in seen:
        seen.add(cursor.id)
        chain.append(cursor)
        cursor = area_by_id.get(cursor.parent_id) if cursor.parent_id else None
    return chain


def _subtree_installations(root: Installation, all_installations: list[Installation]) -> list[Installation]:
    children_by_parent: dict = {}
    for item in all_installations:
        children_by_parent.setdefault(item.parent_id, []).append(item)
    result: list[Installation] = []
    stack = [root]
    seen = set()
    while stack:
        current = stack.pop()
        if current.id in seen:
            continue
        seen.add(current.id)
        result.append(current)
        stack.extend(children_by_parent.get(current.id, []))
    return result


def _relevant_area_ids(
    inst: Installation,
    area,
    all_installations: list[Installation],
    area_by_id,
) -> set:
    ids = {item.id for item in _ancestor_areas(area, area_by_id)}
    for item in _subtree_installations(inst, all_installations):
        ids.add(item.area_id)
    return ids


def _employee_report_counts(employees: list[Employee]) -> dict:
    counts: dict = {}
    for employee in employees:
        if employee.manager_id is not None:
            counts[employee.manager_id] = counts.get(employee.manager_id, 0) + 1
    return counts


def _resolve_responsible(area, area_by_id, employees, report_counts, by_id):
    for candidate in _ancestor_areas(area, area_by_id):
        members = [
            employee
            for employee in employees
            if employee.area_code == candidate.code and employee.status == "activo"
        ]
        if not members:
            continue
        owner = (candidate.owner_role or "").strip().casefold()

        def sort_key(employee: Employee):
            role_match = 1 if owner and employee.position.strip().casefold() == owner else 0
            return (-role_match, -report_counts.get(employee.id, 0), employee.code)

        chosen = sorted(members, key=sort_key)[0]
        manager = by_id.get(chosen.manager_id) if chosen.manager_id else None
        return org_chart_service.employee_read(
            chosen, report_counts=report_counts, manager=manager
        )
    return None


def _resolve_gerencia_manager(gerencia_code, employees, report_counts):
    if not gerencia_code:
        return None
    roots = [
        employee
        for employee in employees
        if employee.gerencia_code == gerencia_code and employee.manager_id is None
    ]
    active = [employee for employee in roots if employee.status == "activo"] or roots
    if not active:
        return None
    chosen = sorted(active, key=lambda employee: employee.code)[0]
    return org_chart_service.employee_read(chosen, report_counts=report_counts, manager=None)


def _serialize_work_order(work_order: WorkOrder, asset_by_id, area_by_id, as_of) -> WorkOrderRead:
    asset = asset_by_id.get(work_order.asset_id)
    area = area_by_id.get(work_order.area_id)
    is_overdue = work_order.status in OPEN_WO_STATUSES and (
        work_order.status == "vencida" or work_order.scheduled_date < as_of
    )
    return WorkOrderRead(
        code=work_order.code,
        title=work_order.title,
        asset_code=asset.code if asset else None,
        asset_name=asset.name if asset else None,
        area_code=area.code if area else None,
        work_type=work_order.work_type,
        work_type_label=_label(WO_TYPE_LABELS, work_order.work_type),
        priority=work_order.priority,
        status=work_order.status,
        status_label=_label(WO_STATUS_LABELS, work_order.status),
        scheduled_date=work_order.scheduled_date.isoformat(),
        completed_date=work_order.completed_date.isoformat() if work_order.completed_date else None,
        cost_usd=float(work_order.cost_usd or 0),
        is_overdue=is_overdue,
    )


def _maintenance_summary(work_orders, asset_by_id, area_by_id, as_of) -> MaintenanceSummary:
    serialized = [
        _serialize_work_order(item, asset_by_id, area_by_id, as_of) for item in work_orders
    ]
    completed = [
        item
        for item in work_orders
        if item.completed_date is not None and item.status == "cerrada"
    ]
    upcoming = [
        item
        for item in work_orders
        if item.status in OPEN_WO_STATUSES and item.scheduled_date >= as_of
    ]
    last = max(completed, key=lambda item: (item.completed_date, item.code), default=None)
    next_item = min(upcoming, key=lambda item: (item.scheduled_date, item.code), default=None)
    return MaintenanceSummary(
        last_completed=_serialize_work_order(last, asset_by_id, area_by_id, as_of) if last else None,
        next_scheduled=(
            _serialize_work_order(next_item, asset_by_id, area_by_id, as_of) if next_item else None
        ),
        open_count=sum(1 for item in work_orders if item.status in OPEN_WO_STATUSES),
        overdue_count=sum(1 for item in serialized if item.is_overdue),
        total_count=len(work_orders),
    )


def _expected_label(days: int) -> str:
    if days < 0:
        return f"Vencida hace {abs(days)} días"
    if days == 0:
        return "Vence hoy"
    return f"Vence en {days} días"


def _supply_summary(
    materials,
    material_reads,
    purchase_orders,
    purchase_requests,
    supplier_names: dict,
    material_by_id: dict,
    as_of,
) -> SupplySummary:
    orders: list[PurchaseOrderRead] = []
    for order in purchase_orders:
        material = material_by_id.get(order.material_id) if order.material_id else None
        days = (order.expected_date - as_of).days
        orders.append(
            PurchaseOrderRead(
                code=order.code,
                description=order.description,
                supplier_name=supplier_names.get(order.supplier_id),
                material_code=material.code if material else None,
                material_name=material.name if material else None,
                quantity=float(order.quantity),
                unit=material.unit if material else None,
                total_amount=float(order.total_amount),
                currency=order.currency,
                issue_date=order.issue_date.isoformat(),
                expected_date=order.expected_date.isoformat(),
                expected_label=_expected_label(days),
                status=order.status,
                status_label=_label(PURCHASE_STATUS_LABELS, order.status),
            )
        )
    return SupplySummary(
        materials_total=len(materials),
        materials_low_stock=sum(1 for item in material_reads if item.stock_status == "bajo_minimo"),
        materials_at_risk=sum(1 for item in material_reads if item.stock_status == "en_riesgo"),
        critical_materials_total=sum(1 for item in material_reads if item.is_critical),
        pending_orders_count=len(orders),
        pending_orders_amount_usd=round(sum(item.total_amount for item in orders), 2),
        pending_requests_count=len(purchase_requests),
        purchase_orders=orders,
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

    relevant_area_ids = _relevant_area_ids(inst, area, all_installations, area_by_id)

    kpis = evaluate_kpis(db, installation_id=inst.id)
    assets = db.scalars(
        select(Asset).where(Asset.installation_id == inst.id).order_by(Asset.code)
    ).all()
    materials = db.scalars(
        select(Material)
        .where(or_(Material.warehouse_id == inst.id, Material.area_id.in_(relevant_area_ids)))
        .order_by(Material.code)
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

    employees = org_chart_service.load_employees(db)
    report_counts = _employee_report_counts(employees)
    employee_by_id = {employee.id: employee for employee in employees}
    responsible = _resolve_responsible(area, area_by_id, employees, report_counts, employee_by_id)
    gerencia_manager = _resolve_gerencia_manager(
        area.gerencia_code, employees, report_counts
    )

    all_assets = db.scalars(select(Asset)).all()
    asset_by_id = {item.id: item for item in all_assets}
    work_orders = db.scalars(
        select(WorkOrder)
        .where(WorkOrder.area_id.in_(relevant_area_ids))
        .order_by(WorkOrder.scheduled_date, WorkOrder.code)
    ).all()
    maintenance = _maintenance_summary(work_orders, asset_by_id, area_by_id, as_of)

    material_ids = [material.id for material in materials]
    order_conditions = [PurchaseOrder.area_id.in_(relevant_area_ids)]
    if material_ids:
        order_conditions.append(PurchaseOrder.material_id.in_(material_ids))
    purchase_orders = db.scalars(
        select(PurchaseOrder)
        .where(PurchaseOrder.status.in_(PENDING_PO_STATUSES))
        .where(or_(*order_conditions))
        .order_by(PurchaseOrder.expected_date, PurchaseOrder.code)
    ).all()
    request_conditions = [PurchaseRequest.area_id.in_(relevant_area_ids)]
    if material_ids:
        request_conditions.append(PurchaseRequest.material_id.in_(material_ids))
    purchase_requests = db.scalars(
        select(PurchaseRequest)
        .where(PurchaseRequest.status == "pendiente")
        .where(or_(*request_conditions))
        .order_by(PurchaseRequest.required_date, PurchaseRequest.code)
    ).all()
    all_materials = db.scalars(select(Material)).all()
    material_by_id = {item.id: item for item in all_materials}
    supplier_names = {
        supplier.id: supplier.name for supplier in db.scalars(select(Supplier)).all()
    }

    process_stage_rows = db.scalars(
        select(ProcessStage)
        .where(or_(ProcessStage.installation_id == inst.id, ProcessStage.area_id == area.id))
        .order_by(ProcessStage.sequence)
    ).all()
    process_stages = [
        ProcessStageLink(code=stage.code, name=stage.name, sequence=stage.sequence)
        for stage in process_stage_rows
    ]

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
    supply = _supply_summary(
        materials,
        material_reads,
        purchase_orders,
        purchase_requests,
        supplier_names,
        material_by_id,
        as_of,
    )

    dataset_refs: dict[str, object] = {}
    for kpi in kpis:
        if kpi.dataset:
            dataset_refs[kpi.dataset.code] = kpi.dataset
    for asset in asset_reads:
        if asset.dataset:
            dataset_refs[asset.dataset.code] = asset.dataset
    for dataset_id in (
        [material.dataset_id for material in materials]
        + [order.dataset_id for order in work_orders]
        + [order.dataset_id for order in purchase_orders]
        + [request.dataset_id for request in purchase_requests]
    ):
        if dataset_id:
            ref = resolve_dataset(dataset_id)
            if ref:
                dataset_refs[ref.code] = ref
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
        responsible=responsible,
        gerencia_manager=gerencia_manager,
        process_stages=process_stages,
        maintenance=maintenance,
        supply=supply,
    )
