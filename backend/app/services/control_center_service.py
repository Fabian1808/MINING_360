"""Centro de Control 360: filtros de período, comparación, tendencias y gerencias."""

from __future__ import annotations

import calendar
import re
from collections import defaultdict
from datetime import date
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Area,
    AttendanceMetric,
    Gerencia,
    HeadcountSnapshot,
    HseIncident,
    ProductionDaily,
    SafetyAction,
)
from app.seed.content_history import MONTH_LABELS, month_periods
from app.services.org_service import demo_as_of

MONTH_RE = re.compile(r"^(\d{4})-(\d{2})$")


def _parse_month(value: str, field: str) -> tuple[int, int]:
    match = MONTH_RE.match(value or "")
    if not match:
        raise ValueError(f"{field} debe tener formato YYYY-MM.")
    year, month = int(match.group(1)), int(match.group(2))
    if not 1 <= month <= 12:
        raise ValueError(f"{field} tiene un mes inválido.")
    return year, month


def _month_value(year: int, month: int) -> str:
    return f"{year:04d}-{month:02d}"


def _month_label(year: int, month: int, as_of: date) -> str:
    label = f"{MONTH_LABELS[month]} {year}"
    if (year, month) == (as_of.year, as_of.month):
        label = f"{label} · corte {as_of.day:02d}/{as_of.month:02d}"
    return label


def _month_start(year: int, month: int) -> date:
    return date(year, month, 1)


def _month_end(year: int, month: int, as_of: date) -> date:
    last = calendar.monthrange(year, month)[1]
    end = date(year, month, last)
    if (year, month) == (as_of.year, as_of.month):
        return min(end, as_of)
    return end


def _shift_month(year: int, month: int, delta: int) -> tuple[int, int]:
    total = year * 12 + (month - 1) + delta
    return total // 12, total % 12 + 1


def _range_months(start: str, end: str) -> list[tuple[int, int]]:
    sy, sm = _parse_month(start, "start")
    ey, em = _parse_month(end, "end")
    if (sy, sm) > (ey, em):
        raise ValueError("El periodo inicial no puede ser posterior al periodo final.")
    months: list[tuple[int, int]] = []
    y, m = sy, sm
    while (y, m) <= (ey, em):
        months.append((y, m))
        y, m = _shift_month(y, m, 1)
    return months


def _period_info(start: str, end: str, as_of: date) -> dict[str, Any]:
    months = _range_months(start, end)
    sy, sm = months[0]
    ey, em = months[-1]
    start_label = _month_label(sy, sm, as_of)
    end_label = _month_label(ey, em, as_of)
    label = start_label if start_label == end_label else f"{start_label} – {end_label}"
    return {
        "start": start,
        "end": end,
        "label": label,
        "start_date": _month_start(sy, sm).isoformat(),
        "end_date": _month_end(ey, em, as_of).isoformat(),
        "months": [_month_value(y, m) for y, m in months],
    }


def _daily_rows(db: Session, start_date: date, end_date: date) -> list[ProductionDaily]:
    return list(
        db.scalars(
            select(ProductionDaily)
            .where(
                ProductionDaily.record_date >= start_date,
                ProductionDaily.record_date <= end_date,
            )
            .order_by(ProductionDaily.record_date.asc())
        ).all()
    )


def _snapshots_between(
    db: Session, start_date: date, end_date: date
) -> list[HeadcountSnapshot]:
    return list(
        db.scalars(
            select(HeadcountSnapshot)
            .where(
                HeadcountSnapshot.period_start >= start_date,
                HeadcountSnapshot.period_start <= end_date,
            )
            .order_by(HeadcountSnapshot.period_start.asc(), HeadcountSnapshot.gerencia_code)
        ).all()
    )


def _incidents_between(db: Session, start_date: date, end_date: date) -> list[HseIncident]:
    return list(
        db.scalars(
            select(HseIncident)
            .where(
                HseIncident.incident_date >= start_date,
                HseIncident.incident_date <= end_date,
            )
            .order_by(HseIncident.incident_date.asc())
        ).all()
    )


