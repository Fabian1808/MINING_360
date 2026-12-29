"""Configuración de la escena 3D de referencia: mina de cobre a tajo abierto con planta concentradora.

Unidad Minera Andes 360 es una unidad SINTÉTICA de demostración. Las coordenadas locales
(x, y, z) se usan en la escena Three.js y se proyectan a geometrías PostGIS sintéticas.
"""

# (code, name, kind, color, description, sort_order)
LAYERS: list[tuple[str, str, str, str, str, int]] = [
    ("infraestructura", "Infraestructura", "physical", "#94A3B8", "Edificaciones, talleres, oficinas, campamento y naves industriales.", 1),
    ("produccion", "Producción", "physical", "#FF5500", "Tajo, stockpile, chancado, planta concentradora, relaves y laboratorio.", 2),
    ("equipos", "Equipos", "physical", "#F59E0B", "Perforadoras, excavadoras y flota de camiones.", 3),
    ("transporte", "Transporte", "physical", "#38BDF8", "Rampas, vías de acarreo, flota y despacho de producto.", 4),
    ("energia", "Energía", "physical", "#FACC15", "Subestación, líneas eléctricas y consumo de energía.", 5),
    ("agua", "Agua", "physical", "#22D3EE", "Tratamiento, recirculación y depósito de relaves.", 6),
    ("logistica", "Logística", "physical", "#A78BFA", "Almacén central, taller de repuestos y despacho de concentrado.", 7),
    ("seguridad", "Seguridad", "insight", "#22C55E", "Capa analítica: instalaciones con indicadores o incidentes HSE.", 8),
    ("medio_ambiente", "Medio ambiente", "insight", "#34D399", "Capa analítica: componentes ambientales y cumplimiento.", 9),
    ("costos", "Costos", "insight", "#FB923C", "Capa analítica: centro de costo con ejecución presupuestal.", 10),
    ("riesgos", "Riesgos", "insight", "#EF4444", "Capa analítica: riesgos operativos y criticidad.", 11),
    ("proyectos", "Proyectos", "insight", "#60A5FA", "Capa analítica: instalaciones vinculadas a proyectos de inversión.", 12),
]

