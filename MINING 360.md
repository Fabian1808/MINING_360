## **1. Diagnóstico de la arquitectura actual**

text

Navegador

  └─ Frontend SPA (React 19 + TypeScript + Vite 8 + Tailwind v4)

       ├─ ECharts 6 (gráficos ejecutivos)

       ├─ Three.js 0.188 + React Three Fiber 9 + Drei 10 (escena 3D procedural)

       └─ proxy /api → Backend FastAPI 0.2.0 (Python 3.12 + SQLAlchemy 2 + Alembic)

                         ├─ PostgreSQL + PostGIS (GeoAlchemy2, 4 migraciones)

                         ├─ Redis 7 opcional (rate limiting / revocación JWT, con fallback en memoria)

                         └─ Observabilidad (X-Request-ID, logs JSON, GET /metrics Prometheus, /livez)

- **Seguridad y auth:** JWT de acceso + refresh cookie `HttpOnly` con rotación/revocación por `jti`, `password_changed_at` que invalida sesiones previas, hash `scrypt`, rate limiting y RBAC en backend y frontend (`backend/app/core/permissions.py`).
- **Infraestructura y CI/CD:** `docker-compose.yml` (dev), `docker-compose.prod.yml` (VPS con Caddy TLS + nginx), `render.yaml` + `deploy/free/Dockerfile` (imagen todo-en-uno SPA + API para Render Free + Neon Free), workflows de GitHub Actions (`ci.yml`, `publish.yml` a GHCR).
- **Calidad declarada en el repo:** 13 archivos de pruebas backend (`pytest`), tests unitarios frontend (`Vitest`), 8 pruebas E2E (`Playwright` con SwiftShader para WebGL).
- **Estética actual:** tema **oscuro industrial** (`#080a0c` / `#0c1013` / `#151c21`), acento naranja `#FF5500`, tipografías `Barlow Condensed` e `Inter Variable` en index.css.

---

## **2. Inventario de módulos existentes**

