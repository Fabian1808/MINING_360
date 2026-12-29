# 02 · Arquitectura

## Visión general

```mermaid
flowchart LR
    U[Usuario] -->|HTTPS/HTTP :5173| NG[frontend · nginx]
    NG -->|estáticos| SPA[React + TypeScript + Vite build]
    NG -->|/api/* proxy| API[backend · FastAPI :8000]
    API -->|SQLAlchemy psycopg| DB[(PostgreSQL 16 + PostGIS 3.4)]
    API -->|Alembic| DB
    API -->|seed idempotente| DB
```

- **Monorepo** con dos aplicaciones: `backend/` (API) y `frontend/` (SPA).
- **Un solo origen en producción Docker:** nginx sirve la SPA y proxya `/api/` al backend; evita CORS en el navegador.
- **Desarrollo local:** Vite en `:5173` con proxy a `http://127.0.0.1:8010`; CORS explícito para orígenes locales.

## Backend

### Capas

```text
app/
├── main.py              # FastAPI, CORS, GZip, /health
├── core/
│   ├── config.py        # pydantic-settings (env + .env)
│   └── security.py      # scrypt + JWT HS256
├── api/
│   ├── deps.py          # get_current_user, require_roles, DbSession
│   └── v1/              # routers por dominio
├── schemas/             # Pydantic v2 (contratos de salida/entrada)
├── services/            # kpi_service, org_service, serializers
├── models/              # SQLAlchemy 2.0 (Mapped / mapped_column)
├── seed/                # contenido y seed_all()
└── db/                  # Base, engine, SessionLocal, get_db
```

### Endpoints

| Método | Ruta | Auth | Descripción |
| --- | --- | --- | --- |
| GET | `/` | No | Información básica y enlaces |
| GET | `/api/v1/health` | No | Health check con `SELECT 1` |
| POST | `/api/v1/auth/login` | No | Login; devuelve JWT y usuario (y cookie refresh `HttpOnly`) |
| POST | `/api/v1/auth/refresh` | Cookie | Renueva access token con la cookie de refresh (rota y revoca el `jti`) |
| POST | `/api/v1/auth/logout` | Sí | Revoca la sesión y limpia la cookie de refresh |
| GET | `/api/v1/auth/me` | Sí | Usuario autenticado y permisos de su rol |
| GET | `/api/v1/users` | `users:manage` | Lista de usuarios y catálogo de roles |
| POST | `/api/v1/users` | `users:manage` | Alta de usuario (correo único, contraseña ≥ 12 caracteres, auditoría `user.create`) |
| PATCH | `/api/v1/users/{user_id}` | `users:manage` | Cambia nombre, rol y/o `is_active` (auditoría `user.update`) |
| POST | `/api/v1/users/{user_id}/password` | `users:manage` | Restablece la contraseña de un usuario (auditoría `user.password_reset`) |
| POST | `/api/v1/users/me/password` | Sí | Cambio de contraseña propia con la contraseña actual (auditoría `user.password_changed`) |
| GET | `/api/v1/executive/overview` | `executive:read` | Resumen ejecutivo completo |
| GET | `/api/v1/areas` | `areas:read` | Inventario de dominios y árbol de áreas |
| GET | `/api/v1/areas/{code}` | `areas:read` | Detalle trazable de área |
| GET | `/api/v1/digital-twin/scene` | `digital_twin:read` | Capas, instalaciones y cámara inicial |
| GET | `/api/v1/digital-twin/installations/{code}` | `digital_twin:read` | Ficha de instalación |
| GET | `/api/v1/processes/value-chain` | `processes:read` | Etapas, flujos y transversales |
| GET | `/api/v1/governance/overview` | `governance:read` | Fuentes, datasets y notas de política |
| GET | `/api/v1/etl/overview` | `governance:read` | Resumen de calidad e historial de importaciones |
| GET | `/api/v1/etl/import-jobs` | `governance:read` | Historial de importaciones con trazabilidad |
| GET | `/api/v1/etl/adapters` | `governance:read` | Adaptadores stub documentados (Graph, SAP, GIS, CAD/BIM) |
| POST | `/api/v1/etl/validate` | `etl:manage` | Valida CSV/JSON/XLSX y devuelve reporte de calidad |
| POST | `/api/v1/etl/ingest` | `etl:manage` | Valida, persiste dataset/filas y crea `ImportJob` |
| GET | `/api/v1/search?q=` | `search:read` | Búsqueda global (mínimo 2 caracteres) |
| GET | `/api/v1/gerencias` | `gerencias:read` | Listado de los 10 módulos dedicados por gerencia |
| GET | `/api/v1/gerencias/{code}` | `gerencias:read` | Detalle del módulo de gerencia (KPIs, gráficos, tablas, áreas y datasets) |

