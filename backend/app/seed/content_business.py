"""Datos sintéticos de demostración (clasificación: synthetic_demo).

Reglas:
- Todos los registros de negocio se generan para demostrar el producto.
- No representan a ninguna empresa, unidad minera ni operación real.
- Cada observación declara su dataset de origen para mantener trazabilidad.
"""

# ---------------------------------------------------------------------------
# KPI: definiciones + observación de diciembre 2026 (corte 2026-12-27)
# ---------------------------------------------------------------------------
KPI_DEFINITIONS: list[dict] = [
    # --- Executive Mining Control Center ---
    {
        "code": "EXEC-PROD", "name": "Producción procesada", "domain": "processing",
        "description": "Mineral procesado en la planta concentradora durante el periodo de corte.",
        "unit": "t/d", "mode": "higher_is_better", "target": 50000, "warning": 0.97, "critical": 0.90,
        "is_executive": True, "order": 1,
        "obs": {"value": 48250, "area": "PLA-PRO", "ds": "DS-DEMO-OPS-2026-12"},
    },
    {
        "code": "EXEC-PLAN", "name": "Cumplimiento del plan", "domain": "mining_ops",
        "description": "Cumplimiento porcentual del plan de producción del periodo.",
        "unit": "%", "mode": "higher_is_better", "target": 100, "warning": 0.97, "critical": 0.90,
        "is_executive": True, "order": 2,
        "obs": {"value": 96.5, "area": "MIN-PL", "ds": "DS-DEMO-OPS-2026-12"},
    },
    {
        "code": "EXEC-INV", "name": "Inversión minera", "domain": "finance",
        "description": "Inversión minera ejecutada en el periodo. Requiere conector financiero o fuente pública con desagregación por unidad; no hay dato cargado para la unidad de demostración.",
        "unit": "USD", "mode": "higher_is_better", "target": None, "is_executive": True, "order": 3,
        "obs": None,
    },
    {
        "code": "EXEC-OPEX", "name": "Costo operativo unitario", "domain": "finance",
        "description": "Costo operativo unitario de cobre. Menor valor es mejor.",
        "unit": "USD/lb Cu", "mode": "lower_is_better", "target": 1.80, "warning": 0.97, "critical": 0.90,
        "is_executive": True, "order": 4,
        "obs": {"value": 1.86, "area": "FIN-CO", "ds": "DS-DEMO-FIN-2026-12"},
    },
    {
        "code": "EXEC-BUD", "name": "Ejecución presupuestal", "domain": "finance",
        "description": "Ejecución acumulada de OPEX frente al avance programado a la fecha de corte.",
        "unit": "%", "mode": "higher_is_better", "target": 68.0, "warning": 0.97, "critical": 0.90,
        "is_executive": True, "order": 5,
        "obs": {"value": 67.5, "area": "FIN-CP", "ds": "DS-DEMO-FIN-2026-12"},
    },
    {
        "code": "EXEC-CAPEX", "name": "Avance CAPEX", "domain": "finance",
        "description": "Ejecución financiera de CAPEX frente al avance programado a la fecha de corte.",
        "unit": "%", "mode": "higher_is_better", "target": 45.0, "warning": 0.97, "critical": 0.90,
        "is_executive": True, "order": 6,
        "obs": {"value": 41.2, "area": "FIN-CA", "ds": "DS-DEMO-FIN-2026-12"},
    },
    {
        "code": "EXEC-AVAIL", "name": "Disponibilidad de equipos", "domain": "maintenance",
        "description": "Disponibilidad promedio simple de los equipos críticos registrados en mantenimiento.",
        "unit": "%", "mode": "higher_is_better", "target": 92.0, "warning": 0.97, "critical": 0.90,
        "is_executive": True, "order": 7,
        "obs": {"value": 91.8, "area": "MAN-GC", "ds": "DS-DEMO-MNT-2026-12"},
    },
    {
        "code": "EXEC-PRODPROD", "name": "Productividad", "domain": "mining_ops",
        "description": "Productividad global (toneladas por hora-hombre). Requiere horas trabajadas conciliadas con HCM; no disponible en el conjunto sintético.",
        "unit": "t/HH", "mode": "higher_is_better", "target": None, "is_executive": True, "order": 8,
        "obs": None,
    },
    {
        "code": "EXEC-CONTR", "name": "Contratos por vencer (30 días)", "domain": "contracts_projects",
        "description": "Contratos vigentes cuya fecha de término ocurre dentro de los próximos 30 días desde la fecha de corte.",
        "unit": "contratos", "mode": "absolute_upper", "warning_max": 1, "critical_max": 3,
        "is_executive": True, "order": 9,
        "obs": {"value": 2, "area": "CYP-AC", "ds": "DS-DEMO-LOG-2026-12"},
    },
    {
        "code": "EXEC-STOCK", "name": "Materiales críticos bajo stock mínimo", "domain": "supply_chain",
        "description": "Materiales marcados como críticos con stock por debajo del punto de reorden.",
        "unit": "ítems", "mode": "absolute_upper", "warning_max": 0, "critical_max": 2,
        "is_executive": True, "order": 10,
        "obs": {"value": 3, "area": "LOG-IN", "ds": "DS-DEMO-LOG-2026-12"},
    },
    {
        "code": "EXEC-BELOW", "name": "Ítems bajo punto de reorden", "domain": "supply_chain",
        "description": "Total de materiales del almacén con stock por debajo del punto de reorden.",
        "unit": "ítems", "mode": "absolute_upper", "warning_max": 2, "critical_max": 4,
        "is_executive": True, "order": 11,
        "obs": {"value": 6, "area": "LOG-IN", "ds": "DS-DEMO-LOG-2026-12"},
    },
    {
        "code": "EXEC-HSE", "name": "Accidentes con tiempo perdido (mes)", "domain": "hse",
        "description": "Accidentes con tiempo perdido registrados en el mes de corte.",
        "unit": "eventos", "mode": "absolute_upper", "warning_max": 0, "critical_max": 1,
        "is_executive": True, "order": 12,
        "obs": {"value": 0, "area": "HSE-SI", "ds": "DS-DEMO-HSE-2026-12"},
    },
    {
        "code": "EXEC-ENV", "name": "Cumplimiento de monitoreos ambientales", "domain": "hse",
        "description": "Porcentaje de monitoreos ambientales programados y ejecutados dentro del plazo.",
        "unit": "%", "mode": "higher_is_better", "target": 100.0, "warning": 0.97, "critical": 0.90,
        "is_executive": True, "order": 13,
        "obs": {"value": 94.0, "area": "AMB-MO", "ds": "DS-DEMO-HSE-2026-12"},
    },
    {
        "code": "EXEC-SPI", "name": "SPI del portafolio de proyectos", "domain": "contracts_projects",
        "description": "Índice de desempeño del cronograma agregado (valor ganado / valor planificado).",
        "unit": "índice", "mode": "higher_is_better", "target": 1.0, "warning": 0.97, "critical": 0.90,
        "is_executive": True, "order": 14,
        "obs": {"value": 0.937, "area": "CYP-PMO", "ds": "DS-DEMO-PRY-2026-12"},
    },
    {
        "code": "EXEC-PRYDEV", "name": "Proyectos con desviación > 5 pp", "domain": "contracts_projects",
        "description": "Proyectos con avance físico real al menos 5 puntos porcentuales por debajo del avance planificado.",
        "unit": "proyectos", "mode": "absolute_upper", "warning_max": 0, "critical_max": 1,
        "is_executive": True, "order": 15,
        "obs": {"value": 2, "area": "CYP-PMO", "ds": "DS-DEMO-PRY-2026-12"},
    },
    {
        "code": "EXEC-RISK", "name": "Riesgos críticos sin tratamiento vigente", "domain": "corporate",
        "description": "Riesgos de nivel crítico sin acción de tratamiento aprobada y vigente.",
        "unit": "riesgos", "mode": "absolute_upper", "warning_max": 0, "critical_max": 2,
        "is_executive": True, "order": 16,
        "obs": {"value": 1, "area": "COR-GR", "ds": "DS-DEMO-CORP-2026-12"},
    },

    # --- Operación mina ---
    {
        "code": "KPI-MIN-MOV", "name": "Movimiento mina", "domain": "mining_ops",
        "description": "Movimiento total de mineral y desmonte (t/día).",
        "unit": "t/d", "mode": "higher_is_better", "target": 210000, "warning": 0.97, "critical": 0.90,
        "obs": {"value": 198500, "area": "MIN-TA", "installation": "INST-TAJO-01", "ds": "DS-DEMO-OPS-2026-12"},
    },
    {
        "code": "KPI-MIN-PERF", "name": "Metros perforados", "domain": "mining_ops",
        "description": "Avance de perforación de producción (m/día).",
        "unit": "m/d", "mode": "higher_is_better", "target": 920, "warning": 0.97, "critical": 0.90,
        "obs": {"value": 962, "area": "MIN-PV", "installation": "INST-PERF-01", "ds": "DS-DEMO-OPS-2026-12"},
    },
    {
        "code": "KPI-MIN-CARG", "name": "Disponibilidad mecánica de excavadora", "domain": "mining_ops",
        "description": "Disponibilidad mecánica del equipo de carguío principal.",
        "unit": "%", "mode": "higher_is_better", "target": 92.0, "warning": 0.97, "critical": 0.90,
        "obs": {"value": 94.1, "area": "MIN-CA", "installation": "INST-CARG-01", "ds": "DS-DEMO-OPS-2026-12"},
    },
    {
        "code": "KPI-MIN-ACAR", "name": "Toneladas acarreadas", "domain": "mining_ops",
        "description": "Mineral y desmonte transportado por la flota de camiones (t/día).",
        "unit": "t/d", "mode": "higher_is_better", "target": 205000, "warning": 0.97, "critical": 0.90,
        "obs": {"value": 189400, "area": "MIN-AC", "installation": "INST-ACAR-01", "ds": "DS-DEMO-OPS-2026-12"},
    },
    {
        "code": "KPI-MIN-STOCK", "name": "Ley media de stockpile", "domain": "mining_ops",
        "description": "Ley media de cobre en el stockpile ROM (%).",
        "unit": "% Cu", "mode": "higher_is_better", "target": 0.62, "warning": 0.97, "critical": 0.90,
        "obs": {"value": 0.58, "area": "MIN-CM", "installation": "INST-STOCK-01", "ds": "DS-DEMO-OPS-2026-12"},
    },

    # --- Planta ---
    {
        "code": "KPI-PLA-TRIT", "name": "Throughput de planta", "domain": "processing",
        "description": "Mineral fresco procesado en la planta concentradora (t/día).",
        "unit": "t/d", "mode": "higher_is_better", "target": 50000, "warning": 0.97, "critical": 0.90,
        "obs": {"value": 48250, "area": "PLA-PRO", "installation": "INST-PLANTA-01", "ds": "DS-DEMO-OPS-2026-12"},
    },
    {
        "code": "KPI-PLA-REC", "name": "Recuperación de cobre", "domain": "processing",
        "description": "Recuperación metalúrgica global de cobre (%) en el periodo.",
        "unit": "%", "mode": "higher_is_better", "target": 89.5, "warning": 0.97, "critical": 0.90,
        "obs": {"value": 88.1, "area": "PLA-RM", "installation": "INST-PLANTA-01", "ds": "DS-DEMO-OPS-2026-12"},
    },
    {
        "code": "KPI-PLA-DISP", "name": "Disponibilidad de planta", "domain": "processing",
        "description": "Disponibilidad operativa de la línea de proceso.",
        "unit": "%", "mode": "higher_is_better", "target": 94.0, "warning": 0.97, "critical": 0.90,
        "obs": {"value": 92.6, "area": "PLA-PRO", "installation": "INST-PLANTA-01", "ds": "DS-DEMO-OPS-2026-12"},
    },
    {
        "code": "KPI-PLA-ENER", "name": "Consumo específico de energía", "domain": "processing",
        "description": "Energía consumida por tonelada procesada en planta (kWh/t).",
        "unit": "kWh/t", "mode": "lower_is_better", "target": 21.5, "warning": 0.97, "critical": 0.90,
        "obs": {"value": 22.3, "area": "PLA-MO", "installation": "INST-PLANTA-01", "ds": "DS-DEMO-OPS-2026-12"},
    },
    {
        "code": "KPI-PLA-AGUA", "name": "Consumo específico de agua", "domain": "processing",
        "description": "Agua fresca consumida por tonelada procesada (m³/t).",
        "unit": "m³/t", "mode": "lower_is_better", "target": 0.62, "warning": 0.97, "critical": 0.90,
        "obs": {"value": 0.58, "area": "PLA-PRO", "installation": "INST-PLANTA-01", "ds": "DS-DEMO-OPS-2026-12"},
    },
    {
        "code": "KPI-PLA-CHAN", "name": "Disponibilidad de chancado", "domain": "processing",
        "description": "Disponibilidad mecánica de la chancadora primaria.",
        "unit": "%", "mode": "higher_is_better", "target": 93.0, "warning": 0.975, "critical": 0.90,
        "obs": {"value": 90.1, "area": "PLA-CH", "installation": "INST-CHAN-01", "ds": "DS-DEMO-OPS-2026-12"},
    },
    {
        "code": "KPI-PLA-REL", "name": "Cumplimiento de monitoreo de relaves", "domain": "hse",
        "description": "Monitoreos geotécnicos y ambientales del depósito de relaves ejecutados en plazo.",
        "unit": "%", "mode": "higher_is_better", "target": 100.0, "warning": 0.97, "critical": 0.90,
        "obs": {"value": 96.0, "area": "PLA-RE", "installation": "INST-RELAVES-01", "ds": "DS-DEMO-HSE-2026-12"},
    },
    {
        "code": "KPI-PLA-AGUA-EF", "name": "Eficiencia de tratamiento de agua", "domain": "hse",
        "description": "Cumplimiento de parámetros de calidad del agua tratada.",
        "unit": "%", "mode": "higher_is_better", "target": 95.0, "warning": 0.97, "critical": 0.90,
        "obs": {"value": 97.2, "area": "PLA-AG", "installation": "INST-AGUA-01", "ds": "DS-DEMO-HSE-2026-12"},
    },

    # --- Mantenimiento ---
    {
        "code": "KPI-MAN-PREV", "name": "Cumplimiento del plan de mantenimiento", "domain": "maintenance",
        "description": "Órdenes de trabajo preventivas ejecutadas dentro de la ventana programada.",
        "unit": "%", "mode": "higher_is_better", "target": 95.0, "warning": 0.97, "critical": 0.90,
        "obs": {"value": 89.0, "area": "MAN-PS", "installation": "INST-TALLER-01", "ds": "DS-DEMO-MNT-2026-12"},
    },
    {
        "code": "KPI-MAN-BACK", "name": "Backlog de mantenimiento", "domain": "maintenance",
        "description": "Backlog de órdenes de trabajo como porcentaje de las horas disponibles del próximo periodo.",
        "unit": "%", "mode": "lower_is_better", "target": 15.0, "warning": 0.97, "critical": 0.90,
        "obs": {"value": 18.5, "area": "MAN-PS", "installation": "INST-TALLER-01", "ds": "DS-DEMO-MNT-2026-12"},
    },
    {
        "code": "KPI-MAN-ELEC", "name": "Continuidad de suministro eléctrico", "domain": "maintenance",
        "description": "Continuidad del suministro eléctrico en barras principales.",
        "unit": "%", "mode": "higher_is_better", "target": 99.5, "warning": 0.995, "critical": 0.98,
        "obs": {"value": 99.1, "area": "MAN-EL", "installation": "INST-ELEC-01", "ds": "DS-DEMO-MNT-2026-12"},
    },

    # --- Logística ---
    {
        "code": "KPI-LOG-DESP", "name": "Cumplimiento de despachos", "domain": "supply_chain",
        "description": "Despachos de concentrado ejecutados según ventana programada.",
        "unit": "%", "mode": "higher_is_better", "target": 98.0, "warning": 0.97, "critical": 0.90,
        "obs": {"value": 93.4, "area": "COM-PT", "installation": "INST-DESP-01", "ds": "DS-DEMO-LOG-2026-12"},
    },
    {
        "code": "KPI-LOG-ALM", "name": "Exactitud de inventario", "domain": "supply_chain",
        "description": "Exactitud entre stock físico y registro del sistema en almacén central.",
        "unit": "%", "mode": "higher_is_better", "target": 99.0, "warning": 0.97, "critical": 0.90,
        "obs": {"value": 99.2, "area": "LOG-AL", "installation": "INST-ALM-01", "ds": "DS-DEMO-LOG-2026-12"},
    },

    # --- Tecnología ---
    {
        "code": "KPI-TEC-TI", "name": "Disponibilidad de servicios TI", "domain": "technology",
        "description": "Disponibilidad de servicios críticos de TI en la unidad.",
        "unit": "%", "mode": "higher_is_better", "target": 99.5, "warning": 0.97, "critical": 0.90,
        "obs": {"value": 99.5, "area": "TEC-INF", "installation": "INST-OFIC-01", "ds": "DS-DEMO-CORP-2026-12"},
    },
]

