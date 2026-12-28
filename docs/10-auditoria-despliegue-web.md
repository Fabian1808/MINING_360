# 10 · Auditoría de despliegue web y pendientes reales

**Proyecto:** MINING 360
**Commit auditado:** `73c1481` (main)
**Fecha:** 2026-12-28
**Alcance:** revisión estática de backend, frontend, Docker/Compose, nginx, Caddy, CI y documentación. No había Docker ni Node en la máquina de auditoría; el último run de CI en GitHub (`52141810386`) está en verde (backend, frontend, `docker compose build`).

---

## 1. Resumen ejecutivo

El producto está **funcionalmente muy completo para una demo** y el CI pasa. Pero **tal como está, un despliegue de producción con `docker-compose.prod.yml` sobre una base de datos nueva no permite iniciar sesión**, y si se activa la semilla, las credenciales de administrador son públicas (están en el README y en la pantalla de login). Además hay tres defectos de integración que solo aparecen detrás del proxy de producción: la sesión no se renueva, el rate limiting agrupa a todos los usuarios en una sola IP y las cabeceras de seguridad de nginx no se aplican al HTML/estáticos.

Nada de esto es un rediseño: son correcciones concretas y acotadas. La lista priorizada está en la sección 3 y el plan de despliegue en la sección 4.

---

## 2. Hallazgos

### P0 — Bloquean "ponerlo en la web"

#### P0-1 · Base de datos de producción vacía y sin usuarios: login imposible
- **Evidencia:** `docker-compose.prod.yml:66-67` define `RUN_MIGRATIONS: "1"` y `SEED_ON_START: "0"`. Las migraciones (`backend/migrations/versions/*.py`) solo contienen DDL (`CREATE EXTENSION/SCHEMA`, tablas). La única creación de usuarios, dominios, áreas, KPIs, instalaciones y del dataset `SRC-DEMO` está en `backend/app/seed/run.py` (`seed_all`, líneas 99-381), que el entrypoint solo ejecuta si `SEED_ON_START=1` (`backend/entrypoint.sh:28-31`).
- **Impacto:** en un volumen `mining360_pgdata` nuevo, la API arranca "healthy" pero `auth/login` devuelve 401 para todos, no hay catálogo, y aprobar un escenario no puede materializar `DS-SIM-*` porque falta `SRC-DEMO` (`scenarios.py:288`).
- **Corrección (elegir una):**
  1. Mínima: `SEED_ON_START: "1"` en `docker-compose.prod.yml` (la semilla es idempotente, no duplica). Suficiente para una demo pública.
  2. Recomendada: separar "datos de referencia + admin" (siempre) de "usuarios demo sintéticos" (solo si `SEED_DEMO_USERS=1`), y arrancar el admin desde `ADMIN_EMAIL` / `ADMIN_PASSWORD`.

#### P0-2 · Credenciales de administrador públicas si se siembra la demo
- **Evidencia:** `backend/app/seed/run.py:62-67` hardcodea `admin@mining360.demo / Mining360!Admin`; `README.md:60-65` las publica; `frontend/src/pages/LoginPage.tsx:9-14,20-21` las muestra, las precarga y las completa con un clic.
- **Impacto:** cualquiera que abra la URL entra como `admin` (acceso total: ETL, aprobaciones, auditoría). Para una demo de portafolio puede ser aceptable, pero debe ser una decisión explícita y no un descuido; para cualquier uso real es inaceptable.
- **Corrección:** en producción crear solo un admin desde variables de entorno, no sembrar usuarios demo y no precargar credenciales en el login cuando `VITE_DEMO_LOGIN` no esté activo. Para demo pública: mantener el acceso demo, pero documentarlo como "entorno de demostración, datos sintéticos" y no reutilizar esas contraseñas en otro sitio.

