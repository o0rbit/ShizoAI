"""
session_manager.py — Backward-compat shim for mcp_routes.py
==========================================================
PHASE_9_FULL_RUNTIME_REBUILD (2026-07-06):
  Originally (Phase 7c) this was a minimal shim for mcphub_client only.
  
  Now: full back-compat shim for mcp_routes.py. The OLD session_manager
  exposed get_crew, create_crew, get_agent, create_agent, etc. as
  module-level functions. mcp_routes.py imports them via:
    from session_manager import (get_crew, create_crew, ..., start_kickoff, ...)
  
  This file re-exports everything from the new modules so mcp_routes.py
  works without changes.

  The new home for these functions is app.crud.entities (CRUD) and
  app.db.session (kickoff lifecycle). This shim is the bridge.
"""
from __future__ import annotations

import datetime
import json
import logging
from typing import Any, List, Optional

from sqlalchemy import text

from app.db.database import get_db_connection, get_engine
from app.db import operations as _ops
from app.db.operations import (
    save_entity, load_entities, get_entity, delete_entity, count_entities, rnd_id,
)
from app.crud.entities import (
    create_crew, get_crew, list_crews, update_crew, delete_crew,
    create_agent, get_agent, list_agents, update_agent, delete_agent,
    create_task, get_task, list_tasks, update_task, delete_task,
)
from app.db import session as _session
from app.db.session import (
    create_kickoff, get_kickoff, get_kickoffs, update_kickoff_status,
    start_kickoff, stop_kickoff, pause_kickoff, resume_kickoff,
    create_human_input, answer_human_input, get_pending_human_inputs,
)

logger = logging.getLogger(__name__)

# ──────────────────────────────────────────────────────────────────────
# Tool CRUD (stored in entities.tool — same as OLD)
# ──────────────────────────────────────────────────────────────────────
def create_tool(name: str, description: str = "", parameters: Optional[dict] = None,
                category: Optional[str] = None, category_id: Optional[int] = None,
                code: Optional[str] = None, user_id: Optional[str] = None,
                is_active: bool = True) -> dict:
    """Create a tool in entities.tool + mirror to typed `tools` table.

    Bug-A fix (2026-07-16): mcphub_client._register_tool + app/templates/
    seed_tools both pass `category_id` (typed FK into tool_categories.id)
    which the old signature rejected with "unexpected keyword argument
    'category_id'". Without the typed `tools` table mirror, MCP-Sync +
    Awesome-Repo tools would be invisible in the UI (which reads from
    `tools`, not from entities.tool).

    `category_id` is the typed FK into `tool_categories.id` (set by
    ensure_category() / _ensure_category() helpers). Falls back to the
    free-text `category` string for backward compat with the legacy
    entities.tool.category field.
    """
    # Bug-F fix (2026-07-16): resolve user_id against users.id before the
    # typed-table insert (FK on tools.user_id → users.id).  We accept the
    # caller-supplied value verbatim, then probe users.id (which can be
    # the literal "system", "0", or "default" — the seeded system user is
    # id="0" per 001_initial_schema.sql).  Falls back to the seeded
    # system user when nothing matches.
    user_id_eff = None
    for cand in [user_id, "system", "0", "default"]:
        if not cand:
            continue
        try:
            row = get_db_connection().connect().execute(
                text("SELECT id FROM users WHERE id = :id LIMIT 1"),
                {"id": cand},
            ).fetchone()
            if row:
                user_id_eff = row[0]
                break
        except Exception:
            continue
    if user_id_eff is None:
        user_id_eff = "0"  # last-resort FK-safe default

    data = {
        "name": name, "description": description,
        "parameters": parameters or {}, "category": category,
        "category_id": category_id,
        "code": code, "user_id": user_id_eff, "is_active": is_active,
    }
    tool_id = "tool_" + rnd_id(8)
    save_entity("tool", tool_id, data)
    # Mirror to typed `tools` table so /api/tools (which queries the typed
    # table) can list MCP-Sync + Awesome-Repo tools alongside Default-CrewAI.
    try:
        with get_db_connection() as conn:
            conn.execute(
                text("""INSERT INTO tools(name, description, code, parameters, category, category_id, user_id, is_active)
                          VALUES (:name, :description, :code, CAST(:parameters_json AS jsonb), :category, :category_id, :user_id, :is_active)
                          ON CONFLICT(name, user_id) DO UPDATE SET
                              description=COALESCE(EXCLUDED.description, tools.description),
                              code=EXCLUDED.code,
                              parameters=EXCLUDED.parameters,
                              category=EXCLUDED.category,
                              category_id=EXCLUDED.category_id,
                              is_active=EXCLUDED.is_active,
                              updated_at=CURRENT_TIMESTAMP"""),
                {"name": name, "description": description, "code": code,
                 "parameters_json": json.dumps(parameters or {}),
                 "category": category, "category_id": category_id,
                 "user_id": user_id_eff, "is_active": is_active},
            )
            conn.commit()
    except Exception as e:
        # Don't break the create_tool call if the typed table insert fails
        # (e.g. category_id not yet a valid FK). The entities.tool row is
        # still saved — the UI will read it via /api/tools (which has a
        # typed-table-first / entities-table fallback).
        logger.warning("typed tools table mirror failed for %r: %s", name, e)
    return {"id": tool_id, **data}


