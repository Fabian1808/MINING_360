from __future__ import annotations

import threading
import time
from collections import deque

from app.core.redis_store import get_redis_client

# Incremento y expiración atómicos en Redis: evita claves sin TTL si el proceso cae entre INCR y EXPIRE.
_RATE_LIMIT_LUA = """
local current = redis.call('INCR', KEYS[1])
if current == 1 then
  redis.call('EXPIRE', KEYS[1], ARGV[1])
end
local ttl = redis.call('TTL', KEYS[1])
if ttl < 0 then
  redis.call('EXPIRE', KEYS[1], ARGV[1])
  ttl = tonumber(ARGV[1])
end
return {current, ttl}
"""


class SlidingWindowRateLimiter:
    """Rate limiter thread-safe por clave con soporte Redis (y fallback en memoria)."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._hits: dict[str, deque[float]] = {}

    def allow(self, key: str, limit: int, window_seconds: float = 60.0) -> tuple[bool, int]:
        if limit <= 0:
            return True, 0
        window = max(1, int(window_seconds))
        redis_client = get_redis_client()
        if redis_client is not None:
            try:
                rkey = f"mining360:rl:{key}"
                count, ttl = redis_client.eval(_RATE_LIMIT_LUA, 1, rkey, window)
                count = int(count)
                ttl = int(ttl)
                if count > limit:
                    return False, max(1, ttl if ttl > 0 else window)
                return True, 0
            except Exception:  # noqa: BLE001
                pass

        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            bucket = self._hits.setdefault(key, deque())
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= limit:
                retry_after = max(1, int(window_seconds - (now - bucket[0])) + 1)
                return False, retry_after
            bucket.append(now)
            return True, 0

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


rate_limiter = SlidingWindowRateLimiter()