# (code, name, type, area_code, model_key, x, y, z, rot_y, scale, layers, description)
INSTALLATIONS: list[tuple[str, str, str, str, str, float, float, float, float, float, list[str], str]] = [
    (
        "INST-TAJO-01", "Tajo Abierto Andes 360", "tajo", "MIN-TA", "open_pit",
        -55.0, 0.0, -18.0, 0.0, 1.0,
        ["produccion", "seguridad", "costos", "riesgos"],
        "Tajo de cobre porfídico con 6 bancos operativos de 12 m y rampa principal en espiral. Opera con perforación, voladura, carguío y acarreo.",
    ),
    (
        "INST-PERF-01", "Perforadora 1", "equipo", "MIN-PV", "drill_rig",
        -42.8, -4.0, -39.1, 0.6, 1.0,
        ["equipos", "produccion", "seguridad", "costos"],
        "Perforadora rotativa de producción ubicada en banco 1. Vinculada al activo PER-01 y al plan de perforación y voladura.",
    ),
    (
        "INST-CARG-01", "Excavadora eléctrica 1", "equipo", "MIN-CA", "electric_shovel",
        -43.1, -12.0, -6.1, -0.8, 1.0,
        ["equipos", "produccion", "seguridad", "costos"],
        "Excavadora eléctrica de 22 yd³ en banco 3. Activo crítico EX-01 para carguío de mineral y desmonte.",
    ),
    (
        "INST-ACAR-01", "Flota de camiones mineros", "equipo", "MIN-AC", "haul_truck",
        -27.0, 0.0, -3.0, 0.4, 1.0,
        ["equipos", "transporte", "produccion", "costos", "riesgos"],
        "Flota de camiones de 240 t en ciclo tajo–stockpile/botadero. El activo CAM-02 se encuentra en mantenimiento programado.",
    ),
    (
        "INST-BOT-01", "Botadero Este", "botadero", "MIN-BO", "waste_dump",
        8.0, 0.0, 36.0, -0.2, 1.0,
        ["produccion", "medio_ambiente", "riesgos"],
        "Depósito de desmonte con terrazas y sistema de manejo de aguas. Sin indicadores cargados en el periodo de demostración.",
    ),
    (
        "INST-STOCK-01", "Stockpile de mineral", "stockpile", "MIN-CM", "stockpile",
        -12.0, 0.0, -10.0, 0.1, 1.0,
        ["produccion", "logistica", "costos", "proyectos"],
        "Acopio de mineral ROM clasificado por ley. Alimenta a la chancadora primaria y regula la mezcla de cabeza.",
    ),
    (
        "INST-CHAN-01", "Chancado primario", "planta", "PLA-CH", "primary_crusher",
        7.0, 0.0, -18.0, 0.0, 1.0,
        ["produccion", "infraestructura", "energia", "seguridad", "costos"],
        "Chancadora primaria de quijadas y edificio de transferencia. Reduce el mineral a P80 aproximado de 150 mm antes de molienda.",
    ),
    (
        "INST-PLANTA-01", "Planta concentradora", "planta", "PLA-PRO", "concentrator",
        42.0, 0.0, -18.0, 0.0, 1.0,
        ["produccion", "infraestructura", "energia", "agua", "seguridad", "costos", "proyectos"],
        "Circuito de molienda SAG/bolas, flotación rougher-cleaner-scavenger, espesamiento y filtrado de concentrado de cobre.",
    ),
    (
        "INST-LAB-01", "Laboratorio metalúrgico", "planta", "PLA-LM", "laboratory",
        67.0, 0.0, -11.0, -0.3, 1.0,
        ["produccion", "infraestructura", "seguridad"],
        "Laboratorio de pruebas metalúrgicas y apoyo al balance metalúrgico. Sin indicadores cargados en el periodo de demostración.",
    ),
    (
        "INST-DESP-01", "Despacho de concentrado", "logistica", "COM-PT", "loadout",
        58.0, 0.0, -49.0, 0.0, 1.0,
        ["logistica", "transporte", "produccion", "costos"],
        "Silos de concentrado, pesaje y carga de camiones hacia almacén portuario. Punto de transferencia entre Operaciones y Comercialización.",
    ),
    (
        "INST-RELAVES-01", "Depósito de relaves", "relaves", "PLA-RE", "tailings",
        86.0, 0.0, 16.0, 0.0, 1.0,
        ["produccion", "medio_ambiente", "agua", "riesgos", "proyectos"],
        "Depósito de relaves espesados con dique de arranque y recrecimiento por etapas. Monitoreo geotécnico y ambiental permanente.",
    ),
    (
        "INST-ALM-01", "Almacén central", "logistica", "LOG-AL", "warehouse",
        15.0, 0.0, 17.0, 0.0, 1.0,
        ["logistica", "infraestructura", "costos", "riesgos"],
        "Almacén de materiales, repuestos críticos y consumibles. Indicador de exactitud de inventario y cobertura de stock.",
    ),
    (
        "INST-TALLER-01", "Taller de mantenimiento", "taller", "MAN-TA", "workshop",
        38.0, 0.0, 23.0, 0.0, 1.0,
        ["infraestructura", "logistica", "seguridad", "costos"],
        "Taller de equipos pesados y mantenimiento central. Gestiona órdenes de trabajo, backlog y confiabilidad de activos.",
    ),
    (
        "INST-ELEC-01", "Subestación eléctrica", "energia", "MAN-EL", "substation",
        7.0, 0.0, -48.0, 0.0, 1.0,
        ["infraestructura", "energia", "riesgos", "proyectos"],
        "Subestación principal y celdas de distribución a chancado, molienda, servicios de mina y campamento.",
    ),
    (
        "INST-AGUA-01", "Planta de tratamiento de agua", "agua", "PLA-AG", "water_plant",
        -24.0, 0.0, 36.0, 0.0, 1.0,
        ["infraestructura", "agua", "medio_ambiente", "energia", "costos"],
        "Tratamiento de agua industrial y doméstica, recirculación de agua de proceso y control de descargas.",
    ),
    (
        "INST-OFIC-01", "Oficinas administrativas", "oficina", "COR-GG", "offices",
        -2.0, 0.0, 55.0, 0.0, 1.0,
        ["infraestructura", "seguridad", "proyectos"],
        "Sede administrativa de la unidad: gerencias, planeamiento, finanzas, SSOMA y centro de control.",
    ),
    (
        "INST-CAMP-01", "Campamento", "campamento", "SRV-CAM", "camp",
        36.0, 0.0, 58.0, 0.0, 1.0,
        ["infraestructura", "seguridad", "agua"],
        "Campamento para personal propio y contratista. Servicios de alojamiento, alimentación y bienestar.",
    ),
    # --- Subinstalaciones y componentes de la planta concentradora (niveles 3 y 4) ---
    (
        "INST-CHAN-SEC-01", "Chancado secundario y terciario", "planta", "PLA-CH", "secondary_crusher",
        24.0, 0.0, -27.0, 0.0, 1.0,
        ["produccion", "infraestructura", "energia", "seguridad", "costos"],
        "Circuito de chancado secundario y terciario con zarandas y clasificación, alimentado por la faja del chancado primario.",
    ),
    (
        "INST-FAJA-01", "Faja transportadora CV-101", "planta", "PLA-CH", "conveyor_belt",
        20.0, 0.0, -20.0, 0.25, 1.0,
        ["produccion", "transporte", "energia", "seguridad"],
        "Faja transportadora principal CV-101 que traslada mineral chancado hacia el stockpile y la molienda.",
    ),
    (
        "INST-MOL-SAG-01", "Molienda SAG", "planta", "PLA-MO", "milling_sag",
        34.0, 0.0, -12.0, 0.0, 1.0,
        ["produccion", "infraestructura", "energia", "seguridad", "costos"],
        "Edificio y circuito de molienda SAG con clasificación primaria y manejo de pebbles.",
    ),
    (
        "INST-MOL-SAG-36-01", "Molino SAG 36'", "equipo", "PLA-MO", "sag_mill",
        31.0, 0.0, -8.0, 0.1, 1.0,
        ["produccion", "energia", "seguridad", "costos"],
        "Molino SAG 36' con accionamiento de alta potencia y sistema de lubricación. Activo crítico SAG-01 en mantenimiento programado.",
    ),
    (
        "INST-MOL-BOL-01", "Molienda de bolas", "planta", "PLA-MO", "milling_ball",
        45.0, 0.0, -8.0, 0.0, 1.0,
        ["produccion", "infraestructura", "energia", "seguridad", "costos"],
        "Circuito de molienda secundaria de bolas y clasificación por ciclones.",
    ),
    (
        "INST-MOL-BOL-24-01", "Molino de bolas 24'", "equipo", "PLA-MO", "ball_mill",
        44.0, 0.0, -4.0, -0.1, 1.0,
        ["produccion", "energia", "seguridad", "costos"],
        "Molino de bolas 24' que reduce el mineral a la granulometría de flotación. Activo BOL-01 operativo.",
    ),
    (
        "INST-FLOT-01", "Circuito de flotación", "planta", "PLA-FL", "flotation",
        52.0, 0.0, -22.0, 0.0, 1.0,
        ["produccion", "infraestructura", "agua", "seguridad", "costos"],
        "Nave de flotación rougher-cleaner-scavenger con dosificación de reactivos y control de espumas.",
    ),
    (
        "INST-FLOT-ROU-01", "Banco de celdas rougher", "equipo", "PLA-FL", "flotation_bank",
        55.0, 0.0, -26.0, 0.0, 1.0,
        ["produccion", "agua", "seguridad"],
        "Banco de celdas de flotación rougher, etapa primaria de recuperación de cobre. Activo FLOT-01 operativo.",
    ),
    (
        "INST-ESP-01", "Espesamiento de concentrado y relaves", "planta", "PLA-ES", "thickener",
        48.0, 0.0, -31.0, 0.0, 1.0,
        ["produccion", "agua", "infraestructura", "medio_ambiente", "costos"],
        "Espesadores de concentrado y relaves con recuperación de agua de proceso.",
    ),
    (
        "INST-ESP-CONC-01", "Espesador de concentrado", "equipo", "PLA-ES", "thickener_tank",
        51.0, 0.0, -35.0, 0.0, 1.0,
        ["produccion", "agua", "seguridad"],
        "Espesador de concentrado con mecanismo de rastrillos y dosificación de floculante. Activo ESP-02 operativo.",
    ),
    (
        "INST-FILT-01", "Filtrado de concentrado", "planta", "PLA-FI", "filter_press",
        38.0, 0.0, -33.0, 0.0, 1.0,
        ["produccion", "agua", "infraestructura", "logistica", "costos"],
        "Circuito de filtrado y secado de concentrado de cobre previo al despacho.",
    ),
    (
        "INST-FILT-PREN-01", "Filtro prensa de concentrado", "equipo", "PLA-FI", "filter_press_unit",
        35.0, 0.0, -37.0, 0.0, 1.0,
        ["produccion", "agua", "seguridad", "logistica"],
        "Filtro prensa de placas para reducir humedad del concentrado. Activo FILT-01 operativo.",
    ),
]