def get_tool(tool_id: str) -> Optional[dict]:
    return get_entity("tool", tool_id)


def list_tools(category: Optional[str] = None) -> list:
    rows = load_entities("tool")
    if category is None or category == "__all__":
        return [{"id": r["id"], **r["data"]} for r in rows]
    return [{"id": r["id"], **r["data"]} for r in rows
            if r["data"].get("category") == category]


def update_tool(tool_id: str, **kwargs) -> Optional[dict]:
    existing = get_tool(tool_id)
    if not existing:
        return None
    existing["data"].update(kwargs)
    save_entity("tool", tool_id, existing["data"])
    return {"id": tool_id, **existing["data"]}


def delete_tool(tool_id: str) -> bool:
    return delete_entity("tool", tool_id)


# ──────────────────────────────────────────────────────────────────────
# Knowledge CRUD (stored in entities.knowledge + knowledge table)
# ──────────────────────────────────────────────────────────────────────
def create_knowledge(name: str, description: str = "", content: Optional[str] = None,
                     source_type: Optional[str] = None, source_path: Optional[str] = None,
                     metadata: Optional[dict] = None, chunk_size: int = 1000,
                     chunk_overlap: int = 200, user_id: Optional[str] = None) -> dict:
    """Create a knowledge source. Uses typed `knowledge` table for queryable fields."""
    sql = """
        INSERT INTO knowledge
            (name, description, content, source_type, source_path, metadata,
             chunk_size, chunk_overlap, user_id)
        VALUES
            (:name, :description, :content, :source_type, :source_path, :metadata,
             :chunk_size, :chunk_overlap, :user_id)
        RETURNING *
    """
    with get_db_connection() as conn:
        result = conn.execute(_ops.text(sql), {
            "name": name, "description": description, "content": content,
            "source_type": source_type, "source_path": source_path,
            "metadata": json.dumps(metadata or {}),
            "chunk_size": chunk_size, "chunk_overlap": chunk_overlap,
            "user_id": user_id,
        })
        conn.commit()
        row = result.mappings().first()
    d = dict(row)
    if isinstance(d.get("metadata"), str):
        d["metadata"] = json.loads(d["metadata"])
    return d


def get_knowledge(knowledge_id: int) -> Optional[dict]:
    """Load one knowledge source joined to its category (if any)."""
    with get_db_connection() as conn:
        result = conn.execute(text("""
            SELECT k.*, kc.name AS category_name
            FROM knowledge k
            LEFT JOIN knowledge_categories kc ON k.category_id = kc.id
            WHERE k.id = :id
        """), {"id": knowledge_id})
        row = result.mappings().first()
    if not row:
        return None
    d = dict(row)
    if isinstance(d.get("metadata"), str):
        d["metadata"] = json.loads(d["metadata"])
    # Stringify datetimes for Pydantic JSON response_model compatibility
    # (FastAPI validates the returned dict against the Knowledge schema; a
    # datetime object fails the "Input should be a valid string" check and
    # surfaces as 500 Security check failed in the error middleware.)
    for _k in ("created_at", "updated_at", "ingested_at"):
        if _k in d and hasattr(d[_k], "isoformat"):
            d[_k] = d[_k].isoformat()
    return d


