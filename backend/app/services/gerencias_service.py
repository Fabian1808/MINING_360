"""Servicios de lectura de los 10 módulos dedicados por gerencia (Fase 5).

Cada gerencia se alimenta de sus propias tablas e indicadores ya sembrados
(`ProductionDaily`, `WorkOrder`, `Material`, `BudgetLine`, `HeadcountSnapshot`,
`HseIncident`, `EnvironmentalMonitoring`, `Project`, `Sale`, ...). No se crean
tablas ni se imputan valores: cuando no existe un registro u observación, el
payload expone `Sin datos` o una lista vacía y la UI aplica la misma regla.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models import (
    Area,
    Asset,
    AttendanceMetric,
    BudgetLine,
    Contract,
    Customer,
    DataClassification,
    Dataset,
    Domain,
    Employee,
    EnvironmentalMonitoring,
    Gerencia,
    HeadcountSnapshot,
    HseIncident,
    ImportJob,
    Installation,
    KpiDefinition,
    Material,
    Milestone,
    MiningUnit,
    ProductionDaily,
    Project,
    PurchaseOrder,
    PurchaseRequest,
    ResourceConsumption,
    SafetyAction,
    Sale,
    Shipment,
    Supplier,
    Training,
    WorkOrder,
)
from app.seed.content_business import (
    ASSET_STATUS_LABELS,
    INCIDENT_TYPE_LABELS,
)
from app.seed.content_history import month_periods
from app.services.kpi_service import (
    STATUS_LABELS,
    build_kpi_read,
    dataset_ref,
    get_latest_observations,
)
from app.services.operations_service import overview_payload
from app.services.org_chart_service import employee_read, load_employees
from app.services.org_service import area_basic, demo_as_of, worst_status
from app.services.serializers import serialize_contract, serialize_material

MISSING = "Sin datos"
CLASSIFICATION_LABEL = "Dato sintético de demostración"
BANNER = (
    "Módulo de gerencia con datos sintéticos de demostración de MINERA ANDES 360. "
    "Los registros provienen de las tablas operativas trazables de la unidad; "
    "no representan a una empresa ni operación real y las celdas sin dato se muestran como «Sin datos»."
)

MODULE_ORDER: tuple[str, ...] = (
    "GER-OPS",
    "GER-MNT",
    "GER-LOG",
    "GER-FIN",
    "GER-RRHH",
    "GER-SSO",
    "GER-MA",
    "GER-TI",
    "GER-PRY",
    "GER-COM",
)

# Códigos KPI formales asignados a cada gerencia (incluye indicadores sin observación
# para conservar la regla «Sin datos» en el módulo correspondiente).
MODULE_KPIS: dict[str, list[str]] = {
    "GER-OPS": [
        "EXEC-PROD",
        "EXEC-PLAN",
        "KPI-MIN-MOV",
        "KPI-PLA-REC",
        "KPI-PLA-ENER",
        "KPI-PLA-AGUA",
        "KPI-PLA-CHAN",
        "KPI-MIN-STOCK",
    ],
    "GER-MNT": ["EXEC-AVAIL", "KPI-MAN-PREV", "KPI-MAN-BACK", "KPI-MAN-ELEC"],
    "GER-LOG": ["EXEC-STOCK", "EXEC-BELOW", "KPI-LOG-ALM"],
    "GER-FIN": ["EXEC-OPEX", "EXEC-BUD", "EXEC-CAPEX", "EXEC-INV"],
    "GER-RRHH": ["EXEC-PRODPROD"],
    "GER-SSO": ["EXEC-HSE"],
    "GER-MA": ["EXEC-ENV"],
    "GER-TI": ["KPI-TEC-TI"],
    "GER-PRY": ["EXEC-CONTR", "EXEC-SPI", "EXEC-PRYDEV"],
    "GER-COM": ["KPI-LOG-DESP"],
}

MODULE_DATASETS: dict[str, list[str]] = {
    "GER-OPS": ["DS-DEMO-OPS-2026-12"],
    "GER-MNT": ["DS-DEMO-MNT-2026-12"],
    "GER-LOG": ["DS-DEMO-LOG-2026-12"],
    "GER-FIN": ["DS-DEMO-FIN-2026-12", "DS-DEMO-OPS-2026-12"],
    "GER-RRHH": ["DS-DEMO-CORP-2026-12"],
    "GER-SSO": ["DS-DEMO-HSE-2026-12"],
    "GER-MA": ["DS-DEMO-HSE-2026-12"],
    "GER-TI": [
        "DS-DEMO-CORP-2026-12",
        "DS-DEMO-OPS-2026-12",
        "DS-DEMO-FIN-2026-12",
        "DS-DEMO-MNT-2026-12",
        "DS-DEMO-LOG-2026-12",
        "DS-DEMO-PRY-2026-12",
        "DS-DEMO-HSE-2026-12",
    ],
    "GER-PRY": ["DS-DEMO-PRY-2026-12"],
    "GER-COM": ["DS-DEMO-LOG-2026-12"],
}

WO_STATUS_LABELS = {
    "abierta": "Abierta",
    "programada": "Programada",
    "en_ejecucion": "En ejecución",
    "cerrada": "Cerrada",
    "vencida": "Vencida",
}
WO_TYPE_LABELS = {
    "preventivo": "Preventivo",
    "correctivo": "Correctivo",
    "inspeccion": "Inspección",
}
SAFETY_STATUS_LABELS = {
    "abierta": "Abierta",
    "en_proceso": "En proceso",
    "vencida": "Vencida",
    "cerrada": "Cerrada",
}
SHIPMENT_STATUS_LABELS = {
    "programado": "Programado",
    "en_transito": "En tránsito",
    "entregado": "Entregado",
    "retrasado": "Retrasado",
}
MILESTONE_STATUS_LABELS = {
    "completado": "Completado",
    "en_curso": "En curso",
    "pendiente": "Pendiente",
    "retrasado": "Retrasado",
}
PURCHASE_STATUS_LABELS = {
    "pendiente": "Pendiente",
    "aprobada": "Aprobada",
    "rechazada": "Rechazada",
    "convertida": "Convertida",
    "emitida": "Emitida",
    "recibida": "Recibida",
    "recibida_parcial": "Recibida parcial",
}
SALE_STATUS_LABELS = {"pagada": "Pagada", "facturada": "Facturada"}
IMPACT_SEVERITY_LABELS = {"baja": "Baja", "leve": "Leve", "media": "Media", "alta": "Alta"}
TRAINING_TYPE_LABELS = {
    "induccion": "Inducción",
    "seguridad": "Seguridad",
    "tecnica": "Técnica",
    "liderazgo": "Liderazgo",
}
IMPORT_STATUS_LABELS = {
    "completado": "Completado",
    "completado_con_errores": "Completado con errores",
    "en_proceso": "En proceso",
    "fallido": "Fallido",
}
DATA_CLASSIFICATION_LABELS = {
    DataClassification.PUBLIC_REAL.value: "Dato público real",
    DataClassification.AUTHORIZED_BUSINESS.value: "Dato empresarial autorizado",
    DataClassification.SYNTHETIC_DEMO.value: "Dato sintético de demostración",
    DataClassification.SIMULATED_SCENARIO.value: "Escenario simulado",
}

CHART_COLORS = ["#FF5500", "#38BDF8", "#22C55E", "#F59E0B", "#A78BFA"]


def _f(value: Any) -> float | None:
    if value is None:
        return None
    return float(value)


def _label(value: str) -> str:
    return value.replace("_", " ").capitalize()


def _num(value: Any, decimals: int = 0, suffix: str = "") -> str:
    number = _f(value)
    if number is None:
        return MISSING
    return f"{number:,.{decimals}f}{suffix}"


def _currency(value: Any, decimals: int = 0) -> str:
    number = _f(value)
    if number is None:
        return MISSING
    return f"US$ {number:,.{decimals}f}"


def _currency_compact(value: Any) -> str:
    number = _f(value)
    if number is None:
        return MISSING
    if abs(number) >= 1_000_000:
        return f"US$ {number / 1_000_000:,.2f} M"
    if abs(number) >= 1_000:
        return f"US$ {number / 1_000:,.1f} K"
    return f"US$ {number:,.0f}"


def _pct(value: Any, decimals: int = 1) -> str:
    number = _f(value)
    if number is None:
        return MISSING
    return f"{number:,.{decimals}f}%"


def _date(value: date | None) -> str:
    if value is None:
        return "Sin fecha"
    return value.strftime("%d/%m/%Y")


def _month_labels(as_of: date) -> list[str]:
    return [p["label"].split(" · ")[0] for p in month_periods(as_of)]


@dataclass
class ModuleContext:
    db: Session
    as_of: date
    areas_by_id: dict[UUID, Area]
    area_by_code: dict[str, Area]
    domains_by_code: dict[str, str]
    gerencias_by_code: dict[str, Gerencia]
    employees: list[Employee]
    report_counts: dict[UUID, int]

    def area_code(self, area_id: UUID | None) -> str | None:
        if area_id is None:
            return None
        area = self.areas_by_id.get(area_id)
        return area.code if area else None

    def area_name(self, area_id: UUID | None) -> str | None:
        if area_id is None:
            return None
        area = self.areas_by_id.get(area_id)
        return area.name if area else None

    def gerencia_name(self, code: str) -> str:
        item = self.gerencias_by_code.get(code)
        return item.name if item else code


def build_context(db: Session, as_of: date) -> ModuleContext:
    areas = list(db.scalars(select(Area).order_by(Area.sort_order, Area.code)).all())
    domains = {d.code: d.name for d in db.scalars(select(Domain)).all()}
    gerencias = {g.code: g for g in db.scalars(select(Gerencia)).all()}
    employees = load_employees(db)
    report_counts: dict[UUID, int] = defaultdict(int)
    for employee in employees:
        if employee.manager_id is not None:
            report_counts[employee.manager_id] += 1
    return ModuleContext(
        db=db,
        as_of=as_of,
        areas_by_id={a.id: a for a in areas},
        area_by_code={a.code: a for a in areas},
        domains_by_code=domains,
        gerencias_by_code=gerencias,
        employees=employees,
        report_counts=report_counts,
    )


def _unit_identity(db: Session) -> tuple[str, str]:
    unit = db.scalar(select(MiningUnit).limit(1))
    if unit is None:
        return "UMA-ANDES-360", "Unidad Minera Andes 360 (sintética)"
    return unit.code, unit.name


def _header(ctx: ModuleContext, gerencia: Gerencia) -> dict[str, Any]:
    members = [e for e in ctx.employees if e.gerencia_code == gerencia.code]
    root = next((e for e in members if e.manager_id is None), None)
    manager = (
        employee_read(root, report_counts=ctx.report_counts, manager=None)
        if root is not None
        else None
    )
    areas = [a for a in ctx.areas_by_id.values() if a.gerencia_code == gerencia.code]
    return {
        "code": gerencia.code,
        "name": gerencia.name,
        "short_name": gerencia.short_name,
        "description": gerencia.description,
        "mission": gerencia.mission,
        "manager": manager.model_dump() if manager else None,
        "headcount": len(members),
        "active_headcount": sum(1 for e in members if e.status == "activo"),
        "area_count": len(areas),
    }


def _module_areas(ctx: ModuleContext, gerencia_code: str) -> list[dict[str, Any]]:
    rows = [a for a in ctx.areas_by_id.values() if a.gerencia_code == gerencia_code]
    db_areas_sorted = sorted(rows, key=lambda a: (a.sort_order, a.code))
    return [
        area_basic(a, ctx.domains_by_code, ctx.areas_by_id).model_dump()
        for a in db_areas_sorted
    ]


def _build_kpis(ctx: ModuleContext, codes: list[str]) -> list[dict[str, Any]]:
    if not codes:
        return []
    definitions = {
        d.code: d
        for d in ctx.db.scalars(select(KpiDefinition).where(KpiDefinition.code.in_(codes))).all()
    }
    latest = get_latest_observations(ctx.db)
    result: list[dict[str, Any]] = []
    for code in codes:
        definition = definitions.get(code)
        if definition is None:
            continue
        kpi = build_kpi_read(
            definition,
            latest.get(str(definition.id)),
            domain_name=ctx.domains_by_code.get(definition.domain_code, definition.domain_code),
        )
        result.append(kpi.model_dump())
    return result


def _datasets(ctx: ModuleContext, codes: list[str], kpis: list[dict[str, Any]]) -> list[dict[str, Any]]:
    all_codes = list(codes)
    for kpi in kpis:
        dataset = kpi.get("dataset")
        if dataset and dataset.get("code") and dataset["code"] not in all_codes:
            all_codes.append(dataset["code"])
    if not all_codes:
        return []
    datasets = ctx.db.scalars(
        select(Dataset).where(Dataset.code.in_(all_codes)).options(joinedload(Dataset.source))
    ).all()
    by_code = {d.code: d for d in datasets}
    refs = []
    for code in all_codes:
        item = by_code.get(code)
        if item is None:
            continue
        ref = dataset_ref(item)
        if ref is not None:
            refs.append(ref.model_dump())
    return refs


def _tile(label: str, value: str, hint: str | None = None, accent: str | None = None) -> dict[str, Any]:
    return {"label": label, "value": value, "hint": hint, "accent": accent}


def _chart(
    key: str,
    title: str,
    chart_type: str,
    categories: list[str],
    series: list[dict[str, Any]],
    subtitle: str | None = None,
) -> dict[str, Any]:
    return {
        "key": key,
        "title": title,
        "subtitle": subtitle,
        "chart_type": chart_type,
        "categories": categories,
        "series": series,
    }


def _series(name: str, values: list[Any], unit: str | None = None) -> dict[str, Any]:
    return {"name": name, "values": [_f(v) for v in values], "unit": unit}


def _table(
    key: str,
    title: str,
    columns: list[tuple[str, str, str]],
    rows: list[dict[str, str]],
    subtitle: str | None = None,
) -> dict[str, Any]:
    return {
        "key": key,
        "title": title,
        "subtitle": subtitle,
        "columns": [{"key": c[0], "label": c[1], "align": c[2]} for c in columns],
        "rows": rows,
    }


# ---------------------------------------------------------------------------
# Builders por gerencia
# ---------------------------------------------------------------------------


def _builder_ops(ctx: ModuleContext) -> dict[str, Any]:
    db = ctx.db
    overview = overview_payload(db)
    monthly = overview["monthly_production"]
    summary = overview["summary"]
    latest = monthly[-1] if monthly else None
    labels = [row["label"].split(" · ")[0] for row in monthly]

    summary_tiles = [
        _tile(
            "Producción procesada (último mes)",
            f"{_num(latest['processed_tpd'] if latest else None)} t/d",
            f"Recuperación {_pct(latest['recovery_pct'] if latest else None)} · "
            f"corte {_date(ctx.as_of)}",
            "#FF5500",
        ),
        _tile(
            "Movimiento mina 12 meses",
            f"{_num((summary['total_mined_tonnes'] or 0) / 1_000_000, 2)} Mt",
            f"{_num((summary['total_processed_tonnes'] or 0) / 1_000_000, 2)} Mt procesadas · "
            f"{_num(summary['total_concentrate_tonnes'])} t concentrado",
        ),
        _tile(
            "Recuperación de cobre",
            _pct(summary["latest_recovery_pct"]),
            "Meta 89.5% · KPI KPI-PLA-REC",
            "#F59E0B" if (summary["latest_recovery_pct"] or 0) < 89.5 * 0.97 else "#22C55E",
        ),
        _tile(
            "Costo operativo unitario",
            f"{_num(summary['latest_unit_cost_usd_lb'], 2)} USD/lb",
            "Meta 1.80 USD/lb · KPI EXEC-OPEX",
        ),
    ]

    charts = [
        _chart(
            "production_trend",
            "Producción procesada mensual",
            "line",
            labels,
            [
                _series("Procesado", [r["processed_tpd"] for r in monthly], "t/d"),
                _series("Meta", [50000 for _ in monthly], "t/d"),
            ],
            "Promedio diario procesado por mes frente a la capacidad de referencia de 50,000 t/d.",
        ),
        _chart(
            "recovery_trend",
            "Recuperación metalúrgica mensual",
            "line",
            labels,
            [_series("Recuperación de cobre", [r["recovery_pct"] for r in monthly], "%")],
            "Recuperación global de cobre (%) de los últimos 12 meses.",
        ),
    ]

    monthly_table = _table(
        "monthly_production",
        "Cadena operativa mensual",
        [
            ("month", "Mes", "left"),
            ("days", "Días", "right"),
            ("mined", "Movimiento mina (t)", "right"),
            ("processed", "Procesado (t)", "right"),
            ("processed_tpd", "Producción (t/d)", "right"),
            ("grade", "Ley (% Cu)", "right"),
            ("recovery", "Recuperación", "right"),
            ("concentrate", "Concentrado (t)", "right"),
            ("energy", "Energía (kWh/t)", "right"),
            ("water", "Agua (m³/t)", "right"),
            ("cost", "Costo (USD/lb)", "right"),
        ],
        [
            {
                "month": r["label"],
                "days": str(r["days"]),
                "mined": _num(r["mined_tonnes"]),
                "processed": _num(r["processed_tonnes"]),
                "processed_tpd": _num(r["processed_tpd"]),
                "grade": _num(r["head_grade_pct"], 2),
                "recovery": _pct(r["recovery_pct"]),
                "concentrate": _num(r["concentrate_tonnes"]),
                "energy": _num(r["energy_kwh_per_t"], 2),
                "water": _num(r["water_m3_per_t"], 2),
                "cost": _num(r["unit_cost_usd_lb"], 2),
            }
            for r in monthly
        ],
        "Tajo → planta → recuperación → concentrado → energía/agua → costo unitario.",
    )

    installations = db.scalars(
        select(Installation)
        .options(joinedload(Installation.area))
        .order_by(Installation.code)
    ).unique().all()
    by_id = {inst.id: inst for inst in installations}
    ops_installations = [
        inst for inst in installations if inst.area and inst.area.gerencia_code == "GER-OPS"
    ]
    installations_table = _table(
        "operations_installations",
        "Instalaciones operadas",
        [
            ("code", "Código", "left"),
            ("name", "Instalación", "left"),
            ("type", "Tipo", "left"),
            ("area", "Área", "left"),
            ("parent", "Instalación padre", "left"),
        ],
        [
            {
                "code": inst.code,
                "name": inst.name,
                "type": inst.installation_type,
                "area": inst.area.code if inst.area else MISSING,
                "parent": by_id[inst.parent_id].code if inst.parent_id and inst.parent_id in by_id else MISSING,
            }
            for inst in ops_installations
        ],
        f"{len(ops_installations)} instalaciones del gemelo digital bajo responsabilidad de Operaciones.",
    )

    areas = sorted(
        [a for a in ctx.areas_by_id.values() if a.gerencia_code == "GER-OPS"],
        key=lambda a: (a.sort_order, a.code),
    )
    areas_table = _table(
        "operations_areas",
        "Áreas de Operaciones",
        [
            ("code", "Código", "left"),
            ("name", "Área", "left"),
            ("domain", "Dominio", "left"),
            ("owner", "Responsable", "left"),
        ],
        [
            {
                "code": a.code,
                "name": a.name,
                "domain": ctx.domains_by_code.get(a.domain_code, a.domain_code),
                "owner": a.owner_role or MISSING,
            }
            for a in areas
        ],
        f"{len(areas)} áreas de geología, planeamiento, mina y planta concentradora.",
    )

    return {
        "summary": summary_tiles,
        "charts": charts,
        "tables": [monthly_table, installations_table, areas_table],
    }


def _builder_mnt(ctx: ModuleContext) -> dict[str, Any]:
    db = ctx.db
    assets = list(db.scalars(select(Asset).order_by(Asset.code)).all())
    areas = {a.id: a for a in ctx.areas_by_id.values()}
    work_orders = list(
        db.scalars(select(WorkOrder).order_by(WorkOrder.scheduled_date.desc())).all()
    )
    availability_values = [_f(a.availability_pct) for a in assets if a.availability_pct is not None]
    avg_availability = (
        sum(v for v in availability_values if v is not None) / len(availability_values)
        if availability_values
        else None
    )
    in_maintenance = sum(
        1 for a in assets if (a.status.value if hasattr(a.status, "value") else str(a.status)) == "en_mantenimiento"
    )
    open_statuses = {"abierta", "en_ejecucion", "programada", "vencida"}
    open_wos = sum(1 for w in work_orders if w.status in open_statuses)
    overdue_wos = sum(1 for w in work_orders if w.status == "vencida")
    total_maint_cost = sum(_f(a.maintenance_cost_ytd) or 0 for a in assets)

    summary_tiles = [
        _tile(
            "Disponibilidad promedio de activos",
            _pct(avg_availability),
            f"{len(assets)} activos registrados · meta 92.0%",
            "#22C55E" if avg_availability is not None and avg_availability >= 92 * 0.97 else "#F59E0B",
        ),
        _tile(
            "Activos en mantenimiento",
            _num(in_maintenance),
            f"{len(assets)} activos totales · costo YTD {_currency_compact(total_maint_cost)}",
            "#F59E0B" if in_maintenance else "#22C55E",
        ),
        _tile(
            "Órdenes de trabajo abiertas",
            _num(open_wos),
            f"{len(work_orders)} órdenes totales · {overdue_wos} vencidas",
            "#EF4444" if overdue_wos else "#FF5500",
        ),
        _tile(
            "Costo de mantenimiento YTD",
            _currency_compact(total_maint_cost),
            f"MTBF promedio {_num(_avg([_f(a.mtbf_hours) for a in assets]), 1)} h · "
            f"MTTR {_num(_avg([_f(a.mttr_hours) for a in assets]), 1)} h",
            "#FF5500",
        ),
    ]

    asset_status_counts = Counter(
        ASSET_STATUS_LABELS.get(
            a.status.value if hasattr(a.status, "value") else str(a.status),
            str(a.status),
        )
        for a in assets
    )
    wo_status_counts = Counter(WO_STATUS_LABELS.get(w.status, _label(w.status)) for w in work_orders)

    charts = [
        _chart(
            "asset_status",
            "Estado de activos",
            "donut",
            list(asset_status_counts.keys()),
            [_series("Activos", list(asset_status_counts.values()), "activos")],
            "Distribución de los activos de mantenimiento por estado operativo.",
        ),
        _chart(
            "work_order_status",
            "Órdenes de trabajo por estado",
            "donut",
            list(wo_status_counts.keys()),
            [_series("Órdenes", list(wo_status_counts.values()), "órdenes")],
            "Preventivo, correctivo e inspección acumulados en la ventana de 12 meses.",
        ),
        _chart(
            "asset_availability",
            "Disponibilidad por activo",
            "bar",
            [a.code for a in assets],
            [_series("Disponibilidad", [a.availability_pct for a in assets], "%")],
            "Disponibilidad mecánica registrada por código de activo.",
        ),
    ]

    assets_table = _table(
        "assets",
        "Activos y confiabilidad",
        [
            ("code", "Código", "left"),
            ("name", "Activo", "left"),
            ("type", "Tipo", "left"),
            ("status", "Estado", "left"),
            ("criticality", "Criticidad", "left"),
            ("availability", "Disponibilidad", "right"),
            ("hours", "Horas YTD", "right"),
            ("mtbf", "MTBF (h)", "right"),
            ("mttr", "MTTR (h)", "right"),
            ("cost", "Costo YTD (USD)", "right"),
        ],
        [
            {
                "code": a.code,
                "name": a.name,
                "type": a.asset_type,
                "status": ASSET_STATUS_LABELS.get(
                    a.status.value if hasattr(a.status, "value") else str(a.status),
                    str(a.status),
                ),
                "criticality": _label(a.criticality),
                "availability": _pct(a.availability_pct),
                "hours": _num(a.operating_hours_ytd),
                "mtbf": _num(a.mtbf_hours, 1),
                "mttr": _num(a.mttr_hours, 1),
                "cost": _num(a.maintenance_cost_ytd),
            }
            for a in assets
        ],
        f"{len(assets)} activos críticos con disponibilidad, horas operadas, MTBF, MTTR y costo.",
    )

    assets_by_id = {a.id: a for a in assets}
    wo_table = _table(
        "work_orders",
        "Órdenes de trabajo",
        [
            ("code", "Código", "left"),
            ("asset", "Activo", "left"),
            ("area", "Área", "left"),
            ("title", "Título", "left"),
            ("type", "Tipo", "left"),
            ("priority", "Prioridad", "left"),
            ("status", "Estado", "left"),
            ("scheduled", "Programada", "left"),
            ("cost", "Costo (USD)", "right"),
        ],
        [
            {
                "code": w.code,
                "asset": (
                    f"{assets_by_id[w.asset_id].code} · {assets_by_id[w.asset_id].name}"
                    if w.asset_id in assets_by_id
                    else MISSING
                ),
                "area": areas[w.area_id].code if w.area_id in areas else MISSING,
                "title": w.title,
                "type": WO_TYPE_LABELS.get(w.work_type, _label(w.work_type)),
                "priority": _label(w.priority),
                "status": WO_STATUS_LABELS.get(w.status, _label(w.status)),
                "scheduled": _date(w.scheduled_date),
                "cost": _num(w.cost_usd),
            }
            for w in work_orders
        ],
        f"{len(work_orders)} órdenes registradas entre mantenimiento preventivo, correctivo e inspecciones.",
    )

    return {"summary": summary_tiles, "charts": charts, "tables": [assets_table, wo_table]}


def _avg(values: list[float | None]) -> float | None:
    clean = [v for v in values if v is not None]
    return sum(clean) / len(clean) if clean else None


def _builder_log(ctx: ModuleContext) -> dict[str, Any]:
    db = ctx.db
    materials = list(db.scalars(select(Material).order_by(Material.code)).all())
    suppliers = list(db.scalars(select(Supplier).order_by(Supplier.code)).all())
    requests = list(db.scalars(select(PurchaseRequest).order_by(PurchaseRequest.code)).all())
    orders = list(db.scalars(select(PurchaseOrder).order_by(PurchaseOrder.code)).all())
    areas = {a.id: a for a in ctx.areas_by_id.values()}
    supplier_by_id = {s.id: s for s in suppliers}
    material_by_id = {m.id: m for m in materials}
    critical_below = [
        m for m in materials if m.is_critical and _f(m.stock_quantity) < _f(m.reorder_point)
    ]
    below = [m for m in materials if _f(m.stock_quantity) < _f(m.reorder_point)]
    committed = sum(_f(o.total_amount) or 0 for o in orders)
    critical_suppliers = sum(1 for s in suppliers if s.is_critical)
    observed_suppliers = sum(1 for s in suppliers if s.status == "observado")

    summary_tiles = [
        _tile(
            "Materiales críticos bajo mínimo",
            _num(len(critical_below)),
            f"{len(materials)} materiales en catálogo · KPI EXEC-STOCK",
            "#EF4444" if critical_below else "#22C55E",
        ),
        _tile(
            "Ítems bajo punto de reorden",
            _num(len(below)),
            f"{len(materials) - len(below)} ítems con stock sobre el mínimo",
            "#F59E0B" if below else "#22C55E",
        ),
        _tile(
            "Compromiso en órdenes de compra",
            _currency_compact(committed),
            f"{len(orders)} órdenes · {len(requests)} solicitudes de compra",
            "#FF5500",
        ),
        _tile(
            "Proveedores registrados",
            _num(len(suppliers)),
            f"{critical_suppliers} críticos · {observed_suppliers} observados",
        ),
    ]

    order_status_counts = Counter(PURCHASE_STATUS_LABELS.get(o.status, _label(o.status)) for o in orders)

    charts = [
        _chart(
            "stock_vs_reorder",
            "Stock actual vs. punto de reorden",
            "bar",
            [m.code for m in materials],
            [
                _series("Stock", [m.stock_quantity for m in materials], "unidades"),
                _series("Punto de reorden", [m.reorder_point for m in materials], "unidades"),
            ],
            "Comparación por material del inventario del almacén central.",
        ),
        _chart(
            "purchase_order_status",
            "Órdenes de compra por estado",
            "donut",
            list(order_status_counts.keys()),
            [_series("Órdenes", list(order_status_counts.values()), "órdenes")],
            "Seguimiento de las órdenes emitidas en los últimos 12 meses.",
        ),
        _chart(
            "supplier_rating",
            "Evaluación de proveedores",
            "bar",
            [s.code for s in suppliers],
            [_series("Evaluación", [s.rating for s in suppliers], "/5")],
            "Calificación registrada de 0 a 5 por código de proveedor.",
        ),
    ]

    materials_table = _table(
        "materials",
        "Inventario de materiales",
        [
            ("code", "Código", "left"),
            ("name", "Material", "left"),
            ("category", "Categoría", "left"),
            ("stock", "Stock", "right"),
            ("reorder", "Punto de reorden", "right"),
            ("unit", "Unidad", "left"),
            ("unit_cost", "Costo unitario (USD)", "right"),
            ("lead_time", "Lead time (d)", "right"),
            ("status", "Estado de stock", "left"),
            ("critical", "Crítico", "left"),
        ],
        [
            {
                "code": m.code,
                "name": m.name,
                "category": m.category,
                "stock": _num(m.stock_quantity),
                "reorder": _num(m.reorder_point),
                "unit": m.unit,
                "unit_cost": _num(m.unit_cost, 2),
                "lead_time": str(m.lead_time_days),
                "status": serialize_material(m).stock_status_label,
                "critical": "Sí" if m.is_critical else "No",
            }
            for m in materials
        ],
        f"{len(materials)} materiales con stock, punto de reorden, lead time y criticidad.",
    )

    orders_table = _table(
        "purchase_orders",
        "Órdenes de compra",
        [
            ("code", "Código", "left"),
            ("supplier", "Proveedor", "left"),
            ("area", "Área", "left"),
            ("description", "Descripción", "left"),
            ("amount", "Monto (USD)", "right"),
            ("issue", "Emisión", "left"),
            ("expected", "Entrega esperada", "left"),
            ("status", "Estado", "left"),
        ],
        [
            {
                "code": o.code,
                "supplier": (
                    supplier_by_id[o.supplier_id].name
                    if o.supplier_id in supplier_by_id
                    else MISSING
                ),
                "area": areas[o.area_id].code if o.area_id in areas else MISSING,
                "description": o.description,
                "amount": _num(o.total_amount),
                "issue": _date(o.issue_date),
                "expected": _date(o.expected_date),
                "status": PURCHASE_STATUS_LABELS.get(o.status, _label(o.status)),
            }
            for o in orders
        ],
        f"Compromiso total {_currency(committed)} en {len(orders)} órdenes.",
    )

    requests_table = _table(
        "purchase_requests",
        "Solicitudes de compra",
        [
            ("code", "Código", "left"),
            ("area", "Área", "left"),
            ("requester", "Solicitante", "left"),
            ("description", "Descripción", "left"),
            ("material", "Material", "left"),
            ("amount", "Monto estimado (USD)", "right"),
            ("required", "Requerida", "left"),
            ("priority", "Prioridad", "left"),
            ("status", "Estado", "left"),
        ],
        [
            {
                "code": r.code,
                "area": areas[r.area_id].code if r.area_id in areas else MISSING,
                "requester": r.requester_name,
                "description": r.description,
                "material": (
                    material_by_id[r.material_id].code
                    if r.material_id and r.material_id in material_by_id
                    else MISSING
                ),
                "amount": _num(r.estimated_amount),
                "required": _date(r.required_date),
                "priority": _label(r.priority),
                "status": PURCHASE_STATUS_LABELS.get(r.status, _label(r.status)),
            }
            for r in requests
        ],
        f"{len(requests)} solicitudes con prioridad, monto estimado y estado.",
    )

    suppliers_table = _table(
        "suppliers",
        "Proveedores",
        [
            ("code", "Código", "left"),
            ("name", "Proveedor", "left"),
            ("category", "Categoría", "left"),
            ("country", "País", "left"),
            ("rating", "Evaluación", "right"),
            ("critical", "Crítico", "left"),
            ("status", "Estado", "left"),
        ],
        [
            {
                "code": s.code,
                "name": s.name,
                "category": s.category,
                "country": s.country,
                "rating": f"{_num(s.rating, 2)} / 5",
                "critical": "Sí" if s.is_critical else "No",
                "status": _label(s.status),
            }
            for s in suppliers
        ],
        f"{len(suppliers)} proveedores evaluados, incluidos los críticos y observados.",
    )

    return {
        "summary": summary_tiles,
        "charts": charts,
        "tables": [materials_table, orders_table, requests_table, suppliers_table],
    }


def _builder_fin(ctx: ModuleContext) -> dict[str, Any]:
    db = ctx.db
    lines = list(db.scalars(select(BudgetLine).order_by(BudgetLine.code)).all())
    areas = {a.id: a for a in ctx.areas_by_id.values()}
    overview = overview_payload(db)
    monthly = overview["monthly_production"]
    summary = overview["summary"]
    labels = [row["label"].split(" · ")[0] for row in monthly]

    totals: dict[str, dict[str, float]] = {}
    for line in lines:
        category = line.category.value if hasattr(line.category, "value") else str(line.category)
        bucket = totals.setdefault(category, {"approved": 0.0, "committed": 0.0, "executed": 0.0})
        bucket["approved"] += _f(line.approved_amount) or 0
        bucket["committed"] += _f(line.committed_amount) or 0
        bucket["executed"] += _f(line.executed_amount) or 0
    opex = totals.get("OPEX", {"approved": 0.0, "committed": 0.0, "executed": 0.0})
    capex = totals.get("CAPEX", {"approved": 0.0, "committed": 0.0, "executed": 0.0})
    total_committed = sum(b["committed"] for b in totals.values())
    total_approved = sum(b["approved"] for b in totals.values())
    opex_exec_pct = opex["executed"] / opex["approved"] * 100 if opex["approved"] else None
    capex_exec_pct = capex["executed"] / capex["approved"] * 100 if capex["approved"] else None
    latest_cost = summary["latest_unit_cost_usd_lb"]

    summary_tiles = [
        _tile(
            "Ejecución presupuestal OPEX",
            _pct(opex_exec_pct),
            f"{_currency_compact(opex['executed'])} ejecutados de {_currency_compact(opex['approved'])} aprobados",
            "#22C55E" if opex_exec_pct is not None and opex_exec_pct >= 65 else "#F59E0B",
        ),
        _tile(
            "Ejecución presupuestal CAPEX",
            _pct(capex_exec_pct),
            f"{_currency_compact(capex['executed'])} ejecutados de {_currency_compact(capex['approved'])} aprobados",
            "#F59E0B" if capex_exec_pct is not None and capex_exec_pct < 45 else "#22C55E",
        ),
        _tile(
            "Costo operativo unitario",
            f"{_num(latest_cost, 2)} USD/lb",
            "Meta 1.80 USD/lb · último mes de producción",
            "#EF4444" if latest_cost is not None and latest_cost > 1.80 * 1.03 else "#22C55E",
        ),
        _tile(
            "Compromisos presupuestales",
            _currency_compact(total_committed),
            f"{_currency_compact(total_approved)} aprobados en {len(lines)} líneas OPEX/CAPEX",
            "#FF5500",
        ),
    ]

    charts = [
        _chart(
            "budget_by_category",
            "Presupuesto OPEX y CAPEX",
            "bar",
            ["OPEX", "CAPEX"],
            [
                _series("Aprobado", [opex["approved"], capex["approved"]], "USD"),
                _series("Comprometido", [opex["committed"], capex["committed"]], "USD"),
                _series("Ejecutado", [opex["executed"], capex["executed"]], "USD"),
            ],
            "Monto aprobado, comprometido y ejecutado por categoría presupuestal.",
        ),
        _chart(
            "budget_line_execution",
            "Ejecución por línea presupuestal",
            "bar",
            [line.code for line in lines],
            [
                _series(
                    "Ejecución",
                    [
                        (_f(line.executed_amount) or 0) / (_f(line.approved_amount) or 1) * 100
                        for line in lines
                    ],
                    "%",
                )
            ],
            "Porcentaje ejecutado respecto al monto aprobado de cada línea.",
        ),
        _chart(
            "unit_cost_trend",
            "Costo operativo unitario mensual",
            "line",
            labels,
            [
                _series("Costo unitario", [r["unit_cost_usd_lb"] for r in monthly], "USD/lb"),
                _series("Meta", [1.80 for _ in monthly], "USD/lb"),
            ],
            "Costo operativo unitario de cobre (USD/lb) y meta de 1.80 USD/lb.",
        ),
    ]

    budget_table = _table(
        "budget_lines",
        "Líneas presupuestales",
        [
            ("code", "Código", "left"),
            ("name", "Línea", "left"),
            ("area", "Área", "left"),
            ("category", "Categoría", "left"),
            ("approved", "Aprobado (USD)", "right"),
            ("committed", "Comprometido (USD)", "right"),
            ("executed", "Ejecutado (USD)", "right"),
            ("execution", "Ejecución (%)", "right"),
            ("available", "Disponible (USD)", "right"),
        ],
        [
            {
                "code": line.code,
                "name": line.name,
                "area": areas[line.area_id].code if line.area_id in areas else MISSING,
                "category": line.category.value if hasattr(line.category, "value") else str(line.category),
                "approved": _num(line.approved_amount),
                "committed": _num(line.committed_amount),
                "executed": _num(line.executed_amount),
                "execution": _pct(
                    (_f(line.executed_amount) or 0) / (_f(line.approved_amount) or 1) * 100
                ),
                "available": _num(
                    (_f(line.approved_amount) or 0) - (_f(line.committed_amount) or 0)
                ),
            }
            for line in lines
        ],
        f"{len(lines)} líneas OPEX y CAPEX con aprobado, comprometido, ejecutado y disponible.",
    )

    cost_table = _table(
        "monthly_cost",
        "Costo y consumo mensual",
        [
            ("month", "Mes", "left"),
            ("days", "Días", "right"),
            ("unit_cost", "Costo unitario (USD/lb)", "right"),
            ("energy", "Energía (kWh/t)", "right"),
            ("water", "Agua (m³/t)", "right"),
        ],
        [
            {
                "month": r["label"],
                "days": str(r["days"]),
                "unit_cost": _num(r["unit_cost_usd_lb"], 2),
                "energy": _num(r["energy_kwh_per_t"], 2),
                "water": _num(r["water_m3_per_t"], 2),
            }
            for r in monthly
        ],
        "Costo unitario e intensidades de energía y agua de los últimos 12 meses.",
    )

    return {"summary": summary_tiles, "charts": charts, "tables": [budget_table, cost_table]}


def _builder_rrhh(ctx: ModuleContext) -> dict[str, Any]:
    db = ctx.db
    snapshots = list(
        db.scalars(
            select(HeadcountSnapshot).order_by(HeadcountSnapshot.period_start, HeadcountSnapshot.gerencia_code)
        ).all()
    )
    trainings = list(db.scalars(select(Training).order_by(Training.start_date.desc())).all())
    attendance = list(
        db.scalars(select(AttendanceMetric).order_by(AttendanceMetric.period_start)).all()
    )
    latest_start = max((s.period_start for s in snapshots), default=None)
    latest = [s for s in snapshots if s.period_start == latest_start]
    latest_label = latest[0].period_label if latest else MISSING
    total_headcount = sum(s.headcount for s in latest)
    total_active = sum(s.active_headcount for s in latest)
    avg_absenteeism = _avg([_f(s.absenteeism_pct) for s in latest])
    total_overtime = sum(_f(s.overtime_hours) or 0 for s in latest)
    total_participants = sum(t.participants for t in trainings)

    summary_tiles = [
        _tile(
            "Personal total",
            _num(total_headcount),
            f"{total_active} activos · corte {latest_label}",
            "#FF5500",
        ),
        _tile(
            "Ausentismo promedio",
            _pct(avg_absenteeism),
            "Promedio simple de las 11 gerencias en el último corte",
            "#F59E0B" if avg_absenteeism is not None and avg_absenteeism > 3.5 else "#22C55E",
        ),
        _tile(
            "Horas extra del mes",
            _num(total_overtime),
            "Horas extra registradas en el último corte de headcount",
        ),
        _tile(
            "Capacitaciones",
            f"{len(trainings)} programas",
            f"{_num(total_participants)} participantes acumulados",
        ),
    ]

    by_period: dict[date, dict[str, Any]] = {}
    for s in snapshots:
        bucket = by_period.setdefault(
            s.period_start,
            {
                "label": s.period_label,
                "headcount": 0,
                "active": 0,
                "absenteeism": [],
            },
        )
        bucket["headcount"] += s.headcount
        bucket["active"] += s.active_headcount
        bucket["absenteeism"].append(_f(s.absenteeism_pct))
    ordered_periods = [by_period[k] for k in sorted(by_period)]
    labels = [p["label"].split(" · ")[0] for p in ordered_periods]

    training_type_counts = Counter(
        TRAINING_TYPE_LABELS.get(t.training_type, _label(t.training_type)) for t in trainings
    )

    charts = [
        _chart(
            "headcount_trend",
            "Evolución del headcount",
            "line",
            labels,
            [
                _series("Headcount", [p["headcount"] for p in ordered_periods], "personas"),
                _series("Activos", [p["active"] for p in ordered_periods], "personas"),
            ],
            "Dotación total y personal activo por mes (suma de 11 gerencias).",
        ),
        _chart(
            "headcount_by_gerencia",
            "Headcount por gerencia",
            "bar",
            [s.gerencia_code for s in sorted(latest, key=lambda x: x.gerencia_code)],
            [
                _series(
                    "Headcount",
                    [s.headcount for s in sorted(latest, key=lambda x: x.gerencia_code)],
                    "personas",
                )
            ],
            "Último corte de headcount por gerencia.",
        ),
        _chart(
            "training_by_type",
            "Capacitaciones por tipo",
            "donut",
            list(training_type_counts.keys()),
            [_series("Programas", list(training_type_counts.values()), "programas")],
            "Programas de capacitación registrados en el año.",
        ),
    ]

    headcount_table = _table(
        "headcount_by_gerencia",
        "Headcount por gerencia",
        [
            ("code", "Código", "left"),
            ("gerencia", "Gerencia", "left"),
            ("headcount", "Headcount", "right"),
            ("active", "Activos", "right"),
            ("absenteeism", "Ausentismo", "right"),
            ("overtime", "Horas extra", "right"),
            ("new_hires", "Ingresos", "right"),
            ("terminations", "Ceses", "right"),
        ],
        [
            {
                "code": s.gerencia_code,
                "gerencia": ctx.gerencia_name(s.gerencia_code),
                "headcount": _num(s.headcount),
                "active": _num(s.active_headcount),
                "absenteeism": _pct(s.absenteeism_pct),
                "overtime": _num(s.overtime_hours, 1),
                "new_hires": _num(s.new_hires),
                "terminations": _num(s.terminations),
            }
            for s in sorted(latest, key=lambda x: x.gerencia_code)
        ],
        f"Corte {latest_label} · {len(latest)} gerencias.",
    )

    trainings_table = _table(
        "trainings",
        "Capacitaciones",
        [
            ("code", "Código", "left"),
            ("title", "Capacitación", "left"),
            ("type", "Tipo", "left"),
            ("gerencia", "Gerencia", "left"),
            ("provider", "Proveedor", "left"),
            ("start", "Inicio", "left"),
            ("hours", "Horas", "right"),
            ("participants", "Participantes", "right"),
            ("completion", "Cumplimiento", "right"),
            ("status", "Estado", "left"),
        ],
        [
            {
                "code": t.code,
                "title": t.title,
                "type": TRAINING_TYPE_LABELS.get(t.training_type, _label(t.training_type)),
                "gerencia": ctx.gerencia_name(t.gerencia_code),
                "provider": t.provider,
                "start": _date(t.start_date),
                "hours": str(t.hours),
                "participants": str(t.participants),
                "completion": _pct(t.completion_pct),
                "status": _label(t.status),
            }
            for t in trainings
        ],
        f"{len(trainings)} programas de capacitación registrados.",
    )

    att_by_period: dict[date, dict[str, Any]] = {}
    for a in attendance:
        bucket = att_by_period.setdefault(
            a.period_start,
            {
                "label": a.period_label,
                "scheduled": 0.0,
                "worked": 0.0,
                "overtime": 0.0,
                "absenteeism": [],
                "incidents": 0,
            },
        )
        bucket["scheduled"] += _f(a.scheduled_hours) or 0
        bucket["worked"] += _f(a.worked_hours) or 0
        bucket["overtime"] += _f(a.overtime_hours) or 0
        bucket["absenteeism"].append(_f(a.absenteeism_pct))
        bucket["incidents"] += a.incidents
    ordered_att = [att_by_period[k] for k in sorted(att_by_period)]
    attendance_table = _table(
        "attendance",
        "Asistencia consolidada por mes",
        [
            ("period", "Periodo", "left"),
            ("scheduled", "Horas programadas", "right"),
            ("worked", "Horas trabajadas", "right"),
            ("overtime", "Horas extra", "right"),
            ("absenteeism", "Ausentismo promedio", "right"),
            ("incidents", "Incidentes", "right"),
        ],
        [
            {
                "period": row["label"],
                "scheduled": _num(row["scheduled"], 1),
                "worked": _num(row["worked"], 1),
                "overtime": _num(row["overtime"], 1),
                "absenteeism": _pct(_avg(row["absenteeism"])),
                "incidents": _num(row["incidents"]),
            }
            for row in ordered_att
        ],
        "Consolidado mensual de las 11 gerencias.",
    )

    return {
        "summary": summary_tiles,
        "charts": charts,
        "tables": [headcount_table, trainings_table, attendance_table],
    }


def _builder_sso(ctx: ModuleContext) -> dict[str, Any]:
    db = ctx.db
    incidents = list(db.scalars(select(HseIncident).order_by(HseIncident.incident_date)).all())
    actions = list(db.scalars(select(SafetyAction).order_by(SafetyAction.due_date)).all())
    areas = {a.id: a for a in ctx.areas_by_id.values()}
    lti_types = {"accidente_con_tiempo_perdido"}
    lti_count = sum(1 for i in incidents if i.incident_type in lti_types)
    near_miss = sum(1 for i in incidents if i.incident_type == "casi_accidente")
    open_statuses = {"abierta", "en_proceso", "vencida"}
    open_actions = sum(1 for a in actions if a.status in open_statuses)
    overdue_actions = sum(1 for a in actions if a.status == "vencida")
    closed_actions = sum(1 for a in actions if a.status == "cerrada")
    december_lti = sum(
        1
        for i in incidents
        if i.incident_type in lti_types and i.incident_date.strftime("%Y-%m") == ctx.as_of.strftime("%Y-%m")
    )

    summary_tiles = [
        _tile(
            "Accidentes con tiempo perdido (mes)",
            _num(december_lti),
            f"Corte {_date(ctx.as_of)} · meta ≤ 0 · KPI EXEC-HSE",
            "#EF4444" if december_lti else "#22C55E",
        ),
        _tile(
            "Incidentes registrados 12 meses",
            _num(len(incidents)),
            f"{lti_count} con tiempo perdido · {near_miss} casi accidentes",
        ),
        _tile(
            "Acciones SSOMA abiertas",
            _num(open_actions),
            f"{len(actions)} acciones totales · {overdue_actions} vencidas",
            "#EF4444" if overdue_actions else "#F59E0B",
        ),
        _tile(
            "Acciones SSOMA cerradas",
            f"{_num(closed_actions)}/{_num(len(actions))}",
            f"{_pct(closed_actions / len(actions) * 100 if actions else None, 0)} de cumplimiento del plan",
            "#22C55E" if closed_actions >= open_actions else "#F59E0B",
        ),
    ]

    by_type = Counter(
        INCIDENT_TYPE_LABELS.get(i.incident_type, _label(i.incident_type)) for i in incidents
    )
    by_month = Counter(i.incident_date.strftime("%Y-%m") for i in incidents)
    periods = month_periods(ctx.as_of)
    month_labels = [p["label"].split(" · ")[0] for p in periods]
    month_values = [by_month.get(f"{p['year']:04d}-{p['month']:02d}", 0) for p in periods]
    by_action_status = Counter(SAFETY_STATUS_LABELS.get(a.status, _label(a.status)) for a in actions)

    charts = [
        _chart(
            "incidents_by_type",
            "Incidentes HSE por tipo",
            "donut",
            list(by_type.keys()),
            [_series("Incidentes", list(by_type.values()), "eventos")],
            "Clasificación de los 16 incidentes sintéticos de los últimos 12 meses.",
        ),
        _chart(
            "incidents_by_month",
            "Incidentes por mes",
            "bar",
            month_labels,
            [_series("Incidentes", month_values, "eventos")],
            "Frecuencia mensual de eventos HSE registrados.",
        ),
        _chart(
            "actions_by_status",
            "Acciones SSOMA por estado",
            "donut",
            list(by_action_status.keys()),
            [_series("Acciones", list(by_action_status.values()), "acciones")],
            "Capacitaciones, inspecciones, acciones correctivas y simulacros.",
        ),
    ]

    incidents_table = _table(
        "incidents",
        "Incidentes HSE",
        [
            ("code", "Código", "left"),
            ("date", "Fecha", "left"),
            ("area", "Área", "left"),
            ("type", "Tipo", "left"),
            ("severity", "Severidad", "left"),
            ("status", "Estado", "left"),
            ("description", "Descripción", "left"),
        ],
        [
            {
                "code": i.code,
                "date": _date(i.incident_date),
                "area": areas[i.area_id].code if i.area_id in areas else MISSING,
                "type": INCIDENT_TYPE_LABELS.get(i.incident_type, _label(i.incident_type)),
                "severity": IMPACT_SEVERITY_LABELS.get(i.severity, _label(i.severity)),
                "status": _label(i.status),
                "description": i.description,
            }
            for i in incidents
        ],
        f"{len(incidents)} incidentes registrados en 12 meses.",
    )

    actions_table = _table(
        "safety_actions",
        "Acciones de seguridad y salud",
        [
            ("code", "Código", "left"),
            ("area", "Área", "left"),
            ("title", "Acción", "left"),
            ("type", "Tipo", "left"),
            ("priority", "Prioridad", "left"),
            ("owner", "Responsable", "left"),
            ("due", "Vencimiento", "left"),
            ("completion", "Avance", "right"),
            ("status", "Estado", "left"),
        ],
        [
            {
                "code": a.code,
                "area": areas[a.area_id].code if a.area_id in areas else MISSING,
                "title": a.title,
                "type": _label(a.action_type),
                "priority": _label(a.priority),
                "owner": a.owner_name,
                "due": _date(a.due_date),
                "completion": _pct(a.completion_pct, 0),
                "status": SAFETY_STATUS_LABELS.get(a.status, _label(a.status)),
            }
            for a in actions
        ],
        f"{len(actions)} acciones con responsable, vencimiento y avance.",
    )

    return {"summary": summary_tiles, "charts": charts, "tables": [incidents_table, actions_table]}


def _builder_ma(ctx: ModuleContext) -> dict[str, Any]:
    db = ctx.db
    monitoring = list(
        db.scalars(
            select(EnvironmentalMonitoring).order_by(EnvironmentalMonitoring.monitoring_date.desc())
        ).all()
    )
    resources = list(
        db.scalars(
            select(ResourceConsumption).order_by(
                ResourceConsumption.period_start, ResourceConsumption.resource_type
            )
        ).all()
    )
    areas = {a.id: a for a in ctx.areas_by_id.values()}
    compliance_counts = Counter(m.compliance for m in monitoring)
    compliant = compliance_counts.get("cumple", 0)
    non_compliant = compliance_counts.get("no_cumple", 0)
    total_monitoring = len(monitoring)

    by_period: dict[date, dict[str, Any]] = {}
    for r in resources:
        bucket = by_period.setdefault(
            r.period_start, {"label": r.period_label, "items": {}}
        )
        bucket["items"][r.resource_type] = r
    periods_sorted = [by_period[k] for k in sorted(by_period)]
    latest_bucket = periods_sorted[-1] if periods_sorted else None
    latest_water = (
        _f(latest_bucket["items"]["agua"].intensity_per_tonne)
        if latest_bucket and "agua" in latest_bucket["items"]
        else None
    )
    latest_emissions = (
        _f(latest_bucket["items"]["emisiones"].quantity)
        if latest_bucket and "emisiones" in latest_bucket["items"]
        else None
    )

    summary_tiles = [
        _tile(
            "Cumplimiento de monitoreos",
            _pct(compliant / total_monitoring * 100 if total_monitoring else None),
            f"Meta 100% · KPI EXEC-ENV · {total_monitoring} registros",
            "#22C55E" if total_monitoring and non_compliant == 0 else "#F59E0B",
        ),
        _tile(
            "No conformidades ambientales",
            _num(non_compliant),
            f"{_num(compliant)} monitoreos conformes · {non_compliant} fuera de límite",
            "#EF4444" if non_compliant else "#22C55E",
        ),
        _tile(
            "Intensidad de agua (último mes)",
            f"{_num(latest_water, 2)} m³/t",
            "Agua fresca consumida por tonelada procesada",
        ),
        _tile(
            "Emisiones del último mes",
            f"{_num(latest_emissions)} tCO₂e",
            "Huella de energía eléctrica y diésel del periodo de corte",
        ),
    ]

    compliance_labels = Counter(
        "Cumple" if k == "cumple" else "No cumple" for k in compliance_counts
    )
    labels = [p["label"].split(" · ")[0] for p in periods_sorted]
    water_series = [
        _f(p["items"]["agua"].intensity_per_tonne) if "agua" in p["items"] else None
        for p in periods_sorted
    ]
    emission_series = [
        _f(p["items"]["emisiones"].quantity) if "emisiones" in p["items"] else None
        for p in periods_sorted
    ]
    waste_series = [
        _f(p["items"]["residuos"].quantity) if "residuos" in p["items"] else None
        for p in periods_sorted
    ]

    charts = [
        _chart(
            "compliance",
            "Monitoreos por cumplimiento",
            "donut",
            list(compliance_labels.keys()),
            [_series("Monitoreos", list(compliance_labels.values()), "registros")],
            "Monitoreos de agua, aire y ruido frente a límites regulatorios de referencia.",
        ),
        _chart(
            "water_intensity",
            "Intensidad de agua mensual",
            "line",
            labels,
            [_series("Agua", water_series, "m³/t")],
            "Agua fresca consumida por tonelada procesada en planta.",
        ),
        _chart(
            "emissions",
            "Emisiones mensuales",
            "bar",
            labels,
            [
                _series("Emisiones", emission_series, "tCO₂e"),
                _series("Residuos", waste_series, "t"),
            ],
            "Emisiones de CO₂ equivalente y residuos no mineros por mes.",
        ),
    ]

    monitoring_table = _table(
        "monitoring",
        "Monitoreo ambiental",
        [
            ("code", "Código", "left"),
            ("station", "Estación", "left"),
            ("type", "Tipo", "left"),
            ("date", "Fecha", "left"),
            ("parameter", "Parámetro", "left"),
            ("value", "Valor", "right"),
            ("limit", "Límite", "right"),
            ("compliance", "Cumplimiento", "left"),
        ],
        [
            {
                "code": m.code,
                "station": m.station_name,
                "type": _label(m.station_type),
                "date": _date(m.monitoring_date),
                "parameter": m.parameter,
                "value": f"{_num(m.value, 2)} {m.unit}",
                "limit": (
                    f"{_num(m.regulatory_limit, 2)} {m.unit}"
                    if m.regulatory_limit is not None
                    else "Sin límite"
                ),
                "compliance": "Cumple" if m.compliance == "cumple" else "No cumple",
            }
            for m in monitoring
        ],
        f"{total_monitoring} monitoreos registrados en 12 meses.",
    )

    resources_table = _table(
        "resources",
        "Consumo de recursos por mes",
        [
            ("period", "Periodo", "left"),
            ("energy", "Energía (kWh)", "right"),
            ("water", "Agua (m³)", "right"),
            ("fuel", "Diésel (L)", "right"),
            ("waste", "Residuos (t)", "right"),
            ("emissions", "Emisiones (tCO₂e)", "right"),
            ("cost", "Costo (USD)", "right"),
        ],
        [
            {
                "period": p["label"],
                "energy": _num(p["items"]["energia"].quantity) if "energia" in p["items"] else MISSING,
                "water": _num(p["items"]["agua"].quantity) if "agua" in p["items"] else MISSING,
                "fuel": _num(p["items"]["combustible"].quantity) if "combustible" in p["items"] else MISSING,
                "waste": _num(p["items"]["residuos"].quantity) if "residuos" in p["items"] else MISSING,
                "emissions": _num(p["items"]["emisiones"].quantity) if "emisiones" in p["items"] else MISSING,
                "cost": _currency(
                    sum(_f(item.cost_usd) or 0 for item in p["items"].values())
                ),
            }
            for p in periods_sorted
        ],
        f"{len(periods_sorted)} periodos con energía, agua, diésel, residuos y emisiones.",
    )

    return {"summary": summary_tiles, "charts": charts, "tables": [monitoring_table, resources_table]}


def _builder_ti(ctx: ModuleContext) -> dict[str, Any]:
    db = ctx.db
    datasets = list(db.scalars(select(Dataset).order_by(Dataset.code)).all())
    jobs = list(db.scalars(select(ImportJob).order_by(ImportJob.started_at.desc())).all())
    installations = list(db.scalars(select(Installation)).all())
    areas_ti = [a for a in ctx.areas_by_id.values() if a.gerencia_code == "GER-TI"]
    count_by_classification = Counter(
        DATA_CLASSIFICATION_LABELS.get(
            d.classification.value if hasattr(d.classification, "value") else str(d.classification),
            str(d.classification),
        )
        for d in datasets
    )
    rows_loaded = sum(j.rows_loaded for j in jobs)
    rows_rejected = sum(j.rows_rejected for j in jobs)
    rows_duplicated = sum(j.rows_duplicated for j in jobs)
    jobs_by_source = Counter(j.source_system for j in jobs)

    tech_def = db.scalar(select(KpiDefinition).where(KpiDefinition.code == "KPI-TEC-TI"))
    tech_obs = get_latest_observations(db).get(str(tech_def.id)) if tech_def else None
    tech_value = tech_obs.value if tech_obs else None

    summary_tiles = [
        _tile(
            "Disponibilidad de servicios TI",
            _pct(tech_value, 2),
            "Indicador KPI-TEC-TI · meta 99.5% · " + ("último periodo observado" if tech_obs else "sin observación registrada"),
            "#22C55E" if tech_value is not None and float(tech_value) >= 99.5 * 0.97 else "#F59E0B",
        ),
        _tile(
            "Datasets gobernados",
            _num(len(datasets)),
            f"{sum(1 for d in datasets if d.classification == DataClassification.PUBLIC_REAL)} públicos reales · "
            f"{sum(1 for d in datasets if d.classification == DataClassification.SYNTHETIC_DEMO)} sintéticos",
            "#FF5500",
        ),
        _tile(
            "Filas cargadas en importaciones",
            _num(rows_loaded),
            f"{len(jobs)} cargas · {rows_duplicated} duplicadas · {rows_rejected} rechazadas",
            "#F59E0B" if rows_rejected else "#22C55E",
        ),
        _tile(
            "Huella digital monitoreada",
            f"{len(installations)} instalaciones",
            f"{len(areas_ti)} áreas de Tecnología y Transformación Digital",
        ),
    ]

    charts = [
        _chart(
            "import_rows",
            "Filas por importación de datos",
            "bar",
            [j.code for j in jobs],
            [
                _series("Cargadas", [j.rows_loaded for j in jobs], "filas"),
                _series("Rechazadas", [j.rows_rejected for j in jobs], "filas"),
                _series("Duplicadas", [j.rows_duplicated for j in jobs], "filas"),
            ],
            "Resultado de cada carga registrada en el gobierno de datos.",
        ),
        _chart(
            "datasets_classification",
            "Datasets por clasificación",
            "donut",
            list(count_by_classification.keys()),
            [_series("Datasets", list(count_by_classification.values()), "datasets")],
            "Clasificación de los datasets registrados en la plataforma.",
        ),
        _chart(
            "imports_by_source",
            "Importaciones por sistema de origen",
            "donut",
            list(jobs_by_source.keys()),
            [_series("Cargas", list(jobs_by_source.values()), "cargas")],
            "Origen declarado de cada carga de datos.",
        ),
    ]

    datasets_table = _table(
        "datasets",
        "Catálogo de datasets",
        [
            ("code", "Código", "left"),
            ("name", "Dataset", "left"),
            ("classification", "Clasificación", "left"),
            ("unit", "Unidad", "left"),
            ("period", "Cobertura", "left"),
            ("source", "Fuente", "left"),
        ],
        [
            {
                "code": d.code,
                "name": d.name,
                "classification": DATA_CLASSIFICATION_LABELS.get(
                    d.classification.value if hasattr(d.classification, "value") else str(d.classification),
                    str(d.classification),
                ),
                "unit": d.unit or MISSING,
                "period": d.period_covered or MISSING,
                "source": d.institution,
            }
            for d in datasets
        ],
        f"{len(datasets)} datasets registrados; todos los operativos son sintéticos trazables.",
    )

    jobs_table = _table(
        "import_jobs",
        "Historial de importaciones",
        [
            ("code", "Código", "left"),
            ("source", "Origen", "left"),
            ("dataset", "Dataset", "left"),
            ("file", "Archivo", "left"),
            ("status", "Estado", "left"),
            ("total", "Total", "right"),
            ("loaded", "Cargadas", "right"),
            ("duplicated", "Duplicadas", "right"),
            ("rejected", "Rechazadas", "right"),
            ("started", "Inicio", "left"),
        ],
        [
            {
                "code": j.code,
                "source": j.source_system,
                "dataset": j.dataset_code or MISSING,
                "file": j.file_name,
                "status": IMPORT_STATUS_LABELS.get(j.status, _label(j.status)),
                "total": str(j.rows_total),
                "loaded": str(j.rows_loaded),
                "duplicated": str(j.rows_duplicated),
                "rejected": str(j.rows_rejected),
                "started": _date(j.started_at.date() if j.started_at else None),
            }
            for j in jobs
        ],
        f"{len(jobs)} cargas registradas por el equipo de datos.",
    )

    return {"summary": summary_tiles, "charts": charts, "tables": [datasets_table, jobs_table]}


def _builder_pry(ctx: ModuleContext) -> dict[str, Any]:
    db = ctx.db
    projects = list(db.scalars(select(Project).order_by(Project.code)).all())
    milestones = list(db.scalars(select(Milestone).order_by(Milestone.due_date)).all())
    contracts = list(db.scalars(select(Contract).order_by(Contract.end_date)).all())
    areas = {a.id: a for a in ctx.areas_by_id.values()}
    project_by_id = {p.id: p for p in projects}
    total_budget = sum(_f(p.budget) or 0 for p in projects)
    total_actual = sum(_f(p.actual_cost) or 0 for p in projects)
    completed_ms = sum(1 for m in milestones if m.status == "completado")
    overdue_ms = sum(1 for m in milestones if m.status == "retrasado")
    in_progress_ms = sum(1 for m in milestones if m.status == "en_curso")
    expiring_contracts = sum(1 for c in contracts if 0 <= (c.end_date - ctx.as_of).days <= 30)
    contract_serialized = [serialize_contract(c, ctx.as_of) for c in contracts]

    summary_tiles = [
        _tile(
            "Portafolio de proyectos",
            f"{len(projects)} proyectos",
            f"Presupuesto {_currency_compact(total_budget)} · costo real {_currency_compact(total_actual)}",
            "#FF5500",
        ),
        _tile(
            "Avance financiero CAPEX",
            _pct(total_actual / total_budget * 100 if total_budget else None),
            f"{_currency_compact(total_actual)} ejecutados de {_currency_compact(total_budget)}",
        ),
        _tile(
            "Hitos del portafolio",
            f"{completed_ms}/{len(milestones)} completados",
            f"{in_progress_ms} en curso · {overdue_ms} retrasados",
            "#F59E0B" if overdue_ms else "#22C55E",
        ),
        _tile(
            "Contratos por vencer (30 días)",
            _num(expiring_contracts),
            f"{len(contracts)} contratos vigentes registrados · KPI EXEC-CONTR",
            "#F59E0B" if expiring_contracts else "#22C55E",
        ),
    ]

    ms_by_status = Counter(MILESTONE_STATUS_LABELS.get(m.status, _label(m.status)) for m in milestones)
    charts = [
        _chart(
            "progress_plan_vs_actual",
            "Avance planificado vs. real",
            "bar",
            [p.code for p in projects],
            [
                _series("Planificado", [p.planned_progress_pct for p in projects], "%"),
                _series("Real", [p.actual_progress_pct for p in projects], "%"),
            ],
            "Porcentaje de avance físico por proyecto de inversión.",
        ),
        _chart(
            "budget_vs_cost",
            "Presupuesto vs. costo real",
            "bar",
            [p.code for p in projects],
            [
                _series("Presupuesto", [p.budget for p in projects], "USD"),
                _series("Costo real", [p.actual_cost for p in projects], "USD"),
            ],
            "Monto presupuestado y ejecutado por proyecto.",
        ),
        _chart(
            "milestones_by_status",
            "Hitos por estado",
            "donut",
            list(ms_by_status.keys()),
            [_series("Hitos", list(ms_by_status.values()), "hitos")],
            "Distribución de los 12 hitos sintéticos del portafolio.",
        ),
    ]

    projects_table = _table(
        "projects",
        "Proyectos de inversión",
        [
            ("code", "Código", "left"),
            ("name", "Proyecto", "left"),
            ("area", "Área", "left"),
            ("status", "Estado", "left"),
            ("budget", "Presupuesto (USD)", "right"),
            ("actual", "Costo real (USD)", "right"),
            ("planned", "Avance plan (%)", "right"),
            ("actual_pct", "Avance real (%)", "right"),
            ("variance", "Desviación (pp)", "right"),
            ("start", "Inicio", "left"),
            ("end", "Fin", "left"),
        ],
        [
            {
                "code": p.code,
                "name": p.name,
                "area": areas[p.area_id].code if p.area_id in areas else MISSING,
                "status": _label(p.status),
                "budget": _num(p.budget),
                "actual": _num(p.actual_cost),
                "planned": _pct(p.planned_progress_pct),
                "actual_pct": _pct(p.actual_progress_pct),
                "variance": f"{(_f(p.actual_progress_pct) or 0) - (_f(p.planned_progress_pct) or 0):+.1f} pp",
                "start": _date(p.planned_start),
                "end": _date(p.planned_end),
            }
            for p in projects
        ],
        f"{len(projects)} proyectos con presupuesto, costo real y avance planificado/real.",
    )

    milestones_table = _table(
        "milestones",
        "Hitos de proyectos",
        [
            ("code", "Código", "left"),
            ("project", "Proyecto", "left"),
            ("name", "Hito", "left"),
            ("due", "Vencimiento", "left"),
            ("weight", "Peso plan", "right"),
            ("completion", "Avance", "right"),
            ("status", "Estado", "left"),
            ("owner", "Responsable", "left"),
        ],
        [
            {
                "code": m.code,
                "project": project_by_id[m.project_id].code
                if m.project_id in project_by_id
                else MISSING,
                "name": m.name,
                "due": _date(m.due_date),
                "weight": _pct(m.planned_weight_pct, 0),
                "completion": _pct(m.completion_pct, 0),
                "status": MILESTONE_STATUS_LABELS.get(m.status, _label(m.status)),
                "owner": m.owner_role or MISSING,
            }
            for m in milestones
        ],
        f"{len(milestones)} hitos con peso, avance y responsable.",
    )

    contracts_table = _table(
        "contracts",
        "Contratos vigentes",
        [
            ("code", "Código", "left"),
            ("name", "Contrato", "left"),
            ("supplier", "Proveedor", "left"),
            ("category", "Categoría", "left"),
            ("amount", "Monto (USD)", "right"),
            ("start", "Inicio", "left"),
            ("end", "Fin", "left"),
            ("expiry", "Vigencia", "left"),
        ],
        [
            {
                "code": c.code,
                "name": c.name,
                "supplier": c.supplier_name,
                "category": c.category,
                "amount": _num(c.amount),
                "start": c.start_date,
                "end": c.end_date,
                "expiry": c.expiry_label,
            }
            for c in sorted(contract_serialized, key=lambda x: x.days_to_expiry)
        ],
        f"{len(contracts)} contratos con fecha de término y estado de vigencia al corte.",
    )

    return {
        "summary": summary_tiles,
        "charts": charts,
        "tables": [projects_table, milestones_table, contracts_table],
    }


def _builder_com(ctx: ModuleContext) -> dict[str, Any]:
    db = ctx.db
    customers = list(db.scalars(select(Customer).order_by(Customer.code)).all())
    shipments = list(db.scalars(select(Shipment).order_by(Shipment.departure_date)).all())
    sales = list(db.scalars(select(Sale).order_by(Sale.sale_date)).all())
    customer_by_id = {c.id: c for c in customers}
    shipment_by_id = {s.id: s for s in shipments}
    total_revenue = sum(_f(s.revenue_usd) or 0 for s in sales)
    total_tonnes = sum(_f(s.quantity_tonnes) or 0 for s in sales)
    avg_price = total_revenue / total_tonnes if total_tonnes else None
    delivered = sum(1 for s in shipments if s.status == "entregado")
    delayed = sum(1 for s in shipments if s.status == "retrasado")
    countries = {c.country for c in customers}

    summary_tiles = [
        _tile(
            "Ingresos por ventas 12 meses",
            _currency_compact(total_revenue),
            f"{len(sales)} facturas · {len(shipments)} despachos",
            "#FF5500",
        ),
        _tile(
            "Concentrado vendido",
            f"{_num(total_tonnes / 1000, 1)} kt",
            f"Precio promedio {_currency(avg_price, 2)}/t",
        ),
        _tile(
            "Despachos entregados",
            f"{delivered}/{len(shipments)}",
            f"{delayed} retrasado · cumplimiento de despachos KPI-LOG-DESP",
            "#F59E0B" if delayed else "#22C55E",
        ),
        _tile(
            "Clientes registrados",
            _num(len(customers)),
            f"{len(countries)} países de destino · cartera comercial sintética",
        ),
    ]

    periods = month_periods(ctx.as_of)
    revenue_by_month = defaultdict(float)
    tonnes_by_month = defaultdict(float)
    for s in sales:
        key = s.sale_date.strftime("%Y-%m")
        revenue_by_month[key] += _f(s.revenue_usd) or 0
        tonnes_by_month[key] += _f(s.quantity_tonnes) or 0
    labels = [p["label"].split(" · ")[0] for p in periods]
    keys = [f"{p['year']:04d}-{p['month']:02d}" for p in periods]
    price_by_month = [
        (revenue_by_month[k] / tonnes_by_month[k]) if tonnes_by_month[k] else None for k in keys
    ]
    shipment_status_counts = Counter(
        SHIPMENT_STATUS_LABELS.get(s.status, _label(s.status)) for s in shipments
    )

    charts = [
        _chart(
            "revenue_trend",
            "Ingresos por ventas mensuales",
            "bar",
            labels,
            [_series("Ingresos", [revenue_by_month[k] for k in keys], "USD")],
            "Facturación sintética de concentrado de cobre por mes.",
        ),
        _chart(
            "price_trend",
            "Precio promedio mensual",
            "line",
            labels,
            [_series("Precio", price_by_month, "USD/t")],
            "Precio promedio ponderado del concentrado vendido por mes.",
        ),
        _chart(
            "shipments_by_status",
            "Despachos por estado",
            "donut",
            list(shipment_status_counts.keys()),
            [_series("Despachos", list(shipment_status_counts.values()), "despachos")],
            "Seguimiento logístico de los despachos de concentrado.",
        ),
    ]

    shipments_table = _table(
        "shipments",
        "Despachos de concentrado",
        [
            ("code", "Código", "left"),
            ("customer", "Cliente", "left"),
            ("product", "Producto", "left"),
            ("tonnes", "Toneladas secas", "right"),
            ("grade", "Ley Cu (%)", "right"),
            ("port", "Puerto destino", "left"),
            ("departure", "Salida", "left"),
            ("arrival", "Llegada", "left"),
            ("status", "Estado", "left"),
            ("freight", "Flete (USD)", "right"),
        ],
        [
            {
                "code": s.code,
                "customer": customer_by_id[s.customer_id].name if s.customer_id in customer_by_id else MISSING,
                "product": _label(s.product),
                "tonnes": _num(s.quantity_dry_tonnes),
                "grade": _num(s.copper_grade_pct, 2),
                "port": s.destination_port,
                "departure": _date(s.departure_date),
                "arrival": _date(s.arrival_date),
                "status": SHIPMENT_STATUS_LABELS.get(s.status, _label(s.status)),
                "freight": _num(s.freight_cost_usd),
            }
            for s in shipments
        ],
        f"{len(shipments)} despachos de concentrado con cliente, puerto y estado logístico.",
    )

    sales_table = _table(
        "sales",
        "Ventas y facturación",
        [
            ("code", "Código", "left"),
            ("customer", "Cliente", "left"),
            ("shipment", "Despacho", "left"),
            ("date", "Fecha", "left"),
            ("tonnes", "Toneladas", "right"),
            ("price", "Precio (USD/t)", "right"),
            ("revenue", "Ingreso (USD)", "right"),
            ("status", "Estado", "left"),
        ],
        [
            {
                "code": s.code,
                "customer": customer_by_id[s.customer_id].name if s.customer_id in customer_by_id else MISSING,
                "shipment": shipment_by_id[s.shipment_id].code
                if s.shipment_id and s.shipment_id in shipment_by_id
                else MISSING,
                "date": _date(s.sale_date),
                "tonnes": _num(s.quantity_tonnes),
                "price": _num(s.price_usd_per_tonne, 2),
                "revenue": _num(s.revenue_usd),
                "status": SALE_STATUS_LABELS.get(s.status, _label(s.status)),
            }
            for s in sales
        ],
        f"Ingresos acumulados {_currency(total_revenue)} en {len(sales)} facturas.",
    )

    customers_table = _table(
        "customers",
        "Clientes",
        [
            ("code", "Código", "left"),
            ("name", "Cliente", "left"),
            ("segment", "Segmento", "left"),
            ("country", "País", "left"),
            ("contact", "Contacto", "left"),
            ("email", "Correo", "left"),
            ("status", "Estado", "left"),
        ],
        [
            {
                "code": c.code,
                "name": c.name,
                "segment": c.segment,
                "country": c.country,
                "contact": c.contact_name or MISSING,
                "email": c.contact_email or MISSING,
                "status": _label(c.status),
            }
            for c in customers
        ],
        f"{len(customers)} clientes sintéticos activos en {len(countries)} países.",
    )

    return {
        "summary": summary_tiles,
        "charts": charts,
        "tables": [shipments_table, sales_table, customers_table],
    }


BUILDERS = {
    "GER-OPS": _builder_ops,
    "GER-MNT": _builder_mnt,
    "GER-LOG": _builder_log,
    "GER-FIN": _builder_fin,
    "GER-RRHH": _builder_rrhh,
    "GER-SSO": _builder_sso,
    "GER-MA": _builder_ma,
    "GER-TI": _builder_ti,
    "GER-PRY": _builder_pry,
    "GER-COM": _builder_com,
}


# ---------------------------------------------------------------------------
# Payloads públicos del servicio
# ---------------------------------------------------------------------------


def gerencia_module_payload(db: Session, code: str) -> dict[str, Any]:
    if code not in BUILDERS:
        raise KeyError(code)
    as_of = demo_as_of()
    ctx = build_context(db, as_of)
    gerencia = ctx.gerencias_by_code.get(code)
    if gerencia is None:
        raise KeyError(code)
    kpis = _build_kpis(ctx, MODULE_KPIS.get(code, []))
    content = BUILDERS[code](ctx)
    statuses = [k["status"] for k in kpis]
    status = worst_status(statuses) if statuses else "sin_datos"
    unit_code, unit_name = _unit_identity(db)
    return {
        "classification": "synthetic_demo",
        "classification_label": CLASSIFICATION_LABEL,
        "banner": BANNER,
        "as_of": as_of.isoformat(),
        "unit_code": unit_code,
        "unit_name": unit_name,
        "gerencia": _header(ctx, gerencia),
        "status": status,
        "status_label": STATUS_LABELS.get(status, status),
        "summary": content["summary"],
        "kpis": kpis,
        "charts": content["charts"],
        "tables": content["tables"],
        "areas": _module_areas(ctx, code),
        "datasets": _datasets(ctx, MODULE_DATASETS.get(code, []), kpis),
    }


def gerencias_list_payload(db: Session) -> dict[str, Any]:
    as_of = demo_as_of()
    ctx = build_context(db, as_of)
    unit_code, unit_name = _unit_identity(db)
    modules = []
    for code in MODULE_ORDER:
        gerencia = ctx.gerencias_by_code.get(code)
        if gerencia is None:
            continue
        members = [e for e in ctx.employees if e.gerencia_code == code]
        kpis = _build_kpis(ctx, MODULE_KPIS.get(code, []))
        statuses = [k["status"] for k in kpis]
        status = worst_status(statuses) if statuses else "sin_datos"
        area_count = sum(1 for a in ctx.areas_by_id.values() if a.gerencia_code == code)
        modules.append(
            {
                "code": gerencia.code,
                "name": gerencia.name,
                "short_name": gerencia.short_name,
                "description": gerencia.description,
                "mission": gerencia.mission,
                "sort_order": gerencia.sort_order,
                "headcount": len(members),
                "active_headcount": sum(1 for e in members if e.status == "activo"),
                "area_count": area_count,
                "kpi_count": len(kpis),
                "status": status,
                "status_label": STATUS_LABELS.get(status, status),
            }
        )
    modules.sort(key=lambda item: item["sort_order"])
    return {
        "classification": "synthetic_demo",
        "classification_label": CLASSIFICATION_LABEL,
        "banner": BANNER,
        "as_of": as_of.isoformat(),
        "unit_code": unit_code,
        "unit_name": unit_name,
        "modules": modules,
    }
