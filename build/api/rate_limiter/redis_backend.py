"""
Redis-Backed Sliding Window Rate Limiter (Phase 8F, 2026-07-06)
================================================================

Atomic Lua-script-based sliding-window rate limiter that runs entirely
in Redis. Used by RateLimiter when REDIS_URL is configured; otherwise
falls back to the in-memory backend in limiter.py.

Why Redis?
- Multi-instance horizontal scaling: in-memory limiter state doesn't
  share across replicas; Redis does.
- Atomicity: the Lua script runs in one Redis command, no race between
  ZREMRANGEBYSCORE + ZCARD + ZADD.
- TTL: keys auto-expire so memory doesn't grow unboundedly.

Why graceful fallback?
- Redis-down during boot shouldn't crash the gateway.
- Development without Redis still works (uses in-memory).
- Both backends share the same RedisLimiterResult dataclass so the
  rest of the code (middleware, headers) doesn't care which one ran.
"""
from __future__ import annotations

import logging
import os
import time
import uuid
from dataclasses import dataclass
from typing import Optional

logger = logging.getLogger("shizoai_gateway")

REDIS_URL = os.getenv("REDIS_URL", "")

# Atomic sliding-window check + insert. Returns:
#   {allowed (0|1), remaining, reset_at_epoch_seconds, retry_after_seconds}
_LUA_SLIDING_WINDOW = """
local key = KEYS[1]
local now = tonumber(ARGV[1])
local window = tonumber(ARGV[2])
local max_requests = tonumber(ARGV[3])
local request_id = ARGV[4]

-- 1. Drop entries outside the window
redis.call('ZREMRANGEBYSCORE', key, '-inf', now - window)

-- 2. Count what's left
local count = redis.call('ZCARD', key)

-- 3. Compute reset time (oldest entry's score + window)
local oldest = redis.call('ZRANGE', key, 0, 0, 'WITHSCORES')
local reset_at = now + window
if #oldest >= 2 then
    reset_at = tonumber(oldest[2]) + window
end

if count < max_requests then
    redis.call('ZADD', key, now, request_id)
    redis.call('EXPIRE', key, window)
    return {1, max_requests - count - 1, reset_at, 0}
else
    return {0, 0, reset_at, reset_at - now}
end
"""


@dataclass
class RedisLimiterResult:
    """Uniform result shape shared with the in-memory backend."""
    allowed: bool
    limit: int
    remaining: int
    reset_at: int      # epoch seconds when oldest entry leaves the window
    retry_after: int   # seconds until next slot opens (0 if allowed)
    backend: str       # "redis" or "memory"


class RedisRateLimiter:
    """
    Sliding-window rate limiter backed by Redis ZSETs.

    Each (route, key) pair gets its own sorted set, with members being
    unique request IDs and scores being monotonic timestamps.
    """

    def __init__(self, redis_url: str = "", key_prefix: str = "ratelimit"):
        self.redis_url = redis_url or REDIS_URL
        self.key_prefix = key_prefix
        self._client = None
        self._script_sha: Optional[str] = None
        self.enabled = bool(self.redis_url)

        if not self.enabled:
            logger.info("⏱️  RedisRateLimiter disabled (REDIS_URL not set)")
            return

        try:
            import redis  # type: ignore
            self._client = redis.Redis.from_url(
                self.redis_url,
                decode_responses=True,
                socket_connect_timeout=2.0,
                socket_timeout=2.0,
            )
            # Load Lua script eagerly so the first request isn't slowed down
            self._script_sha = self._client.script_load(_LUA_SLIDING_WINDOW)
            logger.info(f"⏱️  RedisRateLimiter ready (URL={self._redis_url_host()})")
        except Exception as e:
            logger.warning(f"⚠️  RedisRateLimiter init failed, will degrade to in-memory: {e}")
            self.enabled = False
            self._client = None

    def _redis_url_host(self) -> str:
        # Don't leak password in logs
        try:
            from urllib.parse import urlparse
            u = urlparse(self.redis_url)
            return f"{u.hostname}:{u.port or 6379}/{u.path.lstrip('/') or '0'}"
        except Exception:
            return "redis://..."

    def _ensure_script(self) -> Optional[str]:
        """Re-load the Lua script if Redis was restarted (NOSCRIPT)."""
        if self._client is None or self._script_sha is None:
            return None
        try:
            # Quick check — if the script is gone, reload.
            exists = self._client.script_exists(self._script_sha)
            if not exists or not exists[0]:
                self._script_sha = self._client.script_load(_LUA_SLIDING_WINDOW)
        except Exception as e:
            logger.warning(f"⚠️  Redis script reload failed: {e}")
            return None
        return self._script_sha

    def check(self, route: str, source_key: str, max_requests: int, window: int) -> RedisLimiterResult:
        """Check + consume a token. Returns a RedisLimiterResult."""
        if not self.enabled or self._client is None:
            # Caller decides whether to fall back to in-memory.
            return RedisLimiterResult(
                allowed=True, limit=max_requests, remaining=-1,
                reset_at=int(time.time()) + window, retry_after=0, backend="disabled",
            )

        full_key = f"{self.key_prefix}:{route}:{source_key}"
        now = time.time()
        req_id = uuid.uuid4().hex

        try:
            sha = self._ensure_script()
            if sha is None:
                raise RuntimeError("script not loaded")
            result = self._client.evalsha(
                sha, 1, full_key,
                str(now), str(window), str(max_requests), req_id,
            )
            allowed = bool(int(result[0]))
            remaining = int(result[1])
            reset_at = int(float(result[2]))
            retry_after = max(0, int(float(result[3])))
            return RedisLimiterResult(
                allowed=allowed,
                limit=max_requests,
                remaining=remaining,
                reset_at=reset_at,
                retry_after=retry_after,
                backend="redis",
            )
        except Exception as e:
            logger.warning(f"⚠️  Redis limiter check failed (failing open): {e}")
            # Fail-open: don't block traffic if Redis is sick.
            # The caller can decide to also try in-memory as a second layer.
            return RedisLimiterResult(
                allowed=True, limit=max_requests, remaining=-1,
                reset_at=int(time.time()) + window, retry_after=0, backend="redis-degraded",
            )

    def health(self) -> dict:
        """Lightweight ping + latency probe for /health endpoint."""
        if not self.enabled or self._client is None:
            return {"enabled": False, "status": "disabled", "latency_ms": None}
        start = time.time()
        try:
            pong = self._client.ping()
            latency_ms = round((time.time() - start) * 1000, 2)
            return {
                "enabled": True,
                "status": "ok" if pong else "degraded",
                "latency_ms": latency_ms,
                "url": self._redis_url_host(),
            }
        except Exception as e:
            return {
                "enabled": True,
                "status": "unreachable",
                "error": str(e),
                "latency_ms": round((time.time() - start) * 1000, 2),
                "url": self._redis_url_host(),
            }