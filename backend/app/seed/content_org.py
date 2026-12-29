"""Organización sintética de MINERA ANDES 360: 11 gerencias y organigrama base.

Los 164 colaboradores son ficticios y determinísticos (sin aleatoriedad en tiempo de
ejecución). Cada código `EMP-####` es estable y las jefaturas se expresan por código
para que la semilla y el endpoint de organigrama sean reproducibles.

Mapeo de los 13 dominios del inventario de áreas a las 11 gerencias:
- `corporate` y `legal` → Gerencia General
- `geology`, `mining_ops` y `processing` → Gerencia de Operaciones
- `maintenance` → Gerencia de Mantenimiento
- `supply_chain` → Gerencia de Logística y Abastecimiento
- `finance` → Gerencia de Administración y Finanzas
- `hr_services` → Gerencia de Recursos Humanos (incluye Servicios Generales)
- `hse` → se divide por área: `HSE-*` → Seguridad y Salud; `AMB-*` → Medio Ambiente
- `technology` → Gerencia de Tecnología y Transformación Digital
- `contracts_projects` → Gerencia de Proyectos e Ingeniería
- `commercial` → Gerencia Comercial
"""

from __future__ import annotations

from datetime import date
import unicodedata

GERENCIAS: list[dict] = [
    {
        "code": "GER-GG",
        "name": "Gerencia General",
        "short_name": "General",
        "description": "Dirección ejecutiva, planeamiento corporativo, riesgos, auditoría y asesoría legal.",
        "mission": "Liderar la estrategia, el gobierno corporativo y la asignación de recursos de MINERA ANDES 360.",
        "head_area": "COR-GG",
        "head_position": "Gerente General",
        "leaders": [
            ("COR-PE", "Jefe de Planeamiento Estratégico", ["Analista de Planeamiento Estratégico", "Analista de Portafolio"]),
            ("COR-CG", "Jefe de Control de Gestión", ["Analista de Control de Gestión", "Especialista en Tableros de Gestión"]),
            ("COR-AI", "Jefe de Auditoría Interna", ["Auditor Interno Senior"]),
            ("LEG-LE", "Asesor Legal Corporativo", ["Abogado Minero", "Especialista en Compliance"]),
            ("COR-GR", "Jefe de Gestión de Riesgos", ["Analista de Riesgos Corporativos"]),
            ("COR-DN", "Jefe de Desarrollo de Negocios", ["Analista de Evaluación de Inversiones"]),
        ],
        "direct_staff": [],
    },
    {
        "code": "GER-OPS",
        "name": "Gerencia de Operaciones",
        "short_name": "Operaciones",
        "description": "Planeamiento minero, tajo abierto, planta concentradora, geología y relaves.",
        "mission": "Ejecutar el plan de producción de cobre de forma segura, sustentable y dentro de los estándares de costo y recuperación.",
        "head_area": "MIN-OP",
        "head_position": "Gerente de Operaciones",
        "leaders": [
            ("GEO-EX", "Superintendente de Geología", ["Jefe de Modelamiento Geológico", "Jefe de Estimación de Recursos", "Geólogo Geotécnico"]),
            ("MIN-PL", "Superintendente de Planeamiento Minero", ["Ingeniero de Planeamiento de Largo Plazo", "Ingeniero de Planeamiento de Corto Plazo", "Ingeniero de Programación Minera"]),
            ("MIN-OP", "Superintendente de Operaciones Mina", ["Jefe de Perforación y Voladura", "Jefe de Carguío y Acarreo", "Supervisor de Tajo", "Supervisor de Despacho", "Ingeniero de Control de Leyes"]),
            ("PLA-PRO", "Superintendente de Planta Concentradora", ["Jefe de Chancado", "Jefe de Molienda", "Jefe de Flotación", "Jefe de Espesamiento y Filtrado", "Metalurgista Senior"]),
            ("PLA-RE", "Jefe de Gestión de Relaves", ["Ingeniero de Relaves", "Especialista de Aguas Industriales"]),
        ],
        "direct_staff": [],
    },
    {
        "code": "GER-MNT",
        "name": "Gerencia de Mantenimiento",
        "short_name": "Mantenimiento",
        "description": "Mantenimiento de planta, mina, predictivo, planificación, activos y confiabilidad.",
        "mission": "Maximizar la disponibilidad y confiabilidad de los activos críticos al menor costo de ciclo de vida.",
        "head_area": "MAN-GC",
        "head_position": "Gerente de Mantenimiento",
        "leaders": [
            ("MAN-PL", "Superintendente de Mantenimiento de Planta", ["Jefe de Mantenimiento Mecánico", "Jefe de Mantenimiento Eléctrico"]),
            ("MAN-MN", "Superintendente de Mantenimiento de Mina", ["Jefe de Mantenimiento de Flota", "Supervisor de Mantenimiento de Mina"]),
            ("MAN-PD", "Jefe de Mantenimiento Predictivo", ["Especialista en Análisis de Vibraciones", "Técnico de Lubricación"]),
            ("MAN-PS", "Jefe de Planificación y Programación", ["Planificador de Mantenimiento", "Programador de Backlog"]),
            ("MAN-AC", "Jefe de Gestión de Activos", ["Ingeniero de Confiabilidad"]),
        ],
        "direct_staff": [],
    },
    {
        "code": "GER-LOG",
        "name": "Gerencia de Logística y Abastecimiento",
        "short_name": "Logística",
        "description": "Compras estratégicas y operativas, almacenes, inventarios, proveedores y transporte.",
        "mission": "Asegurar el abastecimiento oportuno y trazable de materiales, repuestos y servicios para la operación.",
        "head_area": "LOG-AB",
        "head_position": "Gerente de Logística y Abastecimiento",
        "leaders": [
            ("LOG-CE", "Jefe de Compras Estratégicas", ["Comprador Estratégico", "Analista de Categorías"]),
            ("LOG-CO", "Jefe de Compras Operativas", ["Comprador Operativo", "Analista de Órdenes de Compra"]),
            ("LOG-AL", "Jefe de Almacenes", ["Supervisor de Almacén", "Controlador de Inventarios"]),
            ("LOG-PR", "Jefe de Gestión de Proveedores", ["Especialista de Homologación"]),
            ("LOG-TR", "Coordinador de Transporte y Distribución", ["Planificador de Transporte", "Analista de Importaciones"]),
        ],
        "direct_staff": [],
    },
    {
        "code": "GER-FIN",
        "name": "Gerencia de Administración y Finanzas",
        "short_name": "Finanzas",
        "description": "Contabilidad, presupuesto, tesorería, costos, FP&A y control de gestión financiera.",
        "mission": "Garantizar la sostenibilidad financiera, el control presupuestal y la toma de decisiones basada en costos confiables.",
        "head_area": "FIN-FIN",
        "head_position": "Gerente de Administración y Finanzas",
        "leaders": [
            ("FIN-CT", "Contador General", ["Analista Contable Senior", "Analista de Cuentas por Pagar"]),
            ("FIN-CP", "Jefe de Control Presupuestal", ["Analista de Presupuesto", "Analista de Control de Compromisos"]),
            ("FIN-TE", "Jefe de Tesorería", ["Analista de Tesorería"]),
            ("FIN-CO", "Jefe de Costos", ["Ingeniero de Costos Mina", "Analista de Costos Planta"]),
            ("FIN-FPA", "Jefe de FP&A", ["Analista Financiero Senior", "Analista de Forecast"]),
        ],
        "direct_staff": [],
    },
    {
        "code": "GER-RRHH",
        "name": "Gerencia de Recursos Humanos",
        "short_name": "RRHH",
        "description": "Reclutamiento, administración de personal, capacitación, bienestar y servicios generales.",
        "mission": "Desarrollar el capital humano y asegurar condiciones laborales y servicios de soporte de calidad.",
        "head_area": "RRH-RH",
        "head_position": "Gerente de Recursos Humanos",
        "leaders": [
            ("RRH-REC", "Jefe de Reclutamiento y Selección", ["Especialista de Atracción de Talento"]),
            ("RRH-AP", "Jefe de Administración de Personal", ["Analista de Planillas", "Analista de Relaciones Laborales"]),
            ("RRH-CAP", "Jefe de Capacitación", ["Especialista de Formación", "Instructor de Seguridad Minera"]),
            ("RRH-BI", "Jefe de Bienestar", []),
            ("SRV-SG", "Superintendente de Servicios Generales", ["Jefe de Campamento", "Coordinador de Transporte de Personal"]),
        ],
        "direct_staff": [],
    },
    {
        "code": "GER-SSO",
        "name": "Gerencia de Seguridad y Salud Ocupacional",
        "short_name": "Seguridad y Salud",
        "description": "Seguridad industrial, salud ocupacional, higiene, riesgos críticos y emergencias.",
        "mission": "Proteger la vida y salud de los trabajadores mediante controles críticos y una cultura de seguridad madura.",
        "head_area": "HSE-SS",
        "head_position": "Gerente de Seguridad y Salud Ocupacional",
        "leaders": [
            ("HSE-SI", "Superintendente de Seguridad Industrial", ["Ingeniero de Seguridad Senior", "Supervisor de Permisos de Trabajo"]),
            ("HSE-SO", "Jefe de Salud Ocupacional", ["Médico Ocupacional", "Enfermera Ocupacional"]),
            ("HSE-GR", "Especialista de Gestión de Riesgos HSE", ["Facilitador IPERC"]),
            ("HSE-EM", "Coordinador de Emergencias y Brigadas", ["Instructor de Brigadas"]),
        ],
        "direct_staff": [],
    },
    {
        "code": "GER-MA",
        "name": "Gerencia de Medio Ambiente",
        "short_name": "Medio Ambiente",
        "description": "Monitoreo ambiental, agua, residuos, cierre de minas y cumplimiento ambiental.",
        "mission": "Cumplir los compromisos ambientales y asegurar la gestión responsable de agua, residuos y biodiversidad.",
        "head_area": "AMB-GA",
        "head_position": "Gerente de Medio Ambiente",
        "leaders": [
            ("AMB-MO", "Jefe de Monitoreo Ambiental", ["Analista de Monitoreo de Agua", "Analista de Monitoreo de Aire"]),
            ("AMB-AG", "Jefe de Gestión de Agua", ["Especialista de Balance Hídrico"]),
            ("AMB-RE", "Jefe de Gestión de Residuos", ["Especialista de Residuos Peligrosos"]),
            ("AMB-CM", "Jefe de Cierre de Minas", ["Especialista de Cierre Progresivo"]),
            ("AMB-CA", "Especialista de Cumplimiento Ambiental", ["Analista de Reportes Ambientales"]),
        ],
        "direct_staff": [],
    },
    {
        "code": "GER-TI",
        "name": "Gerencia de Tecnología y Transformación Digital",
        "short_name": "Tecnología",
        "description": "Infraestructura, redes, soporte, ERP, BI, ingeniería de datos, ciberseguridad y sistemas OT.",
        "mission": "Habilitar la operación digital y segura mediante tecnología confiable, datos gobernados y automatización.",
        "head_area": "TEC-TI",
        "head_position": "Gerente de Tecnología y Transformación Digital",
        "leaders": [
            ("TEC-INF", "Jefe de Infraestructura TI", ["Administrador de Sistemas"]),
            ("TEC-RED", "Jefe de Redes", ["Especialista de Redes Industriales"]),
            ("TEC-SOP", "Jefe de Soporte TI", ["Analista de Mesa de Ayuda", "Técnico de Campo TI"]),
            ("TEC-ERP", "Jefe de ERP / SAP", ["Consultor Funcional SAP"]),
            ("TEC-BI", "Líder de Business Intelligence", ["Analista BI Senior", "Ingeniero de Datos"]),
            ("TEC-CIB", "Especialista de Ciberseguridad", ["Analista SOC"]),
            ("TEC-OT", "Jefe de Sistemas OT / SCADA", ["Ingeniero de Automatización"]),
        ],
        "direct_staff": [],
    },
    {
        "code": "GER-PRY",
        "name": "Gerencia de Proyectos e Ingeniería",
        "short_name": "Proyectos e Ingeniería",
        "description": "PMO, ingeniería, construcción, cronogramas, control CAPEX y gestión contractual.",
        "mission": "Entregar los proyectos de inversión en alcance, plazo, costo y calidad, con control de riesgos.",
        "head_area": "CYP-PMO",
        "head_position": "Gerente de Proyectos e Ingeniería",
        "leaders": [
            ("CYP-PMO", "Jefe de PMO", ["Planificador de Proyectos"]),
            ("CYP-ING", "Jefe de Ingeniería de Proyectos", ["Ingeniero Civil Senior", "Ingeniero Mecánico de Proyectos"]),
            ("CYP-CNS", "Superintendente de Construcción", ["Supervisor de Obra Civil", "Supervisor de Montaje Electromecánico"]),
            ("CYP-CRO", "Controlador de Cronogramas", ["Analista de Cronogramas"]),
            ("CYP-CCA", "Controlador de CAPEX", ["Analista de Control de Costos"]),
        ],
        "direct_staff": [],
    },
    {
        "code": "GER-COM",
        "name": "Gerencia Comercial",
        "short_name": "Comercial",
        "description": "Trading, clientes, liquidación de concentrados, exportaciones, embarques y relaciones comunitarias.",
        "mission": "Maximizar el valor del concentrado de cobre y mantener la licencia social para operar.",
        "head_area": "COM-COM",
        "head_position": "Gerente Comercial",
        "leaders": [
            ("COM-TR", "Jefe de Trading", ["Analista de Mercados de Cobre"]),
            ("COM-CL", "Jefe de Gestión de Clientes", ["Ejecutivo de Cuenta"]),
            ("COM-LC", "Especialista de Liquidación de Concentrados", ["Analista de Liquidaciones", "Analista de Calidad y Reclamos"]),
            ("COM-EX", "Coordinador de Exportaciones y Embarques", ["Analista de Comercio Exterior"]),
            ("COM-RC", "Jefe de Relaciones Comunitarias", ["Especialista de Gestión Social", "Coordinador de Desarrollo Local"]),
        ],
        "direct_staff": [],
    },
]