def _aggregate(
    db: Session,
    start_date: date,
    end_date: date,
) -> dict[str, Any]:
    daily = _daily_rows(db, start_date, end_date)
    snapshots = _snapshots_between(db, start_date, end_date)
    incidents = _incidents_between(db, start_date, end_date)
    attendance = list(
        db.scalars(
            select(AttendanceMetric).where(
                AttendanceMetric.period_start >= start_date,
                AttendanceMetric.period_end <= end_date,
            )
        ).all()
    )

    days = len(daily)
    mined = sum(float(r.mined_tonnes) for r in daily)
    processed = sum(float(r.processed_tonnes) for r in daily)
    concentrate = sum(float(r.concentrate_tonnes) for r in daily)
    copper_fine = sum(float(r.copper_fine_tonnes) for r in daily)
    energy = sum(float(r.energy_kwh) for r in daily)
    water = sum(float(r.water_m3) for r in daily)
    grade_weighted = sum(float(r.processed_tonnes) * float(r.head_grade_pct) for r in daily)
    copper_in_feed = sum(
        float(r.processed_tonnes) * float(r.head_grade_pct) / 100.0 for r in daily
    )
    recovery = (copper_fine / copper_in_feed * 100.0) if copper_in_feed > 0 else None
    unit_cost = (
        sum(float(r.processed_tonnes) * float(r.unit_cost_usd_lb) for r in daily) / processed
        if processed > 0
        else None
    )

    latest_start = max((s.period_start for s in snapshots), default=None)
    latest = [s for s in snapshots if s.period_start == latest_start]
    active_headcount = sum(s.active_headcount for s in latest) if latest else None
    total_headcount = sum(s.headcount for s in latest) if latest else None

    lost_time = sum(
        1 for i in incidents if i.incident_type == "accidente_con_tiempo_perdido"
    )
    total_incidents = len(incidents)
    worked_hours = sum(float(a.worked_hours) for a in attendance)
    lost_time_rate = (
        round(lost_time * 1_000_000.0 / worked_hours, 2) if worked_hours > 0 else None
    )

    # Serie diaria normalizada para el gráfico de producción del periodo.
    daily_points = [
        {
            "date": r.record_date.isoformat(),
            "mined_tonnes": round(float(r.mined_tonnes), 2),
            "processed_tonnes": round(float(r.processed_tonnes), 2),
            "processed_tpd": round(float(r.processed_tonnes), 2),
            "head_grade_pct": round(float(r.head_grade_pct), 3),
            "recovery_pct": round(float(r.recovery_pct), 2),
            "copper_fine_tonnes": round(float(r.copper_fine_tonnes), 2),
            "concentrate_tonnes": round(float(r.concentrate_tonnes), 2),
            "energy_kwh": round(float(r.energy_kwh), 2),
            "water_m3": round(float(r.water_m3), 2),
            "unit_cost_usd_lb": round(float(r.unit_cost_usd_lb), 4),
        }
        for r in daily
    ]

    return {
        "days": days,
        "mined_tonnes": mined,
        "processed_tonnes": processed,
        "concentrate_tonnes": concentrate,
        "copper_fine_tonnes": copper_fine,
        "processed_tpd": (processed / days) if days else None,
        "mined_tpd": (mined / days) if days else None,
        "recovery_pct": recovery,
        "head_grade_pct": (grade_weighted / processed) if processed > 0 else None,
        "energy_kwh": energy,
        "water_m3": water,
        "energy_kwh_per_t": (energy / processed) if processed > 0 else None,
        "water_m3_per_t": (water / processed) if processed > 0 else None,
        "unit_cost_usd_lb": unit_cost,
        "active_headcount": active_headcount,
        "headcount": total_headcount,
        "lost_time_accidents": float(lost_time),
        "total_incidents": float(total_incidents),
        "lost_time_accident_rate": lost_time_rate,
        "daily_points": daily_points,
        "daily_rows_count": days,
        "worked_hours": worked_hours,
    }


def _card_status(
    value: float | None,
    previous: float | None,
    better: str,
) -> tuple[float | None, float | None, str]:
    if value is None or previous is None:
        return None, None, "sin_datos"
    delta = value - previous
    delta_pct = (delta / abs(previous) * 100.0) if previous != 0 else None
    if abs(delta) < 1e-9:
        status = "sin_cambio"
    elif better == "higher":
        status = "mejora" if delta > 0 else "deterioro"
    else:
        status = "mejora" if delta < 0 else "deterioro"
    return round(delta, 4), (round(delta_pct, 2) if delta_pct is not None else None), status


