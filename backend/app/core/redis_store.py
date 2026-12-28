from __future__ import annotations

import logging
import threading
import time

from app.core.config import get_settings

logger = logging.getLogger("mining360.redis")

# Tras un fallo de conexión no se reintenta en cada petición: se espera este enfriamiento.
_RETRY_COOLDOWN_SECONDS = 15.0

_lock = threading.Lock()
_client = None
_initialized = False
_next_attempt_at = 0.0


def get_redis_client():
    """Devuelve cliente Redis si `REDIS_URL` está configurado; si no, `None` (fallback en memoria).

    Si Redis no está disponible en el primer intento, se reintenta cada `_RETRY_COOLDOWN_SECONDS`
    segundos en lugar de quedar degradado en memoria para siempre.
    """
    global _client, _initialized, _next_attempt_at
    url = (get_settings().redis_url or "").strip()
    if not url:
        return None
    with _lock:
        if _initialized and _client is not None:
            return _client
        now = time.monotonic()
        if now < _next_attempt_at:
            return None
        try:
            import redis

            client = redis.Redis.from_url(
                url,
                decode_responses=True,
                socket_connect_timeout=1.5,
                socket_timeout=1.5,
            )
            client.ping()
            _client = client
            _initialized = True
            _next_attempt_at = 0.0
            logger.info("Redis conectado para rate limiting y revocación JWT.")
        except Exception as exc:  # noqa: BLE001
            _client = None
            _initialized = False
            _next_attempt_at = now + _RETRY_COOLDOWN_SECONDS
            logger.warning(
                "Redis no disponible (%s); usando almacenamiento en memoria y reintentando en %.0fs.",
                exc,
                _RETRY_COOLDOWN_SECONDS,
            )
        return _client


def reset_redis_client() -> None:
    global _client, _initialized, _next_attempt_at
    with _lock:
        _client = None
        _initialized = False
        _next_attempt_at = 0.0
