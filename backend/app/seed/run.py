"""Semilla idempotente de MINING 360.

Uso:
    python -m app.seed.run
"""

from __future__ import annotations

import logging
from datetime import UTC, date, datetime, timedelta
from uuid import UUID

from geoalchemy2.elements import WKTElement
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.session import SessionLocal, create_schemas_and_extensions, engine
from app.models import (
    Area,
    AssessmentMode,
    Asset,
    AuditEvent,
    BudgetCategory,
    BudgetLine,
    Company,
    Contract,
    DataClassification,
    DataSource,
    Dataset,
    Domain,
    Employee,
    Gerencia,
    HseIncident,
    Installation,
    KpiDefinition,
    KpiObservation,
    Layer,
    LayerKind,
    Material,
    MiningUnit,
    ProcessFlow,
    ProcessStage,
    Project,
    User,
    UserRole,
)
from app.seed.content_areas import AREAS, DOMAINS
from app.seed.content_business import (
    ASSETS,
    BUDGET_LINES,
    CONTRACTS,
    INCIDENTS,
    KPI_DEFINITIONS,
    MATERIALS,
    PROJECTS,
)
from app.seed.content_org import (
    GERENCIAS,
    build_employee_specs,
    gerencia_for_area,
)
from app.seed.content_processes import STAGES, TRANSVERSAL_FLOWS
from app.seed.content_twin import CAMERA_HOME, INSTALLATIONS, LAYERS

logger = logging.getLogger(__name__)

DEMO_USERS: list[tuple[str, str, UserRole, str]] = [
    ("admin@mining360.demo", "Administrador MINING 360", UserRole.ADMIN, "Mining360!Admin"),
    ("ejecutivo@mining360.demo", "Dirección Ejecutiva", UserRole.EJECUTIVO, "Mining360!Exec"),
    ("operaciones@mining360.demo", "Jefe de Operaciones", UserRole.OPERACIONES, "Mining360!Ops"),
    ("analista@mining360.demo", "Analista de Gestión", UserRole.ANALISTA, "Mining360!Analyst"),
]

OFFICIAL_SOURCES: list[tuple[str, str, str, str, str, str]] = [
    ("SRC-MINEM", "Ministerio de Energía y Minas (MINEM)", "Ministerio de Energía y Minas del Perú", "https://www.gob.pe/minem", "Consultar términos de uso del portal", "Fuente priorizada para estadística minera sectorial (producción, precios, exportaciones). Conector ETL minem_boletin_v1 disponible; sin datos cargados hasta ejecutar una ingesta explícita."),
    ("SRC-INGEMMET", "Instituto Geológico, Minero y Metalúrgico (INGEMMET)", "INGEMMET", "https://www.gob.pe/ingemmet", "Consultar términos de uso del portal", "Cartografía geológica, catastro minero y recursos. Sin conector ETL específico todavía; sin datos cargados."),
    ("SRC-PNDA", "Plataforma Nacional de Datos Abiertos", "Gobierno del Perú", "https://www.datosabiertos.gob.pe", "Consultar licencia de cada conjunto de datos", "Catálogo de datasets abiertos del Estado peruano. Sin conector ETL específico todavía; sin datos cargados."),
    ("SRC-INEI", "Instituto Nacional de Estadística e Informática (INEI)", "INEI", "https://www.gob.pe/inei", "Consultar términos de uso del portal", "Estadísticas económicas, sociales y territoriales. Sin conector ETL específico todavía; sin datos cargados."),
    ("SRC-SENACE", "Servicio Nacional de Certificación Ambiental para las Inversiones Sostenibles (SENACE)", "SENACE", "https://www.gob.pe/senace", "Consultar términos de uso del portal", "Instrumentos de gestión ambiental y estudios de proyectos. Sin conector ETL específico todavía; sin datos cargados."),
    ("SRC-OEFA", "Organismo de Evaluación y Fiscalización Ambiental (OEFA)", "OEFA", "https://www.gob.pe/oefa", "Consultar términos de uso del portal", "Fiscalización ambiental y reportes de monitoreo. Conector ETL oefa_monitoreo_v1 disponible; sin datos cargados hasta ejecutar una ingesta explícita."),
]

