"""Generador determinístico de 12 meses de historia y entidades operativas.

Todos los valores son sintéticos de demostración (`synthetic_demo`) para MINERA
ANDES 360. El generador es determinístico: la misma fecha de corte produce
exactamente las mismas series y registros. La cadena operativa es coherente:
movimiento mina → mineral procesado → recuperación → concentrado → energía/agua
→ costo unitario → HSE, RRHH, logística, comercial y proyectos.
"""

from __future__ import annotations

import calendar
import random
from datetime import date, datetime, timedelta
from typing import Any

MONTH_LABELS = {
    1: "Ene", 2: "Feb", 3: "Mar", 4: "Abr", 5: "May", 6: "Jun",
    7: "Jul", 8: "Ago", 9: "Sep", 10: "Oct", 11: "Nov", 12: "Dic",
}

# Factor operativo mensual (Dic = 1.00, anclado a la observación de corte).
MONTHLY_OPERATING_FACTOR = [0.935, 0.955, 0.972, 0.981, 0.988, 0.974,
                            0.986, 0.997, 0.992, 1.001, 0.988, 1.0]


def _shift_month(year: int, month: int, delta: int) -> tuple[int, int]:
    total = year * 12 + (month - 1) + delta
    return total // 12, total % 12 + 1


def month_periods(as_of: date) -> list[dict[str, Any]]:
    """12 meses calendario terminando en el mes de corte (Ene..Dic 2026)."""
    periods: list[dict[str, Any]] = []
    for idx in range(12):
        year, month = _shift_month(as_of.year, as_of.month, idx - 11)
        start = date(year, month, 1)
        last_day = calendar.monthrange(year, month)[1]
        end = min(date(year, month, last_day), as_of)
        label = f"{MONTH_LABELS[month]} {year}"
        if (year, month) == (as_of.year, as_of.month):
            label = f"{label} · corte {as_of.day:02d}/{as_of.month:02d}"
        periods.append(
            {
                "index": idx,
                "year": year,
                "month": month,
                "label": label,
                "short_label": MONTH_LABELS[month],
                "start": start,
                "end": end,
            }
        )
    return periods


def _round_for(unit: str | None, value: float) -> float:
    if unit in {"t/d", "m/d", "t/día", "USD", "m³", "kWh", "m³/t", "kWh/t", "t/HH"}:
        return round(value, 1)
    if unit == "%" or unit == "% Cu":
        return round(value, 1 if abs(value) >= 10 else 2)
    if unit in {"ítems", "contratos", "riesgos", "eventos"}:
        return float(max(0, round(value)))
    return round(value, 2)


def generate_kpi_history(
    kpi_definitions: list[dict[str, Any]], as_of: date
) -> dict[str, list[float]]:
    """Genera valores mensuales (12) por KPI anclando diciembre al valor de corte."""
    periods = month_periods(as_of)
    series: dict[str, list[float]] = {}
    for spec in kpi_definitions:
        obs = spec.get("obs")
        if not obs or obs.get("value") is None:
            continue
        code = spec["code"]
        base = float(obs["value"])
        unit = spec.get("unit")
        mode = spec.get("mode", "higher_is_better")
        rng = random.Random(f"MINING360-HIST-{as_of.year}-{code}")
        values: list[float] = []
        for idx, _period in enumerate(periods):
            if idx == 11:
                values.append(base)
                continue
            factor = MONTHLY_OPERATING_FACTOR[idx]
            noise = 1.0 + rng.uniform(-0.012, 0.012)
            if mode == "absolute_upper":
                raw = base + rng.choice([-1, 0, 0, 1]) if base >= 1 else base
                raw = max(0.0, raw)
            elif unit in {"USD/lb Cu", "kWh/t", "m³/t"} or code == "KPI-MAN-BACK":
                # Costos e intensidades suben levemente cuando la operación se desvía.
                raw = base * (1.0 + (1.0 - factor) * 0.65) * noise
            else:
                raw = base * (0.25 + 0.75 * factor) * noise
            values.append(_round_for(unit, raw))
        series[code] = values
    return series