# Dominios que se resuelven por prefijo de área (el dominio `hse` se divide en SSO y MA).
DOMAIN_GERENCIA: dict[str, str] = {
    "corporate": "GER-GG",
    "legal": "GER-GG",
    "geology": "GER-OPS",
    "mining_ops": "GER-OPS",
    "processing": "GER-OPS",
    "maintenance": "GER-MNT",
    "supply_chain": "GER-LOG",
    "finance": "GER-FIN",
    "hr_services": "GER-RRHH",
    "technology": "GER-TI",
    "contracts_projects": "GER-PRY",
    "commercial": "GER-COM",
}

EMPLOYEE_STATUS_LABELS: dict[str, str] = {
    "activo": "Activo",
    "licencia": "En licencia",
    "cesado": "Cesado",
}

SYNTHETIC_EMAIL_DOMAIN = "mineraandes360.demo"


def gerencia_for_area(domain_code: str, area_code: str) -> str:
    """Devuelve la gerencia explícita de un área (13 dominios → 11 gerencias)."""
    if domain_code == "hse":
        return "GER-MA" if area_code.startswith("AMB-") else "GER-SSO"
    return DOMAIN_GERENCIA.get(domain_code, "GER-GG")


def _slug(value: str) -> str:
    normalized = unicodedata.normalize("NFD", value)
    ascii_value = "".join(ch for ch in normalized if unicodedata.category(ch) != "Mn")
    return "".join(ch.lower() if ch.isalnum() else "." for ch in ascii_value).strip(".")