# ---------------------------------------------------------------------------
# Presupuesto (USD) — suma OPEX ejecutada / aprobada = 67.5%; CAPEX = 41.2%
# ---------------------------------------------------------------------------
BUDGET_LINES: list[tuple[str, str, str, str, float, float, float]] = [
    ("BUD-OPEX-MIN", "Operaciones Mina — OPEX", "MIN-OP", "OPEX", 42_000_000, 31_000_000, 29_400_000),
    ("BUD-OPEX-PLA", "Planta Concentradora — OPEX", "PLA-PRO", "OPEX", 26_000_000, 19_200_000, 18_100_000),
    ("BUD-OPEX-MAN", "Mantenimiento y Confiabilidad — OPEX", "MAN-GC", "OPEX", 17_500_000, 12_200_000, 11_400_000),
    ("BUD-OPEX-LOG", "Logística y Abastecimiento — OPEX", "LOG-AB", "OPEX", 12_000_000, 7_900_000, 7_400_000),
    ("BUD-OPEX-HSE", "SSOMA y Medio Ambiente — OPEX", "HSE-SS", "OPEX", 6_500_000, 4_200_000, 3_900_000),
    ("BUD-CAPEX-PRY", "Portafolio de Proyectos — CAPEX", "CYP-PMO", "CAPEX", 58_000_000, 33_000_000, 23_900_000),
    ("BUD-CAPEX-MIN", "Desarrollo Mina — CAPEX", "MIN-OP", "CAPEX", 34_000_000, 19_000_000, 13_800_000),
    ("BUD-CAPEX-PLA", "Planta e Infraestructura — CAPEX", "PLA-PRO", "CAPEX", 16_000_000, 10_000_000, 6_800_000),
]