#### P0-3 · No existe destino ni automatización de despliegue
- **Evidencia:** no hay `deploy` job, ni push a registro de imágenes, ni `render.yaml`/`fly.toml`/`vercel.json`, ni workflow de despliegue. `.github/workflows/ci.yml:58-63` solo ejecuta `docker compose build`. `docker-compose.prod.yml` exige un host con Docker, IP pública, puertos 80/443 libres y un dominio con DNS apuntando para que Caddy emita el certificado.
- **Impacto:** el repo está listo para un VPS, pero "subirlo a la web" hoy es 100 % manual.
- **Nota:** GitHub Pages **no** sirve: la app necesita FastAPI + PostgreSQL/PostGIS + Redis y proxy `/api`.
- **Corrección:** elegir destino (sección 4), documentar el runbook (DNS, `.env.prod`, `docker compose -f docker-compose.prod.yml --env-file .env.prod up -d --build`, verificación) y, si es VPS, añadir job de despliegue por SSH o registry (GHCR).

#### P0-4 · Sin gestión de usuarios ni cambio de contraseña (si deja de ser demo)
- **Evidencia:** `backend/app/api/v1/router.py` solo expone `auth` (`login`/`refresh`/`logout`/`me`), no hay registro, recuperación ni CRUD de usuarios. `User` solo se crea en la semilla.
- **Impacto:** fuera del modo demo no se puede dar de alta a un usuario real ni rotar contraseñas sin tocar la base de datos.
- **Corrección:** mínimo un script/CLI `create-admin` o endpoint admin de usuarios con `require_permission`; idealmente cambio de contraseña y flujo de invitación.

---

### P1 — Defectos de integración que aparecen en producción

#### P1-1 · El refresh token existe en backend pero el frontend nunca lo usa
- **Evidencia:** `frontend/src/lib/api.ts:104-107`: ante un 401 hace `clearSession()` y notifica; no hay ninguna llamada a `/auth/refresh` en `frontend/src` (grep vacío). `AuthContext.tsx:46-70`: al arrancar llama `/auth/me` y si falla borra la sesión. El backend sí implementa rotación en `auth.py:112-146` y hay tests solo de backend (`tests/test_security_observability.py:39-44`).
- **Impacto:** en producción `JWT_EXPIRE_MINUTES=60` (`docker-compose.prod.yml:59`): a la hora la sesión se cae aunque la cookie `HttpOnly` siga vigente 7 días; recargar con el access token vencido también expulsa al usuario.
- **Corrección:** en `apiRequest`, ante 401 en petición autenticada y que no sea `/auth/login`, hacer un único `POST /auth/refresh` (con `credentials: 'same-origin'`, compartiendo la promesa entre peticiones concurrentes), guardar el nuevo `access_token` y reintentar una vez; si falla, limpiar sesión. En el arranque de `AuthContext`, intentar refresh antes de descartar la sesión. Añadir test Vitest del reintento.

#### P1-2 · El rate limiting de producción agrupa a todos los usuarios bajo la IP de nginx
- **Evidencia:** `backend/entrypoint.sh:40` lanza `uvicorn ... --proxy-headers` sin `--forwarded-allow-ips`. El valor por defecto de uvicorn es `127.0.0.1` (verificado con uvicorn 0.32: `forwarded_allow_ips='127.0.0.1'`). nginx llega desde la IP del contenedor `frontend`, que no es de confianza, así que uvicorn ignora `X-Forwarded-For`/`X-Real-IP`. Tanto el middleware global (`backend/app/main.py:46-51`) como el de auth (`backend/app/api/v1/auth.py:65-70`) usan `request.client.host`.
- **Impacto:** en producción todos los clientes comparten el bucket `api:<ip nginx>` (180 req/min en total) y `auth:*:<ip nginx>` (10 intentos/min en total). Un usuario activo puede bloquear el login de todos; un atacante no queda aislado. Detrás hay además Caddy, así que la cadena es cliente → Caddy → nginx → uvicorn.
- **Corrección:** en el compose de producción pasar `FORWARDED_ALLOW_IPS=*` (o `--forwarded-allow-ips=*`) al backend; es seguro porque el backend no publica puertos en prod y solo es alcanzable desde nginx/Caddy. Mantener el default restrictivo en desarrollo, donde `:8010` sí está publicado. Verificar que Caddy reemplaza (no reenvía) un `X-Forwarded-For` del cliente; si no, configurar `trusted_proxies` en Caddy o hacer que nginx fije `X-Forwarded-For $remote_addr` en lugar de `$proxy_add_x_forwarded_for` para que no se pueda falsificar la IP por la izquierda.

