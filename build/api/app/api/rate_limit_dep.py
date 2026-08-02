"""
Shared rate-limit dependencies for fastapi routes.

Usage in endpoints:
    from app.api.rate_limit_dep import rate_limit_write, rate_limit_expensive

    @router.post("", dependencies=[Depends(rate_limit_write)])
    async def create_x(...):
        ...

Buckets:
  rate_limit_read       — 100/min (default), all GET endpoints
  rate_limit_write      — 30/min,  POST/PATCH/DELETE
  rate_limit_expensive  — 10/min,  heavy ops (kickoff start, import, export-app)
  rate_limit_auth       — 5/min,   login + OIDC start (anti-brute-force)
  rate_limit_admin      — 20/min,  admin-only write ops

All limits are per-user when authenticated, per-IP for anonymous endpoints.
Falls back to no-op (passthrough) when REDIS_URL is not configured.
"""
from __future__ import annotations

import logging
from typing import Callable, Optional

from fastapi import Depends, HTTPException, Request

logger = logging.getLogger("shizoai.api.rate_limit_dep")


def _rate_limit_dep(bucket: str, limit_per_min: int):
    """Build a dependency that enforces `limit_per_min` requests per minute for `bucket`."""
    async def _check(request: Request) -> None:
        try:
            from rate_limiter import get_rate_limiter
            limiter = get_rate_limiter()
            if not limiter.enabled:
                return
            # Per-IP for anonymous, or attach to limiter's own key-derivation
            # (which prefers Authorization header → per-user).
            allowed, info = limiter.check_rate_limit(request, limit_type=bucket)
            if not allowed:
                retry_after = int(info.get('reset', 60)) if isinstance(info, dict) else 60
                raise HTTPException(
                    status_code=429,
                    detail=f"Rate limit exceeded for {bucket}. Retry after {retry_after}s.",
                    headers={"Retry-After": str(retry_after)},
                )
        except HTTPException:
            raise
        except Exception as e:
            # If rate limiter is misconfigured, fail open (don't block users)
            logger.debug(f"rate_limit_dep[{bucket}] check failed: {e}")
            return
    return _check


# Pre-configured factories for common buckets
def rate_limit_read() -> Callable:
    return _rate_limit_dep("read", 100)

def rate_limit_write() -> Callable:
    return _rate_limit_dep("write", 30)

def rate_limit_expensive() -> Callable:
    return _rate_limit_dep("expensive", 10)

def rate_limit_auth() -> Callable:
    return _rate_limit_dep("auth", 5)

def rate_limit_admin() -> Callable:
    return _rate_limit_dep("admin", 20)