def list_knowledge(user_id: Optional[str] = None, limit: int = 100) -> list:
    """List knowledge sources joined to category (if any). Newest first.

    Bug #221-KNOWLEDGE-FILTER (2026-07-23): also surface
    metadata->>'collection' as top-level `collection` field so the React UI
    can both filter and render the badge without re-parsing metadata.
    """
    sql = ("SELECT k.*, kc.name AS category_name, "
           "k.metadata->>'collection' AS collection, "
           "k.metadata->>'subfolder' AS subfolder "
           "FROM knowledge k "
           "LEFT JOIN knowledge_categories kc ON k.category_id = kc.id "
           "WHERE 1=1")
    params = {"limit": limit}
    # Bug #218-GLOBAL-CONTENT (2026-07-23): no per-user filter.
    # Knowledge sources are global — every authenticated user sees them all.
    if user_id is not None and user_id != "__SHARED__":
        sql += " AND (k.user_id = :user_id OR k.user_id IS NULL OR k.user_id = '0')"
        params["user_id"] = user_id
    sql += " ORDER BY k.created_at DESC LIMIT :limit"
    with get_db_connection() as conn:
        result = conn.execute(text(sql), params)
        rows = result.mappings().all()
    out = []
    for r in rows:
        d = dict(r)
        if isinstance(d.get("metadata"), str):
            d["metadata"] = json.loads(d["metadata"])
        if d.get("id") is not None:
            d["id"] = str(d["id"])
        for tf in ("created_at", "updated_at"):
            v = d.get(tf)
            if v is not None and not isinstance(v, str):
                d[tf] = str(v)
        out.append(d)
    return out


def delete_knowledge(knowledge_id: int) -> bool:
    with get_db_connection() as conn:
        result = conn.execute(text("DELETE FROM knowledge WHERE id = :id"), {"id": knowledge_id})
        conn.commit()
        return result.rowcount > 0


# ──────────────────────────────────────────────────────────────────────
# Result CRUD
# ──────────────────────────────────────────────────────────────────────
def create_result(crew_id: Optional[int] = None, kickoff_id: Optional[int] = None,
                  crew_name: Optional[str] = None, inputs: Optional[dict] = None,
                  result: Any = None, user_id: Optional[str] = None,
                  metadata: Optional[dict] = None) -> dict:
    sql = """
        INSERT INTO results
            (crew_id, kickoff_id, crew_name, inputs, result, user_id, metadata)
        VALUES
            (:crew_id, :kickoff_id, :crew_name, :inputs, :result, :user_id, :metadata)
        RETURNING *
    """
    with get_db_connection() as conn:
        result_row = conn.execute(text(sql), {
            "crew_id": crew_id, "kickoff_id": kickoff_id, "crew_name": crew_name,
            "inputs": json.dumps(inputs or {}, default=str),
            "result": str(result) if result is not None else None,
            "user_id": user_id, "metadata": json.dumps(metadata or {}),
        })
        conn.commit()
        row = result_row.mappings().first()
    d = dict(row)
    if isinstance(d.get("inputs"), str):
        d["inputs"] = json.loads(d["inputs"])
    if isinstance(d.get("metadata"), str):
        d["metadata"] = json.loads(d["metadata"])
    return d


def get_results(crew_id: Optional[int] = None, user_id: Optional[str] = None,
                limit: int = 50, date_from: Optional[str] = None,
                date_to: Optional[str] = None) -> list:
    """List results with optional filters.

    Bug fix (2026-07-30): the UI was showing `status` and `started_at` as
    missing/empty because the results table has no status/timestamp columns
    of its own — those live on kickoff_history. We now LEFT JOIN that table
    so the UI can show real status and durations.
    """
    sql = """
        SELECT r.*, kh.status AS kickoff_status, kh.started_at, kh.finished_at,
               kh.duration_seconds
        FROM results r
        LEFT JOIN kickoff_history kh ON kh.id = r.kickoff_id
        WHERE 1=1
    """
    params: dict = {"limit": limit}
    if crew_id is not None:
        sql += " AND r.crew_id = :crew_id"
        params["crew_id"] = crew_id
    if user_id is not None:
        sql += " AND r.user_id = :user_id"
        params["user_id"] = user_id
    if date_from is not None:
        sql += " AND r.created_at >= :date_from"
        params["date_from"] = date_from
    if date_to is not None:
        sql += " AND r.created_at <= :date_to"
        params["date_to"] = date_to
    sql += " ORDER BY r.created_at DESC LIMIT :limit"
    with get_db_connection() as conn:
        result = conn.execute(text(sql), params)
        rows = result.mappings().all()
    out = []
    for r in rows:
        d = dict(r)
        # Normalize status field: prefer kickoff_status, fall back to result text
        if not d.get("status") and d.get("kickoff_status"):
            d["status"] = d["kickoff_status"]
        for jf in ("inputs", "metadata"):
            if isinstance(d.get(jf), str):
                try:
                    d[jf] = json.loads(d[jf])
                except json.JSONDecodeError:
                    pass
        # Bug #49: sanitize datetime fields for Pydantic 2 strict ISO-mode.
        for k, v in list(d.items()):
            if isinstance(v, (datetime.datetime, datetime.date)):
                d[k] = v.isoformat()
        out.append(d)
    return out