def _monthly_series(
    db: Session,
    periods: list[dict[str, Any]],
    as_of: date,
) -> list[dict[str, Any]]:
    all_daily = _daily_rows(db, periods[0]["start"], as_of)
    by_month: dict[str, list[ProductionDaily]] = defaultdict(list)
    for row in all_daily:
        by_month[row.record_date.strftime("%Y-%m")].append(row)

    snapshots = list(db.scalars(select(HeadcountSnapshot)).all())
    latest_by_month: dict[str, list[HeadcountSnapshot]] = defaultdict(list)
    snapshot_periods: dict[tuple[str, str], list[HeadcountSnapshot]] = defaultdict(list)
    for snap in snapshots:
        snapshot_periods[(snap.period_start.strftime("%Y-%m"), snap.gerencia_code)].append(snap)
    for (month_key, _g), rows in snapshot_periods.items():
        latest_by_month[month_key].extend(rows)

    incidents = list(db.scalars(select(HseIncident)).all())
    incident_by_month: dict[str, list[HseIncident]] = defaultdict(list)
    for incident in incidents:
        incident_by_month[incident.incident_date.strftime("%Y-%m")].append(incident)

    result: list[dict[str, Any]] = []
    for period in periods:
        key = f"{period['year']:04d}-{period['month']:02d}"
        daily = by_month.get(key, [])
        days = len(daily)
        processed = sum(float(r.processed_tonnes) for r in daily)
        mined = sum(float(r.mined_tonnes) for r in daily)
        copper_fine = sum(float(r.copper_fine_tonnes) for r in daily)
        concentrate = sum(float(r.concentrate_tonnes) for r in daily)
        energy = sum(float(r.energy_kwh) for r in daily)
        water = sum(float(r.water_m3) for r in daily)
        copper_in_feed = sum(
            float(r.processed_tonnes) * float(r.head_grade_pct) / 100.0 for r in daily
        )
        grade = (
            sum(float(r.processed_tonnes) * float(r.head_grade_pct) for r in daily) / processed
            if processed > 0
            else None
        )
        recovery = (copper_fine / copper_in_feed * 100.0) if copper_in_feed > 0 else None
        active = sum(s.active_headcount for s in latest_by_month.get(key, [])) or None
        month_incidents = incident_by_month.get(key, [])
        result.append(
            {
                "month": key,
                "label": period["label"],
                "days": days,
                "mined_tonnes": round(mined, 2),
                "processed_tonnes": round(processed, 2),
                "processed_tpd": round(processed / days, 2) if days else 0.0,
                "copper_fine_tonnes": round(copper_fine, 2),
                "concentrate_tonnes": round(concentrate, 2),
                "head_grade_pct": round(grade, 3) if grade is not None else 0.0,
                "recovery_pct": round(recovery, 2) if recovery is not None else 0.0,
                "energy_kwh": round(energy, 2),
                "water_m3": round(water, 2),
                "energy_kwh_per_t": round(energy / processed, 2) if processed > 0 else None,
                "water_m3_per_t": round(water / processed, 4) if processed > 0 else None,
                "active_headcount": active,
                "lost_time_accidents": sum(
                    1 for i in month_incidents if i.incident_type == "accidente_con_tiempo_perdido"
                ),
                "total_incidents": len(month_incidents),
            }
        )
    return result


