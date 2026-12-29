# MINING 360

Referencias de la fase 8: [arquitectura](ARCHITECTURE.md), [base de datos](DATABASE.md), [hoja de ruta](ROADMAP.md), [módulos](MODULES.md), [diccionario](DATA_DICTIONARY.md), [API](API_DOCUMENTATION.md), [historial](CHANGELOG.md) y [entrega de fase 8](docs/19-fase-8.md).

**Plataforma de inteligencia minera y gemelo digital** para una operación peruana de cobre porfídico a tajo abierto con planta concentradora. Entrega una visión integrada de los flujos **físico, financiero y de información** en tres modos de producto: **Ejecutivo**, **Gemelo Digital** y **Gestión**.

> **Aviso de datos — Fase 7.** La empresa y unidad representadas son **MINERA ANDES 360 S.A.C.** y **«Unidad Minera Andes 360 (sintética)»** (capacidad de referencia 50 000 t/d). Todos los indicadores, presupuestos, proyectos, inventarios y contratos provienen de datasets `synthetic_demo` generados por semilla y etiquetados como **«Dato sintético de demostración»**. No representan a ninguna empresa ni operación real. Los indicadores sin observación se muestran como **«Sin datos»** y nunca se rellenan con ceros, promedios ni estimaciones. Los adaptadores de integración empresarial (Microsoft Graph/Entra ID, SAP, GIS y CAD/BIM) son contratos documentados en estado **stub**: no ejecutan conexiones reales.

## Estado actual

| Área | Estado |
| --- | --- |
| Backend FastAPI + PostgreSQL/PostGIS | Operativo (API `0.2.0`), RBAC, ETL, escenarios, aprobaciones, métricas y seguridad |
| Frontend React + TypeScript + Vite | Lazy loading + `echarts/core` modular, compilado y verificado |
| Gemelo digital 3D (React Three Fiber) | 29 instalaciones jerárquicas de 4 niveles, 12 capas, filtro por gerencia, modelos de planta y ficha trazable con responsable, mantenimiento, stock/compras, procesos y enlaces 360 |
| Autenticación JWT | Access + Refresh cookie `HttpOnly`, rotación/revocación `jti`, rate limiting; cambios de contraseña invalidan sesiones previas |
| Usuarios y contraseñas | `/users` (solo `admin`, permiso `users:manage`): alta, rol, activar/desactivar, restablecer contraseña; `/account` para el cambio propio |
| Conectores ETL y Gobernanza | `minem_boletin_v1`, `oefa_monitoreo_v1`, validación SHA-256 y CLI `scripts/validate_etl.py` |
| Centro de Datos e integraciones | `/data-center`: carga y validación de archivos CSV/JSON/XLSX, historial de importaciones, métricas de calidad, detección de duplicados y catálogo de adaptadores stub (Microsoft Graph/Entra ID, SAP, GIS y CAD/BIM) |
| Escenarios y Gestión | Multi-KPI aislado (`simulated_scenario` / `DS-SIM-*`), cambios con aprobación y auditoría |
| Cadena de Valor | 14 etapas, grafo SVG interactivo y flujos físico/financiero/información |
| Organigrama | 11 gerencias y 164 colaboradores sintéticos con jefaturas, búsqueda y ficha interactiva |
| Datos operativos 12 meses | Historia determinística Ene–Dic 2026 (396 observaciones KPI, 361 días de producción) y entidades de mantenimiento, logística, comercial, HSE, RRHH, proyectos e importaciones |
| Centro de Control 360 | Filtros de período y comparación, 8 tarjetas comparadas, 9 curvas de tendencia 12 meses, producción diaria/mensual y resumen por gerencia |
| Módulos por gerencia | 10 módulos de solo lectura (`/gerencias`, `/gerencias/{code}`) con KPIs, 4 tarjetas, ≥2 gráficos, ≥2 tablas, áreas y datasets propios; permiso `gerencias:read` |
| Integración 360 | Ficha 3D enriquecida con responsable por cadena de áreas, titular de gerencia, mantenimiento, stock y compras pendientes y etapas de proceso; enlaces cruzados 3D ↔ Organigrama ↔ Gerencias ↔ Procesos y filtros `?gerencia=` |
| CI/CD y observabilidad | `.github/workflows/ci.yml` (backend, frontend, docker + imagen gratuita y E2E informativo), `.github/workflows/publish.yml` (GHCR en tags `v*`), `X-Request-ID`, logs JSON y `GET /metrics` Prometheus |
| Despliegue gratuito (demo pública) | `render.yaml` + `deploy/free/Dockerfile` (imagen todo-en-uno SPA + API) + Neon Postgres/PostGIS gratuito; guía en `docs/11-despliegue-gratuito.md` |
| Documentación | README y `docs/01` a `docs/18` (auditoría web, despliegue gratuito, organigrama, datos operativos, Centro de Control 360, gemelo 3D jerárquico, módulos por gerencia, integración 360 y Centro de Datos) |