La tabla resume las rutas principales; el total es de **38 rutas y 42 operaciones** bajo `/api/v1` (incluye escenarios, gestión/aprobaciones, ETL, auditoría y métricas internas). OpenAPI disponible en `/docs`, `/redoc` y `/openapi.json`.

### Decisiones técnicas

| Decisión | Motivo |
| --- | --- |
| FastAPI + Pydantic v2 | Contratos tipados, generación automática de OpenAPI y buen rendimiento |
| SQLAlchemy 2.0 síncrono + psycopg 3 | Simplicidad y madurez; el volumen de Fase 1 no exige async |
| PostgreSQL 16 + PostGIS en esquemas | Un solo motor relacional/espacial; schemas separan dominios y facilitan evolución |
| Alembic | Esquema versionado y reproducible; las pruebas recrean la base aplicando migraciones reales |
| Semilla idempotente | El contenedor puede reiniciarse sin duplicar entidades; `seed_all` verifica existencia |
| JWT HS256 + scrypt | Autenticación sin dependencias pesadas (se descartó passlib); hash con sal aleatoria |
| Datos sintéticos con `DEMO_AS_OF` fijo | Resultados repetibles y tests estables; la fecha de corte no depende del reloj del sistema |
| Permisos por rol en API y UI (`permissions.py`, `RequirePermission`) | RBAC real: cada endpoint exige un permiso (`require_permission`) y el rol se resuelve desde la base en cada petición; el permiso `users:manage` es exclusivo de `admin` |
| GZip y CORS en la app | Menores respuestas JSON; CORS solo necesario en desarrollo local |

### Flujo de una petición autenticada

1. El middleware CORS/GZip procesa la petición.
2. `HTTPBearer` extrae el token; `decode_access_token` valida firma, expiración e issuer `mining360-api`.
3. Se carga el usuario desde `iam.users`, se verifica `is_active` y que la marca `pwc` del token coincida con `password_changed_at` (si el usuario cambió su contraseña, los tokens anteriores dejan de ser válidos).
4. La dependencia `require_permission` comprueba el permiso exigido por el endpoint; el router consulta datos con SQLAlchemy usando `joinedload`/`selectinload` para evitar N+1.
5. Los servicios calculan estado y motivos de KPI; los esquemas Pydantic serializan la respuesta.

### Errores y estados

- `401` con `Sesión no válida o expirada.` ante token ausente/inválido/expirado.
- `404` con detalle en español para códigos de área o instalación inexistentes.
- `422` de FastAPI para validación (por ejemplo, búsqueda sin `q` o con 1 carácter).
- Frontend traduce errores de red a mensaje claro y dispara cierre de sesión global en `401`.

## Base de datos

- Imagen `postgis/postgis:16-3.4`, volumen nombrado `mining360_pgdata`.
- Schema de tablas diferente de `public` (por ejemplo, `organization`, `analytics`, `governance`).
- Migración inicial: `9ab4c0894b16_initial_modular_schema.py`.
- Detalle de tablas y relaciones en [03 · Modelo de datos](03-modelo-datos.md).

## Frontend

### Stack

React 19, TypeScript, Vite 8, React Router 7, Tailwind CSS 4, ECharts 6 (gráficos), Three.js 0.188 con React Three Fiber 9 y drei 10 (3D), lucide-react (iconos), Vitest + Testing Library (pruebas), Playwright (E2E).

### Organización

```text
src/
├── main.tsx / App.tsx       # entrada, rutas, layout protegido
├── auth/AuthContext.tsx     # sesión, login, logout, /auth/me inicial
├── lib/api.ts               # fetch tipado, token, manejo de 401
├── lib/format.ts            # números, moneda, porcentajes, fechas, estados
├── hooks/useApi.ts          # carga de datos con loading/error/reload
├── components/              # Layout, GlobalSearch, KpiCard, EChart, ui, boundary
├── three/                   # MineScene y modelos procedurales
├── pages/                   # Login, Executive, Areas, AreaDetail, DigitalTwin,
│                            # Processes, DataCenter, Governance, Scenarios, Management,
│                            # Users, Account, AccessDenied, NotFound
├── test/                    # setup y fixtures
└── types.ts                 # tipos de contratos API
```

