from pathlib import Path

from fastapi import Depends, FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.observability import metrics_registry, observability_middleware
from app.core.rate_limit import rate_limiter
from app.core.redis_store import get_redis_client
from app.db.session import get_db

settings = get_settings()

# Misma CSP que `frontend/nginx.conf` para la SPA servida por FastAPI (imagen todo-en-uno).
_SPA_CSP = (
    "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data: blob:; font-src 'self' data:; connect-src 'self'; "
    "worker-src 'self' blob:; frame-ancestors 'self';"
)


class _ImmutableStaticFiles(StaticFiles):
    """Assets con hash de Vite: caché inmutable de un año."""

    async def get_response(self, path: str, scope) -> Response:
        response = await super().get_response(path, scope)
        if response.status_code == 200:
            response.headers.setdefault("Cache-Control", "public, max-age=31536000, immutable")
        return response


def resolve_static_index(static_dir: str | None) -> Path | None:
    """Devuelve `static_dir/index.html` si existe; `None` desactiva el modo SPA."""
    raw = (static_dir or "").strip()
    if not raw:
        return None
    index = Path(raw).resolve() / "index.html"
    return index if index.is_file() else None


def _html_response(index: Path) -> FileResponse:
    return FileResponse(
        index,
        media_type="text/html",
        headers={"Cache-Control": "no-cache", "Content-Security-Policy": _SPA_CSP},
    )


def mount_spa(application: FastAPI, static_dir: str | None) -> Path | None:
    """Sirve la SPA compilada sin tapar `/api`, `/docs`, `/metrics` ni `/livez`.

    Debe llamarse después de registrar los routers de la API: el catch-all va al final.
    Las rutas del cliente (p. ej. `/areas/PLA-PRO`) reciben `index.html`; los recursos
    inexistentes bajo `/api/` responden 404 JSON en lugar de HTML.
    """
    index = resolve_static_index(static_dir)
    if index is None:
        return None
    static_root = index.parent
    assets_dir = static_root / "assets"
    if assets_dir.is_dir():
        application.mount("/assets", _ImmutableStaticFiles(directory=assets_dir), name="assets")

    @application.get("/{full_path:path}", include_in_schema=False)
    def spa_fallback(full_path: str) -> Response:
        if full_path == "api" or full_path.startswith("api/"):
            return JSONResponse(status_code=404, content={"detail": "Recurso no encontrado."})
        candidate = (static_root / full_path).resolve()
        if full_path and candidate.is_file() and candidate.is_relative_to(static_root):
            headers = {"Cache-Control": "public, max-age=3600", "Content-Security-Policy": _SPA_CSP}
            return FileResponse(candidate, headers=headers)
        return _html_response(index)

    return index


_static_index = resolve_static_index(settings.static_dir)

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "API de MINING 360 — Enterprise Mining Intelligence & Digital Twin Platform. "
        "Los datos de demostración son sintéticos y están etiquetados como tales."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(GZipMiddleware, minimum_size=800)


@app.middleware("http")
async def _rate_limit_middleware(request: Request, call_next) -> Response:
    if (
        settings.environment.lower() != "test"
        and request.url.path.startswith(settings.api_v1_prefix)
        and request.url.path != f"{settings.api_v1_prefix}/health"
    ):
        client_ip = request.client.host if request.client else "unknown"
        allowed, retry_after = rate_limiter.allow(
            f"api:{client_ip}",
            limit=settings.rate_limit_api_per_minute,
            window_seconds=60.0,
        )
        if not allowed:
            return JSONResponse(
                status_code=429,
                content={"detail": "Límite de solicitudes excedido. Intenta en un momento."},
                headers={"Retry-After": str(retry_after)},
            )
    return await call_next(request)


@app.middleware("http")
async def _observability_middleware(request: Request, call_next) -> Response:
    return await observability_middleware(request, call_next)


@app.get("/", tags=["Sistema"])
def root():
    # Con la SPA compilada (STATIC_DIR) la raíz sirve la interfaz; sin ella, la API responde JSON.
    if _static_index is not None:
        return _html_response(_static_index)
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "docs": "/docs",
        "health": f"{settings.api_v1_prefix}/health",
        "metrics": "/metrics",
        "live": "/livez",
    }


@app.get("/livez", tags=["Sistema"], include_in_schema=False)
def liveness() -> dict:
    """Sonda de vida sin consulta a la base de datos (health check de Render / keep-alive)."""
    return {"status": "ok", "version": settings.app_version}


@app.get("/metrics", tags=["Sistema"], include_in_schema=False)
def metrics() -> PlainTextResponse:
    return PlainTextResponse(
        content=metrics_registry.render_prometheus(),
        media_type="text/plain; version=0.0.4",
    )


@app.get(f"{settings.api_v1_prefix}/health", tags=["Sistema"])
def health(db: Session = Depends(get_db)) -> dict:
    db_ok = True
    try:
        db.execute(text("SELECT 1"))
    except Exception:  # noqa: BLE001
        db_ok = False
    redis_status = "disabled"
    if (settings.redis_url or "").strip():
        redis_client = get_redis_client()
        try:
            redis_status = "ok" if (redis_client is not None and redis_client.ping()) else "unavailable"
        except Exception:  # noqa: BLE001
            redis_status = "unavailable"
    return {
        "status": "ok" if db_ok else "degraded",
        "database": "ok" if db_ok else "unavailable",
        "redis": redis_status,
        "version": settings.app_version,
        "environment": settings.environment,
    }


app.include_router(api_router, prefix=settings.api_v1_prefix)

# Catch-all de la SPA al final: nunca debe capturar rutas de la API ni la documentación.
_static_index = mount_spa(app, settings.static_dir)