## Arquitectura en una vista

```text
Navegador
  │  http://localhost:5173
  ▼
frontend (nginx)  ── /api/* ──►  backend (FastAPI :8000)  ──►  db (PostGIS :5432)
  │  SPA React + Three.js + ECharts                             esquema mining360
  ▼
html / assets estáticos
```

En desarrollo local, Vite sirve la SPA y redirige `/api` a la API en `:8010`. En Docker, nginx sirve el build y proxya `/api/` al backend dentro de la red de Compose.

## Inicio rápido con Docker

Requisitos: Docker Engine y Docker Compose v2.

```bash
cp .env.example .env
docker compose up -d --build
docker compose ps
```

Servicios:

| Servicio | URL | Notas |
| --- | --- | --- |
| Frontend | http://localhost:5173 | SPA; rutas directas resueltas por nginx |
| API | http://localhost:8010/api/v1 | También accesible por proxy en `http://localhost:5173/api/v1` |
| Swagger UI | http://localhost:8010/docs | OpenAPI de FastAPI |
| PostgreSQL/PostGIS | `localhost:5432` | Base `mining360`, esquema creado por Alembic |

Al arrancar, el backend espera a la base, aplica `alembic upgrade head` y ejecuta la semilla idempotente. Los puertos se pueden cambiar en `.env` (`BACKEND_PORT`, `FRONTEND_PORT`, `POSTGRES_PORT`).

Para detener: `docker compose down` (conserva el volumen de datos). Para borrar también los datos: `docker compose down -v`.

## Cuentas demo

| Rol | Correo | Contraseña | Enfoque |
| --- | --- | --- | --- |
| Dirección Ejecutiva | `ejecutivo@mining360.demo` | `Mining360!Exec` | Centro de Control |
| Administrador | `admin@mining360.demo` | `Mining360!Admin` | Acceso completo |
| Operaciones | `operaciones@mining360.demo` | `Mining360!Ops` | Operación y gemelo |
| Analista | `analista@mining360.demo` | `Mining360!Analyst` | Análisis y gobernanza |

Todas las rutas de negocio exigen JWT. Desde la Fase 2 existe RBAC por rol en API y UI (`backend/app/core/permissions.py`): `admin` tiene todos los permisos; `ejecutivo` y `analista` ven todos los módulos, con la aprobación de escenarios/solicitudes reservada a `admin` y `ejecutivo` y la gestión ETL para `admin` y `analista`; `operaciones` se limita a áreas, organigrama, datos operativos, gemelo digital, procesos, búsqueda, lectura de escenarios y propuesta de solicitudes de gestión. Desde la Fase 5, `gerencias:read` habilita los módulos por gerencia para `admin`, `ejecutivo` y `analista`; `operaciones` recibe `403`.

> **Importante en producción:** estas cuentas demo solo se crean si `SEED_DEMO_USERS=1`. Por defecto en `docker-compose.prod.yml` se usa `SEED_DEMO_USERS=0` y el acceso inicial se crea con `ADMIN_EMAIL` / `ADMIN_PASSWORD` (variables obligatorias en `.env.prod`). El formulario de login solo muestra los botones demo si el frontend se compila con `VITE_DEMO_LOGIN=true`.

## Qué incluye la Fase 7