# ──────────────────────────────────────────────────────────────────────
# Engine + text (mcphub_client compat)
# ──────────────────────────────────────────────────────────────────────


def get_results_by_kickoff(kickoff_id: int, limit: int = 100) -> list:
    """Bug #118: missing function called by MCP tool result_list_by_kickoff.

    Returns results for a specific kickoff using the new schema.
    """
    sql = """
        SELECT r.id, r.kickoff_id, r.crew_id, r.crew_name, r.user_id,
               r.inputs, r.result, r.metadata, r.created_at
        FROM results r
        WHERE r.kickoff_id = :kickoff_id
        ORDER BY r.created_at DESC
        LIMIT :limit
    """
    with get_db_connection() as conn:
        result = conn.execute(text(sql), {"kickoff_id": kickoff_id, "limit": limit})
        rows = result.mappings().all()
    out = []
    for r in rows:
        d = dict(r)
        if not d.get("status") and d.get("kickoff_status"):
            d["status"] = d["kickoff_status"]
        for jf in ("inputs", "metadata"):
            if isinstance(d.get(jf), str):
                try:
                    d[jf] = json.loads(d[jf])
                except json.JSONDecodeError:
                    pass
        for k, v in list(d.items()):
            if isinstance(v, (datetime.datetime, datetime.date)):
                d[k] = v.isoformat()
        out.append(d)
    return out


def get_results_filtered(crew_id: int = None, agent_id: int = None, limit: int = 50,
                        date_from: str = None, date_to: str = None) -> list:
    """Bug #118: missing function called by MCP tool result_list_filtered.

    Note: results table has no agent_id column - only crew_id.
    Bug fix (2026-07-30): added date_from / date_to for the same filter
    capabilities available in the webui FilterBar.
    """
    sql = """
        SELECT r.id, r.kickoff_id, r.crew_id, r.crew_name, r.user_id,
               r.inputs, r.result, r.metadata, r.created_at,
               kh.status AS kickoff_status, kh.started_at, kh.finished_at
        FROM results r
        LEFT JOIN kickoff_history kh ON kh.id = r.kickoff_id
        WHERE 1=1
    """
    params = {"limit": limit}
    if crew_id is not None:
        sql += " AND r.crew_id = :crew_id"
        params["crew_id"] = crew_id
    if date_from is not None:
        sql += " AND r.created_at >= :date_from"
        params["date_from"] = date_from
    if date_to is not None:
        sql += " AND r.created_at <= :date_to"
        params["date_to"] = date_to
    sql += " ORDER BY r.created_at DESC LIMIT :limit"
    with get_db_connection() as conn:
        result = conn.execute(text(sql), params)
        rows = result.mappings().all()
    out = []
    for r in rows:
        d = dict(r)
        if not d.get("status") and d.get("kickoff_status"):
            d["status"] = d["kickoff_status"]
        for jf in ("inputs", "metadata"):
            if isinstance(d.get(jf), str):
                try:
                    d[jf] = json.loads(d[jf])
                except json.JSONDecodeError:
                    pass
        for k, v in list(d.items()):
            if isinstance(v, (datetime.datetime, datetime.date)):
                d[k] = v.isoformat()
        out.append(d)
    return out




def get_tasks_output_for_kickoff(kickoff_id: int) -> list:
    """Bug fix (2026-07-30): aggregate per-task output for a kickoff.

    The frontend tried to read (selected as any).tasks_output which the API
    never returned. We now query the crew_runs table for any rows tied to
    this kickoff and return them as a list of dicts the UI can render.
    Returns an empty list if no crew_runs exist for the kickoff.
    """
    sql = """
        SELECT id, task_id, agent_id, status, output, error,
               started_at, finished_at, tokens_in, tokens_out
        FROM crew_runs
        WHERE kickoff_id = :kid
        ORDER BY id ASC
    """
    with get_db_connection() as conn:
        result = conn.execute(text(sql), {"kid": kickoff_id})
        rows = result.mappings().all()
    out = []
    for r in rows:
        d = dict(r)
        for k, v in list(d.items()):
            if isinstance(v, (datetime.datetime, datetime.date)):
                d[k] = v.isoformat()
        out.append(d)
    return out

