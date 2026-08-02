"""
Detailed Health Checks — Readiness vs Liveness
================================================
Phase 4: Erweiterte Health Checks.
"""
import logging
import time
from dataclasses import dataclass
from typing import Optional
from enum import Enum

logger = logging.getLogger("shizoai_gateway")

class HealthStatus(str, Enum):
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"

@dataclass
class HealthCheckResult:
    name: str
    status: HealthStatus
    latency_ms: Optional[float] = None
    message: Optional[str] = None
    details: Optional[dict] = None

def check_database_health() -> HealthCheckResult:
    start = time.time()
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("session_manager", "/ShizoAI-Studio/api/session_manager.py")
        sm = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sm)
        
        with sm.engine.connect() as conn:
            conn.execute(sm.text("SELECT 1"))
        
        latency = (time.time() - start) * 1000
        
        with sm.engine.connect() as conn:
            result = conn.execute(sm.text("SELECT COUNT(*) FROM crews"))
            crew_count = result.scalar()
        
        return HealthCheckResult(
            name="database",
            status=HealthStatus.HEALTHY,
            latency_ms=round(latency, 2),
            message="Connection OK",
            details={"crew_count": crew_count}
        )
    except Exception as e:
        latency = (time.time() - start) * 1000
        return HealthCheckResult(
            name="database",
            status=HealthStatus.UNHEALTHY,
            latency_ms=round(latency, 2),
            message=str(e)
        )

def check_mcp_health() -> HealthCheckResult:
    start = time.time()
    try:
        try:
            from core_imports import mcp_server
        except ImportError:
            from api.core_imports import mcp_server
        
        if mcp_server is None:
            return HealthCheckResult(
                name="mcp_server",
                status=HealthStatus.DEGRADED,
                latency_ms=round((time.time() - start) * 1000, 2),
                message="MCP Server not initialized"
            )
        
        # FastMCP list_tools returns a coroutine in async context
        # Since we're in sync context, just check if mcp_server exists
        return HealthCheckResult(
            name="mcp_server",
            status=HealthStatus.HEALTHY,
            latency_ms=round((time.time() - start) * 1000, 2),
            message="MCP Server available",
            details={"server_type": "FastMCP"}
        )
    except Exception as e:
        return HealthCheckResult(
            name="mcp_server",
            status=HealthStatus.DEGRADED,
            latency_ms=round((time.time() - start) * 1000, 2),
            message=str(e)
        )

def check_rate_limiter_health() -> HealthCheckResult:
    start = time.time()
    try:
        try:
            from rate_limiter import get_rate_limiter
        except ImportError:
            from api.rate_limiter import get_rate_limiter

        limiter = get_rate_limiter()
        limits = limiter.get_limits()
        redis_status = limiter.redis_health() if hasattr(limiter, "redis_health") else {"enabled": False}

        # Phase 8F: rate limiter degraded if Redis is enabled but unreachable.
        redis_unhealthy = (
            redis_status.get("enabled") is True
            and redis_status.get("status") not in ("ok",)
        )
        overall = HealthStatus.DEGRADED if redis_unhealthy else HealthStatus.HEALTHY

        return HealthCheckResult(
            name="rate_limiter",
            status=overall,
            latency_ms=round((time.time() - start) * 1000, 2),
            message=f"Rate limiter ({redis_status.get('status', 'memory-only')})",
            details={"limits": limits, "enabled": limiter.enabled, "redis": redis_status},
        )
    except Exception as e:
        return HealthCheckResult(
            name="rate_limiter",
            status=HealthStatus.DEGRADED,
            latency_ms=round((time.time() - start) * 1000, 2),
            message=str(e)
        )

def detailed_health_check() -> dict:
    checks = [
        check_database_health(),
        check_mcp_health(),
        check_rate_limiter_health(),
    ]
    
    statuses = [c.status for c in checks]
    if HealthStatus.UNHEALTHY in statuses:
        overall = HealthStatus.UNHEALTHY
    elif HealthStatus.DEGRADED in statuses:
        overall = HealthStatus.DEGRADED
    else:
        overall = HealthStatus.HEALTHY
    
    return {
        "status": overall.value,
        "service": "shizoai-gateway",
        "version": "1.0.0",
        "timestamp": time.time(),
        "checks": {
            c.name: {
                "status": c.status.value,
                "latency_ms": c.latency_ms,
                "message": c.message,
                "details": c.details
            }
            for c in checks
        }
    }