- **Centro de Datos (`/data-center`):** resumen de importaciones, tasa de carga, filas cargadas, duplicadas y rechazadas, última importación, historial completo de `import_jobs`, conectores ETL activos y catálogo de adaptadores de integración.
- **Carga de archivos CSV, JSON y Excel:** la UI lee `.csv`, `.json` y `.xlsx` (primera hoja convertida a CSV en el backend sin librerías externas), permite elegir conector MINEM/OEFA, clasificación y metadatos del dataset, **valida calidad antes de publicar** e ingesta con confirmación del código de importación.
- **Calidad y duplicados:** el reporte ETL expone `row_count`, `valid_row_count`, `error_count`, `warning_count`, `rejected_rows`, `duplicate_rows`, checksum SHA-256, periodos, incidencias por fila/campo y transformaciones aplicadas. Los duplicados se detectan por clave compuesta y se omiten sin imputar valores.
- **Historial trazable:** cada ingesta exitosa crea un `ImportJob` (`IMP-YYYY-NNN`) asociado al dataset, con filas totales/cargadas/duplicadas/rechazadas, responsable, calidad y auditoría `etl.ingest`; los 4 jobs semilla sintéticos se conservan.
- **API aditiva:** `GET /api/v1/etl/overview`, `GET /api/v1/etl/import-jobs` y `GET /api/v1/etl/adapters` (permiso `governance:read`); `POST /api/v1/etl/validate` y `POST /api/v1/etl/ingest` añaden formato `xlsx` y devuelven `import_job_code`/`file_name`. Sin migraciones nuevas (38 rutas / 42 operaciones).
- **Adaptadores stub desacoplados:** Microsoft Graph/Entra ID, SAP ERP, GIS (GeoJSON/SHP/GPKG) y CAD/BIM (IFC/DXF/GLB) documentan categoría, protocolo, capacidades, configuración requerida y notas; no realizan llamadas externas ni piden credenciales.
- **RBAC y enlaces:** `/data-center` exige `governance:read`; la carga requiere `etl:manage` (modo solo lectura para el resto). Enlaces cruzados con Gobierno de Datos y Gestión Operativa.
- **Pruebas:** backend (`test_etl.py`), Vitest (`DataCenterPage.test.tsx`) y E2E del Centro de Datos.

## Qué incluye la Fase 6

- **Panel contextual 3D enriquecido:** la ficha de cada instalación muestra el **responsable real** resuelto por la cadena de áreas del organigrama (con titular de su gerencia), último y próximo **mantenimiento** desde `work_orders`, **stock y compras pendientes** desde `materials`/`purchase_orders`/`purchase_requests`, y las **etapas de proceso** asociadas a la instalación o su área.
- **Enlaces bidireccionales:** desde el gemelo digital se abre el responsable (`/organization?employee=`), el organigrama y módulo de la gerencia (`/organization?gerencia=`, `/gerencias/{code}`), el área y las etapas (`/processes?stage=`); desde Organigrama, Gerencias y Procesos se vuelve al gemelo digital filtrado por `?gerencia=`.
- **API aditiva:** `GET /api/v1/digital-twin/installations/{code}` amplía su respuesta con `responsible`, `gerencia_manager`, `process_stages`, `maintenance` y `supply`; `GET /api/v1/processes/value-chain` añade `gerencia_code` a cada etapa. Sin tablas, migraciones ni endpoints nuevos (en ese momento 35 rutas / 39 operaciones).
- **RBAC y «Sin datos»:** los enlaces a módulos de gerencia solo se muestran con `gerencias:read`; los bloques sin registros muestran avisos explícitos y nunca inventan valores.
- **Pruebas:** backend (`test_digital_twin.py`, `test_processes.py`), Vitest (`DigitalTwinPage`, `OrganizationPage`, `GerenciaPage`, `ProcessesPage`) y E2E de integración 360.

## Qué incluye la Fase 5

- **Módulos por gerencia (`/gerencias` y `/gerencias/{code}`):** 10 módulos diferenciados (Operaciones, Mantenimiento, Logística, Finanzas, RRHH, Seguridad y Salud, Medio Ambiente, Tecnología, Proyectos e Ingeniería y Comercial), cada uno con ficha y titular desde `employees`, 4 tarjetas de resumen, KPIs propios, al menos 2 gráficos ECharts, al menos 2 tablas de registros, áreas y datasets trazables.
- **API:** `GET /api/v1/gerencias` y `GET /api/v1/gerencias/{code}` con permiso `gerencias:read`; código desconocido devuelve `404` detallado.
- **Navegación y RBAC:** sección lateral desplegable **Gerencias** con vista general y los 10 accesos; visible para `admin`, `ejecutivo` y `analista`, oculta y bloqueada para `operaciones` (`403` en API y acceso denegado en UI).
- **Datos:** sin tablas ni migraciones nuevas; cada módulo reutiliza las tablas operativas sintéticas de las fases 1–2 y aplica la regla **«Sin datos»** en KPIs, series, tablas, áreas y datasets.
- **Pruebas:** backend (`test_gerencias.py`), Vitest (`GerenciasPage.test.tsx` y `GerenciaPage.test.tsx`) y E2E del listado, detalle de Operaciones y bloqueo por rol.