#### P1-3 · Las cabeceras de seguridad de nginx no llegan al HTML de la SPA ni a `/assets/`
- **Evidencia:** `frontend/nginx.conf:16-21` declara CSP, `X-Frame-Options`, `nosniff`, `Referrer-Policy`, `Permissions-Policy` y COOP a nivel `server`. Pero `location /assets/` (línea 42) y `location /` (línea 48) tienen su propio `add_header Cache-Control`; en nginx, si un bloque `location` define cualquier `add_header`, **no hereda ninguno** del nivel superior.
- **Impacto:** la respuesta de `index.html` y todos los assets salen sin CSP, sin `Permissions-Policy` y sin COOP. Caddy añade HSTS, `nosniff`, `X-Frame-Options` y `Referrer-Policy` (`deploy/Caddyfile:4-9`), pero no los tres primeros. La CSP que documenta `docs/09` no está protegiendo la SPA.
- **Corrección:** mover las cabeceras de seguridad a un `include` (p. ej. `deploy/security-headers.conf`) repetido en `location /api/`, `location /assets/` y `location /`. Alternativa: dejar solo las cabeceras de seguridad en nginx y las de caché en otro sitio, o definirlas todas en Caddy. Verificar con `curl -I https://<dominio>/` y `curl -I https://<dominio>/assets/<archivo>.js`.

#### P1-4 · La ingesta ETL valida pero no persiste los datos (docs/09 lo da por "Completo")
- **Evidencia:** `backend/app/api/v1/etl.py:79-150`: valida, crea el registro en `governance.datasets`, cambia `source.connector_status` y audita; `report.normalized_rows` no se guarda en ninguna tabla ni archivo. Solo queda el checksum truncado dentro de `quality_note` y completo en `audit.events.details`. No existe modelo de observaciones ETL.
- **Impacto:** un dataset ingerido aparece en gobernanza con `observation_count = 0` y no alimenta ningún KPI ni serie. La sincronización HTTP (`scripts/sync_public_sources.py`) también es manual; no hay descarga programada, ni almacenamiento de objetos para el crudo, y 4 de las 6 fuentes oficiales no tienen conector (INGEMMET, PNDA, INEI, SENACE).
- **Corrección:** crear tabla de observaciones ETL (`schema etl` o reutilizar `KpiObservation` cuando aplique), persistir filas normalizadas y el payload crudo (objeto/almacenamiento o columna comprimida), y exponer el conteo en gobernanza. Si el alcance es solo demo, corregir `docs/09` para no declararlo completo.

#### P1-5 · El cliente Redis no reintenta tras un fallo inicial
- **Evidencia:** `backend/app/core/redis_store.py:21-40`: `_initialized = True` se fija antes del `ping()`; si falla, `_client = None` queda cacheado para siempre (solo `reset_redis_client()` lo limpia).
- **Impacto:** si Redis no está listo en el primer request, la instancia se queda en rate limiting/revocación en memoria indefinidamente: `/health` reporta `redis: unavailable` para siempre, la revocación JWT no se comparte y con réplicas el rate limiting deja de ser global. En prod Compose espera a `redis` healthy, pero un blip de arranque deja el proceso degradado.
- **Corrección:** no marcar inicializado en fallo, o reintentar con backoff y recargar el cliente periódicamente. El `INCR` + `EXPIRE` del limitador (`rate_limit.py:24-26`) tampoco es atómico; usar un script Lua o `SET NX`/`EXPIRE` para evitar claves sin TTL.

#### P1-6 · Imágenes Docker ejecutadas como root y sin límites de recursos
- **Evidencia:** `backend/Dockerfile` no define `USER`; `frontend/Dockerfile` usa `nginx:1.27-alpine` (master como root). `docker-compose.prod.yml` no fija `mem_limit`/`cpus`, `read_only` ni `security_opt`.
- **Corrección:** usuario no root en backend, imagen `nginxinc/nginx-unprivileged` (o `USER nginx` con puerto 8080) en frontend, límites básicos de CPU/memoria en prod.

