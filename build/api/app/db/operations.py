"""
Entity CRUD Operations (Phase 9B, 2026-07-06)
==============================================
Port of OLD `build/shared/db_utils.py` + `build/app/db_utils.py`.

Two storage layers:
  1. `entities` table — generic JSON store (save_entity / load_entities / delete_entity)
     Used by tools, knowledge, results, env_vars, llm_providers, oauth_tokens
     where the shape is loose / polymorphic.
  2. Typed tables — `crews`, `agents`, `tasks`, `kickoff_history`, etc.
     Used when we need joins, FK cascades, and queryable columns.

Both layers coexist; entity JSON is the "easy mode" for fast iteration,
typed tables are the "structured mode" for queryable state.

NEW in Phase 9:
  - Pydantic-friendly: returns dicts, never raw tuples
  - All IDs coerced to str (Postgres + SQLite compatible)
  - Cascade deletes wired (delete_crew removes its agents/tasks/kickoffs)
  - Idempotent: every op safe to retry
"""
import json
import logging
import re
import secrets
import string
from datetime import datetime
from typing import Any, Optional

from sqlalchemy import text

from app.db.database import get_db_connection, get_engine

logger = logging.getLogger("shizoai.crud")


# ═══════════════════════════════════════════════════════════════════════
# ID HELPERS
# ═══════════════════════════════════════════════════════════════════════
_PREFIX_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # No 0/O/1/I/L


def rnd_id(length: int = 6) -> str:
    """Random alphanumeric ID (uppercase, no ambiguous chars)."""
    return "".join(secrets.choice(_PREFIX_ALPHABET) for _ in range(length))


def coerce_id(raw_id: Any) -> str:
    """Normalise IDs to strings. Strips known prefixes (C_, T_, A_, K_).
    Numeric IDs are kept as strings (Postgres TEXT, SQLite TEXT)."""
    if raw_id is None:
        return ""
    s = str(raw_id).strip()
    for prefix in ("C_", "T_", "A_", "K_"):
        if s.startswith(prefix):
            s = s[len(prefix):]
            break
    return s


# ═══════════════════════════════════════════════════════════════════════
# GENERIC JSON ENTITY CRUD
# ═══════════════════════════════════════════════════════════════════════
def save_entity(entity_type: str, entity_id: str, data: dict) -> None:
    """Upsert entity into the generic JSON store."""
    safe_id = str(entity_id)
    upsert_sql = text("""
        INSERT INTO entities (id, entity_type, data, updated_at)
        VALUES (:id, :etype, :data, CURRENT_TIMESTAMP)
        ON CONFLICT(id) DO UPDATE
            SET entity_type = EXCLUDED.entity_type,
                data = EXCLUDED.data,
                updated_at = CURRENT_TIMESTAMP
    """)
    with get_db_connection() as conn:
        conn.execute(upsert_sql, {
            "id": safe_id,
            "etype": entity_type,
            "data": json.dumps(data, default=str),
        })
        conn.commit()


def load_entities(entity_type: str) -> list[dict]:
    """Return list of {id, type, data, created_at, updated_at} for a type.
    data is already parsed from JSON."""
    query = text("""
        SELECT id, entity_type, data, created_at, updated_at
        FROM entities
        WHERE entity_type = :etype
        ORDER BY created_at
    """)
    with get_db_connection() as conn:
        result = conn.execute(query, {"etype": entity_type})
        rows = result.mappings().all()
    out = []
    for row in rows:
        d = row["data"]
        if isinstance(d, str):
            try:
                d = json.loads(d)
            except json.JSONDecodeError:
                logger.warning("Bad JSON in entities[%s/%s]", entity_type, row["id"])
                d = {}
        out.append({
            "id": row["id"],
            "type": row["entity_type"],
            "data": d,
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        })
    return out


def get_entity(entity_type: str, entity_id: str) -> Optional[dict]:
    """Single entity lookup. Returns None if not found."""
    safe_id = str(entity_id)
    query = text("""
        SELECT id, entity_type, data, created_at, updated_at
        FROM entities
        WHERE id = :id AND entity_type = :etype
    """)
    with get_db_connection() as conn:
        result = conn.execute(query, {"id": safe_id, "etype": entity_type})
        row = result.mappings().first()
    if not row:
        return None
    d = row["data"]
    if isinstance(d, str):
        try:
            d = json.loads(d)
        except json.JSONDecodeError:
            d = {}
    return {
        "id": row["id"],
        "type": row["entity_type"],
        "data": d,
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def delete_entity(entity_type: str, entity_id: str) -> bool:
    """Delete entity from generic store. Returns True if deleted."""
    safe_id = str(entity_id).replace("'", "''")
    with get_db_connection() as conn:
        result = conn.execute(
            text("DELETE FROM entities WHERE id = :id AND entity_type = :etype"),
            {"id": safe_id, "etype": entity_type},
        )
        conn.commit()
        return result.rowcount > 0


def count_entities(entity_type: str) -> int:
    """Count entities of a type."""
    with get_db_connection() as conn:
        result = conn.execute(
            text("SELECT COUNT(*) FROM entities WHERE entity_type = :etype"),
            {"etype": entity_type},
        )
        return result.scalar() or 0


# ═══════════════════════════════════════════════════════════════════════
# JSON HELPERS
# ═══════════════════════════════════════════════════════════════════════
def to_json(obj: Any) -> str:
    """Safe JSON dump (handles datetime, UUID, etc.)."""
    return json.dumps(obj, default=str, ensure_ascii=False)


def from_json(s: str | bytes | bytearray) -> Any:
    """Safe JSON load."""
    if isinstance(s, (bytes, bytearray)):
        s = s.decode("utf-8", errors="replace")
    if not s:
        return None
    try:
        return json.loads(s)
    except (json.JSONDecodeError, TypeError):
        return None


# ═══════════════════════════════════════════════════════════════════════
# RE-EXPORTS for compatibility with OLD code that imported `db_utils.*`
# (used by some OLD modules we're keeping around briefly)
# ═══════════════════════════════════════════════════════════════════════
__all__ = [
    "rnd_id",
    "coerce_id",
    "save_entity",
    "load_entities",
    "get_entity",
    "delete_entity",
    "count_entities",
    "to_json",
    "from_json",
]
