"""
Health Check Module (Phase 10, 2026-07-06)
============================================
Component-level health checks for /monitoring/health/detailed.

Returns a dict with status of each dependency:
- database: SELECT 1 query
- redis: PING (if configured)
- scheduler: APScheduler status
- oauth: at least one provider with valid token
"""
from __future__ import annotations

import logging
from typing import Optional

from sqlalchemy import text

from app.db.database import get_db_connection, get_engine

logger = logging.getLogger("shizoai.monitoring.health")


def get_detailed_health(user_id: Optional[str] = None) -> dict:
    """Detailed component health (requires auth).

    Returns dict like:
        {
            "status": "ok" | "degraded" | "down",
            "components": {
                "database": {"status": "ok", "latency_ms": 3.2},
                "redis": {"status": "ok" | "disabled" | "down", "latency_ms": 1.0},
                "scheduler": {"status": "ok", "jobs": 5},
                "oauth": {"status": "ok" | "none", "providers": ["anthropic"]},
            },
        }
    """
    components = {}
    overall = "ok"

    # 1. Database
    db_status = "down"
    db_latency = None
    try:
        import time
        start = time.perf_counter()
        with get_db_connection() as conn:
            conn.execute(text("SELECT 1"))
        db_latency = (time.perf_counter() - start) * 1000
        db_status = "ok"
    except Exception as e:
        logger.warning(f"DB health check failed: {e}")
        overall = "down"
    components["database"] = {"status": db_status}
    if db_latency is not None:
        components["database"]["latency_ms"] = round(db_latency, 2)

    # 2. Redis (if REDIS_URL set)
    redis_url = None
    try:
        from app.core.config import get_settings
        redis_url = get_settings().redis_url
    except Exception:
        pass
    if redis_url:
        try:
            import time
            import redis
            start = time.perf_counter()
            r = redis.Redis.from_url(redis_url, socket_connect_timeout=2)
            r.ping()
            latency = (time.perf_counter() - start) * 1000
            components["redis"] = {"status": "ok", "latency_ms": round(latency, 2)}
        except Exception as e:
            logger.warning(f"Redis health check failed: {e}")
            components["redis"] = {"status": "down", "error": str(e)}
            if overall == "ok":
                overall = "degraded"
    else:
        components["redis"] = {"status": "disabled"}

    # 3. Scheduler
    try:
        from app.scheduler.scheduler import get_scheduler
        sched = get_scheduler()
        jobs = len(sched.get_jobs()) if sched else 0
        components["scheduler"] = {"status": "ok" if sched else "down", "jobs": jobs}
    except Exception as e:
        logger.warning(f"Scheduler health check failed: {e}")
        components["scheduler"] = {"status": "down", "error": str(e)}
        if overall == "ok":
            overall = "degraded"

    # 4. OAuth
    try:
        from app.oauth import oauth_store
        providers = list(oauth_store.list_stored_providers().keys())
        valid = [p for p in providers if oauth_store.is_token_valid(p, margin_seconds=300)]
        components["oauth"] = {
            "status": "ok" if valid else ("none" if not providers else "expired"),
            "providers": providers,
            "valid": valid,
        }
    except Exception as e:
        components["oauth"] = {"status": "down", "error": str(e)}

    return {"status": overall, "components": components}