DATASETS: list[tuple[str, str, str, str, str]] = [
    ("DS-DEMO-OPS-2026-12", "Operación mina y planta — diciembre 2026 (sintético)", "Valores de producción, disponibilidad, recuperación, energía y agua de la unidad sintética de demostración.", "Múltiple (t/d, %, m/d, kWh/t, m³/t, USD/lb)", "DS-GEN"),
    ("DS-DEMO-FIN-2026-12", "Presupuesto y costos — diciembre 2026 (sintético)", "Líneas de presupuesto OPEX/CAPEX y costo operativo unitario de la unidad sintética.", "USD y %", "DS-GEN"),
    ("DS-DEMO-MNT-2026-12", "Mantenimiento y activos — diciembre 2026 (sintético)", "Ficha, disponibilidad, costos, MTBF y MTTR de activos críticos; indicadores de mantenimiento.", "%, h, USD", "DS-GEN"),
    ("DS-DEMO-LOG-2026-12", "Logística, inventarios y contratos — diciembre 2026 (sintético)", "Stock de materiales, puntos de reorden, contratos y cumplimiento de despachos.", "Múltiple (unid, USD, días, %)", "DS-GEN"),
    ("DS-DEMO-PRY-2026-12", "Portafolio de proyectos — diciembre 2026 (sintético)", "Presupuesto, costo real, avance planificado y avance real de proyectos de inversión.", "USD, % e índice", "DS-GEN"),
    ("DS-DEMO-HSE-2026-12", "SSOMA y ambiente — diciembre 2026 (sintético)", "Incidentes HSE, cumplimiento de monitoreos ambientales y de relaves.", "eventos y %", "DS-GEN"),
    ("DS-DEMO-CORP-2026-12", "Riesgos corporativos y servicios TI — diciembre 2026 (sintético)", "Riesgos críticos abiertos y disponibilidad de servicios TI.", "riesgos y %", "DS-GEN"),
]

PERIOD_LABELS = {
    1: "Ene", 2: "Feb", 3: "Mar", 4: "Abr", 5: "May", 6: "Jun",
    7: "Jul", 8: "Ago", 9: "Sep", 10: "Oct", 11: "Nov", 12: "Dic",
}


def _area_owner(domain_names: dict[str, str], name: str, owner: str | None) -> str:
    return owner or f"Jefatura de {name}"


def _seed_employees(db: Session, area_map: dict[str, Area]) -> int:
    """Inserta el organigrama sintético si aún no existen colaboradores."""
    existing = db.scalar(select(func.count()).select_from(Employee))
    if existing:
        return 0
    specs = build_employee_specs()
    employee_map: dict[str, Employee] = {}
    for spec in specs:
        employee = Employee(
            code=spec["code"],
            full_name=spec["full_name"],
            position=spec["position"],
            email=spec["email"],
            gerencia_code=spec["gerencia_code"],
            area_code=spec["area_code"],
            status=spec["status"],
            work_center=spec["work_center"],
            hire_date=spec["hire_date"],
        )
        if spec["area_code"] not in area_map:
            raise ValueError(f"Área desconocida en organigrama: {spec['area_code']}")
        if spec["manager_code"]:
            employee.manager = employee_map[spec["manager_code"]]
        db.add(employee)
        employee_map[spec["code"]] = employee
    db.flush()
    return len(specs)