# ---------------------------------------------------------------------------
# Activos (mantenimiento)
# (code, name, type, installation, area, status, criticality, availability, hours, maint_cost, mtbf, mttr)
# ---------------------------------------------------------------------------
ASSETS: list[tuple] = [
    ("EX-01", "Excavadora eléctrica 1", "Excavadora eléctrica", "INST-CARG-01", "MIN-CA", "operativo", "alta", 92.4, 5840, 412000, 148, 6.2),
    ("PER-01", "Perforadora 1", "Perforadora rotativa", "INST-PERF-01", "MIN-PV", "operativo", "alta", 88.1, 4920, 356000, 96, 7.8),
    ("CAM-01", "Camión minero 1", "Camión de 240 t", "INST-ACAR-01", "MIN-AC", "operativo", "alta", 93.5, 6210, 528000, 165, 5.9),
    ("CAM-02", "Camión minero 2", "Camión de 240 t", "INST-ACAR-01", "MIN-AC", "en_mantenimiento", "alta", 86.4, 5980, 604000, 132, 8.4),
    ("CHA-01", "Chancadora primaria", "Chancadora de quijadas", "INST-CHAN-01", "PLA-CH", "operativo", "alta", 90.2, 5600, 245000, 180, 5.4),
    ("MOL-01", "Molino de bolas 1", "Molino de bolas", "INST-PLANTA-01", "PLA-MO", "operativo", "alta", 94.0, 6200, 298000, 310, 9.5),
    ("ESP-01", "Espesador de concentrado", "Espesador", "INST-PLANTA-01", "PLA-ES", "operativo", "media", 93.1, 5900, 172000, 240, 4.8),
    ("GEN-01", "Grupo electrógeno de emergencia", "Generador diésel", "INST-ELEC-01", "MAN-EL", "operativo", "media", 97.0, 410, 48000, 720, 4.0),
    ("FAJA-01", "Faja transportadora CV-101", "Faja transportadora", "INST-FAJA-01", "PLA-CH", "operativo", "alta", 91.8, 5100, 142000, 210, 4.6),
    ("SAG-01", "Molino SAG 36'", "Molino SAG", "INST-MOL-SAG-36-01", "PLA-MO", "en_mantenimiento", "alta", 87.4, 4300, 610000, 240, 12.5),
    ("BOL-01", "Molino de bolas 24'", "Molino de bolas", "INST-MOL-BOL-24-01", "PLA-MO", "operativo", "alta", 93.2, 6020, 310000, 300, 8.8),
    ("FLOT-01", "Banco de flotación rougher", "Celdas de flotación", "INST-FLOT-ROU-01", "PLA-FL", "operativo", "alta", 92.6, 5980, 205000, 260, 6.1),
    ("ESP-02", "Espesador de concentrado 2", "Espesador", "INST-ESP-CONC-01", "PLA-ES", "operativo", "media", 94.0, 5900, 160000, 235, 4.5),
    ("FILT-01", "Filtro prensa de concentrado", "Filtro prensa", "INST-FILT-PREN-01", "PLA-FI", "operativo", "alta", 90.5, 5400, 188000, 220, 5.8),
]