def _work_center(gerencia_code: str, area_code: str) -> str:
    prefix = area_code.split("-", 1)[0]
    if prefix in {"MIN", "GEO"}:
        return "Mina / Tajo Abierto"
    if prefix == "PLA":
        return "Planta Concentradora"
    if prefix == "MAN":
        return "Taller / Mantenimiento"
    if prefix in {"HSE", "AMB"}:
        return "Operación / Campo"
    if prefix == "SRV":
        return "Campamento / Servicios"
    if prefix == "LOG":
        return "Almacén / Oficina Logística"
    if prefix == "CYP":
        return "Oficina de Proyectos"
    if prefix == "COM":
        return "Oficina Comercial"
    if prefix in {"TEC", "FIN", "LEG", "RRH"}:
        return "Oficina Administrativa"
    return "Oficina Administrativa" if gerencia_code != "GER-OPS" else "Operación / Campo"


_FIRST_NAMES = [
    "Ana", "Luis", "María", "Carlos", "Rosa", "Jorge", "Elena", "Miguel",
    "Carmen", "José", "Patricia", "Diego", "Lucía", "Raúl", "Sofía", "Andrés",
    "Gabriela", "Fernando", "Daniela", "Ricardo", "Mónica", "Sergio", "Paola", "Álvaro",
    "Verónica", "Héctor", "Claudia", "Martín", "Silvia", "Javier", "Rocío", "Manuel",
    "Valeria", "César", "Natalia", "Iván", "Pilar", "Hugo", "Teresa", "Bruno",
]