## Qué incluye la Fase 4

- **Gemelo Digital jerárquico (`/digital-twin`):** 29 instalaciones en 4 niveles (unidad → 17 instalaciones principales → 6 subinstalaciones → 6 componentes/equipos), con desglose de la planta concentradora (chancado secundario, faja CV-101, molienda SAG y de bolas, flotación, espesamiento y filtrado).
- **Navegación y filtros:** selector de **Filtro por gerencia** con conteo, migas de pan `Unidad › Instalación › Subinstalación › Componente`, lista lateral jerárquica con sangría y bloque de subinstalaciones en la ficha.
- **Escena 3D:** 12 nuevos modelos procedurales para subinstalaciones y equipos de planta, anillo de estado semántico siempre visible (`En plan`, `Desviación moderada`, `Desviación crítica`, `Sin datos`) y campo `model_asset_url` preparado para modelos `.glb`/`.gltf` con fallback procedural.
- **API y datos:** `GET /api/v1/digital-twin/scene` expone `gerencias`, `parent_code`, `level`, `gerencia_code`, `gerencia_name` y `model_asset_url`; `GET /api/v1/digital-twin/installations/{code}` expone `breadcrumb` y `children`. Backfill idempotente `ensure_digital_twin_hierarchy` activa `Installation.parent_id` y añade 12 instalaciones y 6 activos sintéticos sin migración de esquema.
- **Pruebas:** jerarquía 17/6/6, estados por activos, migas de pan 1→4, filtro de gerencia y navegación en backend, Vitest y Playwright.

## Qué incluye la Fase 3

- **Centro de Control 360 (`/`):** filtros globales de período (Ene–Dic 2026), comparación automática contra el período anterior o comparación manual, 8 indicadores comparados (producción diaria, extraídas, procesadas, recuperación, energía, agua, personal activo y accidentes con tiempo perdido), 9 curvas de tendencia de 12 meses en ECharts, gráfico diario de extracción vs. procesado, tabla mensual y resumen por gerencia (11 gerencias).
- **API:** `GET /api/v1/executive/control-center?start=&end=&compare_start=&compare_end=`; meses fuera del histórico se informan como **«Sin datos»** y no se imputan.
- **Accidentabilidad:** semilla sintética de 16 incidentes HSE en 12 meses (2 con tiempo perdido) integrada al backfill idempotente.

## Qué incluye la Fase 2

- **Datos Operativos (`/operations`):** serie coherente de 12 meses (ene–dic 2026) generada de forma determinística: 33 KPI × 12 meses (396 observaciones), 361 días de producción diaria (tajo → planta → recuperación → concentrado → energía/agua → costo unitario), 28 órdenes de trabajo, 8 proveedores, 16 solicitudes y 12 órdenes de compra, 5 clientes, 12 despachos y 12 ventas, 36 monitoreos ambientales, 60 registros de recursos, 16 acciones SSOMA, 132 cortes de headcount/asistencia, 12 capacitaciones, 12 hitos y 4 importaciones. Cada bloque conserva banner `synthetic_demo` y estado **«Sin datos»**.
- **Regeneración DEMO:** `python -m app.seed.regenerate_demo` regenera solo datos sintéticos; `ensure_operational_data` hace backfill idempotente en bases existentes.
- **API:** `GET /api/v1/operations/overview` y `GET /api/v1/operations/series` con permiso `operations:read` para los cuatro roles.
- **Migración:** `0006_operational_domains` crea los esquemas `commercial` y `hr` y 15 tablas nuevas sin modificar tablas previas.

## Qué incluye la Fase 1