def _management_summary(
    db: Session,
    start_date: date,
    end_date: date,
) -> list[dict[str, Any]]:
    gerencias = list(db.scalars(select(Gerencia).order_by(Gerencia.code)).all())
    areas = list(db.scalars(select(Area)).all())
    area_gerencia = {a.id: a.gerencia_code for a in areas}

    snapshots = _snapshots_between(db, start_date, end_date)
    by_gerencia: dict[str, list[HeadcountSnapshot]] = defaultdict(list)
    for snap in snapshots:
        by_gerencia[snap.gerencia_code].append(snap)

    incidents = _incidents_between(db, start_date, end_date)
    incidents_by_gerencia: dict[str, int] = defaultdict(int)
    lost_time_by_gerencia: dict[str, int] = defaultdict(int)
    for incident in incidents:
        gcode = area_gerencia.get(incident.area_id)
        if gcode:
            incidents_by_gerencia[gcode] += 1
            if incident.incident_type == "accidente_con_tiempo_perdido":
                lost_time_by_gerencia[gcode] += 1

    actions = list(db.scalars(select(SafetyAction)).all())
    open_by_gerencia: dict[str, int] = defaultdict(int)
    for action in actions:
        if action.status in {"abierta", "en_proceso", "vencida"}:
            gcode = area_gerencia.get(action.area_id)
            if gcode:
                open_by_gerencia[gcode] += 1

    rows: list[dict[str, Any]] = []
    for gerencia in gerencias:
        history = sorted(by_gerencia.get(gerencia.code, []), key=lambda s: s.period_start)
        latest = history[-1] if history else None
        rows.append(
            {
                "gerencia_code": gerencia.code,
                "gerencia_name": gerencia.name,
                "headcount": latest.headcount if latest else 0,
                "active_headcount": latest.active_headcount if latest else 0,
                "absenteeism_pct": (
                    round(float(latest.absenteeism_pct), 2) if latest else None
                ),
                "overtime_hours": (
                    round(sum(float(s.overtime_hours) for s in history), 1)
                    if history
                    else None
                ),
                "new_hires": sum(s.new_hires for s in history),
                "terminations": sum(s.terminations for s in history),
                "incidents": incidents_by_gerencia.get(gerencia.code, 0),
                "lost_time_accidents": lost_time_by_gerencia.get(gerencia.code, 0),
                "safety_actions_open": open_by_gerencia.get(gerencia.code, 0),
            }
        )
    return rows


