"""
Tool REST Router (Phase 10 + Phase 15 Hardening)
=================================================
CRUD for tools + state management + MCPHub integration.

Phase 15 parity endpoints: enable/disable/activate/deactivate, MCPHub list/import.

Schema reference (001_initial_schema.sql):
    tools (
        id SERIAL PRIMARY KEY,
        name TEXT NOT NULL,
        description TEXT,
        code TEXT,             -- Python source for custom tools
        parameters JSONB DEFAULT '{}',
        category TEXT,         -- free-text category
        user_id TEXT REFERENCES users(id),
        is_active BOOLEAN DEFAULT TRUE,
        created_at TIMESTAMP,
        updated_at TIMESTAMP,
        UNIQUE(name, user_id)
    )
"""
from __future__ import annotations

import json as _json
import logging
from typing import Optional, List, Dict, Any

from sqlalchemy.exc import IntegrityError
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import text

from app.api.deps import get_current_user, get_current_user_optional, ensure_owner, user_filter
from app.api.rate_limit_dep import rate_limit_write, rate_limit_expensive
from app.db.database import get_db_connection

logger = logging.getLogger("shizoai.api.tools")
router = APIRouter(prefix="/tools", tags=["tools"])


# ── Schemas ──

class Tool(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    code: Optional[str] = None
    parameters: Optional[Dict[str, Any]] = None
    category: Optional[str] = None
    user_id: Optional[str] = None
    is_active: bool = False
    enabled: bool = False  # alias for is_active (Phase 15 compat)
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class ToolCreate(BaseModel):
    name: str = Field(..., min_length=1)
    description: str = ""
    code: Optional[str] = None
    parameters: Optional[Dict[str, Any]] = None
    category: Optional[str] = None
    is_active: bool = True


class ToolUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    code: Optional[str] = None
    parameters: Optional[Dict[str, Any]] = None
    category: Optional[str] = None


class McpHubImport(BaseModel):
    name: str = Field(..., min_length=1)


# ── Helpers ──

def _row_to_tool(row) -> dict:
    d = dict(row)
    if isinstance(d.get("parameters"), str):
        try:
            d["parameters"] = _json.loads(d["parameters"])
        except Exception:
            pass
    d["enabled"] = d.get("is_active", False)
    for tf in ("created_at", "updated_at"):
        v = d.get(tf)
        if v is not None and not isinstance(v, str):
            d[tf] = str(v)
    if d.get("id") is not None:
        d["id"] = str(d["id"])
    return d


# ── CRUD ──

@router.get("", response_model=List[Tool], summary="List tools")
async def list_tools_endpoint(
    user: dict | None = Depends(get_current_user_optional),
    enabled: Optional[bool] = None,
    category: Optional[str] = None,
    limit: Optional[int] = None,
    offset: Optional[int] = None,
):
    """P32 (2026-07-20): unauthenticated callers can browse public tools.

    When `user` is None (no token / expired), we return tools with
    user_id IS NULL OR user_id = '0' — i.e. the "system" or "shared"
    tool pool — so the Tools tab renders even before login. Writes
    (create / update / delete / enable / disable) remain gated.
    """
    where, params = [], {}
    if enabled is not None:
        where.append("is_active = :en"); params["en"] = enabled
    if category:
        where.append("category = :cat"); params["cat"] = category
    if user is None:
        # anonymous: public-only
        # Anonymous: tools inserted with user_id IS NULL or '0' (the system/shared pool).
        where.append("(user_id IS NULL OR user_id = '0')")
        # Security hardening (2026-07-26 / Monk pass): unauthenticated callers
        # only see the *external MCP* surface, not the internal admin/
        # management layer.  Categories that start with "MCPHub - " are the
        # mesh-bridged tools (akel, tradeus, terra, rsshub, ...).  "Awesome
        # CrewAI Tools" and "Default CrewAI Tools" are third-party and may
        # contain admin/debug helpers whose names leak the operator toolset.
        where.append(
            "(category LIKE 'MCPHub - %' AND category <> 'MCPHub - 09-core')"
        )
    else:
        # Authenticated: ALL tools global. Bug #218-GLOBAL-CONTENT (2026-07-23):
        # no per-user filtering — everything is shared across users.
        # We still constrain to the system pool (NULL / '0') to keep the
        # scope clean; rows owned by other users are excluded by intent.
        where.append("(user_id IS NULL OR user_id = '0')")
    sql = """
        SELECT id, name, description, code, parameters, category, user_id, is_active, created_at, updated_at
        FROM tools
    """
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += " ORDER BY name"
    if limit is not None and limit > 0:
        params["lim"] = int(limit)
        params["off"] = int(offset or 0)
        sql += " LIMIT :lim OFFSET :off"
    with get_db_connection() as conn:
        rows = conn.execute(text(sql), params).mappings().all()
    return [_row_to_tool(r) for r in rows]


@router.post("", response_model=Tool, status_code=201, summary="Create tool",
             dependencies=[Depends(rate_limit_write)])
async def create_tool_endpoint(
    payload: ToolCreate,
    user: dict = Depends(get_current_user),
):
    code = payload.code or ""
    params_json = _json.dumps(payload.parameters or {})
    # Bug #97: tools.name has UNIQUE constraint. Catching IntegrityError and
    # returning 409 Conflict instead of 500 Internal Server Error.
    try:
        with get_db_connection() as conn:
            row = conn.execute(
                text("""
                    INSERT INTO tools (name, description, code, parameters, category, user_id, is_active, created_at, updated_at)
                    VALUES (:name, :desc, :code, :params, :cat, :uid, :active, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                    RETURNING id, name, description, code, parameters, category, user_id, is_active, created_at, updated_at
                """),
                {
                    "name": payload.name,
                    "desc": payload.description or "",
                    "code": code,
                    "params": params_json,
                    "cat": payload.category,
                    "uid": user["id"],
                    "active": payload.is_active,
                },
            ).mappings().first()
            conn.commit()
    except IntegrityError:
        raise HTTPException(
            status_code=409,
            detail=f"Tool with name '{payload.name}' already exists.",
        )
    return _row_to_tool(row)


@router.get("/mcphub/list", summary="List MCPHub tools (Phase 15)")
async def list_mcphub_tools(user: dict = Depends(get_current_user)):
    """Phase 15 parity: list tools available in MCPHub registry."""
    try:
        import mcphub_client
        return {"tools": mcphub_client.list_mcphub_tools() or []}
    except Exception as e:
        logger.warning(f"MCPHub list failed: {e}")
        return {"tools": [], "error": str(e)}


@router.post("/mcphub/import", response_model=Tool, status_code=201, summary="Import tool from MCPHub (Phase 15)",
                     dependencies=[Depends(rate_limit_expensive)])
async def import_mcphub_tool(
    payload: McpHubImport,
    user: dict = Depends(get_current_user),
):
    """Phase 15 parity: import a tool from MCPHub by name. Falls back to
    manual entry if the tool is not found in the MCPHub registry."""
    try:
        import mcphub_client
        available = []
        try:
            available = mcphub_client.list_mcphub_tools() or []
        except Exception:
            pass
        definition = next(
            (t for t in available if t.get("name") == payload.name),
            {"name": payload.name, "description": f"Imported from MCPHub: {payload.name}", "code": "", "parameters": {}},
        )
        code = definition.get("code") or ""
        params_json = _json.dumps(definition.get("parameters") or {})
        with get_db_connection() as conn:
            row = conn.execute(
                text("""
                    INSERT INTO tools (name, description, code, parameters, category, user_id, is_active, created_at, updated_at)
                    VALUES (:name, :desc, :code, :params, 'mcphub', :uid, TRUE, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                    ON CONFLICT (name, user_id) DO UPDATE
                    SET description = EXCLUDED.description,
                        code = EXCLUDED.code,
                        parameters = EXCLUDED.parameters,
                        updated_at = CURRENT_TIMESTAMP
                    RETURNING id, name, description, code, parameters, category, user_id, is_active, created_at, updated_at
                """),
                {
                    "name": definition.get("name", payload.name),
                    "desc": definition.get("description", ""),
                    "code": code,
                    "params": params_json,
                    "uid": user["id"],
                },
            ).mappings().first()
            conn.commit()
        return _row_to_tool(row)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"MCPHub import failed: {e}")