- **Centro de Control (modo Ejecutivo):** 16 KPI ejecutivos, semáforo por estado (`En plan`, `Desviación moderada`, `Desviación crítica`, `Sin datos`), alertas priorizadas, salud por dominio, presupuesto CAPEX/OPEX, portafolio de proyectos (SPI/CPI), materiales críticos y contratos por vencer.
- **Organigrama (modo Gestión):** 11 gerencias y 164 colaboradores sintéticos en 3 niveles (gerente, jefaturas/superintendencias y equipos de apoyo), con headcount y personal activo por gerencia, búsqueda por nombre/cargo/código/área/correo, expandir/contraer, ficha con jefe directo y subordinados, enlace directo `?employee=EMP-####` y acceso desde la búsqueda global.
- **Inventario de Áreas (modo Gestión):** 13 dominios y 185 áreas jerárquicas con responsable, estado agregado, KPI, presupuesto, instalaciones, activos, materiales, contratos, proyectos, incidentes, etapas del proceso y datasets. Búsqueda global en el encabezado.
- **Gemelo Digital 3D:** escena interactiva de tajo abierto con planta concentradora; 17 instalaciones base (ampliadas a 29 en la Fase 4) con modelos procedurales, 7 capas físicas y 5 capas de insight, camiones animados, selección por clic o lista, foco de cámara, etiquetas y ficha de instalación con trazabilidad. Fallback accesible si el navegador no ofrece WebGL.
- **Cadena de Valor:** 14 etapas del proceso cobre porfídico (exploración a entrega), 39 flujos entre etapas (13 materiales, 13 financieros, 13 de información) y 8 flujos transversales. Enlaces a áreas, instalaciones y etapas.
- **Gobierno de Datos:** catálogo de 7 fuentes (6 portales públicos oficiales registrados sin ETL y 1 generador sintético), 7 datasets `synthetic_demo` con 396 observaciones trazables, clasificación y notas de calidad.
- **Cuentas y seguridad:** un `admin` gestiona usuarios desde **Usuarios** (`/users`): crea cuentas con contraseña inicial de al menos 12 caracteres, cambia roles, desactiva/reactiva cuentas (no se borran, para conservar la auditoría) y restablece contraseñas. Cualquier usuario autenticado cambia su propia contraseña desde **Mi cuenta** (`/account`). Todo cambio de contraseña invalida los tokens emitidos antes del cambio. Un administrador no puede cambiar su propio rol ni desactivarse, y siempre debe quedar al menos un `admin` activo.
- **API REST:** 38 rutas y 42 operaciones bajo `/api/v1`, respuestas tipadas con Pydantic, documentación OpenAPI (incluye `/organization/*`, `/operations/*`, `/executive/control-center`, `/digital-twin/*`, `/gerencias/*` y `/etl/*`).

## Pruebas

```bash
make test            # backend (pytest) + frontend (Vitest)
make test-backend    # 105 pruebas de API y datos
make test-frontend   # 75 pruebas de componentes, páginas y utilidades
make test-e2e        # 15 pruebas Playwright contra http://127.0.0.1:5173
```

- **Backend:** pytest usa una base dedicada `mining360_test` que se recrea en cada sesión aplicando migraciones reales y semilla. Nunca toca la base de desarrollo.
- **Frontend:** Vitest + Testing Library con API mockeada.
- **E2E:** Playwright con Chromium y SwiftShader para renderizar WebGL en headless. Requiere el stack levantado en `:5173` o `E2E_BASE_URL`; si se ejecuta con el servidor Vite local, Playwright lo inicia automáticamente. La primera vez: `cd frontend && npx playwright install chromium`.

Conteo actual: **105 pruebas backend** (pytest), **75 frontend** (Vitest) y **15 E2E** (Playwright). El CI de GitHub ejecuta en cada push backend (con servicio Redis para probar rate limiting/revocación), frontend (Vitest + build de producción), build Docker + validación de `docker-compose.prod.yml` + build y prueba de la imagen todo-en-uno de `deploy/free/Dockerfile` (sirve la SPA y responde `/livez` sin base de datos) y un job **E2E informativo** (`continue-on-error`) que levanta el stack de desarrollo y ejecuta Playwright; cuando se confirme su estabilidad en el runner pasará a bloquear el pipeline. El workflow `Publish images` publica `mining360-backend` y `mining360-frontend` en GitHub Container Registry (`ghcr.io/<propietario>`) al empujar un tag `v*` o manualmente desde Actions; el frontend se construye con `VITE_DEMO_LOGIN=false`.