def ensure_org_reference_data(db: Session) -> None:
    """Migra datos existentes a la organización MINERA ANDES 360 de forma idempotente.

    - Renombra empresa/unidad de demostración si aún conservan los nombres anteriores.
    - Inserta las 11 gerencias y asigna `Area.gerencia_code` cuando falte.
    - Carga el organigrama sintético (164 colaboradores) solo si `employees` está vacío.
    """
    changed = False

    company = db.scalar(select(Company).where(Company.code == "EMP-DEMO"))
    if company and company.name != "MINERA ANDES 360 S.A.C. (sintética)":
        company.name = "MINERA ANDES 360 S.A.C. (sintética)"
        company.legal_name = "MINERA ANDES 360 S.A.C. — entidad ficticia de demostración"
        company.description = "Empresa minera sintética de demostración del producto MINING 360."
        changed = True
    unit = db.scalar(
        select(MiningUnit).where(MiningUnit.code.in_({"UMA-CERRO-ANDINO", "UMA-ANDES-360"}))
    )
    if unit and (
        unit.code != "UMA-ANDES-360" or unit.name != "Unidad Minera Andes 360 (sintética)"
    ):
        unit.code = "UMA-ANDES-360"
        unit.name = "Unidad Minera Andes 360 (sintética)"
        unit.description = (
            "Unidad de cobre porfídico a tajo abierto con planta concentradora de "
            "50 000 t/d de referencia. Datos y ubicación ficticios."
        )
        changed = True

    existing_gerencias = set(db.scalars(select(Gerencia.code)).all())
    for idx, spec in enumerate(GERENCIAS, start=1):
        if spec["code"] not in existing_gerencias:
            db.add(
                Gerencia(
                    code=spec["code"],
                    name=spec["name"],
                    short_name=spec["short_name"],
                    description=spec["description"],
                    mission=spec["mission"],
                    sort_order=idx,
                )
            )
            changed = True
    if changed:
        db.flush()

    areas = db.scalars(select(Area)).all()
    for area in areas:
        expected = gerencia_for_area(area.domain_code, area.code)
        if area.gerencia_code != expected:
            area.gerencia_code = expected
            changed = True
    if areas and db.scalar(select(func.count()).select_from(Employee)) == 0:
        _seed_employees(db, {area.code: area for area in areas})
        changed = True
    if changed:
        db.commit()
        logger.info("Datos de organización MINERA ANDES 360 sincronizados.")