---

### P2 — Higiene, documentación y operación

| # | Hallazgo | Evidencia | Acción |
| --- | --- | --- | --- |
| P2-1 | README desactualizado: dice que "no existen restricciones por rol" y cifras de tests antiguas (50/40/6) | `README.md:67`, `README.md:91` vs RBAC en `core/permissions.py` y `docs/09:35-38` (67/47/8) | Actualizar README |
| P2-2 | `docs/09` afirma que se actualizaron los textos de "Fase 7", pero siguen en `seed/run.py` (se guardan en BD y se muestran en Gobernanza) y en `fixtures.ts` | `backend/app/seed/run.py:70-77`, `frontend/src/test/fixtures.ts:444,456` | Actualizar notas de fuentes (MINEM/OEFA ya tienen conector) o cambiar la afirmación del informe |
| P2-3 | CI sin E2E, sin lint, sin escaneo de dependencias, sin push de imágenes ni smoke test de `docker-compose.prod.yml`; la ruta Redis no se prueba | `.github/workflows/ci.yml` | Añadir job E2E con stack, `pip-audit`/`npm audit`, servicio Redis en tests, job de build+push a GHCR |
| P2-4 | `/metrics` es en memoria por proceso y no es alcanzable desde fuera (nginx solo proxya `/api/`); sin Grafana, agregación de logs, alertas ni backups de PostgreSQL | `backend/app/main.py:77-82`, `frontend/nginx.conf:27-36`, `docker-compose.prod.yml` | No exponer `/metrics` en público; añadir sidecar/exportador o scrape interno, backup programado con `pg_dump` y prueba de restauración, logs JSON a un colector |
| P2-5 | Secretos solo en `.env.prod`; sin gestor externo. `deploy/Caddyfile` sin healthcheck ni logs configurados | `docker-compose.prod.yml:58`, `deploy/Caddyfile` | Documentar rotación de `JWT_SECRET`, `POSTGRES_PASSWORD`; valorar Docker secrets / gestor del proveedor |
| P2-6 | `backend/requirements.txt` con rangos sin lockfile; bases de imagen sin digest | `backend/requirements.txt`, Dockerfiles | Congelar versiones (`pip-compile`) para builds reproducibles |
| P2-7 | Semilla `DEMO_USERS` y `PASSWORD_HASHES` se calculan al importar el módulo (scrypt ×4 en cada import) | `backend/app/seed/run.py:68` | Calcular hashes solo dentro de `seed_all`/bootstrap de usuarios |
| P2-8 | `docs/01` a `docs/07` siguen describiendo limitaciones de Fase 1 (sin RBAC, sin HTTPS, sin conectores) | `docs/07-informe-fase-1.md:87-97` | Marcar como documentos históricos o añadir nota "superado por Fase 2" |

---

## 3. Orden recomendado para "ponerlo en la web"

### Bloque 1 — Corregir antes de exponer (1-2 h de cambios + pruebas)
1. P0-1: habilitar semilla en el primer despliegue **o** bootstrap de admin + datos de referencia.
2. P0-2: decidir modo (demo pública con login demo explícito vs. producción con admin por variables de entorno). Para demo: mantener credenciales demo, no reutilizarlas y etiquetar el entorno como demostración.
3. P1-2: `FORWARDED_ALLOW_IPS=*` en backend de producción y comprobar el `X-Forwarded-For` real.
4. P1-3: cabeceras de seguridad en todos los `location` de nginx; verificar con `curl -I`.
5. P1-1: reintento con `/auth/refresh` en `api.ts` + test.
6. P1-5 y P1-6: reintento Redis, usuario no root y límites.

### Bloque 2 — Desplegar
7. P0-3: elegir destino (sección 4), crear `.env.prod` real con `DOMAIN`, contraseñas fuertes y `JWT_SECRET` aleatorio ≥32 caracteres (`openssl rand -hex 32`).
8. DNS del dominio → IP del servidor; abrir 80/443; `docker compose -f docker-compose.prod.yml --env-file .env.prod up -d --build`.
9. Verificar: `/api/v1/health` (db ok, redis ok), login, `curl -I` de cabeceras, flujo de refresh tras expirar token, rate limiting con dos IPs distintas.

