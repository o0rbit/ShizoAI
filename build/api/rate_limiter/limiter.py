"""
Rate Limiter — Redis-Backed with In-Memory Fallback
====================================================

Phase 8F (2026-07-06): rate limiting now prefers Redis (sliding window in a
ZSET via Lua script) so it works correctly across multiple replicas. If
Redis is not configured or unreachable, falls back to the in-memory bucket.

Sliding Window algorithm:
  1. ZREMRANGEBYSCORE — drop entries older than now-window
  2. ZCARD — count what's left
  3. If under limit: ZADD + EXPIRE (refresh TTL)
  4. Return allowed/remaining/reset/retry_after

Configuration:
- Set REDIS_URL in env (e.g. redis://default:****@shizoai-redis:6379/0) to enable.
- Without it, the limiter uses in-memory buckets (single-replica only).

Headers returned (Phase 8F):
- X-RateLimit-Limit      — max requests per window
- X-RateLimit-Remaining  — slots left in current window
- X-RateLimit-Reset      — epoch seconds when oldest entry leaves window
- Retry-After            — seconds until next slot opens (only on 429)
"""
import logging
import time
from collections import defaultdict
from typing import Optional, Callable
from dataclasses import dataclass, field
from fastapi import Request, HTTPException
from functools import wraps

logger = logging.getLogger("shizoai_gateway")

# ── Default Limits ──
DEFAULT_LIMITS = {
    "default": {"requests": 100, "window": 60},      # 100/min
    "chat": {"requests": 20, "window": 60},          # 20/min
    "order": {"requests": 10, "window": 60},          # 10/min
    "health": {"requests": 300, "window": 60},        # 300/min (für Healthchecks)
    "auth": {"requests": 5, "window": 60},            # 5/min — anti-brute-force (Phase 8E)
    "auth_oidc": {"requests": 10, "window": 60},      # 10/min — OIDC redirect chains
}


@dataclass
class Bucket:
    """Token Bucket für eine Quelle (IP/API-Key)."""
    tokens: float
    last_refill: float
    requests: list = field(default_factory=list)  # Sliding window
    
    def consume(self, cost: float = 1.0) -> bool:
        """
        Versucht Tokens zu verbrauchen.
        Returns True wenn genug Tokens verfügbar sind.
        """
        now = time.time()
        self._refill(now)
        
        if self.tokens >= cost:
            self.tokens -= cost
            self.requests.append(now)
            return True
        return False
    
    def _refill(self, now: float):
        """Füllt Tokens basierend auf der vergangenen Zeit auf."""
        # Token werden kontinuierlich aufgefüllt (proportional zur Zeit)
        elapsed = now - self.last_refill
        refill_amount = elapsed * (self.rate)
        self.tokens = min(self.max_tokens, self.tokens + refill_amount)
        self.last_refill = now
    
    @property
    def rate(self) -> float:
        return self.max_tokens / self.window
    
    @property
    def max_tokens(self) -> float:
        return self._max_tokens
    
    @max_tokens.setter
    def max_tokens(self, value: float):
        self._max_tokens = value
    
    @property
    def window(self) -> float:
        return self._window
    
    @window.setter
    def window(self, value: float):
        self._window = value