@router.get("/{tool_id}", response_model=Tool, summary="Get tool")
async def get_tool_endpoint(
    tool_id: int,
    user: dict = Depends(get_current_user),
):
    with get_db_connection() as conn:
        row = conn.execute(
            text("""
                SELECT id, name, description, code, parameters, category, user_id, is_active, created_at, updated_at
                FROM tools WHERE id = :id
            """),
            {"id": tool_id},
        ).mappings().first()
    if not row:
        raise HTTPException(status_code=404, detail="Tool not found")
    return _row_to_tool(row)


@router.patch("/{tool_id}", response_model=Tool, summary="Update tool")
async def update_tool_endpoint(
    tool_id: int,
    payload: ToolUpdate,
    user: dict = Depends(get_current_user),
):
    # Bug #47: tool ownership check via ensure_owner.
    from app.api.deps import ensure_owner
    with get_db_connection() as conn:
        row = conn.execute(
            text("SELECT user_id FROM tools WHERE id = :id"), {"id": tool_id}
        ).mappings().first()
        if not row:
            raise HTTPException(status_code=404, detail="Tool not found")
        ensure_owner(user, row.get("user_id"))
    updates = payload.model_dump(exclude_unset=True)
    params = {}
    sets = []
    for k, v in updates.items():
        if k == "parameters":
            params["params"] = _json.dumps(v)
            sets.append("parameters = :params")
        else:
            params[k] = v
            sets.append(f"{k} = :{k}")
    if not sets:
        raise HTTPException(status_code=400, detail="No fields to update")
    params["id"] = tool_id
    sets.append("updated_at = CURRENT_TIMESTAMP")
    with get_db_connection() as conn:
        row = conn.execute(
            text(f"""
                UPDATE tools SET {', '.join(sets)} WHERE id = :id
                RETURNING id, name, description, code, parameters, category, user_id, is_active, created_at, updated_at
            """),
            params,
        ).mappings().first()
        conn.commit()
    if not row:
        raise HTTPException(status_code=404, detail="Tool not found")
    return _row_to_tool(row)