def get_results_by_date(start_date: str = None, end_date: str = None,
                       date_from: str = None, date_to: str = None,
                       crew_id: int = None) -> list:
    """Bug #118: missing function called by MCP tool result_list_by_date.

    Date range filter on results.created_at. Accepts both start_date/end_date
    aliases and date_from/date_to for consistency with the webui FilterBar
    (added 2026-07-30). One of the pairs must be supplied.
    """
    sd = start_date or date_from
    ed = end_date or date_to
    if sd is None or ed is None:
        return []
    sql = """
        SELECT r.id, r.kickoff_id, r.crew_id, r.crew_name, r.user_id,
               r.inputs, r.result, r.metadata, r.created_at,
               kh.status AS kickoff_status, kh.started_at, kh.finished_at
        FROM results r
        LEFT JOIN kickoff_history kh ON kh.id = r.kickoff_id
        WHERE r.created_at >= :start_date AND r.created_at < :end_date
    """
    params = {"start_date": sd, "end_date": ed}
    if crew_id is not None:
        sql += " AND r.crew_id = :crew_id"
        params["crew_id"] = crew_id
    sql += " ORDER BY r.created_at DESC"
    with get_db_connection() as conn:
        result = conn.execute(text(sql), params)
        rows = result.mappings().all()
    out = []
    for r in rows:
        d = dict(r)
        if not d.get("status") and d.get("kickoff_status"):
            d["status"] = d["kickoff_status"]
        for jf in ("inputs", "metadata"):
            if isinstance(d.get(jf), str):
                try:
                    d[jf] = json.loads(d[jf])
                except json.JSONDecodeError:
                    pass
        for k, v in list(d.items()):
            if isinstance(v, (datetime.datetime, datetime.date)):
                d[k] = v.isoformat()
        out.append(d)
    return out


_engine = None

def _get_engine():
    global _engine
    if _engine is None:
        _engine = get_engine()
    return _engine

def verify_api_key(candidate: str) -> bool:
    """
    Verify an API key (or JWT) for the /v1/* OpenAI-compatible endpoints.

    Supports two formats:
    1. JWT token issued by mint_token() — verified via app.core.auth.verify_token
    2. Static API key from SHIZOAI_OPENAI_API_KEY env var (for external tool access)

    Phase 31+ (2026-07-22): llm_provider_api.py:49 calls sm.verify_api_key() but
    no such function existed → /v1/models returned 500 'module has no attribute'.
    """
    import os
    if not candidate:
        return False
    # 1) JWT verification via app.core.auth (admin bearer tokens)
    try:
        from app.core.auth import verify_token as _verify_token
        claims = _verify_token(candidate)
        if claims and claims.get("is_admin"):
            return True
    except Exception:
        pass
    # 2) Static API key fallback (env var)
    static = os.environ.get("SHIZOAI_OPENAI_API_KEY", "")
    if static and candidate == static:
        return True
    return False


# Re-export for mcphub_client.sm.engine access
class _SMProxy:
    def __getattr__(self, name):
        if name == "engine":
            return _get_engine()
        if name == "text":
            return text
        raise AttributeError(name)
    @property
    def list_tools(self):
        return list_tools
    @property
    def create_tool(self):
        return create_tool

# Back-compat for direct attribute access: sm.engine, sm.text
class _CompatModule:
    pass

# Replace this shim's globals with a proxy that delegates to the engine
# (used by mcphub_client via importlib.util)
import sys
_engine_ref = _get_engine()

# Phase 20 fix: expose `engine` and `text` as MODULE-LEVEL attributes.
# main.py does `from session_manager import engine, text` and that fails
# silently when only `_engine` (private) and a proxy class exist.
# Without this, uvicorn never reaches the listen phase because main.py
# raises ImportError before the app object is even constructed.
engine = _engine_ref  # alias for `from session_manager import engine`
# `text` is already module-level via `from sqlalchemy import text` at top.
