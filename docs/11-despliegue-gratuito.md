# 11 · Despliegue gratuito para demo pública (Render Free + Neon Free)

Guía para publicar MINING 360 en la web con **coste 0 €** usando cuentas gratuitas, pensada para enseñar el proyecto en LinkedIn o en un portfolio: un único servicio Docker en Render sirve la SPA y la API en el mismo origen y la base PostgreSQL/PostGIS vive en Neon.

> **Alcance:** es una demo con datos y cuentas **sintéticos** de demostración. Para uso real con datos propios hay que usar una base nueva, desactivar las cuentas demo y el administrador se crea por variables de entorno (ver sección 5). La ruta VPS con dominio propio y TLS sigue documentada en `docs/10-auditoria-despliegue-web.md`.

## 1. Arquitectura y coste

```text
Navegador
  │  https://<servicio>.onrender.com  (un solo origen, HTTPS gestionado por Render)
  ▼
Render Web Service (Docker, plan Free)
  └── deploy/free/Dockerfile: build Vite → FastAPI + uvicorn (STATIC_DIR=/app/static)
        ├── /, /assets/*, /login, /areas/... → SPA React (fallback a index.html)
        ├── /api/v1/*                        → API FastAPI
        └── /livez                           → sonda de vida SIN consultar la base
  │
  └── PostgreSQL 16/17 + PostGIS (Neon Free, conexión TLS)
        esquemas iam, audit, governance, organization, … + 5 migraciones Alembic + semilla idempotente
```

| Pieza | Servicio y plan | Coste | Límites relevantes |
| --- | --- | --- | --- |
| Aplicación (SPA + API) | Render Web Service, `plan: free` (`render.yaml`) | 0 € | 0,1 CPU / 512 MB; duerme tras 15 min sin tráfico y despierta en ~1 min; 750 horas-instancia/mes; disco efímero; sin SSH ni réplicas; TLS y dominio propio incluidos |
| Base de datos | Neon Free (`DATABASE_URL`, `sync: false`) | 0 € | 1 GB de almacenamiento por proyecto, 100 CU-hours/mes por proyecto, scale-to-zero a los 5 min (siempre activo), 5 GB de egress/mes, PostGIS disponible |
| Redis | No se usa | 0 € | Rate limiting y revocación `jti` caen al fallback en memoria (instancia única); ver sección 6 |
| Frontend / build | Dentro de la imagen Docker | 0 € | Node solo se usa en la etapa de build; la imagen final es Python slim |

**Por qué Neon y no Render Postgres:** la base gratuita de Render **caduca a los 30 días** (después hay 14 días de gracia y se borra). Neon Free no caduca; a cambio suspende el compute tras 5 minutos de inactividad, lo que encaja con el diseño de la app (pool con `pool_pre_ping` y `pool_recycle=300`, sonda de vida sin base de datos).

## 2. Requisitos