def seed_all(db: Session) -> bool:
    """Carga la semilla si la base está vacía. Devuelve True si insertó datos."""
    existing = db.scalar(select(func.count()).select_from(Company))
    if existing:
        ensure_org_reference_data(db)
        logger.info("Semilla base omitida: la base ya contiene información.")
        return False

    settings = get_settings()
    as_of = date.fromisoformat(settings.demo_as_of)
    downloaded = datetime(as_of.year, as_of.month, as_of.day, 6, 0, tzinfo=UTC)
    period_start = as_of.replace(day=1)
    period_label = f"{PERIOD_LABELS[as_of.month]} {as_of.year} · corte {as_of.day:02d}/{as_of.month:02d}"

    # --- Governance: fuentes y datasets ---
    demo_source = DataSource(
        code="SRC-DEMO",
        name="Generador de datos sintéticos MINING 360",
        institution="MINING 360 — entorno de demostración",
        url=None,
        license="Uso demostrativo interno",
        access_notes="Datos construidos manualmente para MINERA ANDES 360 (unidad minera sintética de demostración). No corresponden a ninguna empresa ni operación real.",
        is_official=False,
        connector_status="internal_seed",
        last_verified_at=downloaded,
    )
    db.add(demo_source)
    official_source_map: dict[str, DataSource] = {}
    for code, name, institution, url, lic, notes in OFFICIAL_SOURCES:
        src = DataSource(
            code=code, name=name, institution=institution, url=url, license=lic,
            access_notes=notes, is_official=True, connector_status="registered",
        )
        db.add(src)
        official_source_map[code] = src
    db.flush()

    dataset_map: dict[str, Dataset] = {}
    for code, name, description, unit, _source in DATASETS:
        ds = Dataset(
            code=code, source_id=demo_source.id, name=name, description=description,
            classification=DataClassification.SYNTHETIC_DEMO,
            institution="MINING 360 (datos sintéticos de demostración)",
            source_url=None, publication_date=as_of, download_date=downloaded,
            period_covered=f"{period_start.isoformat()} a {as_of.isoformat()}",
            unit=unit,
            transformations="Generación determinística en la semilla de la aplicación; sin extracción desde sistemas fuente.",
            quality_note="Dato sintético de demostración. No representa la operación real de ninguna empresa ni unidad minera.",
            license="Uso demostrativo interno",
        )
        db.add(ds)
        dataset_map[code] = ds
    db.flush()

    # --- Usuarios demo (solo si están habilitados; en producción se usa el admin por entorno) ---
    if settings.seed_demo_users:
        for email, full_name, role, password in DEMO_USERS:
            db.add(
                User(
                    email=email,
                    full_name=full_name,
                    role=role,
                    password_hash=hash_password(password),
                )
            )
    else:
        logger.info("Cuentas demo omitidas (SEED_DEMO_USERS=0).")

    # --- Organización ---
    domain_map: dict[str, Domain] = {}
    for idx, (code, name, desc) in enumerate(DOMAINS, start=1):
        dom = Domain(code=code, name=name, description=desc, sort_order=idx)
        db.add(dom)
        domain_map[code] = dom
    db.flush()

    company = Company(
        code="EMP-DEMO", name="MINERA ANDES 360 S.A.C. (sintética)",
        legal_name="MINERA ANDES 360 S.A.C. — entidad ficticia de demostración",
        description="Empresa minera sintética de demostración del producto MINING 360.",
    )
    db.add(company)
    db.flush()
    unit = MiningUnit(
        code="UMA-ANDES-360", company_id=company.id,
        name="Unidad Minera Andes 360 (sintética)",
        description="Unidad de cobre porfídico a tajo abierto con planta concentradora de 50 000 t/d de referencia. Datos y ubicación ficticios.",
        mining_method="open_pit", primary_commodity="cobre",
        secondary_commodities=["molibdeno"], country="Perú", region="Región de demostración",
        status="operacion_demo",
    )
    db.add(unit)
    db.flush()

    # --- Gerencias (11) y organigrama sintético ---
    gerencia_map: dict[str, Gerencia] = {}
    for idx, spec in enumerate(GERENCIAS, start=1):
        gerencia = Gerencia(
            code=spec["code"],
            name=spec["name"],
            short_name=spec["short_name"],
            description=spec["description"],
            mission=spec["mission"],
            sort_order=idx,
        )
        db.add(gerencia)
        gerencia_map[spec["code"]] = gerencia
    db.flush()

    area_map: dict[str, Area] = {}
    for idx, (code, name, domain, parent_code, owner, desc) in enumerate(AREAS, start=1):
        area = Area(
            code=code, name=name, domain_code=domain,
            gerencia_code=gerencia_for_area(domain, code),
            description=desc,
            owner_role=_area_owner(domain_map, name, owner), sort_order=idx,
        )
        if parent_code:
            area.parent_id = area_map[parent_code].id
        db.add(area)
        db.flush()
        area_map[code] = area

    _seed_employees(db, area_map)

    # --- Gemelo digital: capas e instalaciones ---
    layer_map: dict[str, Layer] = {}
    for code, name, kind, color, desc, order in LAYERS:
        layer = Layer(
            code=code, name=name, kind=LayerKind(kind), color=color,
            description=desc, sort_order=order,
        )
        db.add(layer)
        layer_map[code] = layer
    db.flush()

    installation_map: dict[str, Installation] = {}
    for code, name, itype, area_code, model_key, x, y, z, rot, scale, layer_codes, desc in INSTALLATIONS:
        inst = Installation(
            code=code, name=name, description=desc, installation_type=itype,
            area_id=area_map[area_code].id, local_x=x, local_y=y, local_z=z,
            rotation_y=rot, scale=scale, model_key=model_key,
            geom=WKTElement(f"POINT({500000 + x * 10} {8500000 + z * 10})", srid=32718),
            extra={"scene": "DEMO-CU-OPENPIT", "area_code": area_code},
            dataset_id=dataset_map["DS-DEMO-OPS-2026-12"].id,
        )
        inst.layers = [layer_map[lc] for lc in layer_codes]
        db.add(inst)
        db.flush()
        installation_map[code] = inst

    # --- KPI + observaciones ---
    for spec in KPI_DEFINITIONS:
        mode = AssessmentMode(spec["mode"])
        definition = KpiDefinition(
            code=spec["code"], name=spec["name"], description=spec.get("description"),
            domain_code=spec["domain"], unit=spec.get("unit"), assessment_mode=mode,
            target_value=spec.get("target"),
            warning_threshold=spec.get("warning"),
            critical_threshold=spec.get("critical"),
            warning_max=spec.get("warning_max"),
            critical_max=spec.get("critical_max"),
            is_executive=spec.get("is_executive", False),
            sort_order=spec.get("order", 999),
        )
        db.add(definition)
        db.flush()
        obs = spec.get("obs")
        if obs:
            db.add(
                KpiObservation(
                    kpi_id=definition.id,
                    area_id=area_map[obs["area"]].id if obs.get("area") else None,
                    installation_id=(
                        installation_map[obs["installation"]].id if obs.get("installation") else None
                    ),
                    period_label=period_label, period_start=period_start, period_end=as_of,
                    value=obs["value"], target_value=spec.get("target"),
                    notes=obs.get("notes"),
                    dataset_id=dataset_map[obs["ds"]].id,
                )
            )

    # --- Presupuesto ---
    for code, name, area_code, category, approved, committed, executed in BUDGET_LINES:
        db.add(
            BudgetLine(
                code=code, name=name, mining_unit_id=unit.id, area_id=area_map[area_code].id,
                fiscal_year=as_of.year, period_label=period_label, category=BudgetCategory(category),
                approved_amount=approved, committed_amount=committed, executed_amount=executed,
                currency="USD", dataset_id=dataset_map["DS-DEMO-FIN-2026-12"].id,
            )
        )

    # --- Activos ---
    for code, name, atype, inst_code, area_code, status, crit, avail, hours, cost, mtbf, mttr in ASSETS:
        db.add(
            Asset(
                code=code, name=name, asset_type=atype, installation_id=installation_map[inst_code].id,
                area_id=area_map[area_code].id, status=status, criticality=crit,
                availability_pct=avail, operating_hours_ytd=hours, maintenance_cost_ytd=cost,
                mtbf_hours=mtbf, mttr_hours=mttr, dataset_id=dataset_map["DS-DEMO-MNT-2026-12"].id,
            )
        )

    # --- Materiales ---
    for code, name, cat, uname, stock, reorder, cost, lead, crit, is_critical, area_code, wh_code in MATERIALS:
        db.add(
            Material(
                code=code, name=name, category=cat, unit=uname, stock_quantity=stock,
                reorder_point=reorder, unit_cost=cost, lead_time_days=lead, criticality=crit,
                is_critical=is_critical, area_id=area_map[area_code].id,
                warehouse_id=installation_map[wh_code].id,
                dataset_id=dataset_map["DS-DEMO-LOG-2026-12"].id,
            )
        )

    # --- Contratos ---
    for code, name, supplier, cat, area_code, amount, start, end in CONTRACTS:
        db.add(
            Contract(
                code=code, name=name, supplier_name=supplier, category=cat,
                area_id=area_map[area_code].id, amount=amount, currency="USD",
                start_date=date.fromisoformat(start), end_date=date.fromisoformat(end),
                status="vigente", dataset_id=dataset_map["DS-DEMO-LOG-2026-12"].id,
            )
        )

    # --- Proyectos ---
    for code, name, desc, area_code, status, budget, actual_cost, planned, actual, start, end in PROJECTS:
        db.add(
            Project(
                code=code, name=name, description=desc, area_id=area_map[area_code].id,
                status=status, budget=budget, actual_cost=actual_cost,
                planned_progress_pct=planned, actual_progress_pct=actual,
                planned_start=date.fromisoformat(start), planned_end=date.fromisoformat(end),
                dataset_id=dataset_map["DS-DEMO-PRY-2026-12"].id,
            )
        )

    # --- Incidentes HSE ---
    for code, idate, area_code, itype, severity, desc, status in INCIDENTS:
        db.add(
            HseIncident(
                code=code, incident_date=date.fromisoformat(idate), area_id=area_map[area_code].id,
                incident_type=itype, severity=severity, description=desc, status=status,
                dataset_id=dataset_map["DS-DEMO-HSE-2026-12"].id,
            )
        )

    # --- Cadena de valor ---
    stage_map: dict[str, ProcessStage] = {}
    for seq, spec in enumerate(STAGES, start=1):
        stage = ProcessStage(
            code=spec["code"], name=spec["name"], sequence=seq,
            short_description=spec["short_description"], area_id=area_map[spec["area"]].id,
            installation_id=(
                installation_map[spec["installation"]].id if spec.get("installation") else None
            ),
            inputs=spec["inputs"], outputs=spec["outputs"], resources=spec["resources"],
            processes=spec["processes"], systems=spec["systems"], dependencies=spec["dependencies"],
            risks=spec["risks"], cost_driver=spec.get("cost_driver"),
        )
        db.add(stage)
        db.flush()
        stage_map[spec["code"]] = stage

    for idx, spec in enumerate(STAGES[:-1]):
        nxt = STAGES[idx + 1]
        current = stage_map[spec["code"]]
        target = stage_map[nxt["code"]]
        db.add_all(
            [
                ProcessFlow(
                    from_stage_id=current.id, to_stage_id=target.id, flow_type="material",
                    label=spec["handoff_material"],
                    description=f"Entregable físico de {spec['name']} hacia {nxt['name']}.",
                    sort_order=idx * 10 + 1,
                ),
                ProcessFlow(
                    from_stage_id=current.id, to_stage_id=target.id, flow_type="informacion",
                    label=spec["handoff_info"],
                    description=f"Información transferida de {spec['name']} hacia {nxt['name']}.",
                    sort_order=idx * 10 + 2,
                ),
                ProcessFlow(
                    from_stage_id=current.id, to_stage_id=target.id, flow_type="finanzas",
                    label=spec["handoff_finance"],
                    description=f"Valor económico transferido de {spec['name']} hacia {nxt['name']}.",
                    sort_order=idx * 10 + 3,
                ),
            ]
        )

    for idx, spec in enumerate(TRANSVERSAL_FLOWS, start=1):
        db.add(
            ProcessFlow(
                from_stage_id=None, to_stage_id=None, flow_type=spec["flow_type"],
                actor_name=spec["actor"], label=spec["label"], description=spec["description"],
                sort_order=idx,
            )
        )

    db.add(
        AuditEvent(
            actor_email="system@mining360.demo", action="seed.completed", entity_type="database",
            entity_id="initial", details={"as_of": as_of.isoformat(), "classification": "synthetic_demo"},
        )
    )

    db.commit()
    logger.info("Semilla MINING 360 cargada correctamente.")
    return True