_LAST_NAMES = [
    "Quispe", "Mamani", "Huamán", "Condori", "Flores", "Rojas", "Vargas", "Castillo",
    "García", "Rodríguez", "Sánchez", "Ramírez", "Torres", "González", "Díaz", "Chávez",
    "Reyes", "Mendoza", "Cruz", "Paredes", "Cárdenas", "Salazar", "Vásquez", "Campos",
    "Ríos", "Silva", "Medina", "Herrera", "Aguilar", "Ortiz", "Núñez", "Cabrera",
    "Lozano", "Espinoza", "Tello", "Zavala", "Choque", "Ccahuana", "Yupanqui", "Palomino",
]


class _NameFactory:
    """Genera nombres sintéticos únicos (40 × 40 × 40 combinaciones)."""

    def __init__(self) -> None:
        self._used_names: set[str] = set()
        self._used_emails: set[str] = set()
        self._counter = 0

    def name(self, index: int) -> str:
        while True:
            i = self._counter
            self._counter += 1
            first = _FIRST_NAMES[(i * 7 + index * 3 + 3) % len(_FIRST_NAMES)]
            last_a = _LAST_NAMES[(i * 11 + 5) % len(_LAST_NAMES)]
            last_b = _LAST_NAMES[
                (i * 17 + (i // len(_FIRST_NAMES)) * 13 + 9) % len(_LAST_NAMES)
            ]
            full = f"{first} {last_a} {last_b}"
            if full not in self._used_names:
                self._used_names.add(full)
                return full

    def email(self, full_name: str) -> str:
        parts = full_name.split()
        base = f"{_slug(parts[0])}.{_slug(parts[1])}@{SYNTHETIC_EMAIL_DOMAIN}"
        candidate = base
        suffix = 2
        while candidate in self._used_emails:
            candidate = base.replace("@", f"{suffix}@")
            suffix += 1
        self._used_emails.add(candidate)
        return candidate


def build_employee_specs() -> list[dict]:
    """Genera 164 colaboradores sintéticos jerárquicos (11 gerencias, 3 niveles)."""
    names = _NameFactory()
    employees: list[dict] = []
    counter = 0
    manager_codes: set[str] = set()

    def add_employee(
        *,
        full_name: str,
        position: str,
        gerencia_code: str,
        area_code: str,
        manager_code: str | None,
        hire_date: date,
    ) -> str:
        nonlocal counter
        counter += 1
        code = f"EMP-{counter:04d}"
        if manager_code:
            manager_codes.add(manager_code)
        employees.append(
            {
                "code": code,
                "full_name": full_name,
                "position": position,
                "email": names.email(full_name),
                "gerencia_code": gerencia_code,
                "area_code": area_code,
                "manager_code": manager_code,
                "status": "activo",
                "work_center": _work_center(gerencia_code, area_code),
                "hire_date": hire_date,
            }
        )
        return code

    def hire_date_for(index: int, is_head: bool = False) -> date:
        if is_head:
            return date(2014 + (index % 4), 1 + (index % 12), 1 + (index * 3) % 27)
        year = 2012 + ((index * 7 + 3) % 14)
        month = 1 + ((index * 5) % 12)
        day = 1 + ((index * 11) % 27)
        return date(year, month, day)

    for g_index, spec in enumerate(GERENCIAS):
        gerencia_code = spec["code"]
        head_name = names.name(counter + g_index * 31)
        head_code = add_employee(
            full_name=head_name,
            position=spec["head_position"],
            gerencia_code=gerencia_code,
            area_code=spec["head_area"],
            manager_code=None,
            hire_date=hire_date_for(g_index, is_head=True),
        )

        for leader_area, leader_position, team_positions in spec["leaders"]:
            leader_name = names.name(counter + 101 + g_index * 17)
            leader_code = add_employee(
                full_name=leader_name,
                position=leader_position,
                gerencia_code=gerencia_code,
                area_code=leader_area,
                manager_code=head_code,
                hire_date=hire_date_for(len(employees), is_head=True),
            )
            for member_position in team_positions:
                member_name = names.name(counter + 211 + g_index * 13)
                add_employee(
                    full_name=member_name,
                    position=member_position,
                    gerencia_code=gerencia_code,
                    area_code=leader_area,
                    manager_code=leader_code,
                    hire_date=hire_date_for(len(employees)),
                )

        for staff_area, staff_position in spec["direct_staff"]:
            staff_name = names.name(counter + 307 + g_index * 19)
            add_employee(
                full_name=staff_name,
                position=staff_position,
                gerencia_code=gerencia_code,
                area_code=staff_area,
                manager_code=head_code,
                hire_date=hire_date_for(len(employees)),
            )

    # Estados operativos sintéticos: solo personal sin reportes directos puede estar fuera de activo.
    for idx, employee in enumerate(employees):
        code = employee["code"]
        if code in manager_codes or employee["manager_code"] is None:
            continue
        if idx > 0 and idx % 47 == 0:
            employee["status"] = "licencia"
        elif idx > 0 and idx % 83 == 0:
            employee["status"] = "cesado"

    return employees
