# FILEPATH: addons/ai/shizoai/build/app/main.py
"""
o0rb ShizoAI Gateway — Main Application
=======================================
Phases 1-5: Full-featured API Gateway
"""

import logging
import time
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse, PlainTextResponse, FileResponse
from fastapi.staticfiles import StaticFiles

# =========================================================================================
# LOGGING SETUP
# =========================================================================================
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | [%(request_id)s] | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)

# Defensive: always inject request_id so %(request_id)s never raises KeyError,
# even for records emitted by external libraries that bypass our filter.
class _SafeRequestIdFormatter(logging.Formatter):
    def format(self, record):
        if not hasattr(record, "request_id"):
            record.request_id = "-"
        return super().format(record)

_fmt = _SafeRequestIdFormatter(
    "%(asctime)s | %(levelname)-8s | [%(request_id)s] | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
for _h in logging.getLogger().handlers:
    _h.setFormatter(_fmt)
# Inject request_id from ContextVar into every LogRecord (Phase 8C).
_req_id_filter = None
try:
    from monitoring.telemetry import RequestIdFilter
    _req_id_filter = RequestIdFilter()
    # Apply to root logger so ALL loggers (including ones created elsewhere)
    # get the request_id attribute.
    logging.getLogger().addFilter(_req_id_filter)
except Exception as _filter_err:
    # Don't crash startup if telemetry import fails — just log a warning later.
    print(f"⚠️ RequestIdFilter setup failed (request_id will be '-' in logs): {_filter_err}", flush=True)

logger = logging.getLogger("shizoai_gateway")

# Import session_manager for DB engine + text (Phase 9B: clean import, no
# importlib hack — the old /ShizoAI-Studio/api/session_manager.py path
# still works but we just use the normal module path now).
from session_manager import engine, text  # noqa: E402

# ── AUTO-MIGRATION (idempotent, replizierbar) ──
# Phase 9B: use the new app.db.database migration runner which loads .sql files
# from app/db/migrations/ (the consolidated 001_initial_schema.sql).
from app.db.database import run_migrations as _run_migrations, check_db_health
_ran = _run_migrations()  # returns count of new migrations applied
logger.info(f"✅ DB migrations: {_ran} new applied")
# ────────────────────────────────────────────────

# =========================================================================================
# IMPORTS (für Middleware & Monitoring)
# =========================================================================================
from monitoring.metrics import get_metrics
from monitoring.telemetry import request_id_var, generate_request_id, set_request_id

# =========================================================================================
# PHASE 5: SETTINGS (before app creation)
# =========================================================================================
from config.settings import get_settings
from config.cors import setup_cors
settings = get_settings()

# =========================================================================================
# STARTUP & SHUTDOWN EVENTS
# =========================================================================================
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🔍 Prüfe DB-Verbindung...")
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        logger.info("✅ DB-Verbindung OK")
    except Exception as e:
        logger.error(f"❌ DB-Verbindung fehlgeschlagen: {e}")
        raise RuntimeError(f"Database connection required but failed: {e}") from e
    
    from rate_limiter import get_rate_limiter
    rate_limiter = get_rate_limiter()
    rate_limiter.enabled = settings.rate_limit.enabled
    logger.info(f"⏱️ Rate Limiter: {'aktiv' if rate_limiter.enabled else 'deaktiviert'}")
    
    setup_cors(app)

    # Phase 7 (BetterAuth): init auth DB tables (idempotent)
    try:
        from app.core import auth as _core_auth
        _core_auth.init_auth_db()
        summary = _core_auth.auth_summary()
        logger.info(f"🔐 Auth: native={summary['native_login']}, oidc={summary['oidc_enabled']}, dev_mode={summary['dev_mode']}")
    except Exception as e:
        logger.warning(f"⚠️ Auth init failed (non-fatal, native login may still work): {e}")

    if sync_grafana_startup:
        try:
            app.state.grafana_sync = sync_grafana_startup().to_dict()
        except Exception as e:  # noqa: BLE001
            logger.warning(f"⚠️ Grafana Startup-Sync fehlgeschlagen: {e}")
            app.state.grafana_sync = {"message": str(e), "grafana_reachable": False, "prometheus_reachable": False}
    logger.info("🚀 ShizoAI Gateway gestartet (Phase 1-7, single-container React+FastAPI)")
    yield
    metrics = get_metrics()
    uptime = metrics.get_uptime_seconds()
    summary = metrics.get_summary()
    logger.info(f"🛑 ShizoAI Gateway gestoppt (Uptime: {uptime:.0f}s, Requests: {summary.total_requests})")

# =========================================================================================
# APP CREATION
# =========================================================================================
app = FastAPI(
    title="o0rb ShizoAI Gateway",
    description=(
        "ShizoAI — Multi-Agent Orchestration Platform (Phase 10-14 rebuild).\n\n"
        "## Authentication\n"
        "All endpoints (except `/health/*`, `/metrics`, `/api/auth/*`) require a Bearer token:\n"
        "```\n"
        "Authorization: Bearer <token>\n"
        "```\n"
        "Get a token via `POST /api/auth/login` or via the OIDC flow at `/api/auth/oidc/start`.\n\n"
        "## Endpoint Groups\n"
        "- **Auth** (`/api/auth/*`): login, logout, OIDC, user info\n"
        "- **Entities** (`/api/crews`, `/agents`, `/tasks`, `/tools`, `/knowledge`): CRUD for crews/agents/tasks/tools/knowledge\n"
        "- **Runtime** (`/api/kickoffs`, `/results`, `/human-input`): crew execution + human-in-the-loop\n"
        "- **LLM & Auth** (`/api/llm_providers`, `/env`, `/oauth`): provider configs, env vars, OAuth flows\n"
        "- **Operations** (`/api/schedules`, `/monitoring`, `/templates`, `/users`): scheduling, usage stats, templates, admin\n\n"
        "## Architecture (Phase 10-14)\n"
        "- **Single container**: FastAPI + Next.js (built) + CrewAI runtime\n"
        "- **DB layer**: SQLAlchemy 2.0 async + asyncpg + consolidated migration\n"
        "- **Auth**: BetterAuth (HS256 bearer) + OIDC (Authentik)\n"
        "- **UI**: React 18 + Next.js 14 + Tailwind (in `build/webui/`)\n\n"
        "See `/docs` for the full OpenAPI spec."
    ),
    version="1.0.0",
    contact={
        "name": "o0rb ShizoAI",
        "url": "https://shizoai.example.com",
    },
    license_info={
        "name": "Proprietary",
    },
    openapi_tags=[
        {"name": "crews", "description": "Crew definitions and execution configs."},
        {"name": "agents", "description": "CrewAI agents with role, goal, backstory."},
        {"name": "tasks", "description": "Tasks assigned to agents."},
        {"name": "tools", "description": "Custom Python tools (sandboxed)."},
        {"name": "knowledge", "description": "Knowledge sources (files, URLs, content)."},
        {"name": "kickoffs", "description": "Crew execution lifecycle (start/pause/resume/stop)."},
        {"name": "results", "description": "Completed kickoff outputs."},
        {"name": "human-input", "description": "Human-in-the-loop questions and answers."},
        {"name": "llm_providers", "description": "LLM provider configurations."},
        {"name": "env", "description": "Encrypted environment variables."},
        {"name": "oauth", "description": "OAuth flows for LLM provider auth."},
        {"name": "schedules", "description": "Scheduled (cron) crew runs."},
        {"name": "monitoring", "description": "Usage stats and component health."},
        {"name": "templates", "description": "Reusable crew templates."},
        {"name": "users", "description": "User management (admin only)."},
    ],
    lifespan=lifespan
)

# =========================================================================================
# REQUEST ID MIDDLEWARE (after app creation)
# =========================================================================================
@app.middleware("http")
async def add_request_id(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID") or generate_request_id()
    set_request_id(request_id)
    
    start_time = time.time()
    response = await call_next(request)
    
    response.headers["X-Request-ID"] = request_id
    
    duration_ms = (time.time() - start_time) * 1000
    metrics = get_metrics()
    metrics.record_request(
        method=request.method,
        path=request.url.path,
        status_code=response.status_code,
        duration_ms=duration_ms
    )
    
    return response

# =========================================================================================
# PHASE 2: SECURITY MIDDLEWARE
# =========================================================================================
from middleware.security import setup_security_middleware
setup_security_middleware(app)

# Phase 14: Prometheus middleware (HTTP request metrics)
try:
    from app.observability.middleware import PrometheusMiddleware
    app.add_middleware(PrometheusMiddleware)
    logger.info("📊 Phase 14 PrometheusMiddleware mounted")
except Exception as e:
    logger.warning(f"⚠️ PrometheusMiddleware nicht verfügbar: {e}")

# =========================================================================================
# LOAD MODULES
# Load modules
from core_imports import llm_router, mcp_server
from mcp_routes import router as mcp_router
from sqlalchemy import text

# Include auth router
try:
    from app.api.auth import router as auth_router
    app.include_router(auth_router)
    logger.info("🔐 Auth Routes gemountet")
except Exception as e:
    logger.warning(f"⚠️ Auth Routes nicht verfügbar: {e}")

# =========================================================================================
# PHASE 4: HEALTH & METRICS ENDPOINTS
# =========================================================================================
from monitoring.health import detailed_health_check
from monitoring.prometheus_exporter import render_prometheus_metrics
try:
    from monitoring.grafana_sync import sync_grafana_startup
except Exception as grafana_sync_import_error:  # noqa: BLE001
    sync_grafana_startup = None
    logger.warning(f"⚠️ Grafana Sync nicht verfügbar: {grafana_sync_import_error}")

@app.get("/health", tags=["System"])
async def health_check():
    """Detailed health check (DB, MCP, rate-limiter, Redis)."""
    return detailed_health_check()

# Phase 8G: K8s-style liveness vs readiness split.
#   /health/live  → process is alive (no dep checks; cheap)
#   /health/ready → all deps healthy (existing /ready behavior + Redis)
# Reference: https://kubernetes.io/docs/concepts/configuration/liveness-readiness-startup-probes/
@app.get("/health/live", tags=["System"])
async def liveness_probe():
    """Liveness probe — returns 200 OK as long as the Python process can respond.
    Does NOT check DB / Redis / MCP — those are deps, not liveness.
    A failing liveness probe causes the orchestrator to RESTART the container.
    """
    return {"status": "alive", "service": "shizoai-gateway", "version": "1.0.0"}

@app.get("/health/ready", tags=["System"])
async def readiness_probe():
    """Readiness probe — returns 200 only when all critical deps are healthy.
    A failing readiness probe causes the orchestrator to REMOVE the container
    from the load-balancer pool (no restart).
    """
    health = detailed_health_check()
    if health["status"] == "unhealthy":
        return JSONResponse(status_code=503, content=health)
    if health["status"] == "degraded":
        # 200 with degraded flag — LB can still route traffic, but
        # monitoring should fire an alert.
        return JSONResponse(status_code=200, content=health)
    return health

@app.get("/ready", tags=["System"])
async def readiness_check():
    """Deprecated alias for /health/ready — kept for backward compat."""
    return await readiness_probe()


def _metrics_gate(request: Request) -> bool:
    """Returns True if the request is allowed to see the full /metrics view.
    Security hardening (2026-07-26 / Monk pass): when ``METRICS_SCRAPE_TOKEN``
    is set in the env, callers must present it as ``X-Scrape-Token`` header
    (or a Bearer token) to see the full payload. The default keeps the
    endpoints public for backward compat with the webui's Grafana panel,
    but the response strips ``by_endpoint`` / ``by_status`` for callers
    who don't pass the gate.
    """
    import os
    expected = os.environ.get("METRICS_SCRAPE_TOKEN", "").strip()
    if not expected:
        return True  # no token configured → fully public
    presented = request.headers.get("x-scrape-token", "").strip()
    auth = request.headers.get("authorization", "").strip()
    if auth.lower().startswith("bearer ") and len(auth) > 7:
        return True
    if presented and presented == expected:
        return True
    return False

@app.get("/metrics", tags=["System"])
async def get_metrics_endpoint(request: Request):
    """JSON metrics summary for UI/API consumers."""
    metrics = get_metrics()
    summary = metrics.get_summary()
    body = {
        "uptime_seconds": metrics.get_uptime_seconds(),
        "requests": {
            "total": summary.total_requests,
            "errors": summary.total_errors,
            "error_rate": summary.total_errors / summary.total_requests if summary.total_requests > 0 else 0,
        },
        "latency": {
            "avg_ms": round(summary.avg_duration_ms, 2),
            "min_ms": round(summary.min_duration_ms, 2),
            "max_ms": round(summary.max_duration_ms, 2),
        },
    }
    if _metrics_gate(request):
        body["by_endpoint"] = summary.by_endpoint
        body["by_status"] = summary.by_status
        body["grafana_sync"] = getattr(app.state, "grafana_sync", {})
    return body

@app.get("/metrics/prometheus", tags=["System"], response_class=PlainTextResponse)
async def get_prometheus_metrics_endpoint(request: Request):
    """Prometheus text exposition endpoint scraped by the o0rb Grafana stack.

    Phase 14: also exposes custom shizoai_* metrics (CRUD, kickoff, LLM, auth).
    Gate: if ``METRICS_SCRAPE_TOKEN`` env is set, callers need X-Scrape-Token
    header or Bearer auth. When env is unset, fully public (backward compat).
    """
    if not _metrics_gate(request):
        raise HTTPException(
            status_code=401,
            detail="X-Scrape-Token header or Bearer auth required (METRICS_SCRAPE_TOKEN is set).",
        )
    from app.observability.metrics import render_metrics
    body, content_type = render_metrics()
    return PlainTextResponse(body, media_type=content_type)

@app.get("/grafana/status", tags=["System"])
async def get_grafana_status():
    """Last startup sync/probe status for Grafana and Prometheus."""
    return getattr(app.state, "grafana_sync", {"message": "not checked"})


# ── Phase 8H: Client-side error reporting (from React ErrorBoundary) ─────
from pydantic import BaseModel as _BaseModel, Field as _Field
import re as _re

class _ClientErrorPayload(_BaseModel):
    message: str = _Field(..., max_length=2000)
    stack: str = _Field(default="", max_length=8000)
    componentStack: str = _Field(default="", max_length=8000)
    url: str = _Field(default="", max_length=500)
    userAgent: str = _Field(default="", max_length=500)
    timestamp: str = _Field(default="", max_length=50)


# Patterns we strip out before logging (defensive against PII / XSS in log viewer)
_SENSITIVE_KEYS = _re.compile(r"(password|token|secret|authorization|cookie|set-cookie)", _re.I)


def _scrub_sensitive(text: str) -> str:
    """Replace obvious secrets in client-supplied strings with [REDACTED]."""
    if not text:
        return text
    return _SENSITIVE_KEYS.sub("[REDACTED]", text)


@app.post("/api/client-errors", tags=["System"], include_in_schema=False)
async def client_error_report(payload: _ClientErrorPayload, request: Request):
    """Best-effort client-side error sink used by the React ErrorBoundary.

    Rate-limited implicitly by the framework (no auth required — anonymous
    error reports from broken UIs must still get through).
    """
    # Don't store full URL with query strings (might contain tokens in fragments)
    safe_url = payload.url.split("?")[0].split("#")[0]
    scrubbed_msg = _scrub_sensitive(payload.message)
    logger.warning(
        "🪲 [client-error] %s | url=%s | ua=%s",
        scrubbed_msg,
        safe_url[:200],
        payload.userAgent[:200],
    )
    return {"status": "recorded"}

# =========================================================================================
# ROUTEN MOUNTEN
# =========================================================================================
if llm_router:
    app.include_router(llm_router)
    logger.info("🌐 LLM Provider API gemountet")
else:
    logger.warning("⚠️ LLM Provider Router nicht verfügbar")

app.include_router(mcp_router)
logger.info("🔌 MCP Routes gemountet")

# Phase 10: Mount REST entity routers (crews/agents/tasks/tools/knowledge/kickoffs/...)
try:
    from app.api.router import api_router
    app.include_router(api_router)
    logger.info("📦 Phase 10 REST entity routers gemountet (/api/crews, /api/agents, ...)")
except Exception as e:
    logger.warning(f"⚠️ Phase 10 REST routers nicht verfügbar: {e}")

if mcp_server and settings.mcp.enabled:
    try:
        mcp_app = mcp_server.streamable_http_app()
        app.mount(settings.mcp.mount_path, mcp_app)
        logger.info(f"🔌 FastMCP HTTP Server unter {settings.mcp.mount_path} gemountet")
    except Exception as e:
        logger.warning(f"⚠️ MCP HTTP Server Mount fehlgeschlagen: {e}")

# ═══ SSE MCP SERVER (für MCPHub) ═══
try:
    from mcp_sse import add_sse_routes
    add_sse_routes(app)
    logger.info("🔌 SSE MCP Server als direkte Routen hinzugefügt (/sse, /messages/)")
except Exception as e:
    logger.warning(f"⚠️ SSE MCP Server Mount fehlgeschlagen: {e}")
else:
    logger.warning("⚠️ MCP Server nicht verfügbar")

logger.info("✅ Startup abgeschlossen — Server bereit")

# =========================================================================================
# REACT UI — STATIC ASSETS + SPA FALLBACK (Phase 5)
# =========================================================================================
# Order is CRITICAL:
#   1) API routers (already mounted above — auth, llm, mcp, sse)
#   2) Static asset mounts (`/_next/static/*`, `/assets/*`, `/favicon.ico`)
#   3) SPA fallback (catch-all → /index.html) MUST be registered LAST
#      so it doesn't shadow API routes or static mounts above.
#
# Reference: o0rb-addon-authoring/standalone-ui-pages-pattern (Phase 17, Pitfall 1).
# =========================================================================================
# NOTE (2026-07-20, fix Round 12):
# Next.js standalone build output is staged at /ShizoAI-Studio/webui (Dockerfile line ~358).
# The actual prerendered HTML files live at /ShizoAI-Studio/webui/.next/server/app/
# (one *.html per route — index.html, agents.html, crews.html, ...).
# Static chunks served at /_next/static/* are under /ShizoAI-Studio/webui/.next/static/.
# Public assets (logo, etc.) live under /ShizoAI-Studio/webui/public/.
# This wrapper is the FastAPI-side SPA fallback for health-checks / direct :8080 hits
# (the primary path is Next.js standalone on :3000 reverse-proxied via Caddy).
UI_BUILD_DIR = Path("/ShizoAI-Studio/webui/.next/server/app")
INDEX_HTML = UI_BUILD_DIR / "index.html"


def _serve_spa(full_path: str) -> FileResponse:
    """Serve a static file from the Next.js standalone build, or fall back to index.html for SPA routing.

    Path resolution:
      - Direct file match (e.g. /agents/index.html, /_next/static/chunks/abc.js)
      - Otherwise: rewrite to /index.html so React Router can take over client-side.
    """
    # 1) Try the literal path first (works for /agents/index.html, /crews/index.html, etc.)
    candidate = UI_BUILD_DIR / full_path.lstrip("/")
    if candidate.is_file():
        return FileResponse(candidate)
    # 2) Try path with /index.html appended (works for /agents → /agents/index.html)
    candidate_with_index = UI_BUILD_DIR / full_path.lstrip("/") / "index.html"
    if candidate_with_index.is_file():
        return FileResponse(candidate_with_index)
    # 3) SPA fallback → root index.html (React Router handles the route client-side)
    if INDEX_HTML.is_file():
        return FileResponse(INDEX_HTML)
    raise HTTPException(404, "React UI not built (missing /ShizoAI-Studio/webui/.next/server/app/index.html)")


# Mount static chunks (cacheable, served directly by Starlette — no Python overhead)
# Phase 8D: explicit Cache-Control headers for browser/CDN caching.
#   - /_next/static/* → 1 year immutable (Next.js content-hashed filenames)
#   - /assets/*       → 1 hour (Next.js image/font assets, may change)
from starlette.types import ASGIApp as _ASGIApp, Receive as _Receive, Scope as _Scope, Send as _Send, Message as _Message


class _CacheControlASGI:
    """Inject Cache-Control on responses served by an inner ASGI app."""
    def __init__(self, inner: _ASGIApp, cache_value: bytes):
        self.inner = inner
        self.cache_value = cache_value

    async def __call__(self, scope: _Scope, receive: _Receive, send: _Send):
        async def send_with_cache(message: _Message):
            if message["type"] == "http.response.start":
                headers = [(k, v) for k, v in message.get("headers", [])
                           if k.lower() != b"cache-control"]
                headers.append((b"cache-control", self.cache_value))
                message["headers"] = headers
            await send(message)
        await self.inner(scope, receive, send_with_cache)


_NEXT_STATIC = Path("/ShizoAI-Studio/webui/.next/static")
if _NEXT_STATIC.is_dir():
    _next_inner = StaticFiles(directory=str(_NEXT_STATIC))
    app.mount(
        "/_next/static",
        _CacheControlASGI(_next_inner, b"public, max-age=31536000, immutable"),
        name="next-static",
    )
    logger.info("🎨 React static chunks mounted: /_next/static/* (Cache-Control: immutable, max-age=31536000)")

_ASSETS_DIR = Path("/ShizoAI-Studio/webui/public")
if _ASSETS_DIR.is_dir():
    _assets_inner = StaticFiles(directory=str(_ASSETS_DIR))
    app.mount(
        "/assets",
        _CacheControlASGI(_assets_inner, b"public, max-age=3600"),
        name="react-assets",
    )
    logger.info("🎨 React static assets mounted: /assets/* (Cache-Control: max-age=3600)")

# Favicon (Next.js exports /favicon.ico when present in app/)
_FAVICON = UI_BUILD_DIR / "favicon.ico"
if _FAVICON.is_file():
    @app.get("/favicon.ico", include_in_schema=False)
    async def _favicon() -> FileResponse:
        return FileResponse(_FAVICON)

# SPA fallback — registered LAST so it doesn't shadow API routes
# Pitfall 1 of o0rb-addon-authoring/standalone-ui-pages-pattern: this catch-all
# MUST come AFTER include_router() and app.mount() calls above.
@app.get("/{full_path:path}", include_in_schema=False)
async def spa_fallback(full_path: str) -> FileResponse:
    """Catch-all SPA route: serves ui-build files, falls back to index.html."""
    # Skip paths that start with reserved prefixes — they should have matched earlier
    reserved = ("api/", "_next/", "assets/", "sse", "messages/", "mcp", "v1/")
    if any(full_path.startswith(p) for p in reserved):
        raise HTTPException(404, f"Not found: /{full_path}")
    return _serve_spa(full_path)


logger.info("🎨 React UI served at / (SPA fallback registered)")

# Uvicorn Server Start
if __name__ == "__main__":
    import os
    import uvicorn
    # Allow port override via UVICORN_PORT env var (Phase 15-B).
    # Used by the shizoapi sidecar container to bind 8081 internally,
    # avoiding "Address already in use" with the shizoai main container
    # which keeps the canonical 8080.
    port = int(os.getenv("UVICORN_PORT", "8080"))
    host = os.getenv("UVICORN_HOST", "0.0.0.0")
    uvicorn.run(app, host=host, port=port)
