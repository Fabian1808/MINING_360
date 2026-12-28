#!/usr/bin/env bash
set -euo pipefail

echo "[entrypoint] Esperando base de datos..."
python - <<'PY'
import os, time
import psycopg

url = os.environ["DATABASE_URL"].replace("postgresql+psycopg://", "postgresql://")
for attempt in range(60):
    try:
        with psycopg.connect(url, connect_timeout=2) as conn:
            conn.execute("SELECT 1")
        print("[entrypoint] Base de datos disponible.")
        break
    except Exception as exc:  # noqa: BLE001
        print(f"[entrypoint] DB no lista ({attempt + 1}/60): {exc}")
        time.sleep(1)
else:
    raise SystemExit("Base de datos no disponible tras 60 intentos")
PY

if [ "${RUN_MIGRATIONS:-1}" = "1" ]; then
  echo "[entrypoint] Aplicando migraciones..."
  alembic upgrade head
fi

if [ "${SEED_ON_START:-1}" = "1" ]; then
  echo "[entrypoint] Verificando datos semilla..."
  python -m app.seed.run
fi

# Administrador definido por entorno (ADMIN_EMAIL / ADMIN_PASSWORD). Idempotente:
# si no hay variables configuradas no hace nada; si el usuario ya existe no lo toca.
echo "[entrypoint] Verificando administrador de entorno..."
python -m app.seed.admin

if [ "${RUN_TESTS:-0}" = "1" ]; then
  echo "[entrypoint] Ejecutando pruebas..."
  pytest -q
  exit 0
fi

# Render (y otros PaaS) inyectan PORT; en Docker Compose local se usa 8000.
echo "[entrypoint] Iniciando API en :${PORT:-8000}"
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}" --proxy-headers --forwarded-allow-ips="${FORWARDED_ALLOW_IPS:-127.0.0.1}"