### Bloque 3 — Completar pendientes de producto (post-despliegue)
10. P1-4: persistencia real de ingestas ETL, descarga programada y conectores restantes.
11. P0-4: gestión de usuarios / cambio de contraseña.
12. P2-3/P2-4: E2E y escaneo en CI, backups, observabilidad externa, deploy continuo.

---

## 4. Opciones de hosting

| Opción | Encaje | Notas |
| --- | --- | --- |
| **VPS con Docker + dominio** (Hetzner, DigitalOcean, OVH, etc.) | Directo: `docker-compose.prod.yml` + Caddy ya está escrito | Requiere IP pública, DNS y puertos 80/443. Es la ruta con menos cambios. |
| **PaaS tipo Render/Railway/Fly.io** | Adaptado para demo gratuita: `render.yaml` + `deploy/free/Dockerfile` (imagen todo-en-uno) + Neon Free | Un solo Web Service Docker sirve SPA y API en el mismo origen; Neon aporta PostgreSQL/PostGIS gratuito sin caducidad; sin Redis (fallback en memoria). Guía: [11 · Despliegue gratuito](11-despliegue-gratuito.md). El `docker-compose.prod.yml` sigue siendo para VPS. |
| **Solo frontend estático** | No suficiente | Sin backend no hay login ni datos; requeriría mock, que pierde el valor del proyecto. |

---

## 5. Verificación realizada

- `python -m compileall backend/app scripts`: OK.
- Revisión de `docker-compose.yml`, `docker-compose.prod.yml`, `backend/Dockerfile`, `frontend/Dockerfile`, `entrypoint.sh`, `nginx.conf`, `Caddyfile`, `ci.yml`.
- Revisión de `main.py`, `config.py`, `security.py`, `rate_limit.py`, `redis_store.py`, `permissions.py`, `auth.py`, `deps.py`, `scenarios.py`, `management.py`, `etl.py`, `governance.py` y `observability.py`.
- Revisión de `api.ts`, `AuthContext.tsx`, `LoginPage.tsx`, `vite.config.ts`.
- CI de GitHub: último run `52141810386` en `main` con conclusión `success`.
- No ejecutado localmente: pytest, Vitest, Playwright ni Docker (no hay Docker ni Node en esta máquina; el entorno Python es 3.13 y faltan `psycopg`, `geoalchemy2`, `redis`).

---

## 6. Estado de correcciones aplicadas (2026-12-28)

Cambios aplicados en código y validados por el CI de GitHub (run `52311282785` sobre `16bcf87`: backend, frontend y docker en verde). En la máquina local no había Docker ni Node.

