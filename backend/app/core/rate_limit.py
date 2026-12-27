from __future__ import annotations

import threading
import time
from collections import deque

from app.core.redis_store import get_redis_client


class SlidingWindowRateLimiter:
    """Rate limiter thread-safe por clave con soporte Redis (y fallback en memoria)."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._hits: dict[str, deque[float]] = {}

    def allow(self, key: str, limit: int, window_seconds: float = 60.0) -> tuple[bool, int]:
        if limit <= 0:
            return True, 0
        redis_client = get_redis_client()
        if redis_client is not None:
            try:
                rkey = f"mining360:rl:{key}"
                count = int(redis_client.incr(rkey))
                if count == 1:
                    redis_client.expire(rkey, max(1, int(window_seconds)))
                if count > limit:
                    ttl = int(redis_client.ttl(rkey))
                    return False, max(1, ttl if ttl > 0 else int(window_seconds))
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