- Cuenta de GitHub con el repositorio (este proyecto usa la rama `main`).
- Cuenta gratuita en [Neon](https://console.neon.tech) (no pide tarjeta para el plan Free).
- Cuenta gratuita en [Render](https://dashboard.render.com) conectada a GitHub (no pide tarjeta para el plan Free).
- Nada que instalar en local: el despliegue se hace desde los paneles web; Render construye `deploy/free/Dockerfile` desde el repositorio.

## 3. Paso a paso

### 3.1 Crear la base de datos en Neon

1. En Neon: **New project**. Nombre sugerido `mining360`, versión de PostgreSQL 16 o 17 y región **AWS `us-east-1` (N. Virginia)** para que quede cerca de Render `virginia`.
2. En el panel del proyecto, pulsar **Connect** y **desactivar “Connection pooling”** para copiar la conexión **directa** (host `ep-…` sin sufijo `-pooler`). Debe verse así:
   ```text
   postgresql://neondb_owner:<PASSWORD>@ep-xxxx-xxxx.us-east-1.aws.neon.tech/neondb?sslmode=require&channel_binding=require
   ```
   La app acepta la URL tal cual (`postgresql://…`): `Settings` la normaliza a `postgresql+psycopg://…`. El `entrypoint.sh` también la usa para esperar a la base.
3. No hace falta crear tablas ni extensiones a mano: la primera migración ejecuta `CREATE EXTENSION IF NOT EXISTS postgis`. Si el rol no tuviera permisos (raro en el rol propietario de Neon), ejecutar una vez en el **SQL Editor** de Neon:
   ```sql
   CREATE EXTENSION IF NOT EXISTS postgis;
   ```

### 3.2 Desplegar el Blueprint en Render

1. En Render: **New → Blueprint** y seleccionar el repositorio `Fabian1808/MINING_360` (rama `main`). Render detecta `render.yaml` en la raíz.
2. Revisar el servicio `mining360` (tipo Web Service, runtime Docker, `plan: free`, región `virginia`, `dockerfilePath: ./deploy/free/Dockerfile`, `healthCheckPath: /livez`).
3. Render pedirá el único valor manual, `DATABASE_URL`: pegar la cadena **directa** de Neon copiada en 3.1.
4. **Apply** / **Create**. Render clona el repo, construye la imagen (Node 22 compila la SPA con `VITE_DEMO_LOGIN=true`; Python 3.12 instala la API) y arranca el contenedor. El primer build tarda varios minutos.
5. Al arrancar, el entrypoint muestra en los logs de Render:
   ```text
   [entrypoint] Esperando base de datos...
   [entrypoint] Base de datos disponible.
   [entrypoint] Aplicando migraciones...
   [entrypoint] Verificando datos semilla...
   [entrypoint] Verificando administrador de entorno...
   [entrypoint] Iniciando API en :10000
   ```
   `RUN_MIGRATIONS=1`, `SEED_ON_START=1` y `SEED_DEMO_USERS=1` ya vienen fijados en `render.yaml`; `JWT_SECRET` lo genera Render (256 bits), `ENVIRONMENT=production` y `COOKIE_SECURE=true` activan las validaciones de seguridad.
6. Cuando el estado sea **Live**, abrir la URL pública `https://<nombre>.onrender.com` (Render la muestra arriba del servicio). El login ya trae precargadas las 4 cuentas demo con botones de acceso rápido (las mismas del README).

Cada push a `main` vuelve a desplegar automáticamente (migraciones y semilla son idempotentes al arrancar).

### 3.3 Comprobar el despliegue

```bash
# Sonda de vida (sin base de datos): debe responder al instante
curl -s https://<servicio>.onrender.com/livez
# → {"status":"ok","version":"0.2.0"}

# Salud con base de datos: despierta Neon si estaba suspendido
curl -s https://<servicio>.onrender.com/api/v1/health
# → {"status":"ok","database":"ok","redis":"disabled",...}

# La SPA se sirve en la raíz y en rutas profundas, con CSP
curl -sI https://<servicio>.onrender.com/ | grep -i -E "HTTP/|content-security-policy|cache-control"
curl -sI https://<servicio>.onrender.com/login | grep -i "HTTP/"
```

En el navegador: entrar con el botón **Dirección Ejecutiva** o **Administrador**, comprobar el Centro de Control, el Gemelo Digital 3D y (como admin) **Usuarios** y **Mi cuenta**. En Render → **Logs** no deben aparecer errores de conexión a PostgreSQL.

## 4. Mantener la demo “caliente” sin gastar Neon

Render duerme el servicio tras 15 min sin tráfico; el siguiente visitante espera ~1 min. Si se quiere evitar esa espera, se puede usar un monitor HTTP gratuito (UptimeRobot, cron-job.org, etc.) con una petición cada 5–10 min a:

- `https://<servicio>.onrender.com/livez`, o
- `https://<servicio>.onrender.com/login`

**Nunca apuntar el monitor a `/api/v1/health`:** ese endpoint ejecuta `SELECT 1` y despertaría Neon cada pocos minutos; como Neon mantiene el compute 5 min activo tras cada consulta, un ping constante lo mantendría encendido 24/7 (~180 CU-hours/mes a 0,25 CU) y agotaría las 100 CU-hours gratuitas antes de fin de mes (la base quedaría suspendida hasta el siguiente ciclo). Con `/livez` o `/login` Render permanece despierto y Neon sigue suspendiéndose por inactividad.

> Consumo de Render: un servicio encendido 24/7 consume como máximo ~744 horas en un mes de 31 días, dentro de las 750 horas-instancia gratuitas. Si se añaden más servicios gratuitos en la misma cuenta, las horas se comparten.

## 5. Modo demo (por defecto) vs. uso real

| Aspecto | Demo pública (lo que aplica `render.yaml`) | Uso real con datos propios |
| --- | --- | --- |
| Imagen | `VITE_DEMO_LOGIN=true` (botones demo en el login) | Cambiar `ARG VITE_DEMO_LOGIN=false` en `deploy/free/Dockerfile` (o construir con `--build-arg VITE_DEMO_LOGIN=false`) para ocultar y no precargar cuentas demo |
| Cuentas | `SEED_DEMO_USERS=1` crea las 4 cuentas sintéticas del README | `SEED_DEMO_USERS=0` en Render (Environment) y **base nueva** en Neon (las cuentas demo ya creadas no se borran solas) |
| Administrador | `admin@mining360.demo` / `Mining360!Admin` (público) | Añadir `ADMIN_EMAIL` y `ADMIN_PASSWORD` (≥ 12 caracteres) en Render → Environment; `app.seed.admin` lo crea al arrancar si no existe |
| Datos | Semilla sintética; cualquier visitante con la cuenta admin demo puede modificar usuarios/escenarios/ETL | Semilla de referencia + ingestas propias; la cuenta admin demo no existe |
| Reset | Restaurar la rama en Neon (instant restore de 6 h en Free) o crear un proyecto Neon nuevo y actualizar `DATABASE_URL` | Backups propios (pendiente P2-4) |

> En la demo pública la cuenta `admin` es compartida y cualquiera puede cambiar su contraseña, desactivar cuentas o modificar datos. Es aceptable porque todo es sintético y reversible (restaurando Neon), pero **no** debe usarse para información real. `/docs`, `/redoc`, `/openapi.json` y `/metrics` quedan expuestos, igual que en la ruta VPS (ver limitaciones en `docs/10`).

## 6. Límites y diferencias respecto a la ruta VPS

- **Sin Redis:** en Render Free no hay Redis. `REDIS_URL` queda vacío y la app usa el rate limiter en memoria y la revocación `jti` en memoria. Con una sola instancia es suficiente para una demo; al reiniciar el proceso se pierden los contadores y las revocaciones de `jti` (los tokens siguen caducando por `exp` y el cambio de contraseña sigue invalidando sesiones porque la marca `pwc` se guarda en PostgreSQL).
- **Arranque en frío:** ~1 min si Render ha dormido el servicio; Neon añade ~0,5–1 s al despertar su compute. El health check de Render usa `/livez` (no toca la base) precisamente para no impedir que Neon se suspenda.
- **Recursos:** 512 MB y 0,1 CPU compartida bastan para la API y la semilla; el primer arranque puede tardar más que en local. No hay réplicas ni despliegue sin corte.
- **Base de datos:** Neon Free ofrece 1 GB y 100 CU-hours/mes; si se agotan, el compute se suspende hasta el siguiente ciclo (no se borran los datos). El egress gratuito es de 5 GB/mes.
- **Tráfico saliente a servicios externos:** Render indica que puede suspender un servicio gratuito que genere un volumen inusualmente alto de tráfico hacia internet (por ejemplo, hacia una base externa como Neon); el uso normal de la demo está muy lejos de ese umbral, pero conviene tenerlo presente si se comparte masivamente.
- **Subdominio:** si el nombre `mining360` no está disponible en Render, cambiar `name:` en `render.yaml` (y opcionalmente añadir un dominio propio en Render → Settings → Custom Domains, con TLS gestionado gratuito).
- **Actualizaciones:** al hacer push a `main`, Render reconstruye la imagen y el entrypoint aplica migraciones pendientes; conviene no romper el esquema en caliente (misma disciplina que en VPS).

## 7. Solución de problemas

| Síntoma | Causa probable | Solución |
| --- | --- | --- |
| El deploy falla en el health check | La URL de Neon es incorrecta, falta `sslmode=require` o el entrypoint agotó los 60 s esperando la base | Revisar los logs de Render; copiar de nuevo la cadena directa de Neon y actualizar `DATABASE_URL` |
| `password authentication failed for user` | Contraseña desactualizada tras rotarla en Neon | Recopiar la cadena desde **Connect** y actualizar la variable en Render |
| `permission denied to create extension "postgis"` | El rol de la cadena no es propietario | Ejecutar `CREATE EXTENSION IF NOT EXISTS postgis;` en el SQL Editor de Neon con el rol propietario y redeploy |
| `prepared statement ... already exists` con el pooler | Uso de la cadena `-pooler` en modo transacción | La app ya desactiva sentencias preparadas (`prepare_threshold=None`); si persiste, usar la conexión directa sin `-pooler` |
| Espera de ~1 min en la primera visita | Render durmió el servicio | Es esperable en Free; opcionalmente configurar monitor a `/livez` o `/login` (sección 4) |
| `429` demasiado frecuente | Rate limiting con IP del proxy | Confirmar `FORWARDED_ALLOW_IPS=*` (ya está en `render.yaml`) y que `uvicorn` arranca con `--proxy-headers` (lo hace `entrypoint.sh`) |
| El login no muestra botones demo | La imagen se construyó con `VITE_DEMO_LOGIN=false` | Revisar el `ARG` de `deploy/free/Dockerfile` y redeploy |
| Se modificaron los datos demo | Cualquier visitante con la cuenta admin demo puede editar | Restaurar la rama en Neon o crear un proyecto nuevo y actualizar `DATABASE_URL` |

## 8. Alternativas gratuitas evaluadas

| Opción | Valoración |
| --- | --- |
| **Render Free + Neon Free** (esta guía) | Recomendada: un solo servicio, mismo origen (sin CORS ni cookies entre dominios), TLS y despliegue continuo; Neon no caduca y soporta PostGIS |
| Render Free + Render Postgres Free | No apta para dejarla publicada: la base caduca a los 30 días |
| Render Free + Supabase Free | Viable (Supabase incluye PostGIS), pero su plan gratuito pausa los proyectos con poca actividad tras una semana y hay que reactivarlos a mano |
| Hugging Face Spaces (Docker) / otras PaaS | El sueño/almacenamiento efímero y las cuotas cambian a menudo; seguiría haciendo falta una base externa como Neon. Revisar condiciones antes de usarlas |
| VPS (Oracle Always Free, etc.) | Más control y sin arranque en frío, pero requiere tarjeta, administrar SO/Docker/TLS y no es “cero mantenimiento” |

## 9. Verificación

- `backend/tests/test_free_deploy.py` (4 pruebas): normalización de `DATABASE_URL` de Neon, servido de la SPA con `mount_spa` (raíz, rutas profundas, assets inmutables, 404 JSON en `/api/*`, sin fuga de archivos fuera de `STATIC_DIR`) y caso sin frontend compilado.
- CI (`docker` job de `.github/workflows/ci.yml`): construye `deploy/free/Dockerfile` y, sin base de datos, arranca la imagen y comprueba `/`, `/areas/PLA-PRO`, `/livez` y `/api/v1/no-existe`.
- `render.yaml` validado con `yaml.safe_load`; `python -m compileall` sobre backend y tests.
- **Pendiente de ejecución real:** crear el proyecto Neon y aplicar el Blueprint en Render requiere las cuentas del propietario; tras el primer despliegue, ejecutar las comprobaciones de la sección 3.3 y anotar la URL pública en el README.