# Jerarquía de instalaciones (parent_code) para navegación 1→4 niveles:
# Unidad (1) → Instalación principal (2) → Subinstalación (3) → Componente/equipo (4).
INSTALLATION_PARENTS: dict[str, str | None] = {
    "INST-TAJO-01": None,
    "INST-PERF-01": None,
    "INST-CARG-01": None,
    "INST-ACAR-01": None,
    "INST-BOT-01": None,
    "INST-STOCK-01": None,
    "INST-CHAN-01": None,
    "INST-PLANTA-01": None,
    "INST-LAB-01": None,
    "INST-DESP-01": None,
    "INST-RELAVES-01": None,
    "INST-ALM-01": None,
    "INST-TALLER-01": None,
    "INST-ELEC-01": None,
    "INST-AGUA-01": None,
    "INST-OFIC-01": None,
    "INST-CAMP-01": None,
    "INST-CHAN-SEC-01": "INST-PLANTA-01",
    "INST-MOL-SAG-01": "INST-PLANTA-01",
    "INST-MOL-BOL-01": "INST-PLANTA-01",
    "INST-FLOT-01": "INST-PLANTA-01",
    "INST-ESP-01": "INST-PLANTA-01",
    "INST-FILT-01": "INST-PLANTA-01",
    "INST-FAJA-01": "INST-CHAN-SEC-01",
    "INST-MOL-SAG-36-01": "INST-MOL-SAG-01",
    "INST-MOL-BOL-24-01": "INST-MOL-BOL-01",
    "INST-FLOT-ROU-01": "INST-FLOT-01",
    "INST-ESP-CONC-01": "INST-ESP-01",
    "INST-FILT-PREN-01": "INST-FILT-01",
}

# Modelos .glb/.gltf opcionales. La API expone `model_asset_url`; si es None
# la escena usa el modelo procedural Three.js y queda lista para reemplazarlo.
INSTALLATION_MODEL_ASSETS: dict[str, str] = {}

# Desglose jerárquico de la planta concentradora y equipos clave.

CAMERA_HOME = {
    "position": [92.0, 78.0, 122.0],
    "target": [4.0, -6.0, 2.0],
    "fov": 38,
}
