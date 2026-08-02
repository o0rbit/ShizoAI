"""
FastAPI Dependencies (Phase 10, 2026-07-06)
=============================================
Shared dependencies for all routers:
- Authentication (BetterAuth + OIDC, Phase 7)
- Database connection (with role-based filtering)
- Rate limiting (per-user)
- Pagination

Pattern: dependencies are declared with `Depends(...)` in route signatures.
FastAPI resolves them at request time, before the route handler runs.

**Phase 10 improvements over OLD pg_*.py:**
- Single auth dependency (vs. per-page session_state checks)
- Type-safe (Pydantic schemas) — auto-validates request bodies
- Async-native (no DB connection-per-request leaks; uses FastAPI's generator pattern)
"""
from __future__ import annotations

import logging
import uuid
from datetime import datetime, timedelta
from typing import Annotated, Any, Optional

from fastapi import Depends, HTTPException, Header, Query, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import text

from app.db.database import get_db_connection, get_engine

logger = logging.getLogger("shizoai.api.deps")

# ═══════════════════════════════════════════════════════════════════════
# AUTH
# ═══════════════════════════════════════════════════════════════════════
_bearer = HTTPBearer(auto_error=False)


async def get_current_user(
    request: Request,
    creds: Optional[HTTPAuthorizationCredentials] = Depends(_bearer),
) -> dict:
    """Resolve current user from BetterAuth token (cookie or Bearer header).

    Returns dict with at least: {"id": str, "email": str, "is_admin": bool}

    Raises 401 if no valid token.

    Token resolution order:
    1. httpOnly cookie `shizoai_session` (browser requests)
    2. Authorization: Bearer <token> (API calls)
    """
    from app.core import auth as core_auth  # late import (avoid circular)
    token = None
    # 1. Cookie
    token = request.cookies.get("shizoai_session")
    # 2. Bearer header
    if not token and creds:
        token = creds.credentials
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    payload = core_auth.verify_token(token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        )

    # app.core.auth.mint_token/verify_token uses the canonical BetterAuth-ish
    # shape {"subject": ..., "username": ..., "is_admin": ...}. Older deps.py
    # expected JWT-style "sub", which broke OIDC/httpOnly cookie sessions for
    # every entity endpoint while /api/auth/me worked.
    user_id = str(payload.get("subject") or payload.get("sub") or "")
    username = payload.get("username") or ""
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token missing subject",
        )

    # Native/env admin token uses subject 0 and does not necessarily have a DB row.
    if user_id == "0":
        return {
            "id": "0",
            "username": username,
            "email": None,
            "display_name": username,
            "is_admin": bool(payload.get("is_admin", False)),
        }

    # DB-backed OIDC/native users live in shizoai_users and are resolved through
    # app.core.auth to avoid schema drift with the Phase 7 auth tables.
    user = core_auth.get_user_by_username(username) if username else None
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )

    # Normalize id and carry over token claims.
    user["id"] = str(user["id"])
    user["is_admin"] = bool(user.get("is_admin", payload.get("is_admin", False)))
    return user


async def get_current_user_optional(
    request: Request,
    creds: Optional[HTTPAuthorizationCredentials] = Depends(_bearer),
) -> Optional[dict]:
    """Same as get_current_user but returns None instead of raising 401."""
    try:
        return await get_current_user(request, creds)
    except HTTPException:
        return None


async def require_admin(
    user: dict = Depends(get_current_user),
) -> dict:
    """Require admin user. Use as dependency on admin-only endpoints."""
    if not user.get("is_admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required",
        )
    return user


# ═══════════════════════════════════════════════════════════════════════
# PAGINATION
# ═══════════════════════════════════════════════════════════════════════
class Pagination:
    """Standard pagination params."""
    def __init__(
        self,
        limit: int = Query(50, ge=1, le=500, description="Max items to return"),
        offset: int = Query(0, ge=0, description="Number of items to skip"),
    ):
        self.limit = limit
        self.offset = offset


PaginationDep = Annotated[Pagination, Depends(Pagination)]


# ═══════════════════════════════════════════════════════════════════════
# REQUEST CONTEXT
# ═══════════════════════════════════════════════════════════════════════
async def get_request_id(request: Request) -> str:
    """Get or generate a request ID. Set by middleware earlier in the chain."""
    rid = getattr(request.state, "request_id", None)
    if not rid:
        rid = uuid.uuid4().hex[:16]
        request.state.request_id = rid
    return rid


RequestIdDep = Annotated[str, Depends(get_request_id)]


# ═══════════════════════════════════════════════════════════════════════
# PERMISSION HELPERS
# ═══════════════════════════════════════════════════════════════════════
def ensure_owner(user: dict, resource_user_id: Optional[str], allow_admin: bool = True) -> None:  # noqa: ARG001
    """Ensure the current user can act on a resource.

    Bug #218-GLOBAL-CONTENT (2026-07-23):
    All content is shared. There is no ownership constraint anymore. Every
    authenticated user may mutate any shared resource. The legacy owner
    match (resource_user_id == user["id"]) and the admin-bypass are kept
    for compatibility but are effectively always True.
    """
    return  # everyone can mutate everything — content is global


def user_filter(user: dict, admin_sees_all: bool = True) -> Optional[str]:  # noqa: ARG001
    """ALL CONTENT IS GLOBAL — NO per-user filtering.

    Bug #218-GLOBAL-CONTENT (2026-07-23):
    User demanded that ALL crews, agents, tasks, tools, knowledge sources,
    templates, LLM providers and kanban boards be SHARED across all users.
    No resource is owner-scoped. This function returns None for every caller
    so that endpoints render the full shared pool.

    The `admin_sees_all` flag is kept for backwards compatibility but is
    effectively always True now — there is no per-user partition anymore.
    The `user_id` column on every table still exists (nullable text) and
    is populated for audit only; it is NEVER used to filter reads.
    """
    return None  # always show full shared pool


__all__ = [
    "get_current_user",
    "get_current_user_optional",
    "require_admin",
    "Pagination",
    "PaginationDep",
    "RequestIdDep",
    "ensure_owner",
    "user_filter",
]

# Bug #49 + #50: shared datetime sanitizer for Pydantic 2 strict ISO-mode.
def _stringify_datetimes(d: dict) -> dict:
    """Convert any datetime/date values in dict to isoformat strings."""
    import datetime as _dt
    out = dict(d)
    for k, v in list(out.items()):
        if isinstance(v, (_dt.datetime, _dt.date)):
            out[k] = v.isoformat()
    return out
