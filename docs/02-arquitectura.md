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
| POST | `/api/v1/auth/login` | No | Login; devuelve JWT y usuario |
| GET | `/api/v1/auth/me` | Sí | Usuario autenticado |
| GET | `/api/v1/executive/overview` | Sí | Resumen ejecutivo completo |
| GET | `/api/v1/areas` | Sí | Inventario de dominios y árbol de áreas |
| GET | `/api/v1/areas/{code}` | Sí | Detalle trazable de área |
| GET | `/api/v1/digital-twin/scene` | Sí | Capas, instalaciones y cámara inicial |
| GET | `/api/v1/digital-twin/installations/{code}` | Sí | Ficha de instalación |
| GET | `/api/v1/processes/value-chain` | Sí | Etapas, flujos y transversales |
| GET | `/api/v1/governance/overview` | Sí | Fuentes, datasets y notas de política |
| GET | `/api/v1/search?q=` | Sí | Búsqueda global (mínimo 2 caracteres) |

OpenAPI disponible en `/docs`, `/redoc` y `/openapi.json`.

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
| `require_roles` como dependencia disponible | Prepara autorización por rol; en Fase 1 los endpoints exigen autenticación únicamente |
| GZip y CORS en la app | Menores respuestas JSON; CORS solo necesario en desarrollo local |

### Flujo de una petición autenticada

1. El middleware CORS/GZip procesa la petición.
2. `HTTPBearer` extrae el token; `decode_access_token` valida firma, expiración e issuer `mining360-api`.
3. Se carga el usuario desde `iam.users` y se verifica `is_active`.
4. El router consulta datos con SQLAlchemy usando `joinedload`/`selectinload` para evitar N+1.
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
│                            # Processes, Governance, NotFound
├── test/                    # setup y fixtures
└── types.ts                 # tipos de contratos API
```

### Rutas

| Ruta | Vista | Notas |
| --- | --- | --- |
| `/login` | Inicio de sesión | Cuentas demo clicables |
| `/` | Centro de Control | Resumen ejecutivo |
| `/areas` | Inventario de Áreas | 13 dominios, árbol jerárquico |
| `/areas/:code` | Detalle de área | Múltiples secciones trazables |
| `/digital-twin` | Gemelo Digital 3D | Acepta `?installation=CODIGO` |
| `/processes` | Cadena de Valor | Acepta `?stage=CODIGO` |
| `/governance` | Gobierno de Datos | Fuentes, datasets, notas |
| `*` | 404 | Dentro del layout autenticado |

### Sesión y API

- Token y usuario en `localStorage` (`mining360.token`, `mining360.user`).
- `apiRequest` añade `Authorization: Bearer`; en `401` limpia sesión y notifica mediante `onUnauthorized`.
- `AuthProvider` valida la sesión al iniciar con `/auth/me`; mientras tanto muestra estado de inicialización.
- `useApi` encapsula carga, error y recarga; las páginas muestran loading, error con reintento y estado vacío.

### Diseño visual

- Tema oscuro industrial con variables de Tailwind: naranja `#FF5500`, gris `#3B3B3B`, negro grafito y escala de grises.
- Tipografías: Inter Variable para texto y Barlow Condensed para titulares/display.
- Navegación lateral en escritorio; menú deslizante en móvil; banner de datos sintéticos reutilizable.
- Componentes base en `ui.tsx`: Panel, badges de estado, barras de progreso, estados vacío/error/carga.

### Gemelo digital 3D

- `MineScene.tsx` monta un `<Canvas>` R3F con iluminación, terreno procedural, tajo, rampa, camiones animados y 17 instalaciones.
- Cada instalación tiene `model_key` y se dibuja con un modelo procedural en `models.tsx` (sin assets externos): tajo, camión, pala eléctrica, perforadora, chancadora, concentradora, relaves, botadero, stockpile, almacén, taller, oficinas, campamento, laboratorio, subestación, planta de agua y despacho.
- Layout de la escena: tajo en `(-55, -18)` con radio 45, bancos cada 2 m y caída de pared 1.5 m; el resto de instalaciones se ubica con coordenadas `local_x/y/z`, rotación y escala.
- **Capas:** 7 físicas (`infraestructura`, `produccion`, `equipos`, `transporte`, `energia`, `agua`, `logistica`) controlan visibilidad; 5 de insight (`seguridad`, `medio_ambiente`, `costos`, `riesgos`, `proyectos`) muestran badges sobre las instalaciones.
- **Selección:** clic en el modelo o en la lista; `?installation=` abre la ficha directamente. Un `Html` unificado por instalación agrupa etiqueta, badges y ficha activa para evitar solapamientos.
- **Foco de cámara:** `cameraGoalFor` calcula posición/objetivo; la cámara interpola suavemente.
- **Resiliencia:** `SceneErrorBoundary` captura errores de render y `webglAvailable()` detecta soporte; si no hay WebGL se muestra un fallback accesible y la lista de instalaciones sigue operativa.
- **Ficha:** panel lateral con estado, KPI, activos, materiales, contratos, proyectos, incidentes y datasets; si no hay datos muestra la nota `No hay indicadores ni registros operativos... no se inventan valores.`