# ---------------------------------------------------------------------------
# Materiales / inventario
# (code, name, category, unit, stock, reorder, unit_cost, lead_time, criticality, is_critical, area, warehouse)
# ---------------------------------------------------------------------------
MATERIALS: list[tuple] = [
    ("MAT-001", "Neumáticos 59/80R63", "Neumáticos OTR", "unid", 6, 10, 58000, 120, "alta", True, "MAN-RP", "INST-ALM-01"),
    ("MAT-002", "Forros de molino 3.5\"", "Repuestos críticos", "juegos", 2, 4, 42000, 90, "alta", True, "MAN-RP", "INST-ALM-01"),
    ("MAT-003", "Cóncavo de chancadora primaria", "Repuestos críticos", "unid", 1, 2, 36500, 110, "alta", True, "MAN-RP", "INST-ALM-01"),
    ("MAT-004", "Bolas de molienda 3.5\"", "Consumibles de proceso", "t", 410, 380, 980, 30, "media", False, "PLA-MO", "INST-ALM-01"),
    ("MAT-005", "Reactivo colector X-231", "Reactivos", "gal", 14200, 12000, 6.4, 45, "media", False, "PLA-FL", "INST-ALM-01"),
    ("MAT-006", "Cal hidratada", "Reactivos", "t", 130, 120, 210, 15, "alta", True, "PLA-FL", "INST-ALM-01"),
    ("MAT-007", "Aceite hidráulico ISO 68", "Lubricantes", "cil", 140, 180, 420, 20, "media", False, "MAN-LU", "INST-ALM-01"),
    ("MAT-008", "Filtros de aire y aceite", "Repuestos", "juegos", 64, 80, 310, 25, "media", False, "MAN-RP", "INST-ALM-01"),
    ("MAT-009", "Pernos de revestimiento", "Repuestos", "unid", 850, 1000, 18, 35, "baja", False, "MAN-RP", "INST-ALM-01"),
    ("MAT-010", "Electrodos de soldadura", "Consumibles", "kg", 520, 400, 9.5, 12, "baja", False, "MAN-RP", "INST-ALM-01"),
]

