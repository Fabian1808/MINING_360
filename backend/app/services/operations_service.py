"""Servicios de lectura para datos operativos de 12 meses (Fase 2)."""

from __future__ import annotations

from collections import defaultdict
from datetime import date
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models import (
    Area,
    Asset,
    AttendanceMetric,
    Customer,
    DataClassification,
    Dataset,
    EnvironmentalMonitoring,
    Gerencia,
    HeadcountSnapshot,
    ImportJob,
    KpiDefinition,
    Material,
    KpiObservation,
    Milestone,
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
from app.seed.content_history import month_periods
from app.services.org_service import demo_as_of


def _f(value: Any) -> float | None:
    return float(value) if value is not None else None


def _iso(value: Any) -> str | None:
    return value.isoformat() if value is not None else None


def series_payload(
    db: Session,
    *,
    kpi_codes: list[str] | None = None,
    months: int = 12,
) -> dict[str, Any]:
    """Devuelve series mensuales de KPI (clasificación synthetic_demo) sin mezclar escenarios."""
    synthetic_ids = db.scalars(
        select(Dataset.id).where(Dataset.classification == DataClassification.SYNTHETIC_DEMO)
    ).all()
    stmt = (
        select(KpiObservation)
        .join(KpiDefinition, KpiObservation.kpi_id == KpiDefinition.id)
        .where(KpiObservation.dataset_id.in_(synthetic_ids))
        .options(joinedload(KpiObservation.kpi), joinedload(KpiObservation.dataset))
        .order_by(KpiObservation.period_start.asc())
    )
    if kpi_codes:
        stmt = stmt.where(KpiDefinition.code.in_(kpi_codes))
    observations = db.scalars(stmt).unique().all()

    by_kpi: dict[str, list[KpiObservation]] = defaultdict(list)
    for obs in observations:
        by_kpi[obs.kpi.code].append(obs)

    items = []
    all_periods: dict[date, dict[str, Any]] = {}
    for code, rows in sorted(by_kpi.items()):
        rows = rows[-months:]
        definition = rows[0].kpi
        points = []
        for obs in rows:
            key = obs.period_start
            all_periods.setdefault(
                key,
                {
                    "period_start": obs.period_start.isoformat(),
                    "period_end": obs.period_end.isoformat(),
                    "period_label": obs.period_label,
                },
            )
            points.append(
                {
                    "period_label": obs.period_label,
                    "period_start": obs.period_start.isoformat(),
                    "period_end": obs.period_end.isoformat(),
                    "value": _f(obs.value),
                    "target_value": _f(obs.target_value),
                    "dataset_code": obs.dataset.code if obs.dataset else None,
                }
            )
        items.append(
            {
                "code": code,
                "name": definition.name,
                "unit": definition.unit,
                "domain_code": definition.domain_code,
                "assessment_mode": definition.assessment_mode.value
                if hasattr(definition.assessment_mode, "value")
                else str(definition.assessment_mode),
                "target_value": _f(definition.target_value),
                "is_executive": definition.is_executive,
                "points": points,
            }
        )

    return {
        "classification": "synthetic_demo",
        "classification_label": "Dato sintético de demostración",
        "as_of": demo_as_of().isoformat(),
        "months": months,
        "periods": [all_periods[key] for key in sorted(all_periods)],
        "series": items,
    }


def overview_payload(db: Session) -> dict[str, Any]:
    """Resumen operativo integral de 12 meses, coherente con los catálogos base."""
    as_of = demo_as_of()
    areas = {a.id: a for a in db.scalars(select(Area)).all()}
    gerencias = {g.code: g for g in db.scalars(select(Gerencia)).all()}

    # --- Serie diaria / mensual agregada de producción ---
    daily_rows = db.scalars(
        select(ProductionDaily)
        .where(ProductionDaily.record_date <= as_of)
        .order_by(ProductionDaily.record_date.asc())
    ).all()
    month_labels = {
        f"{p['year']:04d}-{p['month']:02d}": p["label"] for p in month_periods(as_of)
    }
    monthly_prod: dict[str, dict[str, Any]] = {}
    for row in daily_rows:
        key = row.record_date.strftime("%Y-%m")
        bucket = monthly_prod.setdefault(
            key,
            {
                "month": key,
                "label": month_labels.get(key, key),
                "days": 0,
                "mined_tonnes": 0.0,
                "processed_tonnes": 0.0,
                "concentrate_tonnes": 0.0,
                "copper_fine_tonnes": 0.0,
                "energy_kwh": 0.0,
                "water_m3": 0.0,
                "recovery_sum": 0.0,
                "grade_sum": 0.0,
                "opex_sum": 0.0,
            },
        )
        bucket["days"] += 1
        bucket["mined_tonnes"] += float(row.mined_tonnes)
        bucket["processed_tonnes"] += float(row.processed_tonnes)
        bucket["concentrate_tonnes"] += float(row.concentrate_tonnes)
        bucket["copper_fine_tonnes"] += float(row.copper_fine_tonnes)
        bucket["energy_kwh"] += float(row.energy_kwh)
        bucket["water_m3"] += float(row.water_m3)
        bucket["recovery_sum"] += float(row.recovery_pct)
        bucket["grade_sum"] += float(row.head_grade_pct)
        bucket["opex_sum"] += float(row.unit_cost_usd_lb)

    monthly_production = []
    for key in sorted(monthly_prod):
        b = monthly_prod[key]
        days = max(1, b["days"])
        processed = b["processed_tonnes"]
        monthly_production.append(
            {
                "month": b["month"],
                "label": b["label"],
                "days": b["days"],
                "mined_tonnes": round(b["mined_tonnes"], 2),
                "processed_tonnes": round(processed, 2),
                "processed_tpd": round(processed / days, 2),
                "concentrate_tonnes": round(b["concentrate_tonnes"], 2),
                "copper_fine_tonnes": round(b["copper_fine_tonnes"], 2),
                "recovery_pct": round(b["recovery_sum"] / days, 2),
                "head_grade_pct": round(b["grade_sum"] / days, 3),
                "energy_kwh": round(b["energy_kwh"], 2),
                "water_m3": round(b["water_m3"], 2),
                "energy_kwh_per_t": round(b["energy_kwh"] / processed, 2) if processed else None,
                "water_m3_per_t": round(b["water_m3"] / processed, 4) if processed else None,
                "unit_cost_usd_lb": round(b["opex_sum"] / days, 4),
            }
        )

    latest_prod = monthly_production[-1] if monthly_production else None
    total_daily = {
        "records": len(daily_rows),
        "mined_tonnes": round(sum(float(r.mined_tonnes) for r in daily_rows), 2),
        "processed_tonnes": round(sum(float(r.processed_tonnes) for r in daily_rows), 2),
        "concentrate_tonnes": round(sum(float(r.concentrate_tonnes) for r in daily_rows), 2),
        "copper_fine_tonnes": round(sum(float(r.copper_fine_tonnes) for r in daily_rows), 2),
        "energy_kwh": round(sum(float(r.energy_kwh) for r in daily_rows), 2),
        "water_m3": round(sum(float(r.water_m3) for r in daily_rows), 2),
    }

    # --- Mantenimiento ---
    work_orders = db.scalars(
        select(WorkOrder)
        .order_by(WorkOrder.scheduled_date.desc())
    ).unique().all()
    assets = {a.id: a for a in db.scalars(select(Asset)).all()}
    wo_items = []
    for wo in work_orders:
        asset = assets.get(wo.asset_id)
        wo_items.append(
            {
                "code": wo.code,
                "asset_code": asset.code if asset else None,
                "asset_name": asset.name if asset else None,
                "area_code": areas[wo.area_id].code if wo.area_id in areas else None,
                "area_name": areas[wo.area_id].name if wo.area_id in areas else None,
                "title": wo.title,
                "description": wo.description,
                "work_type": wo.work_type,
                "priority": wo.priority,
                "status": wo.status,
                "scheduled_date": _iso(wo.scheduled_date),
                "started_date": _iso(wo.started_date),
                "completed_date": _iso(wo.completed_date),
                "estimated_hours": _f(wo.estimated_hours),
                "actual_hours": _f(wo.actual_hours),
                "cost_usd": _f(wo.cost_usd),
            }
        )
    wo_status_counts: dict[str, int] = defaultdict(int)
    wo_type_counts: dict[str, int] = defaultdict(int)
    for row in wo_items:
        wo_status_counts[row["status"]] += 1
        wo_type_counts[row["work_type"]] += 1

    # --- Logística ---
    suppliers = db.scalars(select(Supplier).order_by(Supplier.code)).all()
    requests = db.scalars(select(PurchaseRequest).order_by(PurchaseRequest.code)).all()
    orders = db.scalars(select(PurchaseOrder).order_by(PurchaseOrder.code)).all()
    supplier_by_id = {s.id: s for s in suppliers}
    request_by_id = {r.id: r for r in requests}
    material_by_id = {m.id: m for m in db.scalars(select(Material)).all()}

    supplier_items = [
        {
            "code": s.code,
            "name": s.name,
            "category": s.category,
            "contact_name": s.contact_name,
            "contact_email": s.contact_email,
            "country": s.country,
            "rating": _f(s.rating),
            "is_critical": s.is_critical,
            "status": s.status,
        }
        for s in suppliers
    ]
    request_items = [
        {
            "code": r.code,
            "area_code": areas[r.area_id].code if r.area_id in areas else None,
            "material_code": material_by_id[r.material_id].code if r.material_id in material_by_id else None,
            "requester_name": r.requester_name,
            "description": r.description,
            "quantity": _f(r.quantity),
            "unit_cost": _f(r.unit_cost),
            "estimated_amount": _f(r.estimated_amount),
            "required_date": _iso(r.required_date),
            "priority": r.priority,
            "status": r.status,
        }
        for r in requests
    ]
    order_items = [
        {
            "code": o.code,
            "supplier_code": supplier_by_id[o.supplier_id].code if o.supplier_id in supplier_by_id else None,
            "supplier_name": supplier_by_id[o.supplier_id].name if o.supplier_id in supplier_by_id else None,
            "purchase_request_code": request_by_id[o.purchase_request_id].code
            if o.purchase_request_id in request_by_id
            else None,
            "material_code": material_by_id[o.material_id].code if o.material_id in material_by_id else None,
            "area_code": areas[o.area_id].code if o.area_id in areas else None,
            "description": o.description,
            "quantity": _f(o.quantity),
            "unit_cost": _f(o.unit_cost),
            "total_amount": _f(o.total_amount),
            "currency": o.currency,
            "issue_date": _iso(o.issue_date),
            "expected_date": _iso(o.expected_date),
            "status": o.status,
            "notes": o.notes,
        }
        for o in orders
    ]

    # --- Comercial ---
    customers = db.scalars(select(Customer).order_by(Customer.code)).all()
    shipments = db.scalars(select(Shipment).order_by(Shipment.departure_date)).all()
    sales = db.scalars(select(Sale).order_by(Sale.sale_date)).all()
    customer_by_id = {c.id: c for c in customers}
    shipment_by_id = {s.id: s for s in shipments}
    customer_items = [
        {
            "code": c.code,
            "name": c.name,
            "segment": c.segment,
            "country": c.country,
            "contact_name": c.contact_name,
            "contact_email": c.contact_email,
            "status": c.status,
        }
        for c in customers
    ]
    shipment_items = [
        {
            "code": s.code,
            "customer_code": customer_by_id[s.customer_id].code if s.customer_id in customer_by_id else None,
            "customer_name": customer_by_id[s.customer_id].name if s.customer_id in customer_by_id else None,
            "product": s.product,
            "quantity_dry_tonnes": _f(s.quantity_dry_tonnes),
            "copper_grade_pct": _f(s.copper_grade_pct),
            "moisture_pct": _f(s.moisture_pct),
            "destination_port": s.destination_port,
            "departure_date": _iso(s.departure_date),
            "arrival_date": _iso(s.arrival_date),
            "status": s.status,
            "freight_cost_usd": _f(s.freight_cost_usd),
        }
        for s in shipments
    ]
    sale_items = [
        {
            "code": s.code,
            "customer_code": customer_by_id[s.customer_id].code if s.customer_id in customer_by_id else None,
            "shipment_code": shipment_by_id[s.shipment_id].code if s.shipment_id in shipment_by_id else None,
            "sale_date": _iso(s.sale_date),
            "product": s.product,
            "quantity_tonnes": _f(s.quantity_tonnes),
            "price_usd_per_tonne": _f(s.price_usd_per_tonne),
            "revenue_usd": _f(s.revenue_usd),
            "currency": s.currency,
            "status": s.status,
        }
        for s in sales
    ]

    # --- HSE ---
    monitoring = db.scalars(
        select(EnvironmentalMonitoring).order_by(EnvironmentalMonitoring.monitoring_date.desc())
    ).all()
    resources = db.scalars(
        select(ResourceConsumption).order_by(ResourceConsumption.period_start, ResourceConsumption.resource_type)
    ).all()
    safety_actions = db.scalars(select(SafetyAction).order_by(SafetyAction.due_date)).all()
    monitoring_items = [
        {
            "code": m.code,
            "station_name": m.station_name,
            "station_type": m.station_type,
            "area_code": areas[m.area_id].code if m.area_id in areas else None,
            "monitoring_date": _iso(m.monitoring_date),
            "parameter": m.parameter,
            "value": _f(m.value),
            "unit": m.unit,
            "regulatory_limit": _f(m.regulatory_limit),
            "compliance": m.compliance,
            "lab_name": m.lab_name,
        }
        for m in monitoring
    ]
    resource_items = [
        {
            "code": r.code,
            "area_code": areas[r.area_id].code if r.area_id in areas else None,
            "period_label": r.period_label,
            "period_start": _iso(r.period_start),
            "period_end": _iso(r.period_end),
            "resource_type": r.resource_type,
            "quantity": _f(r.quantity),
            "unit": r.unit,
            "cost_usd": _f(r.cost_usd),
            "intensity_per_tonne": _f(r.intensity_per_tonne),
        }
        for r in resources
    ]
    safety_items = [
        {
            "code": s.code,
            "area_code": areas[s.area_id].code if s.area_id in areas else None,
            "title": s.title,
            "description": s.description,
            "action_type": s.action_type,
            "priority": s.priority,
            "owner_name": s.owner_name,
            "due_date": _iso(s.due_date),
            "status": s.status,
            "completion_pct": _f(s.completion_pct),
            "closed_date": _iso(s.closed_date),
        }
        for s in safety_actions
    ]
    compliance_counts: dict[str, int] = defaultdict(int)
    for row in monitoring_items:
        compliance_counts[row["compliance"]] += 1

    # --- RRHH ---
    snapshots = db.scalars(
        select(HeadcountSnapshot).order_by(HeadcountSnapshot.period_start, HeadcountSnapshot.gerencia_code)
    ).all()
    trainings = db.scalars(select(Training).order_by(Training.start_date)).all()
    attendance = db.scalars(
        select(AttendanceMetric).order_by(AttendanceMetric.period_start)
    ).all()
    latest_start = max((s.period_start for s in snapshots), default=None)
    latest_period = next(
        (s.period_label for s in snapshots if s.period_start == latest_start), None
    )
    latest_headcount = [
        {
            "gerencia_code": s.gerencia_code,
            "gerencia_name": gerencias[s.gerencia_code].name if s.gerencia_code in gerencias else s.gerencia_code,
            "period_label": s.period_label,
            "headcount": s.headcount,
            "active_headcount": s.active_headcount,
            "absenteeism_pct": _f(s.absenteeism_pct),
            "overtime_hours": _f(s.overtime_hours),
        }
        for s in snapshots
        if s.period_start == latest_start
    ]
    training_items = [
        {
            "code": t.code,
            "title": t.title,
            "training_type": t.training_type,
            "gerencia_code": t.gerencia_code,
            "gerencia_name": gerencias[t.gerencia_code].name if t.gerencia_code in gerencias else t.gerencia_code,
            "provider": t.provider,
            "start_date": _iso(t.start_date),
            "end_date": _iso(t.end_date),
            "hours": t.hours,
            "participants": t.participants,
            "completion_pct": _f(t.completion_pct),
            "status": t.status,
        }
        for t in trainings
    ]
    attendance_items = [
        {
            "code": a.code,
            "period_label": a.period_label,
            "gerencia_code": a.gerencia_code,
            "scheduled_hours": _f(a.scheduled_hours),
            "worked_hours": _f(a.worked_hours),
            "overtime_hours": _f(a.overtime_hours),
            "absenteeism_pct": _f(a.absenteeism_pct),
            "incidents": a.incidents,
        }
        for a in attendance
    ]

    # --- Proyectos / hitos ---
    milestones = db.scalars(select(Milestone).order_by(Milestone.due_date)).all()
    projects = {p.id: p for p in db.scalars(select(Project)).all()}
    milestone_items = [
        {
            "code": m.code,
            "project_code": projects[m.project_id].code if m.project_id in projects else None,
            "project_name": projects[m.project_id].name if m.project_id in projects else None,
            "name": m.name,
            "description": m.description,
            "due_date": _iso(m.due_date),
            "actual_date": _iso(m.actual_date),
            "planned_weight_pct": _f(m.planned_weight_pct),
            "completion_pct": _f(m.completion_pct),
            "status": m.status,
            "owner_role": m.owner_role,
        }
        for m in milestones
    ]

    # --- Gobernanza ---
    jobs = db.scalars(select(ImportJob).order_by(ImportJob.started_at.desc())).all()
    job_items = [
        {
            "code": j.code,
            "source_system": j.source_system,
            "dataset_code": j.dataset_code,
            "file_name": j.file_name,
            "status": j.status,
            "rows_total": j.rows_total,
            "rows_loaded": j.rows_loaded,
            "rows_duplicated": j.rows_duplicated,
            "rows_rejected": j.rows_rejected,
            "started_at": j.started_at.isoformat() if j.started_at else None,
            "finished_at": j.finished_at.isoformat() if j.finished_at else None,
            "created_by": j.created_by,
            "error_summary": j.error_summary,
            "quality_note": j.quality_note,
        }
        for j in jobs
    ]

    summary = {
        "production_days": len(daily_rows),
        "latest_processed_tpd": latest_prod["processed_tpd"] if latest_prod else None,
        "latest_recovery_pct": latest_prod["recovery_pct"] if latest_prod else None,
        "latest_unit_cost_usd_lb": latest_prod["unit_cost_usd_lb"] if latest_prod else None,
        "total_mined_tonnes": total_daily["mined_tonnes"],
        "total_processed_tonnes": total_daily["processed_tonnes"],
        "total_concentrate_tonnes": total_daily["concentrate_tonnes"],
        "total_copper_fine_tonnes": total_daily["copper_fine_tonnes"],
        "work_orders_total": len(wo_items),
        "work_orders_open": sum(
            1 for w in wo_items if w["status"] in {"abierta", "en_ejecucion", "programada", "vencida"}
        ),
        "work_orders_overdue": wo_status_counts.get("vencida", 0),
        "suppliers_total": len(supplier_items),
        "purchase_requests_total": len(request_items),
        "purchase_orders_total": len(order_items),
        "purchase_orders_committed_usd": round(
            sum(o["total_amount"] or 0 for o in order_items), 2
        ),
        "customers_total": len(customer_items),
        "shipments_total": len(shipment_items),
        "shipments_delivered": sum(1 for s in shipment_items if s["status"] == "entregado"),
        "sales_revenue_usd": round(sum(s["revenue_usd"] or 0 for s in sale_items), 2),
        "environmental_records": len(monitoring_items),
        "environmental_non_compliant": compliance_counts.get("no_cumple", 0),
        "safety_actions_total": len(safety_items),
        "safety_actions_open": sum(1 for a in safety_items if a["status"] in {"abierta", "en_proceso", "vencida"}),
        "latest_headcount": sum(item["headcount"] for item in latest_headcount),
        "latest_active_headcount": sum(item["active_headcount"] for item in latest_headcount),
        "trainings_total": len(training_items),
        "milestones_total": len(milestone_items),
        "milestones_completed": sum(1 for m in milestone_items if m["status"] == "completado"),
        "milestones_overdue": sum(1 for m in milestone_items if m["status"] == "retrasado"),
        "import_jobs_total": len(job_items),
        "import_rows_loaded": sum(j["rows_loaded"] for j in job_items),
        "import_rows_rejected": sum(j["rows_rejected"] for j in job_items),
        "import_rows_duplicated": sum(j["rows_duplicated"] for j in job_items),
    }

    return {
        "classification": "synthetic_demo",
        "classification_label": "Dato sintético de demostración",
        "as_of": as_of.isoformat(),
        "unit_code": "UMA-ANDES-360",
        "unit_name": "Unidad Minera Andes 360 (sintética)",
        "banner": (
            "Serie sintética de 12 meses generada de forma determinística para MINERA ANDES 360. "
            "No representa a ninguna empresa ni operación real."
        ),
        "summary": summary,
        "monthly_production": monthly_production,
        "work_orders": {
            "total": len(wo_items),
            "by_status": dict(sorted(wo_status_counts.items())),
            "by_type": dict(sorted(wo_type_counts.items())),
            "items": wo_items,
        },
        "supply": {
            "suppliers": supplier_items,
            "purchase_requests": request_items,
            "purchase_orders": order_items,
        },
        "commercial": {
            "customers": customer_items,
            "shipments": shipment_items,
            "sales": sale_items,
        },
        "hse": {
            "monitoring": monitoring_items,
            "compliance_counts": dict(sorted(compliance_counts.items())),
            "resource_consumption": resource_items,
            "safety_actions": safety_items,
        },
        "hr": {
            "latest_period_label": latest_period,
            "latest_headcount": latest_headcount,
            "trainings": training_items,
            "attendance_metrics": attendance_items,
        },
        "projects": {"milestones": milestone_items},
        "governance": {"import_jobs": job_items},
    }