def generate_production_daily(
    as_of: date, kpi_series: dict[str, list[float]]
) -> list[dict[str, Any]]:
    """Serie diaria coherente desde 1 de enero hasta la fecha de corte."""
    periods = month_periods(as_of)
    month_by_ym = {(p["year"], p["month"]): p["index"] for p in periods}
    start = periods[0]["start"]
    rows: list[dict[str, Any]] = []
    day = start
    while day <= as_of:
        idx = month_by_ym.get((day.year, day.month), 10)
        processed_tpd = (kpi_series.get("KPI-PLA-TRIT") or [48250] * 12)[idx]
        recovery = (kpi_series.get("KPI-PLA-REC") or [88.1] * 12)[idx]
        grade = (kpi_series.get("KPI-MIN-STOCK") or [0.58] * 12)[idx]
        energy_specific = (kpi_series.get("KPI-PLA-ENER") or [22.3] * 12)[idx]
        water_specific = (kpi_series.get("KPI-PLA-AGUA") or [0.58] * 12)[idx]
        unit_cost = (kpi_series.get("EXEC-OPEX") or [1.86] * 12)[idx]
        rng = random.Random(f"MINING360-DAILY-{day.isoformat()}")
        processed = processed_tpd * rng.uniform(0.965, 1.035)
        mined = processed * rng.uniform(4.02, 4.16)
        grade_day = grade * rng.uniform(0.97, 1.03)
        recovery_day = recovery * rng.uniform(0.995, 1.005)
        copper_fine = processed * (grade_day / 100.0) * (recovery_day / 100.0)
        concentrate = copper_fine / 0.28
        energy = processed * energy_specific * rng.uniform(0.99, 1.01)
        water = processed * water_specific * rng.uniform(0.99, 1.01)
        rows.append(
            {
                "record_date": day,
                "mined_tonnes": round(mined, 2),
                "processed_tonnes": round(processed, 2),
                "head_grade_pct": round(grade_day, 3),
                "recovery_pct": round(recovery_day, 2),
                "concentrate_tonnes": round(concentrate, 2),
                "copper_fine_tonnes": round(copper_fine, 2),
                "energy_kwh": round(energy, 2),
                "water_m3": round(water, 2),
                "unit_cost_usd_lb": round(unit_cost * rng.uniform(0.99, 1.01), 4),
            }
        )
        day += timedelta(days=1)
    return rows


def supplier_specs() -> list[dict[str, Any]]:
    return [
        {"code": "SUP-001", "name": "Servicios Industriales Andinos S.A.C.", "category": "Mantenimiento", "contact_name": "Marco Salas", "contact_email": "ventas@servindustriales.demo", "country": "Perú", "rating": 4.6, "is_critical": True, "status": "activo"},
        {"code": "SUP-002", "name": "Logística Costa Norte S.A.", "category": "Transporte", "contact_name": "Elena Ríos", "contact_email": "operaciones@costa-norte.demo", "country": "Perú", "rating": 4.4, "is_critical": True, "status": "activo"},
        {"code": "SUP-003", "name": "Comercial Minera del Pacífico S.A.C.", "category": "Neumáticos OTR", "contact_name": "Jorge Paredes", "contact_email": "cotizaciones@pacifico-minero.demo", "country": "Perú", "rating": 4.1, "is_critical": True, "status": "activo"},
        {"code": "SUP-004", "name": "Voladuras Seguras Perú S.A.C.", "category": "Voladura", "contact_name": "Lucía Campos", "contact_email": "proyectos@voladuras-seguras.demo", "country": "Perú", "rating": 4.5, "is_critical": True, "status": "activo"},
        {"code": "SUP-005", "name": "Reactivos Químicos del Sur S.A.", "category": "Reactivos", "contact_name": "Pedro Núñez", "contact_email": "comercial@reactivos-sur.demo", "country": "Perú", "rating": 4.2, "is_critical": False, "status": "activo"},
        {"code": "SUP-006", "name": "Aceros y Forros del Norte S.A.C.", "category": "Repuestos críticos", "contact_name": "Sofía Lazo", "contact_email": "ventas@aceros-norte.demo", "country": "Perú", "rating": 3.9, "is_critical": True, "status": "observado"},
        {"code": "SUP-007", "name": "Consultora Ambiental Pacífico S.A.C.", "category": "SSOMA y Ambiente", "contact_name": "Andrés Ponce", "contact_email": "estudios@ambiental-pacifico.demo", "country": "Perú", "rating": 4.7, "is_critical": False, "status": "activo"},
        {"code": "SUP-008", "name": "Energía Andina Comercial S.A.C.", "category": "Energía", "contact_name": "Paola Vega", "contact_email": "cuentas@energia-andina.demo", "country": "Perú", "rating": 4.3, "is_critical": True, "status": "activo"},
    ]