# ---------------------------------------------------------------------------
# Contratos (corte 2026-12-27): 2 vencen dentro de 30 días
# (code, name, supplier, category, area, amount, start, end)
# ---------------------------------------------------------------------------
CONTRACTS: list[tuple] = [
    ("CTR-2025-014", "Servicio de mantenimiento mecánico planta concentradora", "Servicios Industriales Andinos S.A.C.", "Mantenimiento", "MAN-PL", 8_600_000, "2025-03-01", "2027-01-15"),
    ("CTR-2026-003", "Transporte de concentrado a puerto", "Logística Costa Norte S.A.", "Logística", "LOG-TR", 5_200_000, "2026-02-01", "2027-01-24"),
    ("CTR-2026-011", "Provisión de neumáticos OTR", "Comercial Minera del Pacífico S.A.C.", "Suministros", "MAN-RP", 6_400_000, "2026-03-01", "2027-02-10"),
    ("CTR-2026-007", "Servicio de voladura y accesorios", "Voladuras Seguras Perú S.A.C.", "Operaciones Mina", "MIN-PV", 9_800_000, "2026-01-15", "2027-04-30"),
    ("CTR-2025-021", "Operación de campamento y alimentación", "Servicios Integrales del Sur E.I.R.L.", "Servicios generales", "SRV-SG", 3_900_000, "2025-06-01", "2027-03-31"),
    ("CTR-2026-015", "Monitoreo ambiental participativo", "Consultora Ambiental Pacífico S.A.C.", "SSOMA y Ambiente", "AMB-MO", 980_000, "2026-04-01", "2027-05-31"),
]