@router.delete("/{tool_id}", summary="Delete tool")
async def delete_tool_endpoint(
    tool_id: int,
    user: dict = Depends(get_current_user),
):
    # Bug #42: tool ownership check — tools have user_id column, ensure_owner.
    from app.api.deps import ensure_owner
    with get_db_connection() as conn:
        row = conn.execute(
            text("SELECT user_id FROM tools WHERE id = :id"), {"id": tool_id}
        ).mappings().first()
        if not row:
            raise HTTPException(status_code=404, detail="Tool not found")
        ensure_owner(user, row.get("user_id"))
        result = conn.execute(text("DELETE FROM tools WHERE id = :id"), {"id": tool_id})
        conn.commit()
    return {"deleted": 1}


# ── State management (Phase 15 parity) ──

@router.post("/{tool_id}/enable", response_model=Tool, summary="Enable tool")
async def enable_tool(tool_id: int, user: dict = Depends(get_current_user)):
    return _set_tool_state(tool_id, is_active=True)


@router.post("/{tool_id}/disable", response_model=Tool, summary="Disable tool")
async def disable_tool(tool_id: int, user: dict = Depends(get_current_user)):
    return _set_tool_state(tool_id, is_active=False)


@router.post("/{tool_id}/activate", response_model=Tool, summary="Activate tool")
async def activate_tool(tool_id: int, user: dict = Depends(get_current_user)):
    return _set_tool_state(tool_id, is_active=True)


@router.post("/{tool_id}/deactivate", response_model=Tool, summary="Deactivate tool")
async def deactivate_tool(tool_id: int, user: dict = Depends(get_current_user)):
    return _set_tool_state(tool_id, is_active=False)


def _set_tool_state(tool_id: int, is_active: bool) -> dict:
    with get_db_connection() as conn:
        row = conn.execute(
            text("""
                UPDATE tools SET is_active = :act, updated_at = CURRENT_TIMESTAMP
                WHERE id = :id
                RETURNING id, name, description, code, parameters, category, user_id, is_active, created_at, updated_at
            """),
            {"id": tool_id, "act": is_active},
        ).mappings().first()
        conn.commit()
    if not row:
        raise HTTPException(status_code=404, detail="Tool not found")
    return _row_to_tool(row)