def work_order_specs(as_of: date) -> list[dict[str, Any]]:
    assets = ["EX-01", "PER-01", "CAM-01", "CAM-02", "CHA-01", "MOL-01", "ESP-01", "GEN-01"]
    asset_area = {
        "EX-01": "MIN-CA", "PER-01": "MIN-PV", "CAM-01": "MIN-AC", "CAM-02": "MIN-AC",
        "CHA-01": "PLA-CH", "MOL-01": "PLA-MO", "ESP-01": "PLA-ES", "GEN-01": "MAN-EL",
    }
    titles = [
        ("preventivo", "Inspección programada de sistema hidráulico"),
        ("preventivo", "Cambio de lubricantes y filtros"),
        ("correctivo", "Reparación de componente de transmisión"),
        ("inspeccion", "Inspección de guardas y dispositivos de seguridad"),
        ("preventivo", "Calibración de sensores y telemetría"),
        ("correctivo", "Reemplazo de revestimiento por desgaste"),
    ]
    rng = random.Random(f"MINING360-WO-{as_of.year}")
    rows: list[dict[str, Any]] = []
    for i in range(28):
        asset = assets[i % len(assets)]
        work_type, title = titles[i % len(titles)]
        scheduled = as_of - timedelta(days=150 - i * 5 + rng.randint(0, 4))
        if i < 8:
            status = "cerrada"
            started = scheduled + timedelta(days=rng.randint(0, 2))
            completed = started + timedelta(days=rng.randint(1, 4))
            actual = round(rng.uniform(5.0, 18.0), 1)
            cost = round(rng.uniform(3500, 42000), 2)
        elif i < 12:
            status = "en_ejecucion"
            started = as_of - timedelta(days=rng.randint(1, 5))
            completed = None
            actual = round(rng.uniform(2.0, 10.0), 1)
            cost = round(rng.uniform(2000, 18000), 2)
        elif i < 16:
            status = "vencida" if i % 2 == 0 else "abierta"
            started = None
            completed = None
            actual = None
            cost = round(rng.uniform(1000, 15000), 2)
        else:
            status = "abierta" if i % 4 else "programada"
            scheduled = as_of + timedelta(days=rng.randint(2, 60))
            started = None
            completed = None
            actual = None
            cost = round(rng.uniform(1500, 22000), 2)
        rows.append(
            {
                "code": f"WO-2026-{i + 1:04d}",
                "asset_code": asset,
                "area_code": asset_area[asset],
                "title": title,
                "description": f"Orden de trabajo {work_type} generada para {asset} en la unidad sintética Andes 360.",
                "work_type": work_type,
                "priority": "alta" if i % 5 == 0 else ("media" if i % 2 == 0 else "baja"),
                "status": status,
                "scheduled_date": scheduled,
                "started_date": started,
                "completed_date": completed,
                "estimated_hours": round(rng.uniform(4.0, 16.0), 1),
                "actual_hours": actual,
                "cost_usd": cost,
            }
        )
    return rows