## Desarrollo local (sin contenedor de frontend)

Requisitos: Python 3.12, Node 22 y PostgreSQL/PostGIS accesible en `localhost:5432` (puede ser el contenedor `db` de Compose).

```bash
# 1. Base de datos
docker compose up -d db

# 2. Backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export DATABASE_URL=postgresql+psycopg://mining360:mining360_dev@localhost:5432/mining360
alembic upgrade head
python -m app.seed.run
uvicorn app.main:app --reload --port 8010

# 3. Frontend (otra terminal)
cd frontend
npm ci
npm run dev
```

Vite escucha en `http://localhost:5173` y proxya `/api` a `http://127.0.0.1:8010`.

## Variables de entorno

| Variable | Valor por defecto (dev) | Uso |
| --- | --- | --- |
| `POSTGRES_DB` / `POSTGRES_USER` / `POSTGRES_PASSWORD` | `mining360` / `mining360` / `mining360_dev` | Contenedor PostgreSQL |
| `DATABASE_URL` | `postgresql+psycopg://mining360:mining360_dev@db:5432/mining360` | SQLAlchemy/Alembic; acepta `postgresql://…` (Neon) y lo normaliza a `postgresql+psycopg://…` |
| `JWT_SECRET` | secreto de desarrollo | Firma HS256; **cambiar en producción** |
| `JWT_EXPIRE_MINUTES` | `480` | Vigencia del token |
| `DEMO_AS_OF` | `2026-12-27` | Fecha de corte de los datos sintéticos |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Orígenes permitidos en desarrollo directo |
| `BACKEND_PORT` / `FRONTEND_PORT` | `8010` / `5173` | Puertos publicados por Compose (el contenedor frontend escucha en `:8080` sin root) |
| `RUN_MIGRATIONS` / `SEED_ON_START` | `1` / `1` | Automatización del entrypoint backend |
| `SEED_DEMO_USERS` | `1` en dev, `0` en prod | Crea las 4 cuentas demo con contraseñas públicas solo si es `1` |
| `ADMIN_EMAIL` / `ADMIN_PASSWORD` | vacío en dev, obligatorio en prod | Administrador inicial idempotente (`app.seed.admin`); contraseña ≥ 12 caracteres |
| `FORWARDED_ALLOW_IPS` | `127.0.0.1` (uvicorn) / `*` en prod | Confía en `X-Forwarded-For` solo detrás de nginx/Caddy para rate limiting por IP real |
| `VITE_DEMO_LOGIN` | `true` (build) / `false` en prod | Muestra y precarga las cuentas demo en el login |
| `STATIC_DIR` | vacío (solo API) | Directorio con la SPA compilada; en la imagen gratuita es `/app/static` y FastAPI sirve la SPA con fallback de rutas |
| `PORT` | `8000` | Puerto de uvicorn dentro del contenedor del backend; Render inyecta su propio `PORT` |

## Demo pública gratuita (Render Free + Neon Free)

Ruta pensada para publicar el proyecto en la web **sin pagar nada** (por ejemplo, para LinkedIn): un único Web Service Docker en Render sirve la SPA y la API en el mismo origen, y la base PostgreSQL/PostGIS vive en Neon (el Postgres gratuito de Render caduca a los 30 días). La imagen es `deploy/free/Dockerfile` y el blueprint es `render.yaml`.

