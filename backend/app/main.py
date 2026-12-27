from fastapi import Depends, FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse, PlainTextResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.observability import metrics_registry, observability_middleware
from app.core.rate_limit import rate_limiter
from app.core.redis_store import get_redis_client
from app.db.session import get_db

settings = get_settings()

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
def root() -> dict:
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "docs": "/docs",
        "health": f"{settings.api_v1_prefix}/health",
        "metrics": "/metrics",
    }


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