class RateLimiter:
    """
    Two-tier rate limiter:
      - Primary:   Redis-backed sliding window (multi-replica correct)
      - Fallback:  In-memory bucket (single replica only, but always available)

    The RedisLimiter is created at __init__ time. If REDIS_URL is unset or
    Redis is unreachable, `_redis.enabled` is False and every check uses
    the in-memory bucket silently.
    """

    def __init__(self, limits: dict = None):
        self.limits = limits or DEFAULT_LIMITS
        self.buckets: dict[str, Bucket] = defaultdict(self._create_bucket)
        self.enabled = True

        # Try to enable Redis backend (lazy import so the file works
        # in tests without redis-py installed)
        self._redis = None
        try:
            from rate_limiter.redis_backend import RedisRateLimiter
            self._redis = RedisRateLimiter()
        except Exception as e:
            logger.warning(f"⚠️  Redis backend unavailable, using in-memory only: {e}")

        backend = "redis+memory" if self._redis and self._redis.enabled else "memory-only"
        logger.info(f"⏱️ Rate Limiter initialisiert (backend={backend})")
    
    def _create_bucket(self) -> Bucket:
        """Defaultdict factory for the default policy. Phase 8F note: only used as
        initial seeding — actual bucket re-creation uses _make_bucket() which
        takes the real limit_type config into account."""
        default = self.limits.get("default", {"requests": 100, "window": 60})
        bucket = Bucket(
            tokens=default["requests"],
            last_refill=time.time(),
            requests=[],
        )
        bucket.max_tokens = default["requests"]   # via @property setter
        bucket.window = default["window"]         # via @property setter
        return bucket

    def _make_bucket(self, max_requests: int, window: int) -> Bucket:
        """Create a Bucket sized for a specific limit_type.

        Note: `_max_tokens` and `_window` are plain instance attributes (not
        dataclass fields) accessed via the @property setters. We set them
        BEFORE the dataclass init by creating the instance, then assigning
        through the property setter. This avoids the "unexpected kwarg" error
        the original buggy implementation triggered."""
        bucket = Bucket(
            tokens=max_requests,
            last_refill=time.time(),
            requests=[],
        )
        bucket.max_tokens = max_requests  # uses @max_tokens.setter
        bucket.window = window            # uses @window.setter
        return bucket
    
    def _get_key(self, request: Request, api_key: str = None) -> str:
        """
        Generiert einen eindeutigen Key für die Rate-Limit-Zuordnung.
        Priorisiert API-Key über IP (API-Key ist spezifischer).
        """
        if api_key:
            return f"key:{api_key}"
        
        # Fallback auf IP
        client_ip = request.client.host if request.client else "unknown"
        forwarded = request.headers.get("X-Forwarded-For", "").split(",")[0].strip()
        if forwarded:
            client_ip = forwarded
        return f"ip:{client_ip}"
    
    def check_rate_limit(
        self,
        request: Request,
        limit_type: str = "default",
        api_key: str = None
    ) -> tuple[bool, dict]:
        """
        Check whether a request is allowed under the limit_type policy.

        Returns: (is_allowed, info_dict with limit/remaining/reset/window/backend)

        Backend selection:
        1. If Redis backend enabled → try Redis first
        2. On Redis miss/error → fall back to in-memory bucket
        """
        if not self.enabled:
            return True, {"remaining": -1, "reset": -1, "limit": -1, "backend": "disabled"}

        key = self._get_key(request, api_key)
        limit_config = self.limits.get(limit_type, self.limits["default"])
        max_req = limit_config["requests"]
        window = limit_config["window"]

        # ── 1. Try Redis backend first ──
        if self._redis and self._redis.enabled:
            result = self._redis.check(
                route=limit_type, source_key=key,
                max_requests=max_req, window=window,
            )
            if result.backend == "redis":
                info = {
                    "limit": result.limit,
                    "remaining": result.remaining,
                    "reset": result.reset_at,
                    "window": window,
                    "backend": "redis",
                }
                return result.allowed, info
            # If backend == "redis-degraded", fall through to in-memory

        # ── 2. In-memory fallback ──
        if key not in self.buckets:
            self.buckets[key] = self._make_bucket(max_req, window)

        bucket = self.buckets[key]
        allowed = bucket.consume()

        now = time.time()
        oldest_in_window = now - window
        bucket.requests = [r for r in bucket.requests if r > oldest_in_window]

        remaining = max(0, int(bucket.tokens))
        reset = int(now + window)

        info = {
            "limit": max_req,
            "remaining": remaining,
            "reset": reset,
            "window": window,
            "backend": "memory",
        }
        return allowed, info

    def redis_health(self) -> dict:
        """Expose Redis backend health for /health endpoint."""
        if self._redis is None:
            return {"enabled": False, "status": "not-configured"}
        return self._redis.health()
    
    def get_limits(self) -> dict:
        """Gibt die konfigurierten Limits zurück."""
        return {
            name: {"requests": config["requests"], "window": config["window"]}
            for name, config in self.limits.items()
        }


# ── Global Rate Limiter Instance ──
_rate_limiter: Optional[RateLimiter] = None

def get_rate_limiter() -> RateLimiter:
    """Gibt die globale Rate Limiter Instanz zurück."""
    global _rate_limiter
    if _rate_limiter is None:
        _rate_limiter = RateLimiter()
    return _rate_limiter

def rate_limit(limit_type: str = "default"):
    """
    Decorator for rate-limited endpoints.

    Usage:
        @app.get("/chat")
        @rate_limit("chat")
        async def chat():
            ...
    """
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, request: Request = None, **kwargs):
            limiter = get_rate_limiter()

            # Extract API key from header if present
            api_key = request.headers.get("X-Api-Key") if request else None

            allowed, info = limiter.check_rate_limit(request, limit_type, api_key)

            if not allowed:
                logger.warning(
                    f"⏱️ Rate limit exceeded: {limit_type} from "
                    f"{request.client.host if request else 'unknown'} "
                    f"(backend={info.get('backend', '?')})"
                )
                retry_after = info.get("window", 60)
                raise HTTPException(
                    status_code=429,
                    detail={
                        "error": "Too Many Requests",
                        "message": f"Rate limit exceeded for {limit_type}",
                        "retry_after": info["reset"],
                        "backend": info.get("backend", "?"),
                    },
                    headers={
                        "Retry-After": str(retry_after),
                        "X-RateLimit-Limit": str(info["limit"]),
                        "X-RateLimit-Remaining": "0",
                        "X-RateLimit-Reset": str(info["reset"]),
                    },
                )

            # Call the actual handler
            response = await func(*args, request=request, **kwargs)

            # Add rate-limit headers to successful responses
            if hasattr(response, "headers"):
                response.headers["X-RateLimit-Limit"] = str(info["limit"])
                response.headers["X-RateLimit-Remaining"] = str(info["remaining"])
                response.headers["X-RateLimit-Reset"] = str(info["reset"])

            return response

        return wrapper
    return decorator