### Cadena de valor

- Línea de 14 etapas con selección persistida en URL (`?stage=`).
- Panel de detalle con entradas, salidas, recursos, procesos, sistemas, dependencias, riesgos, costo impulsor, enlaces a área e instalación, flujos entrantes/salientes y leyenda por tipo de flujo (`material`, `finanzas`, `informacion`).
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
- `backend/entrypoint.sh`: espera la base, aplica migraciones, ejecuta semilla (ambas configurables), crea el admin definido por `ADMIN_EMAIL`/`ADMIN_PASSWORD` si existe y arranca uvicorn con `--proxy-headers`; si `RUN_TESTS=1` ejecuta pytest y termina.
- `frontend/nginx.conf`: escucha en `:8080` sin root, fallback SPA (`try_files`), proxy `/api/` a `http://backend:8000`, gzip, caché inmutable para `/assets/` y cabeceras de seguridad repetidas en cada `location` (CSP, COOP, `Permissions-Policy`, `nosniff`, `SAMEORIGIN`, `Referrer-Policy`).
- `Makefile`: `up`, `down`, `build`, `migrate`, `seed`, `test`, `test-backend`, `test-frontend`, `test-e2e`, `build-frontend`, `dev-backend`, `dev-frontend`, `clean`.

## Estrategia de pruebas

```mermaid
flowchart LR
    PT[Playwright E2E · 8] -->|UI real| FE[Frontend en :5173]
    VT[Vitest · 49] -->|mock API| C[Componentes y páginas]
    PY[pytest · 69] -->|HTTP + DB real| A[API FastAPI]
    A --> T[(mining360_test)]
```

- **pytest:** `conftest.py` fija variables de entorno antes de importar la app, recrea `mining360_test`, aplica Alembic y semilla; usa `TestClient`. Cubre auth, ejecutivo, áreas, gemelo digital, procesos, gobernanza y búsqueda.
- **Vitest:** `jsdom`, fixtures tipados (`src/test/fixtures.ts`), mocks de `useApi`, `EChart` y escena 3D. Cubre formato, API, KPI, login, ejecutivo, gemelo digital (incluido fallback WebGL), procesos, gobernanza y rutas protegidas/404.
- **Playwright:** flujos reales contra frontend + backend (login, credenciales inválidas, áreas y detalle, gemelo 3D, cadena de valor/gobernanza, 404). En headless usa SwiftShader para WebGL. Puede apuntar al contenedor nginx con `E2E_BASE_URL`.

## Seguridad y operación

- Contraseñas almacenadas como `scrypt$N$r$p$salt$hash`; comparación en tiempo constante.
- JWT con `sub`, `role`, `iat`, `exp`, `iss=mining360-api`; algoritmo fijado en HS256 al decodificar.
- `JWT_SECRET` por defecto es solo de desarrollo; en `ENVIRONMENT=production` se rechazan secretos cortos, el valor por defecto y los placeholders `REEMPLAZAR…`. Lo mismo aplica a `ADMIN_PASSWORD`.
- Refresh token en cookie `HttpOnly` (`SameSite=Lax`, `Secure` en producción) con rotación y revocación por `jti`; el frontend renueva ante un 401 y reintenta la petición una vez.
- Rate limiting por IP real del cliente (`FORWARDED_ALLOW_IPS=*` solo en producción detrás de Caddy→nginx) con Redis (script Lua atómico) y fallback en memoria; Redis se reintenta cada 15 s si no está disponible al arrancar.
- Auditoría de accesos y acciones en `audit.events`; cabeceras de seguridad (CSP, COOP, `Permissions-Policy`, `nosniff`, `X-Frame-Options`, `Referrer-Policy`) en nginx y HSTS en Caddy.
- Pendiente: Swagger/`/docs` y `/metrics` quedan expuestos por el backend; no hay bloqueo por intentos fallidos por cuenta ni gestor de secretos externo.
