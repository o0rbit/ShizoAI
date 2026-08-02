"""
Prometheus Middleware (Phase 14, 2026-07-06)
==============================================
ASGI middleware that records per-request HTTP metrics.
"""
from __future__ import annotations

import re
import time
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.observability.metrics import http_requests_total, http_request_duration


# Pre-compile path normalization to avoid high-cardinality labels
_PATH_NORMALIZE = re.compile(r"/([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})", re.I)
_ID_NORMALIZE = re.compile(r"/\d+")


def _normalize_path(path: str) -> str:
    """Replace dynamic path segments (UUIDs, IDs) with placeholders.

    Examples:
        /api/crews/abc123def → /api/crews/{id}
        /api/agents/42 → /api/agents/{id}
        /api/auth/oidc/callback?code=... → /api/auth/oidc/callback
    """
    # Strip query string
    p = path.split("?")[0]
    # UUIDs
    p = _PATH_NORMALIZE.sub("/{id}", p)
    # Numeric IDs
    p = _ID_NORMALIZE.sub("/{id}", p)
    return p


class PrometheusMiddleware(BaseHTTPMiddleware):
    """Records per-request HTTP metrics.

    Skips the /metrics endpoints themselves (would be self-referential).
    """

    SKIP_PATHS = {"/metrics", "/metrics/prometheus", "/health/live", "/health/ready", "/ready"}

    async def dispatch(self, request: Request, call_next) -> Response:
        path = _normalize_path(request.url.path)
        if request.url.path in self.SKIP_PATHS:
            return await call_next(request)
        method = request.method
        start = time.perf_counter()
        status_code = 500  # default to error
        try:
            response = await call_next(request)
            status_code = response.status_code
            return response
        except Exception:
            # re-raised — middleware shouldn't swallow exceptions
            raise
        finally:
            duration = time.perf_counter() - start
            http_requests_total.labels(
                method=method,
                path=path,
                status=str(status_code),
            ).inc()
            http_request_duration.labels(
                method=method,
                path=path,
            ).observe(duration)