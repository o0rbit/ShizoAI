"""
Env Var REST Router (Phase 10, 2026-07-06)
===========================================
Encrypted environment variable storage. API keys, secrets, etc.

Phase 10 improvements over OLD pg_env.py:
- Never return plaintext value in list (only metadata)
- Only on explicit GET-by-name (when caller has permission)
- Audit log via env_var_usage (env_store.execute_action)

Backed by `app.env.env_store` (Phase 9F port).
"""
from __future__ import annotations

import logging
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from typing import Optional

from app.api.deps import get_current_user
from app.api.rate_limit_dep import rate_limit_write
from app.api.schemas import CountResponse

logger = logging.getLogger("shizoai.api.env")
router = APIRouter(prefix="/env", tags=["env"])


# ═══════════════════════════════════════════════════════════════════════
# SCHEMAS (extra ones specific to env)
# ═══════════════════════════════════════════════════════════════════════
class EnvVarSet(BaseModel):
    """Body for PUT /env/{name}."""
    value: str
    description: Optional[str] = ""
    category: Optional[str] = None
    allowed_actions: Optional[list[str]] = None


class EnvVarOut(BaseModel):
    """Public view of env var (no plaintext value)."""
    name: str
    description: Optional[str] = ""
    category: Optional[str] = None
    allowed_actions: list[str] = []
    enabled: bool = True


class EnvVarValue(BaseModel):
    """Single-name fetch with decrypted value (audit-logged)."""
    name: str
    value: str
    enabled: bool = True


# ═══════════════════════════════════════════════════════════════════════
# ENDPOINTS
# ═══════════════════════════════════════════════════════════════════════
@router.get("", response_model=list[EnvVarOut], summary="List env var metadata")
async def list_env_endpoint(
    user: dict = Depends(get_current_user),
    enabled_only: bool = False,
):
    """List env vars WITHOUT plaintext values. Use GET /env/{name} for value."""
    from app.env import env_store
    rows = env_store.list_env_vars(enabled_only=enabled_only)
    return [
        EnvVarOut(
            name=r["name"],
            description=r.get("description", ""),
            category=r.get("category"),
            allowed_actions=r.get("allowed_actions", []) or [],
            enabled=bool(r.get("enabled", True)),
        )
        for r in rows
    ]


@router.get("/{name}", response_model=EnvVarValue, summary="Get env var with decrypted value")
async def get_env_endpoint(
    name: str,
    user: dict = Depends(get_current_user),
):
    """Fetch a single env var with decrypted value. Logs usage."""
    from app.env import env_store
    val = env_store.get_env_var(name, with_value=True)
    if val is None:
        raise HTTPException(status_code=404, detail="Env var not found")
    # Bug-O fix (2026-07-17): when decrypt fails, _row_to_dict returns
    # {value: None, _value_error: ...}. Surface that as 500 with a
    # descriptive message — the old code passed `None` straight to the
    # pydantic response model and the gateway middleware wrapped the
    # resulting ValidationError as the generic "Security check failed".
    if isinstance(val, dict) and val.get("value") is None:
        detail = val.get("_value_error", "could not decrypt env var value")
        raise HTTPException(status_code=500, detail=f"decrypt failed: {detail}")
    # Audit (Bug-P fix: pass name positional arg)
    try:
        env_store.execute_action(
            name,
            action="read",
            env_var_name=name,
            user_id=user["id"],
        )
    except Exception as e:
        logger.warning(f"Audit log failed for env read {name}: {e}")
    if isinstance(val, dict):
        return EnvVarValue(name=name, value=val.get("value", ""), enabled=val.get("enabled", True))
    return EnvVarValue(name=name, value=str(val), enabled=True)


@router.put("/{name}", response_model=CountResponse, summary="Set env var",
           dependencies=[Depends(rate_limit_write)])
async def set_env_endpoint(
    name: str,
    payload: EnvVarSet,
    user: dict = Depends(get_current_user),
):
    """Set/replace an env var. Value is AES-encrypted at rest."""
    from app.env import env_store
    existing = env_store.get_env_var(name)
    if existing:
        env_store.update_env_var(
            name,
            value=payload.value,
            description=payload.description,
            category=payload.category,
            allowed_actions=payload.allowed_actions,
        )
    else:
        env_store.create_env_var(
            name=name,
            value=payload.value,
            description=payload.description or "",
            category=payload.category,
            allowed_actions=payload.allowed_actions or [],
        )
    return CountResponse(count=1)


@router.delete("/{name}", response_model=CountResponse, summary="Delete env var",
              dependencies=[Depends(rate_limit_write)])
async def delete_env_endpoint(
    name: str,
    user: dict = Depends(get_current_user),
):
    from app.env import env_store
    # Bug-D fix (2026-07-16): admin override.  Regular users can only delete
    # their own env vars; admins (user.role == "admin") can delete any.
    target = env_store.get_env_var(name)
    if not target:
        raise HTTPException(status_code=404, detail="Env var not found")
    if user.get("role") != "admin" and target.get("created_by") not in (None, user.get("id")):
        raise HTTPException(status_code=403, detail="Admin override required")
    ok = env_store.remove_env_var(name)
    return CountResponse(count=1 if ok else 0)


# ═══════════════════════════════════════════════════════════════════════
# Bug-D fix (2026-07-16): audit-log query endpoint, admin-scoped.
# ═══════════════════════════════════════════════════════════════════════
@router.get("/usage/log", summary="Audit log (admin sees all, user sees own)")
async def usage_log_endpoint(
    user: dict = Depends(get_current_user),
    env_var_id: Optional[int] = None,
    kickoff_id: Optional[int] = None,
    limit: int = 100,
):
    """Return recent env_var_usage rows.  Admins get an unfiltered feed
    (user_id=None), regular users only see their own rows.
    """
    from app.env import env_store
    if user.get("role") == "admin":
        return env_store.get_usage_log(
            env_var_id=env_var_id, kickoff_id=kickoff_id, limit=limit,
        )
    return env_store.get_usage_log(
        env_var_id=env_var_id, kickoff_id=kickoff_id,
        user_id=user.get("id"), limit=limit,
    )