| Hallazgo | Estado | Cambio aplicado |
| --- | --- | --- |
| P0-1 · BD de producción sin usuarios | Corregido | `docker-compose.prod.yml` activa `SEED_ON_START=1` por defecto (semilla idempotente) y `backend/app/seed/admin.py` crea el administrador de `ADMIN_EMAIL`/`ADMIN_PASSWORD` en cada arranque si no existe (también con `SEED_ON_START=0`). |
| P0-2 · Credenciales demo públicas | Corregido | `SEED_DEMO_USERS=0` por defecto en producción (solo crea las 4 cuentas demo si es `1`); `VITE_DEMO_LOGIN=false` en el build de producción oculta y deja de precargar las cuentas demo en `LoginPage`; `.env.prod.example` documenta ambos modos. |
| P0-3 · Sin destino/automatización de despliegue | Corregido (demo gratuita) | Runbook VPS + `.env.prod.example` y publicación de imágenes en GHCR (`publish.yml`, tags `v*`/manual). Además, ruta gratuita lista para usar: `render.yaml` (Render Web Service `plan: free`, auto-deploy en push a `main`, `JWT_SECRET` generado por Render, health check `/livez`) + `deploy/free/Dockerfile` (SPA + API en un solo origen) + Neon Free como `DATABASE_URL`; pasos en `docs/11-despliegue-gratuito.md`. Pendiente: ejecutar el primer despliegue real con las cuentas del propietario y, si se quiere dominio propio, decidir VPS. |
| P0-4 · Sin gestión de usuarios | Corregido | API `/api/v1/users` (permiso `users:manage`, solo `admin`): listar, crear (contraseña ≥ 12 caracteres, correo único → 409), editar nombre/rol/`is_active`, restablecer contraseña y cambio propio (`POST /users/me/password` con la contraseña actual); auditoría `user.*`. Protecciones: un admin no puede cambiar su propio rol ni desactivarse y debe quedar al menos un `admin` activo; las cuentas se desactivan, no se borran. UI `/users` (admin) y `/account` (mi cuenta, accesible desde el footer del sidebar). Migración `0004_user_password_changed_at` + claim `pwc`: todo cambio/restablecimiento de contraseña invalida access y refresh tokens previos. Limitaciones: sin recuperación por correo ni borrado físico; el `jti` revocado en Redis expira por TTL. |
| P1-1 · Frontend no usa `/auth/refresh` | Corregido | `frontend/src/lib/api.ts` hace `POST /auth/refresh` single-flight con credenciales same-origin y reintenta la petición una sola vez ante 401; `AuthContext` conserva el token renovado; tests Vitest nuevos en `api.test.ts`. |
| P1-2 · Rate limiting con IP de nginx | Corregido | `FORWARDED_ALLOW_IPS=*` en el backend de `docker-compose.prod.yml` (el backend no publica puertos); cadena Caddy → nginx → uvicorn conserva la IP real del cliente. |
| P1-3 · Cabeceras de seguridad ausentes en SPA/assets | Corregido | CSP, COOP, `Permissions-Policy`, `nosniff`, `X-Frame-Options` y `Referrer-Policy` repetidas en `location /`, `/assets/` y `/api/` de `frontend/nginx.conf`; `proxy_hide_header` evita duplicados de la API. |
| P1-4 · ETL valida pero no persiste filas | Corregido (base) | Nuevo modelo `DatasetRecord` + migración `0003_etl_dataset_records` (`governance.dataset_records`); `POST /etl/ingest` persiste las filas normalizadas y devuelve `records_persisted`; gobernanza suma el conteo; test de integración ampliado. Sigue sin alimentar KPIs ni descarga programada. |
| P1-5 · Redis no reintenta / `INCR`+`EXPIRE` no atómicos | Corregido | `redis_store.py` no marca inicializado hasta que `ping()` tiene éxito y reintenta cada 15 s; `rate_limit.py` usa un script Lua atómico (`INCR` + `EXPIRE` + `TTL`). |
| P1-6 · Contenedores root y sin límites | Corregido | Backend con usuario `appuser` (UID 10001); frontend con `nginxinc/nginx-unprivileged:1.27-alpine` escuchando en `:8080` (host `5173` sin cambios); `mem_limit`/`cpus` en todos los servicios de producción. |
| P2-1 / P2-2 / P2-7 / P2-8 · README, textos “Fase 7” y docs | Corregido | README actualizado (RBAC, cifras, variables, despliegue); notas de fuentes en `seed/run.py` y fixtures actualizadas; hashes scrypt calculados solo al sembrar; `docs/02`, `03`, `06`, `07` y `09` alineados. |
| P2-3 · CI sin Redis, auditoría ni validación de prod | Parcial | CI añade servicio Redis en backend, `pip-audit` y `npm audit` informativos (`continue-on-error`), `docker compose -f docker-compose.prod.yml config -q`, build de `deploy/free/Dockerfile` con prueba de la SPA embebida (`/`, ruta profunda, `/livez` y 404 en `/api/*` desconocido), job `e2e` informativo (`continue-on-error`, stack dev + Playwright Chromium con artefacto de resultados) y workflow `publish.yml` a GHCR en tags `v*`/manual (`VITE_DEMO_LOGIN=false` en frontend). El deploy continuo queda cubierto para la demo gratuita por el auto-deploy de Render al hacer push a `main`. Pendiente: validar el job E2E en el runner y convertirlo en bloqueante, probar el primer tag `v*` y el primer despliegue real en Render. |
| P2-4 / P2-5 / P2-6 · Observabilidad, secretos y lockfile | Pendiente | `/metrics` sigue interno por proceso; sin backups, colector de logs, gestor de secretos ni lockfile de dependencias. |
| P1-4 (resto) / P2-3 (resto) | Pendiente | Conectores INGEMMET/PNDA/INEI/SENACE, KPIs desde datos reales y, si se quiere dominio propio, decidir VPS (la demo gratuita ya tiene ruta y auto-deploy). |