### Rutas

| Ruta | Vista | Notas |
| --- | --- | --- |
| `/login` | Inicio de sesión | Cuentas demo clicables solo si `VITE_DEMO_LOGIN` no es `false`; muestra aviso tras cambiar contraseña |
| `/` | Centro de Control | Resumen ejecutivo (`executive:read`) |
| `/areas` | Inventario de Áreas | 13 dominios, árbol jerárquico (`areas:read`) |
| `/areas/:code` | Detalle de área | Múltiples secciones trazables (`areas:read`) |
| `/digital-twin` | Gemelo Digital 3D | Acepta `?installation=CODIGO` y `?gerencia=CODIGO` (`digital_twin:read`) |
| `/organization` | Organigrama | Acepta `?employee=CODIGO` y `?gerencia=CODIGO` (`organization:read`) |
| `/gerencias` | Gerencias | Listado de los 10 módulos por gerencia (`gerencias:read`) |
| `/gerencias/:code` | Módulo de gerencia | Detalle con KPIs, gráficos, tablas, áreas y datasets (`gerencias:read`) |
| `/processes` | Cadena de Valor | Acepta `?stage=CODIGO` (`processes:read`); enlaza a 3D, área, gerencia y organigrama |
| `/scenarios` | Escenarios | Multi-KPI aislado (`scenarios:read`) |
| `/management` | Gestión | Solicitudes, aprobaciones y conector ETL (`management:read`) |
| `/data-center` | Centro de Datos | Carga CSV/JSON/XLSX, historial, calidad y adaptadores stub (`governance:read`; carga con `etl:manage`) |
| `/governance` | Gobierno de Datos | Fuentes, datasets, notas (`governance:read`) |
| `/users` | Usuarios | Solo `admin` (`users:manage`): alta, rol, activación y reset de contraseña |
| `/account` | Mi cuenta | Cualquier usuario autenticado: datos de sesión y cambio de contraseña |
| `*` | 404 | Dentro del layout autenticado |

### Sesión y API

- Token y usuario en `localStorage` (`mining360.token`, `mining360.user`).
- `apiRequest` añade `Authorization: Bearer`; ante un `401` intenta una vez `POST /auth/refresh` (single-flight) y, si falla, limpia la sesión y notifica mediante `onUnauthorized`.
- Tras cambiar la contraseña en `/account`, la UI cierra sesión y vuelve al login con un aviso, porque el backend invalida los tokens previos.
- `AuthProvider` valida la sesión al iniciar con `/auth/me`; mientras tanto muestra estado de inicialización.
- `useApi` encapsula carga, error y recarga; las páginas muestran loading, error con reintento y estado vacío.

### Diseño visual

- Tema oscuro industrial con variables de Tailwind: naranja `#FF5500`, gris `#3B3B3B`, negro grafito y escala de grises.
- Tipografías: Inter Variable para texto y Barlow Condensed para titulares/display.
- Navegación lateral en escritorio; menú deslizante en móvil; banner de datos sintéticos reutilizable.
- Componentes base en `ui.tsx`: Panel, badges de estado, barras de progreso, estados vacío/error/carga.

### Gemelo digital 3D