# ---------------------------------------------------------------------------
# Proyectos / CAPEX (valores en USD)
# (code, name, description, area, status, budget, actual_cost, planned_pct, actual_pct, start, end)
# ---------------------------------------------------------------------------
PROJECTS: list[tuple] = [
    ("PRY-001", "Ampliación Depósito de Relaves Fase 3", "Recrecimiento del dique y sistema de manejo de aguas para el nuevo horizonte de operación.", "PLA-RE", "en_ejecucion", 28_000_000, 14_900_000, 48.0, 41.0, "2025-09-01", "2027-08-31"),
    ("PRY-002", "Planta solar para suministro de mina", "Instalación de 20 MW fotovoltaicos para reducir consumo de red y huella de carbono.", "CYP-PMO", "en_ejecucion", 22_000_000, 6_100_000, 30.0, 33.0, "2026-04-01", "2027-06-30"),
    ("PRY-003", "Modernización del sistema de despacho mina", "Renovación de hardware, red de comunicaciones y despacho de flota.", "MIN-DM", "en_ejecucion", 9_500_000, 4_200_000, 55.0, 49.0, "2026-02-01", "2027-03-31"),
    ("PRY-004", "Optimización del espesamiento de relaves", "Mejoras en floculantes y control de espesadores para aumentar recuperación de agua.", "PLA-ES", "en_ejecucion", 6_000_000, 2_700_000, 45.0, 47.0, "2026-03-01", "2027-02-28"),
]