### Verificación estática tras los cambios

- `python -m compileall backend/app backend/tests backend/migrations scripts`: OK.
- `alembic upgrade head --sql` (modo offline): OK; genera la cadena `9ab4c0894b16 → 0002_scenarios_approvals → 0003_etl_dataset_records → 0004_user_password_changed_at` con `CREATE TABLE governance.dataset_records`, su índice y `ALTER TABLE iam.users ADD COLUMN password_changed_at TIMESTAMPTZ`.
- Importación real de `app.models` (mappers configurados, FK de `DatasetRecord` y `User.password_changed_at`) y `app.main` (rutas `/api/v1/users`, `/api/v1/users/me/password`, `/api/v1/users/{user_id}` y `/api/v1/users/{user_id}/password`): OK usando dependencias instaladas en un directorio temporal; OpenAPI se genera sin errores.
- Esquemas Pydantic de usuarios validados con casos positivos y negativos (correo normalizado, nombre limpio, rol inválido, contraseña corta o solo espacios, cuerpo vacío en `PATCH`): OK. Claims `pwc` (`password_stamp`/`password_stamp_matches`) probados unitariamente.
- `Settings` (pydantic-settings): rechazo de `JWT_SECRET` corto/por defecto/placeholder y `ADMIN_PASSWORD` corto/placeholder en `production`; lectura de `SEED_DEMO_USERS=0/1`: OK.
- `redis_store`: fallo inicial, enfriamiento de 15 s y reintento con `ping()` verificado con un módulo `redis` simulado; `SlidingWindowRateLimiter` en memoria: OK.
- `yaml.safe_load` de `.github/workflows/ci.yml` (jobs `backend`, `frontend`, `docker`, `e2e`), `.github/workflows/publish.yml` (job `publish` con matriz backend/frontend), `docker-compose.yml` y `docker-compose.prod.yml`: OK.
- Revisión por inspección de `frontend/nginx.conf`, `deploy/Caddyfile`, `frontend/Dockerfile`, `backend/Dockerfile` y de los cambios TypeScript (`api.ts`, `AuthContext.tsx`, `LoginPage.tsx`, `permissions.ts`, `UsersPage.tsx`, `AccountPage.tsx`, `Layout.tsx` y tests).
- El CI de GitHub valida en ejecución `pytest` (con Redis), `vitest`, `tsc -b && vite build`, `docker compose build`, `docker compose -f docker-compose.prod.yml --env-file .env.prod.example config -q` y el job E2E informativo.
- No ejecutado localmente: `pytest` completo (requiere PostgreSQL/PostGIS), `vitest`, `tsc`, `playwright` ni `docker compose` (sin Docker/Node en la máquina).
- **Validación en CI (GitHub Actions):**
  - Run `52311282785` y `52311726208` sobre `16bcf87` / `e1a4e1a`: jobs `backend` (pytest con PostgreSQL/PostGIS + Redis), `frontend` (Vitest + `tsc -b && vite build`) y `docker` (`docker compose build` + `docker compose -f docker-compose.prod.yml --env-file .env.prod.example config -q`) con conclusión `success`.
  - Run `52315041821` sobre `63d48da` (gestión de usuarios, migración `0004`, job E2E y `publish.yml`): los cuatro jobs `backend`, `frontend`, `docker` y `e2e` en `success`; el job `e2e` levantó el stack de desarrollo con `docker compose up -d --build --wait`, ejecutó las 8 pruebas Playwright contra `http://127.0.0.1:5173` y desmontó el stack. El workflow `publish.yml` no se disparó en este push (solo se activa con tags `v*` o `workflow_dispatch`), por lo que su primera ejecución real queda pendiente de un tag.
  - Run `52315958001` sobre `b67e08a` (solo documentación): los cuatro jobs `backend`, `frontend`, `docker` y `e2e` en `success` (segunda pasada consecutiva del E2E).