- `MineScene.tsx` monta un `<Canvas>` R3F con iluminación, terreno procedural, tajo, rampa, camiones animados y 29 instalaciones jerárquicas de 4 niveles.
- Cada instalación tiene `model_key` y se dibuja con un modelo procedural en `models.tsx` (sin assets externos): tajo, camión, pala eléctrica, perforadora, chancadora, concentradora, relaves, botadero, stockpile, almacén, taller, oficinas, campamento, laboratorio, subestación, planta de agua y despacho.
- Layout de la escena: tajo en `(-55, -18)` con radio 45, bancos cada 2 m y caída de pared 1.5 m; el resto de instalaciones se ubica con coordenadas `local_x/y/z`, rotación y escala.
- **Capas:** 7 físicas (`infraestructura`, `produccion`, `equipos`, `transporte`, `energia`, `agua`, `logistica`) controlan visibilidad; 5 de insight (`seguridad`, `medio_ambiente`, `costos`, `riesgos`, `proyectos`) muestran badges sobre las instalaciones.
- **Selección:** clic en el modelo o en la lista; `?installation=` abre la ficha directamente y `?gerencia=` filtra la escena y el selector. Un `Html` unificado por instalación agrupa etiqueta, badges y ficha activa para evitar solapamientos.
- **Foco de cámara:** `cameraGoalFor` calcula posición/objetivo; la cámara interpola suavemente.
- **Resiliencia:** `SceneErrorBoundary` captura errores de render y `webglAvailable()` detecta soporte; si no hay WebGL se muestra un fallback accesible y la lista de instalaciones sigue operativa.
- **Ficha:** panel lateral con estado, KPI, activos, materiales, contratos, proyectos, incidentes y datasets; desde la Fase 6 añade responsable por cadena de áreas, titular de gerencia, último/próximo mantenimiento, stock y compras pendientes, etapas de proceso y enlaces a Organigrama, Gerencias (según `gerencias:read`), Áreas y Procesos. Si no hay datos muestra la nota `No hay indicadores ni registros operativos... no se inventan valores.`

### Cadena de valor

- Línea de 14 etapas con selección persistida en URL (`?stage=`).
- Panel de detalle con entradas, salidas, recursos, procesos, sistemas, dependencias, riesgos, costo impulsor, enlaces a área, instalación en 3D, gerencia (`gerencias:read`), organigrama e instalaciones 3D de la gerencia, flujos entrantes/salientes y leyenda por tipo de flujo (`material`, `finanzas`, `informacion`).
- Franja independiente con 8 flujos transversales.

### Rendimiento

- Build de producción con `tsc -b && vite build`.
- Bundle único superior a 500 kB (Three.js + ECharts); Vite emite advertencia de tamaño. Próxima iteración: `React.lazy` por ruta y carga diferida de la escena 3D y gráficos.

## Infraestructura Docker

| Servicio | Imagen / build | Puerto host | Healthcheck |
| --- | --- | --- | --- |
| `db` | `postgis/postgis:16-3.4` | `${POSTGRES_PORT:-5432}` | `pg_isready` |
| `backend` | `backend/Dockerfile` (Python 3.12-slim) | `${BACKEND_PORT:-8010}` → 8000 | `curl /api/v1/health` |
| `frontend` | `frontend/Dockerfile` (Node 22 build → `nginxinc/nginx-unprivileged:1.27-alpine`) | `${FRONTEND_PORT:-5173}` → 8080 | `wget /` (healthcheck de imagen) |

- `backend/Dockerfile`: ejecuta la API como usuario sin privilegios `appuser` (UID 10001).
- `backend/entrypoint.sh`: espera la base, aplica migraciones, ejecuta semilla (ambas configurables), crea el admin definido por `ADMIN_EMAIL`/`ADMIN_PASSWORD` si existe y arranca uvicorn en `${PORT:-8000}` con `--proxy-headers --forwarded-allow-ips="${FORWARDED_ALLOW_IPS:-127.0.0.1}"`; si `RUN_TESTS=1` ejecuta pytest y termina.
- `frontend/nginx.conf`: escucha en `:8080` sin root, fallback SPA (`try_files`), proxy `/api/` a `http://backend:8000`, gzip, caché inmutable para `/assets/` y cabeceras de seguridad repetidas en cada `location` (CSP, COOP, `Permissions-Policy`, `nosniff`, `SAMEORIGIN`, `Referrer-Policy`).
- **Despliegue gratuito (Render Free + Neon Free):** `deploy/free/Dockerfile` construye la SPA con Node 22 y la copia en `/app/static` de la imagen Python (`STATIC_DIR=/app/static`); FastAPI sirve la SPA con `mount_spa` (fallback a `index.html`, `/assets` con caché inmutable, CSP y 404 JSON para `/api/*` desconocido) y la API en el mismo origen. `render.yaml` define el Web Service `plan: free`, `healthCheckPath: /livez` (sonda sin consulta a la BD para no despertar Neon) y `DATABASE_URL` de Neon como variable manual. El engine SQLAlchemy normaliza `postgresql://…` a `postgresql+psycopg://…`, usa `pool_recycle=300` y `prepare_threshold=None` (compatible con el pooler de Neon). Guía: `docs/11-despliegue-gratuito.md`.
- `Makefile`: `up`, `down`, `build`, `migrate`, `seed`, `test`, `test-backend`, `test-frontend`, `test-e2e`, `build-frontend`, `dev-backend`, `dev-frontend`, `clean`.