1. Crear un proyecto gratuito en [Neon](https://console.neon.tech) (región AWS `us-east-1`/Virginia) y copiar la cadena de conexión **directa** (`postgresql://…`, sin `-pooler`).
2. En [Render](https://dashboard.render.com): **New → Blueprint**, conectar este repositorio y aplicar `render.yaml`; pegar la URL de Neon en `DATABASE_URL` cuando la pida. Render genera `JWT_SECRET` y despliega la URL pública `https://<servicio>.onrender.com`.
3. El arranque espera a Neon, aplica las 5 migraciones, ejecuta la semilla y crea las cuentas demo (`SEED_DEMO_USERS=1`). El login muestra los botones de acceso rápido porque la imagen gratuita se compila con `VITE_DEMO_LOGIN=true`.

- **Frío:** Render duerme el servicio tras 15 min sin tráfico y tarda ~1 min en despertar; se puede mantener caliente con un monitor HTTP gratuito (UptimeRobot/cron-job.org) apuntando a `/livez` o `/login`, **nunca** a `/api/v1/health` (despertaría Neon y consumiría sus 100 CU-hours/mes). El health check de Render usa `/livez`, que no consulta la base.
- **Sin Redis:** el plan gratuito no incluye Redis; el rate limiting y la revocación `jti` usan el fallback en memoria (instancia única). El cambio de contraseña sigue invalidando sesiones por la marca `pwc` guardada en la base.
- **Modo demo vs. uso real:** el blueprint usa datos y cuentas sintéticas de demostración. Para uso real: base nueva en Neon, `SEED_DEMO_USERS=0`, `ADMIN_EMAIL`/`ADMIN_PASSWORD` en Render y compilar con `--build-arg VITE_DEMO_LOGIN=false`.
- Guía paso a paso, límites de los planes gratuitos y solución de problemas: [11 · Despliegue gratuito](docs/11-despliegue-gratuito.md).

## Despliegue en producción (VPS con Docker + dominio)

```bash
cp .env.prod.example .env.prod   # completar DOMAIN, POSTGRES_PASSWORD, JWT_SECRET, ADMIN_EMAIL, ADMIN_PASSWORD
# El DNS de DOMAIN debe apuntar a la IP del servidor y los puertos 80/443 estar abiertos.
docker compose -f docker-compose.prod.yml --env-file .env.prod up -d --build
```

- En un volumen nuevo, `SEED_ON_START=1` carga los datos de referencia sintéticos y `ADMIN_*` crea el administrador (sin cuentas demo).
- Para una **demo pública** con los botones de acceso rápido: `SEED_DEMO_USERS=1` y `VITE_DEMO_LOGIN=true` en `.env.prod`.
- Caddy emite el certificado TLS automáticamente; el frontend nginx corre sin privilegios en `:8080` y añade CSP y cabeceras de seguridad a todas las respuestas.
- La sesión se renueva automáticamente: ante un 401, el frontend llama a `POST /api/v1/auth/refresh` (cookie `HttpOnly`) y reintenta la petición una vez.
- Runbook y hallazgos de la auditoría: [10 · Auditoría de despliegue web](docs/10-auditoria-despliegue-web.md).

## Estructura del repositorio

```text
.
├── docker-compose.yml        # db (PostGIS), backend (FastAPI), frontend (nginx)
├── docker-compose.prod.yml   # VPS con Caddy + nginx + Redis
├── render.yaml               # Blueprint Render Free + Neon (demo pública gratuita)
├── Makefile                  # atajos de operación y pruebas
├── .env.example
├── backend/
│   ├── app/
│   │   ├── api/v1/           # auth, users, executive, areas, organization, digital_twin, processes, governance, search…
│   │   ├── core/             # configuración y seguridad (JWT + scrypt)
│   │   ├── db/               # engine y sesión SQLAlchemy
│   │   ├── models/           # 9 módulos ORM en esquemas PostgreSQL
│   │   ├── schemas/          # contratos Pydantic
│   │   ├── seed/             # contenido y semilla idempotente
│   │   └── services/         # KPI, organización y serializadores
│   ├── migrations/           # Alembic (inicial + revisiones 0002 a 0006)
│   ├── tests/                # pytest (API, datos, RBAC y gemelo digital)
│   ├── Dockerfile
│   └── entrypoint.sh
├── deploy/
│   ├── Caddyfile             # TLS automático para VPS
│   └── free/Dockerfile       # imagen todo-en-uno SPA + API (Render/Neon)
├── frontend/
│   ├── src/
│   │   ├── pages/            # Login, Ejecutivo, Áreas, Organigrama, Datos Operativos, Gerencias, Detalle, Gemelo, Procesos, Centro de Datos, Gobernanza, Gestión, Escenarios, Usuarios, Mi cuenta, 404
│   │   ├── three/            # modelos procedurales y escena R3F
│   │   ├── components/       # layout, búsqueda, KPI, gráficos, UI
│   │   ├── hooks/ lib/ auth/ # API, formato, sesión
│   │   └── test/             # setup y fixtures
│   ├── e2e/                  # Playwright
│   ├── Dockerfile / nginx.conf
│   └── playwright.config.ts
└── docs/                     # discovery, arquitectura, datos, áreas, procesos, gobernanza, informe
```

## Documentación

- [01 · Discovery y alcance](docs/01-discovery.md)
- [02 · Arquitectura](docs/02-arquitectura.md)
- [03 · Modelo de datos](docs/03-modelo-datos.md)
- [04 · Inventario de áreas](docs/04-inventario-areas.md)
- [05 · Mapa de procesos](docs/05-mapa-procesos.md)
- [06 · Gobernanza de datos](docs/06-gobernanza-datos.md)
- [07 · Informe de Fase 1](docs/07-informe-fase-1.md)
- [08 · Informe de Fase 2](docs/08-informe-fase-2.md)
- [09 · Auditoría Final](docs/09-auditoria-final.md)
- [10 · Auditoría de despliegue web](docs/10-auditoria-despliegue-web.md)
- [11 · Despliegue gratuito (Render + Neon)](docs/11-despliegue-gratuito.md)
- [12 · Organigrama y base organizacional](docs/12-organigrama-base-organizacional.md)
- [13 · Datos operativos de 12 meses](docs/13-datos-operativos-12-meses.md)
- [14 · Centro de Control 360](docs/14-centro-control-360.md)
- [15 · Gemelo digital jerárquico de 4 niveles](docs/15-modelo-3d-jerarquico.md)
- [16 · Fase 5 — Módulos dedicados por gerencia](docs/16-fase-5-modulos-gerencia.md)
- [17 · Fase 6 — Integración 360 total](docs/17-integracion-360.md)

## Limitaciones residuales para producción real

- Los datos operativos de la semilla siguen siendo sintéticos (`synthetic_demo`) hasta ejecutar una ingesta real o integración con ERP/SCADA/GIS. La historia de 12 meses es determinística y se regenera con `python -m app.seed.regenerate_demo`.
- El gemelo digital no incluye binarios `.glb`/`.gltf`; los 12 modelos nuevos son procedurales y `model_asset_url` permite incorporar activos 3D reales sin cambiar la API.
- Rate limiting y revocación JWT usan Redis (`redis:7-alpine`) con fallback automático en memoria si `REDIS_URL` no está definido; el cliente reintenta la conexión cada 15 s si Redis no está disponible al arrancar.
- Las ingestas ETL (`POST /etl/ingest`) ya persisten las filas normalizadas en `governance.dataset_records` (migración `0003_etl_dataset_records`) y se reflejan en el conteo de registros de gobernanza; siguen sin alimentar KPIs históricos.
- Despliegue TLS/HTTPS listo vía `docker compose -f docker-compose.prod.yml --env-file .env.prod up -d --build` (Caddy + `.env.prod.example`).
- Demo pública gratuita lista vía `render.yaml` + `deploy/free/Dockerfile` + Neon Free (ver `docs/11-despliegue-gratuito.md`): sin Redis, sin réplicas, con arranque en frío de ~1 min si Render duerme, base Neon de 1 GB / 100 CU-hours al mes y datos demo que cualquier visitante con la cuenta `admin` demo puede modificar (para uso real, base nueva y modo real).
- Sincronización HTTP oficial lista vía `scripts/sync_public_sources.py --url <URL> --connector <minem_boletin_v1|oefa_monitoreo_v1> [--dry-run]` (manual; no hay descarga programada ni almacenamiento de objetos para el crudo).
- Gestión de usuarios limitada a lo descrito (no hay recuperación de contraseña por correo ni borrado físico de cuentas; un usuario desactivado conserva su historial de auditoría). El cambio de contraseña invalida los tokens previos, pero la revocación de `jti` en Redis se conserva hasta su expiración natural.
- Pendientes operativos: backups de PostgreSQL, observabilidad externa (Grafana/logs), convertir el job E2E informativo en bloqueante cuando se estabilice en CI, validar el primer tag `v*` en el workflow de publicación a GHCR, ejecutar el primer despliegue real del blueprint gratuito (requiere cuentas de Render y Neon), gestor de secretos externo y decisión final si se quiere dominio propio/VPS (ruta ya documentada en `docs/10`).