|Capa|Ubicación|Qué contiene hoy|
|---|---|---|
|**Modelos ORM (15 módulos)**|models/**init**.py|`organization` (`Domain`, `Company`, `MiningUnit`, `Area`), `iam` (`User`, `UserRole`), `digital_twin` (`Layer`, `Installation`, `installation_layers`), `analytics` (`KpiDefinition`, `KpiObservation`), `processes` (`ProcessStage`, `ProcessFlow`), `maintenance` (`Asset`), `supply` (`Material`), `contracts` (`Contract`), `finance` (`BudgetLine`), `projects` (`Project`), `hse` (`HseIncident`), `governance` (`DataSource`, `Dataset`, `DatasetRecord`), `scenarios` (`Scenario`, `ScenarioKpi`), `approvals` (`ChangeRequest`), `audit` (`AuditEvent`).|
|**API REST (11 routers, 30 operaciones `@router.*`)**|router.py|`auth`, `users`, `executive`, `areas`, `digital_twin`, `processes`, `governance`, `search`, `etl`, `scenarios`, `management`.|
|**ETL**|etl/**init**.py|Conectores `minem_boletin_v1` y `oefa_monitoreo_v1` con validación SHA-256 y persistencia en `governance.dataset_records`.|
|**Páginas frontend (13 componentes)**|App.tsx|`LoginPage`, `ExecutivePage`, `AreasPage`, `AreaDetailPage`, `DigitalTwinPage`, `ProcessesPage`, `ScenariosPage`, `ManagementPage`, `GovernancePage`, `UsersPage`, `AccountPage`, `AccessDeniedPage`, `NotFoundPage`.|
|**Motor 3D**|MineScene.tsx, models.tsx|Escena R3F/Three.js con terreno, vías, camiones animados en espiral y 17 modelos procedurales vinculados por `code` a PostGIS/BD.|
|**Documentación**|`docs/01` a `docs/11`|Discovery, arquitectura, modelo de datos, inventario de áreas, mapa de procesos, gobernanza, informes de fases 1–2, auditorías y guías de despliegue.|

---

## **3. Funcionalidades que ya están implementadas**

1. **Centro de Control Ejecutivo** (ExecutivePage.tsx): 16 KPI ejecutivos con semáforo (`En plan`, `Desviación moderada`, `Desviación crítica`, `Sin datos`), alertas priorizadas, salud por dominio, presupuesto OPEX/CAPEX en ECharts, proyectos (SPI/CPI), materiales críticos y contratos por vencer.
2. **Inventario jerárquico de áreas** (AreasPage.tsx, content_areas.py): 13 dominios y 185 áreas/subáreas con buscador local, estado agregado, responsable (como texto `owner_role`) y ficha detallada por área (`/areas/:code`).
3. **Gemelo Digital 3D conectado a datos** (DigitalTwinPage.tsx, digital_twin.py): 17 instalaciones, 12 capas (7 físicas + 5 analíticas), etiquetas, foco de cámara, selección por clic o lista, panel lateral con pestañas _Resumen / Activos / Negocio / Datos_ y fallback accesible sin WebGL.
4. **Cadena de Valor**: 14 etapas de cobre porfídico, grafo SVG interactivo y flujos físico, financiero e información vinculados a áreas e instalaciones.
5. **Escenarios simulados aislados** (`scenarios.py`): multi-KPI (`simulated_scenario` / `DS-SIM-*`), comparación vs línea base y flujo de aprobación/rechazo.
6. **Gestión operativa y auditoría** (`management.py`): solicitudes de cambio para metas de KPI, proyectos y contratos, con aprobación y registro en `AuditEvent`.
7. **Gobernanza y ETL base** (`governance.py`, `etl.py`): 7 fuentes (6 oficiales registradas + 1 sintética), 7 datasets `synthetic_demo`, validación y carga CSV/JSON para MINEM y OEFA (y script `scripts/sync_public_sources.py`).
8. **Búsqueda global** (search.py): busca áreas, instalaciones, KPIs, activos, proyectos y contratos y navega directo al 3D o a la ficha del área.
9. **Autenticación y gestión de usuarios** (`users.py`, `/users`, `/account`): alta, cambio de rol, desactivación lógica y cambio/restablecimiento de contraseña con invalidación de tokens.

## **4. Funcionalidades que faltan frente al Prompt Maestro**

|Requisito del Prompt Maestro|Estado actual en el repo|Qué falta construir|
|---|---|---|
|**Empresa demo**|«Unidad Minera Cerro Andino (sintética)» / `Compañía Minera Demo S.A.C.` (run.py)|Decidir si se renombra a **MINERA ANDES 360** o se mantiene Cerro Andino como unidad de demostración.|
|**Organigrama de personal real (BD)**|Solo existe `Area.owner_role` (string) y 4 usuarios de login. **No existe tabla de empleados.**|Modelo `employees` (código, nombre, cargo, gerencia, departamento, jefe directo, correo, estado, centro de trabajo), semilla coherente, endpoints API y vista interactiva de organigrama (expandir/contraer, búsqueda, jefes/subordinados, headcount por gerencia).|
|**Historial de 12 meses y tendencias**|Solo **1 período de corte** (`Dic 2026 · corte 27/12` en run.py).|Generador determinístico de 12 meses de series coherentes (tajo → planta → recuperación → concentrado → costos/OPEX/CAPEX → HSE → energía/agua), endpoint de series temporales, filtros globales de fecha, comparación de períodos y gráficos de tendencia.|
|**Módulos dedicados por gerencia (10 gerencias)**|Existe una vista genérica AreaDetailPage.tsx reutilizada por las 185 áreas.|Vistas funcionales diferenciadas para las gerencias pedidas (Operaciones, Mantenimiento, Logística, Finanzas, RRHH, Seguridad y Salud, Medio Ambiente, Tecnología, Proyectos e Ingeniería, Comercial), respaldadas por datos reales de cada dominio.|
|**Entidades transaccionales faltantes**|Existen `Asset`, `Material`, `Contract`, `Project`, `BudgetLine`, `HseIncident`.|Faltan: órdenes de trabajo (preventivo/correctivo/backlog), solicitudes y órdenes de compra, proveedores/evaluaciones, registros diarios/mensuales de producción, consumo de energía/agua/emisiones/residuos, clientes/despachos/ventas, incidencias TI, hitos de proyectos y capacitaciones/asistencia RRHH.|
|**Navegación 3D jerárquica (4 niveles) y filtros**|Nivel 1 (panorámica) y Nivel 2 (17 instalaciones con foco).|Falta: desglose real en sub-áreas/equipos dentro de una instalación (aprovechando `Installation.parent_id`), filtro por **gerencia**, modo de **coloreado por estado operativo** en los meshes 3D, migas de pan de nivel 1→4 y soporte para modelos `.glb`/`.gltf` (sin duplicar Three.js) y evaluación de CesiumJS/GeoJSON cuando se requiera terreno real.|
|**Infraestructura 3D adicional**|17 instalaciones principales cubiertas (`tajo`, `chancado`, `planta`, `relaves`, `taller`, `almacén`, `subestación`, `agua`, `oficinas`, `campamento`, `lab`, `despacho`, etc.).|Faltan componentes granulares como chancado secundario, fajas transportadoras explícitas, tolvas, celdas de flotación/espesadores/filtros seleccionables individualmente, reservorios/tuberías, patio de vehículos y zonas diferenciadas de perforación/voladura/carguío.|
|**Búsqueda global completa**|Busca áreas, instalaciones, KPIs, activos, proyectos y contratos.|Agregar búsqueda de **trabajadores** y **procesos**, y previsualización rápida de ubicación 3D.|
|**Roles DEMO**|4 roles (`admin`, `ejecutivo`, `operaciones`, `analista`).|Incorporar `jefe_area` y `consulta` (si se desean los 5 roles del prompt) con permisos acotados por ámbito/gerencia.|
|**Centro de Datos e integraciones**|API `POST /etl/validate` e `POST /etl/ingest` solo CSV/JSON para MINEM y OEFA.|UI de carga/validación de archivos (Excel/CSV/JSON), historial de importaciones, detección de duplicados, métricas de calidad y conectores desacoplados (_adapters_ listos para conectar después) para **Microsoft Graph/Entra ID**, **SAP**, **GIS (GeoJSON/SHP/GPKG)** y **CAD/BIM (IFC/DXF/GLB)**.|
|**Transversales y documentación**|Exportación de reportes, notificaciones internas, configuración de plataforma, comparación de períodos.|Agregar gradualmente y alinear o enlazar `README.md`, `ARCHITECTURE.md`, `DATABASE.md`, `ROADMAP.md`, `MODULES.md`, `DATA_DICTIONARY.md`, `API_DOCUMENTATION.md` y `CHANGELOG.md` (conservando `docs/01..11`).|

---

## **5. Problemas técnicos y detalles concretos detectados**

1. **`Installation.parent_id` sin explotar:** el modelo en digital_twin.py ya soporta jerarquía padre-hijo para instalaciones, pero api/v1/digital_twin.py no devuelve el árbol ni los hijos en `/scene` ni en `/installations/{code}`.
2. **Solo 1 corte temporal:** run.py inserta una sola observación por KPI (`Dic 2026`). Por eso hoy el Centro de Control no tiene curvas de tendencia ni selector de fechas.
3. **Coherencia ETL → KPIs pendiente:** `POST /etl/ingest` guarda filas en `governance.dataset_records`, pero no alimenta series en `analytics.kpi_observations` ni actualiza indicadores visibles en dashboards (limitación ya documentada en el propio README).
4. **Brecha entre `Domain` (13) y las 11 gerencias del prompt:** content_areas.py agrupa `hse` + Medio Ambiente, `hr_services` + Servicios Generales y `contracts_projects` + PMO. Es un buen mapeo conceptual, pero conviene añadir una relación explícita a Gerencias (11) para que el filtro de gerencia en 3D, el organigrama y las páginas por gerencia sean exactos.
5. **Escena 3D monolítica y sin capas de estado:** las instalaciones se muestran/ocultan por capa física primaria (`PRIMARY_LAYER` en MineScene.tsx), pero no existe un modo «colorear por estado operativo» (verde/ámbar/rojo/gris) ni filtro por gerencia dentro de la vista 3D. Además, `models.tsx` (700+ líneas) crecerá rápido si no se modulariza al añadir sub-equipos y soporte GLB.
6. **Pequeño desfase documental:** el README.md menciona _«27 rutas y 31 operaciones»_ mientras que el conteo actual de decoradores `@router.*` es **30 operaciones** (y el footer de Layout.tsx sigue mostrando `v0.1.0` aunque la API ya está en `0.2.0`).
7. **Diseño claro vs. oscuro:** tu repo usa tema **oscuro industrial** muy logrado; el prompt sugiere fondo blanco/neutros con `#3B3B3B` y `#FF5500`. Podemos respetar tu tema oscuro actual o incorporar un selector claro/oscuro, sin destruir la estética existente.

---

## **6. Arquitectura objetivo (evolucionando la existente)**

Mantener exactamente el stack probado —**FastAPI + SQLAlchemy 2 + Alembic + PostgreSQL/PostGIS + React 19 + TS + Tailwind v4 + ECharts + R3F/Three.js**— y extenderlo con módulos limpios:

- **Nuevos esquemas/tablas vía migraciones Alembic (`0005+`):**
    - `organization.employees` (organigrama jerárquico conectado a `Area` y opcionalmente a `iam.users`) y mapeo explícito `gerencia` para las 11 gerencias.
    - `analytics.production_daily` / series mensuales de `kpi_observations` (12 meses determinísticos + mecanismo idempotente de regeneración DEMO).
    - `maintenance.work_orders` (preventivo, correctivo, backlog, fecha último/próximo mantenimiento por `Asset`).
    - `supply_chain.suppliers`, `purchase_requests`, `purchase_orders` (conectados a `Material`, `Contract` y `Area`).
    - `commercial.customers`, `shipments` / `sales`.
    - `hse.environmental_monitoring`, `resource_consumption` (agua, energía, emisiones, residuos) y `hse.safety_actions`.
    - `hr.headcount_snapshots` / `trainings` / `attendance_metrics`.
    - `projects.milestones`.
    - `governance.import_jobs` (historial de importaciones, duplicados, errores y métricas de calidad).
- **Motor 3D evolutivo:** reutilizar **Three.js + R3F** existente (no agregar CesiumJS hasta contar con coordenadas/DEM reales, para no duplicar motores). Añadir:
    - Jerarquía de 4 niveles usando `Installation.parent_id` + `Asset` (Mina → Instalación → Área/Proceso → Equipo).
    - Modularización de `src/three/` + cargador opcional de `.glb`/`.gltf` (`useGLTF`) coexistiendo con los modelos procedurales.
    - Filtro por gerencia y coloreado semántico por estado operativo en la escena.
- **Capa de integración (`backend/app/integrations/`):** interfaces/adaptadores preparados para `microsoft_graph`, `sap_erp`, `gis_geojson`, `cad_bim` y carga de archivos Excel/CSV/JSON — todos claramente marcados como _No conectado / Solo demo_ hasta tener credenciales reales.

---

## **7. Plan de integración sin perder el trabajo existente**

1. **Conservar 100 % de las tablas, endpoints `/api/v1/*`, pruebas (`pytest`, `Vitest`, `Playwright`) y despliegues (`Docker`, `Render/Neon`) vigentes.**
2. **Solo migraciones Alembic aditivas** (`0005_employees_orgchart`, `0006_operational_domains`, etc.), sin romper las revisiones `0001–0004`.
3. **Reutilizar las claves de negocio estables** (`area.code`, `installation.code`, `asset.code`, `kpi.code`, `dataset.code`) como puente único entre 3D, organigrama, dashboards y búsqueda global.
4. **Reutilizar `KpiDefinition` / `KpiObservation`** para las series de 12 meses (la tabla ya tiene `period_start`, `period_end`, `period_label`, `area_id`, `installation_id` y `dataset_id`).
5. **Reutilizar `AuditEvent`, `ChangeRequest`, `Scenario` y `permissions.py`** en todos los nuevos módulos.
6. **Mantener las etiquetas `synthetic_demo` y la regla _«Sin datos»_** en toda nueva métrica o vista.
7. **Cada cambio se entrega con backend + datos semilla + frontend + pruebas verdes** antes de pasar a la siguiente fase.

---

## **8. Orden recomendado de implementación**

1. **Fase 1 — Base organizacional y organigrama real (`employees` + 11 gerencias):** migración `0005`, semilla de personal coherente (~120–180 registros distribuidos en las 11 gerencias), endpoints `/api/v1/organization/org-chart` y `/employees`, integración con búsqueda global y página interactiva de Organigrama.
2. **Fase 2 — Datos empresariales coherentes (12 meses) y entidades operativas:** generador determinístico de 12 meses de historial conectado (tajo → planta → recuperación → concentrado → energía/agua → OPEX/CAPEX → HSE), más `work_orders`, `suppliers`, `purchase_orders`, `shipments/sales`, `environmental_monitoring`, `milestones` y script de regeneración DEMO.
3. **Fase 3 — Evolución del Centro de Control 360:** filtros globales de fecha y comparación de períodos, curvas de tendencia (12 meses) en ECharts, indicadores de producción diaria/mensual, toneladas extraídas/procesadas, recuperación, energía, agua, personal activo y accidentabilidad, y resumen por gerencia.
4. **Fase 4 — Modelo 3D jerárquico (4 niveles):** activar `Installation.parent_id`, desglosar planta concentradora y equipos clave (chancado secundario, fajas, molinos SAG/bolas, flotación, espesadores, filtros), filtro por gerencia, coloreado por estado operativo, migas de pan de navegación 1→4 y arquitectura lista para `.glb`/`.gltf` (evaluando CesiumJS solo si más adelante se añaden coordenadas reales).
5. **Fase 5 — Módulos dedicados por gerencia (10 páginas):** vistas diferenciadas en el menú lateral bajo _Gerencias_, conectadas a sus propias tablas, indicadores y gráficos (Operaciones, Mantenimiento, Logística, Finanzas, RRHH, Seguridad y Salud, Medio Ambiente, Tecnología, Proyectos e Ingeniería, Comercial).
6. **Fase 6 — Integración 360 total:** enriquecer el panel contextual 3D con responsable real (desde `employees`), último/próximo mantenimiento (desde `work_orders`), stock y OC pendientes (desde `supply_chain`), y enlaces bidireccionales 3D ↔ Organigrama ↔ Gerencias ↔ Procesos.
7. **Fase 7 — Centro de Datos e integraciones:** UI de importación Excel/CSV/JSON sobre `governance`/`etl`, historial de cargas, detección de duplicados, reporte de calidad y adaptadores _stub_ documentados para Microsoft Graph, SAP, GIS y CAD/BIM.
8. **Fase 8 — Calidad, roles y documentación:** sumar roles `jefe_area` y `consulta` (si se desean), exportación de reportes, notificaciones, suite de pruebas actualizada y sincronización de documentación (`README`, `ARCHITECTURE`, `DATABASE`, `ROADMAP`, `MODULES`, `DATA_DICTIONARY`, `API_DOCUMENTATION`, `CHANGELOG` + enlaces a `docs/01..11`).

---

### **Dos decisiones rápidas antes de empezar la Fase 1**

1. **Identidad de la empresa demo:** ¿mantenemos _«Unidad Minera Cerro Andino»_ o la actualizamos a **«MINERA ANDES 360»** (con una capacidad de referencia coherente, p. ej., mantener 50 000 t/d o ajustar a 20 000 t/d)?
2. **Tema visual:** ¿mantenemos el tema **oscuro industrial** actual (con `#FF5500`) o prefieres agregar también un **modo claro corporativo**?