---

## 7. Ruta gratuita para demo pública (Render Free + Neon Free, 2026-12-28)

Se añadió una ruta de despliegue sin coste para publicar la demo en LinkedIn o un portfolio, independiente de la decisión VPS/PaaS:

- **Aplicación:** `deploy/free/Dockerfile` (imagen todo-en-uno: Node 22 compila la SPA, Python 3.12 sirve FastAPI + uvicorn). Con `STATIC_DIR=/app/static`, `app.main.mount_spa` sirve `index.html` en `/` y rutas profundas, assets con caché inmutable, CSP y cabeceras de seguridad, y devuelve 404 JSON para `/api/*` desconocido sin tapar la API ni `/docs`. `render.yaml` define el Web Service `plan: free` (región `virginia`, auto-deploy en push a `main`, `healthCheckPath: /livez`, `JWT_SECRET` generado por Render, `COOKIE_SECURE=true`, `ENVIRONMENT=production`, semilla y cuentas demo activas para la demo pública).
- **Base de datos:** Neon Free con PostGIS (no caduca, a diferencia de Render Postgres Free que expira a los 30 días). `DATABASE_URL` se pega tal cual la entrega Neon (`postgresql://…`): `Settings.normalize_database_url` la convierte a `postgresql+psycopg://…`; el engine usa `pool_recycle=300`, `pool_pre_ping=True` y `prepare_threshold=None` para convivir con el scale-to-zero y el pooler de Neon.
- **Sonda de vida `/livez`:** Render ejecuta health checks HTTP cada pocos segundos también sobre instancias en marcha. Apuntar el health check a `/api/v1/health` consultaría la base continuamente e impediría que Neon se suspendiera (≈180 CU-hours/mes, por encima de las 100 gratuitas); `/livez` responde sin tocar la base y permite que Neon siga en scale-to-zero. Por el mismo motivo, el keep-alive opcional (UptimeRobot/cron-job.org) debe apuntar a `/livez` o `/login`, nunca a `/api/v1/health`.
- **Entrypoint:** `PORT` configurable (`${PORT:-8000}`; Render inyecta `10000`) y `--forwarded-allow-ips="${FORWARDED_ALLOW_IPS:-127.0.0.1}"` para rate limiting por IP real detrás del proxy de Render (`FORWARDED_ALLOW_IPS=*` en `render.yaml`).
- **Límites asumidos en la demo gratuita:** Render duerme el servicio tras 15 min de inactividad (~1 min de arranque en frío) y tiene 512 MB / 0,1 CPU, disco efímero, 750 horas-instancia/mes y sin Redis (rate limiting y revocación `jti` en memoria; el cambio de contraseña sigue invalidando por `pwc` en base); Neon Free tiene 1 GB, 100 CU-hours y 5 GB de egress al mes; la cuenta `admin` demo es pública y modificable (todo es sintético y reversible restaurando la rama de Neon). Para uso real: base nueva, `SEED_DEMO_USERS=0`, `ADMIN_EMAIL`/`ADMIN_PASSWORD` en Render y build con `VITE_DEMO_LOGIN=false`.
- **Verificación:** `backend/tests/test_free_deploy.py` (4 pruebas: normalización de URL, SPA servida con assets y 404 de API, protección frente a traversal y caso sin SPA) y nueva etapa del job `docker` que construye `deploy/free/Dockerfile` y comprueba la imagen sin base de datos (`/`, `/areas/PLA-PRO`, `/livez`, `/api/v1/no-existe`). Guía completa: [11 · Despliegue gratuito](11-despliegue-gratuito.md).
- **Pendiente:** el primer despliegue real en Render + Neon requiere las cuentas del propietario; no se ha podido ejecutar desde esta máquina (sin Docker ni Node). Tras el push, el CI valida la imagen y el total de pruebas backend pasa a 77.
