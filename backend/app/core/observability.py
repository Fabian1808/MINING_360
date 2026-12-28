from __future__ import annotations

import json
import logging
import threading
import time
import uuid
from collections import defaultdict
from typing import Callable

from fastapi import Request, Response

logger = logging.getLogger("mining360.http")


class MetricsRegistry:
    """Colector de métricas Prometheus en memoria (thread-safe)."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._requests_total: dict[tuple[str, str, int], int] = defaultdict(int)
        self._duration_sum: dict[tuple[str, str], float] = defaultdict(float)
        self._duration_count: dict[tuple[str, str], int] = defaultdict(int)
        self._errors_total: int = 0

    def record(self, method: str, path: str, status_code: int, duration_seconds: float) -> None:
        with self._lock:
            self._requests_total[(method, path, status_code)] += 1
            self._duration_sum[(method, path)] += duration_seconds
            self._duration_count[(method, path)] += 1
            if status_code >= 500:
                self._errors_total += 1

    def reset(self) -> None:
        with self._lock:
            self._requests_total.clear()
            self._duration_sum.clear()
            self._duration_count.clear()
            self._errors_total = 0

    def render_prometheus(self) -> str:
        lines = [
            "# HELP mining360_http_requests_total Total HTTP requests processed.",
            "# TYPE mining360_http_requests_total counter",
        ]
        with self._lock:
            for (method, path, status_code), count in sorted(self._requests_total.items()):
                lines.append(
                    f'mining360_http_requests_total{{method="{method}",path="{path}",status="{status_code}"}} {count}'
                )
            lines.extend(
                [
                    "# HELP mining360_http_request_duration_seconds Total HTTP latency in seconds.",
                    "# TYPE mining360_http_request_duration_seconds summary",
                ]
            )
            for (method, path), total in sorted(self._duration_sum.items()):
                cnt = self._duration_count[(method, path)]
                lines.append(
                    f'mining360_http_request_duration_seconds_sum{{method="{method}",path="{path}"}} {total:.6f}'
                )
                lines.append(
                    f'mining360_http_request_duration_seconds_count{{method="{method}",path="{path}"}} {cnt}'
                )
            lines.extend(
                [
                    "# HELP mining360_http_errors_total Total 5xx responses.",
                    "# TYPE mining360_http_errors_total counter",
                    f"mining360_http_errors_total {self._errors_total}",
                ]
            )
        return "\n".join(lines) + "\n"


metrics_registry = MetricsRegistry()


def _route_label(request: Request) -> str:
    route = request.scope.get("route")
    path = getattr(route, "path", None)
    return path if isinstance(path, str) else request.url.path


async def observability_middleware(request: Request, call_next: Callable) -> Response:
    request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    start = time.perf_counter()
    response: Response | None = None
    try:
        response = await call_next(request)
        return response
    finally:
        duration_s = time.perf_counter() - start
        status_code = response.status_code if response is not None else 500
        route_path = _route_label(request)
        if route_path != "/metrics":
            metrics_registry.record(request.method, route_path, status_code, duration_s)
        if response is not None:
            response.headers["X-Request-ID"] = request_id
            response.headers.setdefault("X-Content-Type-Options", "nosniff")
            response.headers.setdefault("X-Frame-Options", "DENY")
            response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
            response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
            if request.url.path.startswith("/api/v1/auth"):
                response.headers["Cache-Control"] = "no-store"
        # Las sondas de vida exitosas (cada pocos segundos en Render) no ensucian los logs.
        if request.url.path != "/livez" or status_code >= 400:
            logger.info(
                json.dumps(
                    {
                        "event": "http_request",
                        "request_id": request_id,
                        "method": request.method,
                        "path": route_path,
                        "status": status_code,
                        "duration_ms": round(duration_s * 1000, 2),
                    },
                    ensure_ascii=False,
                )
            )