def control_center_payload(
    db: Session,
    *,
    start: str | None = None,
    end: str | None = None,
    compare_start: str | None = None,
    compare_end: str | None = None,
) -> dict[str, Any]:
    as_of = demo_as_of()
    periods = month_periods(as_of)
    available_values = [f"{p['year']:04d}-{p['month']:02d}" for p in periods]
    available_set = set(available_values)
    options = [
        {"value": f"{p['year']:04d}-{p['month']:02d}", "label": p["label"]}
        for p in periods
    ]

    selected_end = end or available_values[-1]
    selected_start = start or selected_end
    if selected_start not in available_set or selected_end not in available_set:
        raise ValueError(
            f"El periodo seleccionado debe estar entre {available_values[0]} y {available_values[-1]}."
        )
    if selected_start > selected_end:
        raise ValueError("El periodo inicial no puede ser posterior al periodo final.")

    sy, sm = _parse_month(selected_start, "start")
    ey, em = _parse_month(selected_end, "end")
    selected_months = _range_months(selected_start, selected_end)
    if compare_start and compare_end:
        csy, csm = _parse_month(compare_start, "compare_start")
        _cey, _cem = _parse_month(compare_end, "compare_end")
        if compare_start > compare_end:
            raise ValueError("El periodo de comparación inicial no puede ser posterior al final.")
        compare_start_value, compare_end_value = compare_start, compare_end
        comparison_months = _range_months(compare_start, compare_end)
    else:
        count = len(selected_months)
        py, pm = _shift_month(sy, sm, -count)
        ey2, em2 = _shift_month(ey, em, -count)
        compare_start_value = _month_value(py, pm)
        compare_end_value = _month_value(ey2, em2)
        comparison_months = [
            _month_value(*_shift_month(sy, sm, idx - count)) for idx in range(count)
        ]

    selected_start_date = _month_start(sy, sm)
    selected_end_date = _month_end(ey, em, as_of)
    current = _aggregate(db, selected_start_date, selected_end_date)

    comparison_available = all(
        _month_value(y, m) in available_set for y, m in _range_months(compare_start_value, compare_end_value)
    )
    csy, csm = _parse_month(compare_start_value, "compare_start")
    cey, cem = _parse_month(compare_end_value, "compare_end")
    compare_start_date = _month_start(csy, csm)
    compare_end_date = _month_end(cey, cem, as_of)
    previous = (
        _aggregate(db, compare_start_date, compare_end_date)
        if comparison_available
        else None
    )
    comparison_label = _period_info(compare_start_value, compare_end_value, as_of)["label"]
    comparison_reason = (
        None
        if comparison_available
        else "Sin datos comparables: el periodo anterior está fuera del histórico disponible."
    )

    def metric(
        code: str,
        label: str,
        unit: str | None,
        source_key: str,
        better: str,
        detail: str | None = None,
    ) -> dict[str, Any]:
        value = current.get(source_key)
        prev = previous.get(source_key) if previous else None
        delta_abs, delta_pct, status = _card_status(value, prev, better)
        return {
            "code": code,
            "label": label,
            "unit": unit,
            "value": round(value, 4) if value is not None else None,
            "previous_value": round(prev, 4) if prev is not None else None,
            "delta_abs": delta_abs,
            "delta_pct": delta_pct,
            "better": better,
            "status": status,
            "detail": detail,
        }

    accident_detail = (
        f"{int(current['total_incidents'])} incidentes totales · "
        f"tasa {current['lost_time_accident_rate'] if current['lost_time_accident_rate'] is not None else 'Sin datos'} "
        "por millón de horas trabajadas"
    )
    cards = [
        metric("processed_tpd", "Producción diaria", "t/d", "processed_tpd", "higher", f"{current['days']} días con registro"),
        metric("mined_tonnes", "Toneladas extraídas", "t", "mined_tonnes", "higher"),
        metric("processed_tonnes", "Toneladas procesadas", "t", "processed_tonnes", "higher"),
        metric("recovery_pct", "Recuperación de cobre", "%", "recovery_pct", "higher"),
        metric("energy_kwh_per_t", "Energía específica", "kWh/t", "energy_kwh_per_t", "lower"),
        metric("water_m3_per_t", "Agua específica", "m³/t", "water_m3_per_t", "lower"),
        metric("active_headcount", "Personal activo", "personas", "active_headcount", "higher"),
        metric("lost_time_accidents", "Accidentes con tiempo perdido", "eventos", "lost_time_accidents", "lower", accident_detail),
    ]

    monthly = _monthly_series(db, periods, as_of)
    trend_defs = [
        ("processed_tpd", "Producción diaria", "t/d", "higher", "processed_tpd"),
        ("mined_tonnes", "Toneladas extraídas", "t", "higher", "mined_tonnes"),
        ("processed_tonnes", "Toneladas procesadas", "t", "higher", "processed_tonnes"),
        ("recovery_pct", "Recuperación de cobre", "%", "higher", "recovery_pct"),
        ("energy_kwh_per_t", "Energía específica", "kWh/t", "lower", "energy_kwh_per_t"),
        ("water_m3_per_t", "Agua específica", "m³/t", "lower", "water_m3_per_t"),
        ("active_headcount", "Personal activo", "personas", "higher", "active_headcount"),
        ("lost_time_accidents", "Accidentes con tiempo perdido", "eventos", "lower", "lost_time_accidents"),
        ("total_incidents", "Incidentes totales", "eventos", "lower", "total_incidents"),
    ]
    trends = [
        {
            "code": code,
            "label": label,
            "unit": unit,
            "better": better,
            "points": [
                {"month": row["month"], "label": row["label"], "value": row.get(field)}
                for row in monthly
            ],
        }
        for code, label, unit, better, field in trend_defs
    ]

    management = _management_summary(db, selected_start_date, selected_end_date)

    period_info = _period_info(selected_start, selected_end, as_of)
    return {
        "classification": "synthetic_demo",
        "classification_label": "Dato sintético de demostración",
        "as_of": as_of.isoformat(),
        "banner": (
            "Centro de Control 360 con historia sintética de 12 meses para MINERA ANDES 360. "
            "Los valores comparados son determinísticos y no representan una operación real."
        ),
        "filters": {
            "available_periods": options,
            "default_start": available_values[-1],
            "default_end": available_values[-1],
            "selected_start": selected_start,
            "selected_end": selected_end,
            "compare_start": compare_start_value,
            "compare_end": compare_end_value,
        },
        "period": period_info,
        "comparison": {
            "start": compare_start_value,
            "end": compare_end_value,
            "label": comparison_label,
            "available": comparison_available,
            "reason": comparison_reason,
        },
        "cards": cards,
        "trends": trends,
        "daily_production": current["daily_points"],
        "monthly_production": monthly,
        "management_summary": management,
    }