def purchase_specs(as_of: date) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    materials = [
        ("MAT-001", "Neumáticos 59/80R63", 58000, "MAN-RP", 4),
        ("MAT-002", "Forros de molino 3.5\"", 42000, "MAN-RP", 4),
        ("MAT-003", "Cóncavo de chancadora primaria", 36500, "MAN-RP", 2),
        ("MAT-004", "Bolas de molienda 3.5\"", 980, "PLA-MO", 180),
        ("MAT-005", "Reactivo colector X-231", 6.4, "PLA-FL", 6000),
        ("MAT-006", "Cal hidratada", 210, "PLA-FL", 90),
        ("MAT-007", "Aceite hidráulico ISO 68", 420, "MAN-LU", 60),
        ("MAT-008", "Filtros de aire y aceite", 310, "MAN-RP", 40),
    ]
    suppliers = ["SUP-001", "SUP-002", "SUP-003", "SUP-004", "SUP-005", "SUP-006", "SUP-007", "SUP-008"]
    requesters = ["Carlos Quispe", "María Flores", "Luis Mendoza", "Ana Torres", "Jorge Ramos", "Elena Vargas"]
    rng = random.Random(f"MINING360-SUP-{as_of.year}")
    requests: list[dict[str, Any]] = []
    orders: list[dict[str, Any]] = []
    for i in range(16):
        material_code, name, unit_cost, area, base_qty = materials[i % len(materials)]
        qty = base_qty * rng.randint(1, 3)
        amount = round(qty * unit_cost, 2)
        req_date = as_of - timedelta(days=120 - i * 7)
        if i < 12:
            status = "convertida" if i % 2 == 0 else "aprobada"
        else:
            status = "pendiente" if i % 2 == 0 else "rechazada"
        req_code = f"PR-2026-{i + 1:04d}"
        requests.append(
            {
                "code": req_code,
                "area_code": area,
                "material_code": material_code,
                "requester_name": requesters[i % len(requesters)],
                "description": f"Reposición de {name} para operación de la unidad sintética.",
                "quantity": qty,
                "unit_cost": unit_cost,
                "estimated_amount": amount,
                "required_date": as_of + timedelta(days=rng.randint(-10, 45)),
                "priority": "alta" if i % 4 == 0 else "media",
                "status": status,
            }
        )
        if i < 12 and status in {"convertida", "aprobada"}:
            issue = req_date + timedelta(days=rng.randint(2, 7))
            orders.append(
                {
                    "code": f"PO-2026-{i + 1:04d}",
                    "supplier_code": suppliers[(i + 1) % len(suppliers)],
                    "purchase_request_code": req_code,
                    "material_code": material_code,
                    "area_code": area,
                    "description": f"Orden de compra — {name}",
                    "quantity": qty,
                    "unit_cost": unit_cost,
                    "total_amount": amount,
                    "issue_date": issue,
                    "expected_date": issue + timedelta(days=rng.randint(15, 45)),
                    "status": ["recibida", "recibida_parcial", "emitida", "aprobada"][i % 4],
                    "notes": "Compra sintética de demostración.",
                }
            )
    return requests, orders


def commercial_specs(as_of: date) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    customers = [
        {"code": "CLI-001", "name": "Fundición Andina del Norte S.A.", "segment": "Fundición", "country": "Perú", "contact_name": "Diego Arce", "contact_email": "compras@fundicion-andina.demo", "status": "activo"},
        {"code": "CLI-002", "name": "Comercializadora Global Copper Ltd.", "segment": "Trader internacional", "country": "Chile", "contact_name": "Sara Lin", "contact_email": "trading@globalcopper.demo", "status": "activo"},
        {"code": "CLI-003", "name": "Metales Refinados del Pacífico S.A.", "segment": "Refinería", "country": "Perú", "contact_name": "Mauricio León", "contact_email": "suministros@metales-pacifico.demo", "status": "activo"},
        {"code": "CLI-004", "name": "Asia Copper Trading Pte. Ltd.", "segment": "Trader internacional", "country": "Singapur", "contact_name": "Wei Zhang", "contact_email": "procurement@asia-copper.demo", "status": "activo"},
        {"code": "CLI-005", "name": "EuroMetals GmbH", "segment": "Refinería", "country": "Alemania", "contact_name": "Klaus Berger", "contact_email": "einkauf@eumetals.demo", "status": "activo"},
    ]
    ports = ["Callao, Perú", "Matarani, Perú", "Antofagasta, Chile", "Shanghái, China", "Hamburgo, Alemania"]
    rng = random.Random(f"MINING360-COM-{as_of.year}")
    shipments: list[dict[str, Any]] = []
    sales: list[dict[str, Any]] = []
    for i in range(12):
        customer = customers[i % len(customers)]
        departure = as_of - timedelta(days=330 - i * 28)
        status = "entregado" if departure < as_of - timedelta(days=40) else ("en_transito" if departure < as_of else "programado")
        if i == 6:
            status = "retrasado"
        qty = round(rng.uniform(32000, 48000), 2)
        grade = round(rng.uniform(27.0, 29.5), 3)
        shipment_code = f"SH-2026-{i + 1:03d}"
        shipments.append(
            {
                "code": shipment_code,
                "customer_code": customer["code"],
                "product": "concentrado_cobre",
                "quantity_dry_tonnes": qty,
                "copper_grade_pct": grade,
                "moisture_pct": round(rng.uniform(7.5, 9.5), 2),
                "destination_port": ports[i % len(ports)],
                "departure_date": departure,
                "arrival_date": None if status in {"programado", "en_transito", "retrasado"} else departure + timedelta(days=28),
                "status": status,
                "freight_cost_usd": round(qty * rng.uniform(42, 58), 2),
            }
        )
        price = round(rng.uniform(3400, 3950), 2)
        sales.append(
            {
                "code": f"INV-2026-{i + 1:03d}",
                "customer_code": customer["code"],
                "shipment_code": shipment_code,
                "sale_date": departure,
                "product": "concentrado_cobre",
                "quantity_tonnes": qty,
                "price_usd_per_tonne": price,
                "revenue_usd": round(qty * price, 2),
                "status": "pagada" if status == "entregado" and i % 2 == 0 else "facturada",
            }
        )
    return customers, shipments, sales