## Estrategia de pruebas

```mermaid
flowchart LR
    PT[Playwright E2E · 14] -->|UI real| FE[Frontend en :5173]
    VT[Vitest · 72] -->|mock API| C[Componentes y páginas]
    PY[pytest · 102] -->|HTTP + DB real| A[API FastAPI]
    A --> T[(mining360_test)]
```

- **pytest:** `conftest.py` fija variables de entorno antes de importar la app, recrea `mining360_test`, aplica Alembic y semilla; usa `TestClient`. Cubre auth (incluido bootstrap de admin), usuarios y contraseñas, ejecutivo, áreas, gemelo digital (incluida la integración 360), procesos, gobernanza, escenarios, gestión, ETL (incluido Centro de Datos), búsqueda, gerencias y despliegue gratuito (`test_free_deploy.py`: URL de Neon y SPA servida por FastAPI).
- **Vitest:** `jsdom`, fixtures tipados (`src/test/fixtures.ts`), mocks de `useApi`, `EChart` y escena 3D. Cubre formato, API, KPI, login, ejecutivo, áreas, organigrama (incluido `?gerencia=`), datos operativos, centro de control 360, gerencias, gemelo digital (integrado con responsable, mantenimiento, stock/compras, procesos y fallback WebGL), procesos, gobernanza, gestión, usuarios, mi cuenta y rutas protegidas/404.
- **Playwright:** flujos reales contra frontend + backend (login, credenciales inválidas, áreas y detalle, gemelo 3D e integración 360, cadena de valor/gobernanza, gerencias, 404). En headless usa SwiftShader para WebGL. Puede apuntar al contenedor nginx con `E2E_BASE_URL`.

## Seguridad y operación

- Contraseñas almacenadas como `scrypt$N$r$p$salt$hash`; comparación en tiempo constante.
- JWT con `sub`, `role`, `iat`, `exp`, `iss=mining360-api`; algoritmo fijado en HS256 al decodificar.
- `JWT_SECRET` por defecto es solo de desarrollo; en `ENVIRONMENT=production` se rechazan secretos cortos, el valor por defecto y los placeholders `REEMPLAZAR…`. Lo mismo aplica a `ADMIN_PASSWORD`.
- Refresh token en cookie `HttpOnly` (`SameSite=Lax`, `Secure` en producción) con rotación y revocación por `jti`; el frontend renueva ante un 401 y reintenta la petición una vez.
- Rate limiting por IP real del cliente (`FORWARDED_ALLOW_IPS=*` solo en producción detrás de Caddy→nginx o del proxy de Render) con Redis (script Lua atómico) y fallback en memoria; Redis se reintenta cada 15 s si no está disponible al arrancar. En la imagen gratuita (sin Redis) el fallback en memoria es el modo normal de una única instancia.
- Endpoints de sistema: `/livez` (sonda de vida sin base de datos, usada por Render y disponible para keep-alive), `/api/v1/health` (comprueba base y Redis), `/metrics` y `/` (JSON de la API o `index.html` si `STATIC_DIR` está configurado).
- Auditoría de accesos y acciones en `audit.events` (`auth.login`, `user.create`, `user.update`, `user.password_changed`, `user.password_reset`, entre otras; nunca se guardan contraseñas ni hashes); cabeceras de seguridad (CSP, COOP, `Permissions-Policy`, `nosniff`, `X-Frame-Options`, `Referrer-Policy`) en nginx y HSTS en Caddy.
- Gestión de usuarios: solo `admin` (`users:manage`). Las cuentas se desactivan en lugar de borrarse; un administrador no puede cambiar su propio rol ni desactivarse y debe quedar al menos un `admin` activo. Todo cambio o restablecimiento de contraseña actualiza `password_changed_at` (migración `0004_user_password_changed_at`) e invalida access y refresh tokens emitidos antes.
- Pendiente: Swagger/`/docs` y `/metrics` quedan expuestos por el backend; no hay bloqueo por intentos fallidos por cuenta ni gestor de secretos externo.
