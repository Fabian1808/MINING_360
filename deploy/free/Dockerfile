# Imagen todo-en-uno para planes gratuitos (Render Web Service + Neon Postgres/PostGIS).
# Un solo contenedor sirve la SPA compilada y la API en el mismo origen (sin CORS ni
# cookies entre dominios). Construir desde la raíz del repositorio:
#
#   docker build -f deploy/free/Dockerfile -t mining360-free .
#
# Para uso real (sin botones de cuentas demo en el login):
#   docker build -f deploy/free/Dockerfile --build-arg VITE_DEMO_LOGIN=false -t mining360-free .

FROM node:22-alpine AS frontend-build

WORKDIR /web

COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund

COPY frontend/ ./

# Por defecto demo pública con botones de acceso rápido (cuentas sintéticas).
ARG VITE_DEMO_LOGIN=true
ENV VITE_DEMO_LOGIN=${VITE_DEMO_LOGIN}
RUN npm run build

FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    STATIC_DIR=/app/static

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --uid 10001 --shell /usr/sbin/nologin appuser

COPY backend/requirements.txt ./
RUN pip install --upgrade pip && pip install -r requirements.txt

COPY backend/ ./
COPY --from=frontend-build /web/dist ./static

RUN chmod +x /app/entrypoint.sh && chown -R appuser:appuser /app

USER appuser

EXPOSE 8000

# Sonda de vida sin consulta a la base: en Render/Neon el health check no debe despertar la BD.
HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --retries=3 \
  CMD-SHELL curl -fsS "http://127.0.0.1:${PORT:-8000}/livez" || exit 1

ENTRYPOINT ["/app/entrypoint.sh"]