def hse_specs(
    as_of: date, production_daily: list[dict[str, Any]]
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    periods = month_periods(as_of)
    stations = [
        ("EST-AGUA-01", "Estación de monitoreo de agua superficial", "agua", "PLA-AG"),
        ("EST-AIRE-01", "Estación de calidad de aire — planta", "aire", "PLA-PRO"),
        ("EST-RUIDO-01", "Estación de ruido — borde de mina", "ruido", "MIN-TA"),
    ]
    parameters = {
        "agua": ("pH", "pH", 6.5, 9.0, "cumple"),
        "aire": ("PM10", "µg/m³", None, None, "cumple"),
        "ruido": ("Nivel sonoro diurno", "dB(A)", 70.0, None, "cumple"),
    }
    rng = random.Random(f"MINING360-HSE-{as_of.year}")
    monitoring: list[dict[str, Any]] = []
    counter = 0
    for idx, period in enumerate(periods):
        for station_code, station_name, stype, area in stations:
            counter += 1
            param, unit, lo, limit, default = parameters[stype]
            if stype == "agua":
                value = round(7.2 + rng.uniform(-0.35, 0.45), 2)
                compliance = "cumple" if lo <= value <= limit else "no_cumple"
            elif stype == "aire":
                value = 79.4 if idx == 8 else round(38 + rng.uniform(-8, 18), 1)
                compliance = "cumple" if value <= 75 else "no_cumple"
            else:
                value = 72.5 if idx == 9 else round(59 + rng.uniform(-4, 9), 1)
                compliance = "cumple" if value <= 70 else "no_cumple"
            monitoring.append(
                {
                    "code": f"MON-2026-{counter:04d}",
                    "station_code": station_code,
                    "station_name": station_name,
                    "station_type": stype,
                    "area_code": area,
                    "monitoring_date": period["end"],
                    "parameter": param,
                    "value": value,
                    "unit": unit,
                    "regulatory_limit": limit,
                    "compliance": compliance,
                    "lab_name": "Laboratorio Ambiental Acreditado (sintético)",
                }
            )

    consumption: list[dict[str, Any]] = []
    counter = 0
    for idx, period in enumerate(periods):
        days = [r for r in production_daily if period["start"] <= r["record_date"] <= period["end"]]
        processed = sum(r["processed_tonnes"] for r in days)
        energy = sum(r["energy_kwh"] for r in days)
        water = sum(r["water_m3"] for r in days)
        diesel = processed * 0.58
        waste = processed * 0.011
        emissions = energy * 0.00045 + diesel * 0.00268
        items = [
            ("energia", "electricidad", energy, "kWh", energy * 0.082, energy / processed if processed else 0),
            ("agua", "agua_fresca", water, "m³", water * 1.35, water / processed if processed else 0),
            ("combustible", "diesel", diesel, "L", diesel * 1.15, diesel / processed if processed else 0),
            ("residuos", "residuos_no_mineros", waste, "t", None, waste / processed if processed else 0),
            ("emisiones", "co2e", emissions, "tCO2e", None, emissions / processed if processed else 0),
        ]
        for resource_type, _label, qty, unit, cost, intensity in items:
            counter += 1
            consumption.append(
                {
                    "code": f"REC-2026-{counter:04d}",
                    "area_code": "PLA-PRO" if resource_type in {"energia", "agua"} else "HSE-SS",
                    "period_label": period["label"],
                    "period_start": period["start"],
                    "period_end": period["end"],
                    "resource_type": resource_type,
                    "quantity": round(qty, 3),
                    "unit": unit,
                    "cost_usd": round(cost, 2) if cost is not None else None,
                    "intensity_per_tonne": round(intensity, 4),
                }
            )

    action_types = ["capacitacion", "inspeccion", "accion_correctiva", "simulacro"]
    action_titles = [
        "Capacitación en trabajo seguro en alturas",
        "Inspección de fajas transportadoras",
        "Cierre de hallazgo de orden y limpieza",
        "Simulacro de respuesta a derrame de hidrocarburos",
        "Inspección de extintores y red contra incendios",
        "Capacitación en uso de EPP para soldadura",
    ]
    areas = ["MIN-TA", "PLA-PRO", "MAN-PL", "PLA-RE", "HSE-SS", "LOG-AL"]
    owners = ["Rosa Paredes", "Iván Soto", "Carla Ruiz", "Hugo Medina", "Paola Díaz", "Raúl Castro"]
    actions: list[dict[str, Any]] = []
    for i in range(16):
        due = as_of + timedelta(days=-90 + i * 12)
        if i < 8:
            status = "cerrada"
            completion = 100.0
            closed = due - timedelta(days=rng.randint(0, 4))
        elif i < 12:
            status = "en_proceso"
            completion = round(rng.uniform(35, 85), 1)
            closed = None
        else:
            status = "vencida" if i == 12 else "abierta"
            completion = 0.0 if status == "abierta" else 20.0
            closed = None
        actions.append(
            {
                "code": f"SAC-2026-{i + 1:04d}",
                "area_code": areas[i % len(areas)],
                "title": action_titles[i % len(action_titles)],
                "description": "Acción SSOMA sintética de demostración vinculada a la operación.",
                "action_type": action_types[i % len(action_types)],
                "priority": "alta" if i % 4 == 0 else "media",
                "owner_name": owners[i % len(owners)],
                "due_date": due,
                "status": status,
                "completion_pct": completion,
                "closed_date": closed,
            }
        )
    return monitoring, consumption, actions


def hr_specs(
    as_of: date,
    gerencia_headcounts: dict[str, int],
    gerencia_active: dict[str, int],
    gerencia_names: dict[str, str],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    periods = month_periods(as_of)
    gerencia_codes = list(gerencia_headcounts.keys())
    snapshots: list[dict[str, Any]] = []
    attendance: list[dict[str, Any]] = []
    counter = 0
    att_counter = 0
    for idx, period in enumerate(periods):
        for gcode in gerencia_codes:
            final_hc = gerencia_headcounts[gcode]
            final_active = gerencia_active[gcode]
            rng = random.Random(f"MINING360-HR-{gcode}-{period['year']}-{period['month']}")
            growth_step = max(0, round(final_hc * 0.004))
            delta = (11 - idx) * growth_step
            hc = max(1, final_hc - delta)
            active = min(hc, max(1, final_active - max(0, delta - (final_hc - final_active))))
            hiring = 1 if idx in (2, 5, 8) and growth_step > 0 else 0
            terminations = 1 if idx == 10 and growth_step > 0 else 0
            absenteeism = round(rng.uniform(1.8, 4.2), 2)
            overtime = round(hc * rng.uniform(4.5, 9.0), 1)
            counter += 1
            snapshots.append(
                {
                    "code": f"HCS-{period['year']}-{counter:04d}",
                    "period_label": period["label"],
                    "period_start": period["start"],
                    "period_end": period["end"],
                    "gerencia_code": gcode,
                    "headcount": hc,
                    "active_headcount": active,
                    "new_hires": hiring,
                    "terminations": terminations,
                    "absenteeism_pct": absenteeism,
                    "overtime_hours": overtime,
                }
            )
            att_counter += 1
            scheduled = round(hc * 160.0, 1)
            attendance.append(
                {
                    "code": f"ATT-{period['year']}-{att_counter:04d}",
                    "period_label": period["label"],
                    "period_start": period["start"],
                    "period_end": period["end"],
                    "gerencia_code": gcode,
                    "scheduled_hours": scheduled,
                    "worked_hours": round(scheduled * (1 - absenteeism / 100), 1),
                    "overtime_hours": overtime,
                    "absenteeism_pct": absenteeism,
                    "incidents": 0 if idx < 11 else 1,
                }
            )

    trainings: list[dict[str, Any]] = []
    topics = [
        ("Inducción en seguridad minera", "induccion"),
        ("Trabajo en espacios confinados", "seguridad"),
        ("Operación segura de fajas transportadoras", "tecnica"),
        ("Liderazgo para supervisores", "liderazgo"),
        ("Manejo de residuos peligrosos", "seguridad"),
        ("Mantenimiento predictivo con análisis de vibraciones", "tecnica"),
    ]
    providers = ["Centro de Capacitación Minera (sintético)", "Instituto Técnico Andino (sintético)", "Proveedor Interno SSOMA"]
    rng = random.Random(f"MINING360-TRN-{as_of.year}")
    for i in range(12):
        gcode = gerencia_codes[i % len(gerencia_codes)]
        start = as_of - timedelta(days=300 - i * 24)
        end = start + timedelta(days=rng.randint(1, 5))
        title, ttype = topics[i % len(topics)]
        trainings.append(
            {
                "code": f"TRN-2026-{i + 1:03d}",
                "title": title,
                "training_type": ttype,
                "gerencia_code": gcode,
                "provider": providers[i % len(providers)],
                "start_date": start,
                "end_date": end,
                "hours": rng.randint(4, 24),
                "participants": rng.randint(8, 35),
                "completion_pct": round(rng.uniform(88, 100), 1),
                "status": "completado" if end <= as_of else "programado",
                "gerencia_name": gerencia_names.get(gcode, gcode),
            }
        )
    return snapshots, trainings, attendance


def milestone_specs(as_of: date) -> list[dict[str, Any]]:
    specs = [
        ("PRY-001", "MS-001-01", "Cierre de diseño de dique Fase 3", 20.0, -240, "completado", 100.0),
        ("PRY-001", "MS-001-02", "Inicio de movimiento de tierras", 15.0, -120, "completado", 100.0),
        ("PRY-001", "MS-001-03", "Colocación de geomembrana sector norte", 25.0, 35, "en_curso", 62.0),
        ("PRY-001", "MS-001-04", "Prueba hidráulica del sistema", 15.0, 150, "pendiente", 0.0),
        ("PRY-002", "MS-002-01", "Estudio de interconexión aprobado", 20.0, -90, "completado", 100.0),
        ("PRY-002", "MS-002-02", "Montaje de estructuras fotovoltaicas", 35.0, 60, "en_curso", 41.0),
        ("PRY-002", "MS-002-03", "Puesta en servicio fase 1", 25.0, 190, "pendiente", 0.0),
        ("PRY-003", "MS-003-01", "Instalación de red de comunicaciones", 40.0, 15, "retrasado", 72.0),
        ("PRY-003", "MS-003-02", "Capacitación de operadores", 20.0, 80, "pendiente", 0.0),
        ("PRY-004", "MS-004-01", "Pruebas de dosificación de floculante", 30.0, -30, "completado", 100.0),
        ("PRY-004", "MS-004-02", "Optimización de espesador 2", 40.0, 45, "en_curso", 55.0),
        ("PRY-004", "MS-004-03", "Cierre técnico y transferencia", 20.0, 120, "pendiente", 0.0),
    ]
    owner_roles = ["Gerencia de Proyectos", "Gerencia de Planta", "Gerencia de Operaciones", "Gerencia de Tecnología"]
    rows: list[dict[str, Any]] = []
    for i, (project_code, code, name, weight, offset, status, completion) in enumerate(specs):
        due = as_of + timedelta(days=offset)
        actual = due - timedelta(days=3) if status == "completado" else None
        rows.append(
            {
                "code": code,
                "project_code": project_code,
                "name": name,
                "description": f"Hito sintético del proyecto {project_code}.",
                "due_date": due,
                "actual_date": actual,
                "planned_weight_pct": weight,
                "completion_pct": completion,
                "status": status,
                "owner_role": owner_roles[i % len(owner_roles)],
            }
        )
    return rows


def import_job_specs(as_of: date) -> list[dict[str, Any]]:
    base_dt = datetime(as_of.year, as_of.month, as_of.day, 9, 0)
    specs = [
        ("IMP-2026-001", "CSV", "DS-DEMO-OPS-2026-12", "operacion_planta_dic2026.csv", "completado", 42, 42, 0, 0, 38),
        ("IMP-2026-002", "Excel", "DS-DEMO-MNT-2026-12", "ordenes_mantenimiento_2026.xlsx", "completado_con_errores", 68, 65, 2, 1, 32),
        ("IMP-2026-003", "JSON", "DS-DEMO-HSE-2026-12", "monitoreo_ambiental_2026.json", "completado", 36, 36, 0, 0, 21),
        ("IMP-2026-004", "SAP (stub)", "DS-DEMO-LOG-2026-12", "compras_sap_export.csv", "completado", 120, 118, 1, 1, 14),
    ]
    rows: list[dict[str, Any]] = []
    for i, (code, source_system, ds_code, file_name, status, total, loaded, dup, rejected, days_ago) in enumerate(specs):
        started = base_dt - timedelta(days=days_ago, hours=i * 2)
        finished = started + timedelta(minutes=4 + i * 2)
        rows.append(
            {
                "code": code,
                "source_system": source_system,
                "dataset_code": ds_code,
                "file_name": file_name,
                "status": status,
                "rows_total": total,
                "rows_loaded": loaded,
                "rows_duplicated": dup,
                "rows_rejected": rejected,
                "started_at": started,
                "finished_at": finished,
                "created_by": "analista@mining360.demo",
                "error_summary": "1 fila con periodo inválido rechazada; 2 duplicados omitidos." if status == "completado_con_errores" or rejected else None,
                "quality_note": "Importación sintética de demostración. No proviene de sistemas reales.",
            }
        )
    return rows


def incident_specs(as_of: date) -> list[dict[str, Any]]:
    """Incidentes HSE sintéticos de 12 meses; diciembre conserva los códigos base."""
    rows = [
        ("HSE-2026-001", "2026-01-18", "MIN-TA", "casi_accidente", "baja", "Deslizamiento leve en berma sin lesiones; se reforzó señalización."),
        ("HSE-2026-002", "2026-02-14", "PLA-FL", "primeros_auxilios", "leve", "Corte superficial en mano atendido en tópico; retorno a labores."),
        ("HSE-2026-003", "2026-03-22", "MAN-TA", "accidente_leve", "leve", "Golpe leve en pierna durante maniobra de taller; atención ambulatoria."),
        ("HSE-2026-004", "2026-04-09", "LOG-AL", "casi_accidente", "baja", "Carga mal estibada detectada antes del despacho; corregida en sitio."),
        ("HSE-2026-005", "2026-05-27", "PLA-ES", "incidente_ambiental", "media", "Pequeño derrame de reactivo contenido en cubeto; sin afectación externa."),
        ("HSE-2026-006", "2026-06-16", "MIN-CA", "primeros_auxilios", "leve", "Exposición leve a polvo; trabajador evaluado y dado de alta."),
        ("HSE-2026-007", "2026-07-21", "PLA-CH", "casi_accidente", "baja", "Falla de guarda detectada en inspección; equipo detenido y asegurado."),
        ("HSE-2026-008", "2026-08-12", "MAN-PL", "accidente_con_tiempo_perdido", "alta", "Lesión en mano durante cambio de revestimiento; descanso médico 7 días."),
        ("HSE-2026-009", "2026-09-08", "PLA-AG", "casi_accidente", "baja", "Derrame menor de solución de proceso contenido en canaleta."),
        ("HSE-2026-010", "2026-09-25", "HSE-SS", "primeros_auxilios", "leve", "Mareo por esfuerzo físico en simulacro; evaluación médica sin secuelas."),
        ("HSE-2026-011", "2026-10-19", "MIN-AC", "accidente_con_tiempo_perdido", "alta", "Atrapamiento leve de pie en unidad de acarreo; descanso médico 5 días."),
        ("HSE-2026-012", "2026-11-06", "LOG-AL", "accidente_leve", "leve", "Contusión en hombro durante carga manual; atención y retorno a labores."),
        ("HSE-2026-013", "2026-11-24", "PLA-FL", "casi_accidente", "baja", "Fuga de aire comprimido detectada por ruido; línea aislada."),
        ("HSE-2026-041", "2026-12-03", "MIN-TA", "casi_accidente", "baja", "Deslizamiento menor de material en berma del banco 4; sin lesiones. Se reforzó señalización y se inspeccionó el talud."),
        ("HSE-2026-042", "2026-12-11", "PLA-MO", "casi_accidente", "baja", "Fuga menor de aceite detectada en inspección; contenida en bandeja de emergencia. Orden de trabajo correctiva ejecutada."),
        ("HSE-2026-043", "2026-12-18", "MAN-TA", "primeros_auxilios", "leve", "Contusión leve en mano durante cambio de neumático; trabajador atendido por tópico y retornó a labores."),
    ]
    return [
        {
            "code": code,
            "incident_date": date.fromisoformat(incident_date),
            "area_code": area,
            "incident_type": incident_type,
            "severity": severity,
            "description": description,
            "status": "cerrado",
        }
        for code, incident_date, area, incident_type, severity, description in rows
        if date.fromisoformat(incident_date) <= as_of
    ]