def ensure_admin_user(db: Session) -> bool:
    """Crea el administrador definido por entorno (`ADMIN_EMAIL` / `ADMIN_PASSWORD`) si no existe.

    Es idempotente: si el correo ya existe no modifica su contraseña ni su rol. Se ejecuta
    siempre al arrancar (también con `SEED_ON_START=0`) para que un despliegue nuevo tenga
    un administrador válido sin depender de las cuentas demo públicas.
    """
    settings = get_settings()
    email = (settings.admin_email or "").strip().lower()
    password = settings.admin_password or ""
    if not email and not password:
        return False
    if not email or not password:
        logger.warning("ADMIN_EMAIL y ADMIN_PASSWORD deben definirse juntos; no se crea administrador.")
        return False
    existing = db.scalar(select(User).where(User.email == email))
    if existing is not None:
        logger.info("Administrador de entorno ya existe (%s); no se modifica.", email)
        return False
    admin = User(
        email=email,
        full_name=(settings.admin_full_name or "Administrador MINING 360").strip(),
        role=UserRole.ADMIN,
        password_hash=hash_password(password),
        is_active=True,
    )
    db.add(admin)
    db.flush()
    db.add(
        AuditEvent(
            actor_id=admin.id,
            actor_email=email,
            action="bootstrap.admin_created",
            entity_type="user",
            entity_id=str(admin.id),
            details={"source": "environment"},
        )
    )
    db.commit()
    logger.info("Administrador de entorno creado (%s).", email)
    return True


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    # Importar todos los modelos para registrar el metadata antes de create_all.
    import app.models  # noqa: F401

    create_schemas_and_extensions()
    from app.db.base import Base

    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_all(db)
        ensure_admin_user(db)


if __name__ == "__main__":
    main()