# ---------------------------------------------------------------------------
# Incidentes HSE — diciembre 2026 (sin accidentes con tiempo perdido)
# (code, date, area, type, severity, description, status)
# ---------------------------------------------------------------------------
INCIDENTS: list[tuple] = [
    ("HSE-2026-041", "2026-12-03", "MIN-TA", "casi_accidente", "baja", "Deslizamiento menor de material en berma del banco 4; sin lesiones. Se reforzó señalización y se inspeccionó el talud.", "cerrado"),
    ("HSE-2026-042", "2026-12-11", "PLA-MO", "casi_accidente", "baja", "Fuga menor de aceite detectada en inspección; contenida en bandeja de emergencia. Orden de trabajo correctiva ejecutada.", "cerrado"),
    ("HSE-2026-043", "2026-12-18", "MAN-TA", "primeros_auxilios", "leve", "Contusión leve en mano durante cambio de neumático; trabajador atendido por tópico y retornó a labores.", "cerrado"),
]

INCIDENT_TYPE_LABELS = {
    "casi_accidente": "Casi accidente",
    "primeros_auxilios": "Primeros auxilios",
    "accidente_leve": "Accidente leve",
    "accidente_con_tiempo_perdido": "Accidente con tiempo perdido",
    "incidente_ambiental": "Incidente ambiental",
}

ASSET_STATUS_LABELS = {
    "operativo": "Operativo",
    "en_mantenimiento": "En mantenimiento",
    "fuera_de_servicio": "Fuera de servicio",
}
