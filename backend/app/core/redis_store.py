from __future__ import annotations

import logging
import threading

from app.core.config import get_settings

logger = logging.getLogger("mining360.redis")

_lock = threading.Lock()
_client = None
_initialized = False


def get_redis_client():
    """Devuelve cliente Redis si `REDIS_URL` está configurado; si no, `None` (fallback en memoria)."""
    global _client, _initialized
    url = (get_settings().redis_url or "").strip()
    if not url:
        return None
    with _lock:
        if _initialized:
            return _client
        _initialized = True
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
            logger.info("Redis conectado para rate limiting y revocación JWT.")
        except Exception as exc:  # noqa: BLE001
            logger.warning("Redis no disponible (%s); usando almacenamiento en memoria.", exc)
            _client = None
        return _client


def reset_redis_client() -> None:
    global _client, _initialized
    with _lock:
        _client = None
        _initialized = False
