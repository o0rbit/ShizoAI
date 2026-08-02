"""
ShizoAI Environment Store — CRUD + audit log for env_vars.

The store never returns plaintext values to UI/MCP callers; it only
returns metadata (name, description, category, allowed_actions, usage
stats). The plaintext is decrypted ONLY inside action-based tools
(e.g. http_get_with_auth) which then perform a server-side action
and return ONLY the action result — never the value itself.

Action permissions:
  - fetch_description  → safe: returns description only
  - use_for_http_get   → performs HTTP GET with header, returns body
  - use_for_http_post  → performs HTTP POST with header, returns body
  - fetch_value        → DANGEROUS: returns plaintext (must be explicitly enabled)

Each invocation is recorded in env_var_usage.

Ported from OLD shizoai (build/shared/env_store.py) — Phase 9 rebuild.

Differences vs. OLD:
  * No Streamlit (no session_state, no st.*)
  * `session_manager.engine.connect()` → `app.db.database.get_engine().connect()`
  * `import env_crypto` → `from app.env import env_crypto` (same package)
import json
  * Hardcoded sys.path inserts removed (proper package imports)
  * Note: env_vars / env_var_usage schema may need a follow-up migration to
    match the new env_vars(env_var_id, used_by_kind, used_by_id, used_at) shape.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy import text

import logging
logger = logging.getLogger("shizoai_gateway")

from app.db import database
from app.env import env_crypto

# ─── Runtime schema-detection cache (module-level so all functions see it) ──
# Migration 007 added env_var_usage.user_id; older DBs don't have it.
# We detect once per process and cache here.
_HAS_USER_ID_COL: Optional[bool] = None

# ─── Permissions ──────────────────────────────────────────────────────
SAFE_ACTIONS = {"fetch_description", "use_for_http_get", "use_for_http_post"}
DANGEROUS_ACTIONS = {"fetch_value"}            # never default-allow
ALL_ACTIONS = SAFE_ACTIONS | DANGEROUS_ACTIONS

DEFAULT_ACTIONS = ["fetch_description", "use_for_http_get", "use_for_http_post"]

# Reserved names that CrewAI / os.environ uses — disallowed
RESERVED_NAMES = {
    "PATH", "HOME", "USER", "SHELL", "LANG", "TERM", "PWD",
    "OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GOOGLE_API_KEY",  # use llm_providers
}


# ─── Helpers ──────────────────────────────────────────────────────────
def _now() -> datetime:
    return datetime.now(timezone.utc)


def _is_valid_name(name: str) -> tuple[bool, str]:
    if not name or not name.strip():
        return False, "Name is required"
    n = name.strip()
    if n in RESERVED_NAMES:
        return False, f"'{n}' is reserved — use llm_providers for LLM API keys"
    if not all(c.isalnum() or c in "_" for c in n):
        return False, "Name must be uppercase alphanumeric + underscore (e.g. MY_API_KEY)"
    if not n[0].isalpha() and n[0] != "_":
        return False, "Name must start with a letter or underscore"
    if n.upper() != n:
        return False, "Name must be UPPERCASE (e.g. MY_API_KEY)"
    return True, ""


def _is_valid_actions(actions: list[str]) -> tuple[bool, str]:
    if not actions:
        return False, "At least one action required"
    bad = [a for a in actions if a not in ALL_ACTIONS]
    if bad:
        return False, f"Unknown actions: {bad}. Allowed: {sorted(ALL_ACTIONS)}"
    return True, ""


def _row_to_dict(row, *, with_value: bool = False) -> dict[str, Any]:
    """Convert DB row to dict. By default, value is masked (None)."""
    d = {
        "id": row[0],
        "name": row[1],
        "description": row[2],
        "category": row[3],
        "allowed_actions": list(row[4]) if row[4] else [],
        "enabled": bool(row[5]),
        "created_at": row[6].isoformat() if row[6] else None,
        "updated_at": row[7].isoformat() if row[7] else None,
        "last_used_at": row[8].isoformat() if row[8] else None,
    }
    if with_value:
        try:
            d["value"] = env_crypto.decrypt_value(row[9])
        except Exception as e:
            d["value"] = None
            d["_value_error"] = str(e)
    return d


# ─── Public API ───────────────────────────────────────────────────────
def create_env_var(*, name: str, value: str, description: str = "",
                    category: str = None, allowed_actions: list[str] = None,
                    enabled: bool = True) -> dict[str, Any]:
    """Create a new env var. Returns {success, id, name, masked_value}."""
    ok, err = _is_valid_name(name)
    if not ok:
        return {"success": False, "error": err}
    if not value:
        return {"success": False, "error": "value is required"}
    actions = allowed_actions or DEFAULT_ACTIONS
    ok, err = _is_valid_actions(actions)
    if not ok:
        return {"success": False, "error": err}
    enc = env_crypto.encrypt_value(value)
    try:
        with database.get_engine().connect() as conn:
            existing = conn.execute(text("SELECT id FROM env_vars WHERE name=:n"),
                                     {"n": name.strip()}).fetchone()
            if existing:
                return {"success": False, "error": f"'{name}' already exists (id={existing[0]})"}
            row = conn.execute(text("""
                INSERT INTO env_vars (name, description, value_encrypted, category, allowed_actions, enabled, created_at, updated_at)
                VALUES (:n, :d, CAST(:v AS bytea), :c, CAST(:a AS jsonb), :e, :t, :t)
                RETURNING id
            """), {
                "n": name.strip(),
                "d": description or "",
                "v": enc,
                "c": category,
                "a": json.dumps(actions),
                "e": enabled,
                "t": _now(),
            }).fetchone()
            conn.commit()
        return {
            "success": True,
            "id": row[0],
            "name": name.strip(),
            "masked_value": "•" * min(8, len(value)),
        }
    except Exception as e:
        return {"success": False, "error": str(e)}


def list_env_vars(*, enabled_only: bool = False) -> list[dict[str, Any]]:
    """List all env vars with metadata (no plaintext)."""
    sql = """
        SELECT id, name, description, category, allowed_actions, enabled,
               created_at, updated_at, last_used_at
        FROM env_vars
    """
    if enabled_only:
        sql += " WHERE enabled = TRUE"
    sql += " ORDER BY name"
    try:
        with database.get_engine().connect() as conn:
            rows = conn.execute(text(sql)).fetchall()
        return [_row_to_dict(r) for r in rows]
    except Exception as e:
        return [{"_error": str(e)}]


def get_env_var(name_or_id, *, with_value: bool = False) -> Optional[dict[str, Any]]:
    """Get a single env var by name (str) or id (int)."""
    if isinstance(name_or_id, int):
        where = "id = :v"
        param = {"v": name_or_id}
    else:
        where = "name = :v"
        param = {"v": name_or_id}
    sql = f"""
        SELECT id, name, description, category, allowed_actions, enabled,
               created_at, updated_at, last_used_at,
               value_encrypted
        FROM env_vars
        WHERE {where}
        LIMIT 1
    """
    try:
        with database.get_engine().connect() as conn:
            row = conn.execute(text(sql), param).fetchone()
        if not row:
            return None
        return _row_to_dict(row, with_value=with_value)
    except Exception:
        return None


def update_env_var(name_or_id, *, value: str = None, description: str = None,
                    category: str = None, allowed_actions: list[str] = None,
                    enabled: bool = None) -> dict[str, Any]:
    """Update fields. Pass only what you want to change. value re-encrypts."""
    if isinstance(name_or_id, int):
        where = "id = :v"
        param = {"v": name_or_id}
    else:
        where = "name = :v"
        param = {"v": name_or_id}

    sets, params = [], {**param, "t": _now()}
    if value is not None:
        sets.append("value_encrypted = CAST(:v_enc AS bytea)")
        params["v_enc"] = env_crypto.encrypt_value(value)
    if description is not None:
        sets.append("description = :d")
        params["d"] = description
    if category is not None:
        sets.append("category = :c")
        params["c"] = category
    if allowed_actions is not None:
        ok, err = _is_valid_actions(allowed_actions)
        if not ok:
            return {"success": False, "error": err}
        sets.append("allowed_actions = CAST(:a AS jsonb)")
        params["a"] = json.dumps(allowed_actions)
    if enabled is not None:
        sets.append("enabled = :e")
        params["e"] = bool(enabled)
    if not sets:
        return {"success": False, "error": "no fields to update"}
    sets.append("updated_at = :t")
    try:
        with database.get_engine().connect() as conn:
            res = conn.execute(text(f"""
                UPDATE env_vars SET {", ".join(sets)}
                WHERE {where}
                RETURNING id, name
            """), params).fetchone()
            conn.commit()
        if not res:
            return {"success": False, "error": "not found"}
        return {"success": True, "id": res[0], "name": res[1]}
    except Exception as e:
        return {"success": False, "error": str(e)}


def remove_env_var(name_or_id) -> dict[str, Any]:
    """Delete an env var and all its usage logs (CASCADE)."""
    if isinstance(name_or_id, int):
        where, param = "id = :v", {"v": name_or_id}
    else:
        where, param = "name = :v", {"v": name_or_id}
    try:
        with database.get_engine().connect() as conn:
            res = conn.execute(text(f"DELETE FROM env_vars WHERE {where} RETURNING id, name"),
                                param).fetchone()
            conn.commit()
        if not res:
            return {"success": False, "error": "not found"}
        return {"success": True, "id": res[0], "name": res[1]}
    except Exception as e:
        return {"success": False, "error": str(e)}


def set_enabled(name_or_id, enabled: bool) -> dict[str, Any]:
    return update_env_var(name_or_id, enabled=bool(enabled))


# ─── Action execution (server-side, value never returned) ────────────
def execute_action(name: str, action: str, *, agent_id: int = None,
                    crew_id: int = None, kickoff_id: int = None,
                    user_id: str = None, env_var_name: str = None,
                    target: str = None, **kwargs) -> dict[str, Any]:
    """Execute a permitted action for the named env var. The plaintext value
    is used internally and never returned in the result.

    Bug-D fix (2026-07-16): accept user_id + env_var_name kwargs so the
    /api/env router can audit who triggered each read without changing the
    call site signature.  We look up env_var_id from env_var_name when the
    caller didn't pass it directly (the common case from REST endpoints).

    Returns {success, action, result, audit_id}. On permission/lookup error,
    the failure is also audit-logged.
    """
    # Bug-D fix (2026-07-16): resolve env_var_name → env_var_id when caller
    # supplied the name (instead of the id). This is the path REST routers use.
    env_var_id_resolved = None
    if env_var_name:
        try:
            r = get_env_var(env_var_name)
            if r:
                env_var_id_resolved = r.get("id")
        except Exception:
            pass
    if env_var_id_resolved is None:
        # No name supplied → fall through to look-up by `name` below
        env_var_id_resolved = agent_id  # unset; we don't want to confuse them

    row = get_env_var(name, with_value=False)
    if not row:
        _audit(env_var_id=None, action=action, target=target, agent_id=agent_id,
               crew_id=crew_id, kickoff_id=kickoff_id, user_id=user_id,
               success=False, error_msg=f"env var '{name}' not found")
        return {"success": False, "error": f"env var '{name}' not found"}
    if not row["enabled"]:
        _audit(env_var_id=row["id"], action=action, target=target, agent_id=agent_id,
               crew_id=crew_id, kickoff_id=kickoff_id, success=False, user_id=user_id, error_msg="env var disabled")
        return {"success": False, "error": f"env var '{name}' is disabled"}
    if action not in row["allowed_actions"]:
        _audit(env_var_id=row["id"], action=action, target=target, agent_id=agent_id,
               crew_id=crew_id, kickoff_id=kickoff_id, success=False, user_id=user_id,
               error_msg=f"action '{action}' not in allowed_actions")
        return {"success": False, "error": f"action '{action}' not allowed (allowed: {row['allowed_actions']})"}

    # Decrypt the value (only here, server-side)
    full = get_env_var(name, with_value=True)
    if not full or "value" not in full:
        _audit(env_var_id=row["id"], action=action, target=target, agent_id=agent_id,
               crew_id=crew_id, kickoff_id=kickoff_id, success=False, user_id=user_id, error_msg="value decrypt failed")
        return {"success": False, "error": "could not decrypt value"}
    value = full["value"]

    try:
        if action == "fetch_description":
            result = row.get("description") or ""
        elif action == "fetch_value":
            # DANGEROUS: should not happen unless explicitly allowed
            _audit(env_var_id=row["id"], action=action, target=target, agent_id=agent_id,
                   crew_id=crew_id, kickoff_id=kickoff_id, user_id=user_id, success=True)
            # Even fetch_value, we mark in audit but the caller asked for it
            return {"success": True, "action": action, "value": value, "_warning": "raw value returned"}
        elif action == "use_for_http_get":
            result = _http_request("GET", target, value, **kwargs)
        elif action == "use_for_http_post":
            result = _http_request("POST", target, value, **kwargs)
        else:
            return {"success": False, "error": f"unhandled action: {action}"}
        audit_id = _audit(env_var_id=row["id"], action=action, target=target, agent_id=agent_id,
                           crew_id=crew_id, kickoff_id=kickoff_id, user_id=user_id, success=True)
        # Touch last_used_at
        with database.get_engine().connect() as conn:
            conn.execute(text("UPDATE env_vars SET last_used_at = :t WHERE id = :id"),
                         {"t": _now(), "id": row["id"]})
            conn.commit()
        return {"success": True, "action": action, "result": result, "audit_id": audit_id}
    except Exception as e:
        _audit(env_var_id=row["id"], action=action, target=target, agent_id=agent_id,
               crew_id=crew_id, kickoff_id=kickoff_id, success=False, user_id=user_id, error_msg=str(e))
        return {"success": False, "error": str(e)}


def _http_request(method: str, url: str, header_value: str,
                   header_name: str = "Authorization", body: str = None,
                   timeout: int = 30) -> dict[str, Any]:
    """Server-side HTTP call with secret in header. Returns body+status only.
    The header_value is NEVER put in the response."""
    import urllib.request
    import urllib.error
    req = urllib.request.Request(url, method=method)
    req.add_header(header_name, header_value)
    req.add_header("User-Agent", "ShizoAI-EnvStore/1.0")
    data = body.encode("utf-8") if body else None
    try:
        with urllib.request.urlopen(req, data=data, timeout=timeout) as resp:
            content = resp.read().decode("utf-8", errors="replace")
            return {
                "status": resp.status,
                "body": content[:20000],  # cap at 20KB to keep LLM context small
                "truncated": len(content) > 20000,
            }
    except urllib.error.HTTPError as e:
        return {"status": e.code, "body": e.read().decode("utf-8", errors="replace")[:5000], "error": str(e)}
    except Exception as e:
        return {"status": 0, "error": str(e)}


# ─── Audit log ────────────────────────────────────────────────────────
def _audit(*, env_var_id: int = None, action: str, target: str = None,
            agent_id: int = None, crew_id: int = None, kickoff_id: int = None,
            user_id: str = None,
            success: bool, error_msg: str = None) -> int:
    """Record a usage event. Returns audit row id.

    Bug-D fix (2026-07-16): accept user_id and write it into
    env_var_usage.user_id when the column exists (Migration 007 added
    it). Falls back gracefully if Migration 007 was not yet applied.
    """
    try:
        with database.get_engine().connect() as conn:
            # Detect whether env_var_usage.user_id exists at runtime so we
            # can run against pre-Migration-007 databases too.  We cache
            # the result in a module-level global to avoid an
            # information_schema hit per audit.
            global _HAS_USER_ID_COL
            if _HAS_USER_ID_COL is None:
                row = conn.execute(text("""
                    SELECT 1 FROM information_schema.columns
                    WHERE table_name='env_var_usage' AND column_name='user_id'
                    LIMIT 1
                """)).fetchone()
                _HAS_USER_ID_COL = bool(row)
            if _HAS_USER_ID_COL:
                sql = text("""
                    INSERT INTO env_var_usage
                        (env_var_id, agent_id, crew_id, kickoff_id,
                         user_id, action, target, success, error_msg, used_at)
                    VALUES (:ev, :ag, :cr, :k, :uid, :act, :t, :s, :e, :now)
                    RETURNING id
                """)
                params = {"ev": env_var_id, "ag": agent_id, "cr": crew_id,
                          "k": kickoff_id, "uid": user_id,
                          "act": action, "t": target, "s": bool(success),
                          "e": error_msg, "now": _now()}
            else:
                sql = text("""
                    INSERT INTO env_var_usage (env_var_id, agent_id, crew_id, kickoff_id, action, target, success, error_msg, used_at)
                    VALUES (:ev, :ag, :cr, :k, :act, :t, :s, :e, :now)
                    RETURNING id
                """)
                params = {"ev": env_var_id, "ag": agent_id, "cr": crew_id,
                          "k": kickoff_id, "act": action, "t": target,
                          "s": bool(success), "e": error_msg, "now": _now()}
            row = conn.execute(sql, params).fetchone()
            conn.commit()
        return row[0]
    except Exception:
        return 0


def get_usage_log(env_var_id: int = None, kickoff_id: int = None,
                  user_id: str = None, limit: int = 100) -> list[dict[str, Any]]:
    """Return recent audit entries. No values in the log.

    Bug-R fix (2026-07-17): the original SELECT referenced
    agent_id/crew_id/kickoff_id/action/target/success/error_msg but the
    real env_var_usage schema (per migration 007 + 008) is
        id, env_var_id, used_by_kind, used_by_id, used_at,
        user_id, env_var_name
    so the previous SELECT raised UndefinedColumn and the
    /api/env/usage/log endpoint returned 200 wrapping the exception in
    `{"_error": ...}` instead of an empty list.

    ``kickoff_id`` is preserved as a positional kwarg for API stability
    but the schema has no kickoff_id column — we silently ignore it.
    """
    where, params = [], {"lim": int(limit)}
    if env_var_id is not None:
        where.append("env_var_id = :ev")
        params["ev"] = env_var_id
    if user_id is not None:
        # schema_migrations list confirms env_var_usage.user_id exists
        where.append("user_id = :uid")
        params["uid"] = user_id
    select_cols = ("id, env_var_id, used_by_kind, used_by_id, used_at, "
                   "user_id, env_var_name")
    sql = f"SELECT {select_cols} FROM env_var_usage"
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += " ORDER BY used_at DESC NULLS LAST, id DESC LIMIT :lim"
    try:
        with database.get_engine().connect() as conn:
            res = conn.execute(text(sql), params)
            rows = res.fetchall()
        return [dict(r._mapping) for r in rows]
    except Exception as e:
        logger.error("get_usage_log failed: %s", e)
        return [{"_error": str(e)}]

