"""
Entity-Specific CRUD Modules (Phase 9C, 2026-07-06)
====================================================
Typed-table CRUD for crews, agents, tasks, tools, knowledge, results,
llm_providers, env_vars. Replaces the mixed UI+DB code in OLD `pg_*.py` files.

Pattern: every entity gets a module with create/list/get/update/delete
functions that return dicts (Pydantic-friendly). All functions are
synchronous (DB operations); wrap in `run_in_executor` for async use.

Auto-generates IDs. Resolves FKs (e.g. delete_crew cascades to agents
+ tasks + kickoffs via DB constraints).
"""
import json
import logging
import re
from datetime import datetime
from typing import Any, Optional

from sqlalchemy import text

from app.db.database import get_db_connection
from app.db.operations import (
    save_entity, load_entities, get_entity, delete_entity, count_entities, rnd_id,
)

logger = logging.getLogger("shizoai.crud")

# ═══════════════════════════════════════════════════════════════════════
# HELPERS
# ═══════════════════════════════════════════════════════════════════════
def _row_to_dict(row) -> dict:
    """Convert SQL row → dict, parsing JSON columns + stringifying timestamps."""
    # Bug #52, #53: row may be a SQLAlchemy Row, Mapping, or DictRow.
    # Use the most defensive pattern that works for all three.
    if row is None:
        return {}
    if hasattr(row, "_mapping"):
        try:
            d = dict(row._mapping) if row._mapping is not None else dict(row)
        except (TypeError, ValueError):
            d = dict(row)
    elif hasattr(row, "_asdict"):
        d = row._asdict()
    else:
        try:
            d = dict(row)
        except (TypeError, ValueError):
            d = {k: getattr(row, k) for k in dir(row) if not k.startswith("_")}
    for jf in ("inputs", "metadata", "agent_ids", "task_ids", "knowledge_source_ids",
               "tool_ids", "context_from_async_tasks_ids", "context_from_sync_tasks_ids",
               "available_models", "parameters", "crew_data"):
        v = d.get(jf)
        if isinstance(v, str):
            try:
                d[jf] = json.loads(v)
            except json.JSONDecodeError:
                pass
        # Bug #88: a JSONB NULL column is returned as Python None — but
        # Pydantic schemas declare these as `list[int]` (not Optional).
        # Coerce None to empty list so the response validates.
        if v is None and jf in ("agent_ids", "task_ids", "knowledge_source_ids",
                                "tool_ids", "available_models", "parameters"):
            d[jf] = []
    for tf in ("created_at", "updated_at", "started_at", "finished_at",
               "last_used_at", "last_login_at", "expires_at", "answered_at",
               "next_run_at", "last_run_at"):
        v = d.get(tf)
        if v is None:
            continue
        if hasattr(v, "isoformat"):
            d[tf] = v.isoformat()
        elif not isinstance(v, str):
            d[tf] = str(v)
    return d


def _rows_to_list(rows) -> list[dict]:
    return [_row_to_dict(r) for r in rows]


# ═══════════════════════════════════════════════════════════════════════
# CREWS
# ═══════════════════════════════════════════════════════════════════════
def create_crew(name: str, user_id: Optional[str] = None, **kwargs) -> dict:
    """Create a crew. Returns the full row."""
    fields = {
        "name": name,
        "goal": kwargs.get("goal"),
        "process": kwargs.get("process", "sequential"),
        "max_rpm": kwargs.get("max_rpm", 1000),
        "planning": kwargs.get("planning", False),
        "manager_llm": kwargs.get("manager_llm"),
        "agent_ids": json.dumps(kwargs.get("agent_ids", [])),
        "task_ids": json.dumps(kwargs.get("task_ids", [])),
        "knowledge_source_ids": json.dumps(kwargs.get("knowledge_source_ids", [])),
        "category_id": kwargs.get("category_id"),
        "user_id": user_id,
        "is_active": kwargs.get("is_active", True),
    }
    sql = text("""
        INSERT INTO crews
            (name, goal, process, max_rpm, planning, manager_llm,
             agent_ids, task_ids, knowledge_source_ids, category_id, user_id, is_active)
        VALUES
            (:name, :goal, :process, :max_rpm, :planning, :manager_llm,
             :agent_ids, :task_ids, :knowledge_source_ids, :category_id, :user_id, :is_active)
        RETURNING *
    """)
    with get_db_connection() as conn:
        result = conn.execute(sql, fields)
        conn.commit()
        row = result.mappings().first()
    return _row_to_dict(row)


def get_crew(crew_id: int) -> Optional[dict]:
    with get_db_connection() as conn:
        result = conn.execute(text("SELECT * FROM crews WHERE id = :id"), {"id": crew_id})
        row = result.mappings().first()
    return _row_to_dict(row) if row else None


def list_crews(user_id: Optional[str] = None, limit: int = 100, offset: int = 0) -> list[dict]:
    sql = "SELECT * FROM crews WHERE 1=1"
    params: dict = {"limit": limit, "offset": offset}
        # Bug #218-GLOBAL-CONTENT (2026-07-23): no per-user filter at all.
    # user_filter() always returns None now; only rows with NULL user_id
    # or the legacy '0' (system pool) are exposed to keep the table clean.
    if user_id is not None and user_id != '__SHARED__':
        sql += " AND (user_id = :user_id OR user_id IS NULL OR user_id = '0')"
        params["user_id"] = user_id
    sql += " ORDER BY created_at DESC LIMIT :limit OFFSET :offset"
    with get_db_connection() as conn:
        result = conn.execute(text(sql), params)
        rows = result.mappings().all()
    return _rows_to_list(rows)


def update_crew(crew_id: int, **kwargs) -> Optional[dict]:
    """Update crew fields. Only provided keys are updated."""
    if not kwargs:
        return get_crew(crew_id)
    # Map column names
    col_map = {
        "name": "name", "goal": "goal", "process": "process", "max_rpm": "max_rpm",
        "planning": "planning", "manager_llm": "manager_llm",
        "agent_ids": "agent_ids", "task_ids": "task_ids",
        "knowledge_source_ids": "knowledge_source_ids",
        "category_id": "category_id", "is_active": "is_active",
        # Bug fix (2026-07-30): "status" was missing, so PATCH /api/crews/{id}
        # with {status: ...} was a no-op (col_map filtered it out before SQL).
        "status": "status",
    }
    sets = []
    params: dict = {"id": crew_id}
    for k, v in kwargs.items():
        if k in col_map:
            if k in ("agent_ids", "task_ids", "knowledge_source_ids"):
                v = json.dumps(v if isinstance(v, list) else [])
            sets.append(f"{col_map[k]} = :{k}")
            params[k] = v
    if not sets:
        return get_crew(crew_id)
    sets.append("updated_at = CURRENT_TIMESTAMP")
    sql = f"UPDATE crews SET {', '.join(sets)} WHERE id = :id RETURNING *"
    with get_db_connection() as conn:
        result = conn.execute(text(sql), params)
        conn.commit()
        row = result.mappings().first()
    return _row_to_dict(row) if row else None


def delete_crew(crew_id: int) -> bool:
    """Delete a crew. Cascades to its agents, tasks, kickoffs (via FK)."""
    with get_db_connection() as conn:
        result = conn.execute(text("DELETE FROM crews WHERE id = :id"), {"id": crew_id})
        conn.commit()
        return result.rowcount > 0


# ═══════════════════════════════════════════════════════════════════════
# AGENTS
# ═══════════════════════════════════════════════════════════════════════
def create_agent(crew_id: Optional[int] = None, user_id: Optional[str] = None,
                 name: Optional[str] = None, **kwargs) -> dict:
    fields = {
        "crew_id": crew_id, "name": name,
        "role": kwargs.get("role"),
        "goal": kwargs.get("goal"),
        "backstory": kwargs.get("backstory"),
        "tool_ids": json.dumps(kwargs.get("tool_ids", [])),
        "knowledge_source_ids": json.dumps(kwargs.get("knowledge_source_ids", [])),
        "llm_model": kwargs.get("llm_model") or kwargs.get("llm_provider_model"),
        "temperature": kwargs.get("temperature", 0.7),
        "max_iter": kwargs.get("max_iter", 25),
        "allow_delegation": kwargs.get("allow_delegation", True),
        "verbose": kwargs.get("verbose", False),
        "cache": kwargs.get("cache", True),
        "category_id": kwargs.get("category_id"),
        "user_id": user_id,
        "is_active": kwargs.get("is_active", True),
    }
    sql = text("""
        INSERT INTO agents
            (crew_id, name, role, goal, backstory, tool_ids, knowledge_source_ids,
             llm_model, temperature, max_iter, allow_delegation, "verbose", cache,
             category_id, user_id, is_active)
        VALUES
            (:crew_id, :name, :role, :goal, :backstory, :tool_ids, :knowledge_source_ids,
             :llm_model, :temperature, :max_iter, :allow_delegation, :verbose, :cache,
             :category_id, :user_id, :is_active)
        RETURNING *
    """)
    with get_db_connection() as conn:
        result = conn.execute(sql, fields)
        conn.commit()
        row = result.mappings().first()
    return _row_to_dict(row)


def get_agent(agent_id: int) -> Optional[dict]:
    with get_db_connection() as conn:
        result = conn.execute(text("SELECT * FROM agents WHERE id = :id"), {"id": agent_id})
        row = result.mappings().first()
    return _row_to_dict(row) if row else None


def list_agents(crew_id: Optional[int] = None, user_id: Optional[str] = None,
                limit: int = 100, offset: int = 0) -> list[dict]:
    sql = "SELECT * FROM agents WHERE 1=1"
    params: dict = {"limit": limit, "offset": offset}
    if crew_id is not None:
        sql += " AND crew_id = :crew_id"
        params["crew_id"] = crew_id
        # Bug #218-GLOBAL-CONTENT (2026-07-23): no per-user filter at all.
    # user_filter() always returns None now; only rows with NULL user_id
    # or the legacy '0' (system pool) are exposed to keep the table clean.
    if user_id is not None and user_id != '__SHARED__':
        sql += " AND (user_id = :user_id OR user_id IS NULL OR user_id = '0')"
        params["user_id"] = user_id
    sql += " ORDER BY created_at DESC LIMIT :limit OFFSET :offset"
    with get_db_connection() as conn:
        result = conn.execute(text(sql), params)
        rows = result.mappings().all()
    return _rows_to_list(rows)


def update_agent(agent_id: int, **kwargs) -> Optional[dict]:
    if not kwargs:
        return get_agent(agent_id)
    col_map = {
        "name": "name", "role": "role", "goal": "goal", "backstory": "backstory",
        "tool_ids": "tool_ids", "knowledge_source_ids": "knowledge_source_ids",
        "llm_model": "llm_model", "temperature": "temperature", "max_iter": "max_iter",
        "allow_delegation": "allow_delegation", "verbose": "verbose", "cache": "cache",
        "category_id": "category_id", "is_active": "is_active",
        # Bug fix (2026-07-30): status was missing, so kanban drag-drop on
        # agent cards was a no-op (PATCH accepted, DB ignored).
        "status": "status",
    }
    sets = []
    params: dict = {"id": agent_id}
    for k, v in kwargs.items():
        if k in col_map:
            if k in ("tool_ids", "knowledge_source_ids"):
                v = json.dumps(v if isinstance(v, list) else [])
            sets.append(f"{col_map[k]} = :{k}")
            params[k] = v
    if not sets:
        return get_agent(agent_id)
    sets.append("updated_at = CURRENT_TIMESTAMP")
    sql = f"UPDATE agents SET {', '.join(sets)} WHERE id = :id RETURNING *"
    with get_db_connection() as conn:
        result = conn.execute(text(sql), params)
        conn.commit()
        row = result.mappings().first()
    return _row_to_dict(row) if row else None


def delete_agent(agent_id: int) -> bool:
    with get_db_connection() as conn:
        result = conn.execute(text("DELETE FROM agents WHERE id = :id"), {"id": agent_id})
        conn.commit()
        return result.rowcount > 0


# ═══════════════════════════════════════════════════════════════════════
# TASKS
# ═══════════════════════════════════════════════════════════════════════
def create_task(crew_id: Optional[int] = None, user_id: Optional[str] = None,
                name: Optional[str] = None, **kwargs) -> dict:
    fields = {
        "crew_id": crew_id, "name": name,
        "description": kwargs.get("description"),
        "expected_output": kwargs.get("expected_output"),
        "agent_id": kwargs.get("agent_id"),
        "context_from_async_tasks_ids": json.dumps(kwargs.get("context_from_async_tasks_ids", [])),
        "context_from_sync_tasks_ids": json.dumps(kwargs.get("context_from_sync_tasks_ids", [])),
        "async_execution": kwargs.get("async_execution", False),
        "category_id": kwargs.get("category_id"),
        "user_id": user_id,
    }
    sql = text("""
        INSERT INTO tasks
            (crew_id, name, description, expected_output, agent_id,
             context_from_async_tasks_ids, context_from_sync_tasks_ids,
             async_execution, category_id, user_id)
        VALUES
            (:crew_id, :name, :description, :expected_output, :agent_id,
             :context_from_async_tasks_ids, :context_from_sync_tasks_ids,
             :async_execution, :category_id, :user_id)
        RETURNING *
    """)
    with get_db_connection() as conn:
        result = conn.execute(sql, fields)
        conn.commit()
        row = result.mappings().first()
    return _row_to_dict(row)


def get_task(task_id: int) -> Optional[dict]:
    with get_db_connection() as conn:
        result = conn.execute(text("SELECT * FROM tasks WHERE id = :id"), {"id": task_id})
        row = result.mappings().first()
    return _row_to_dict(row) if row else None


def list_tasks(crew_id: Optional[int] = None, user_id: Optional[str] = None,
               limit: int = 100, offset: int = 0) -> list[dict]:
    sql = "SELECT * FROM tasks WHERE 1=1"
    params: dict = {"limit": limit, "offset": offset}
    if crew_id is not None:
        sql += " AND crew_id = :crew_id"
        params["crew_id"] = crew_id
        # Bug #218-GLOBAL-CONTENT (2026-07-23): no per-user filter at all.
    # user_filter() always returns None now; only rows with NULL user_id
    # or the legacy '0' (system pool) are exposed to keep the table clean.
    if user_id is not None and user_id != '__SHARED__':
        sql += " AND (user_id = :user_id OR user_id IS NULL OR user_id = '0')"
        params["user_id"] = user_id
    sql += " ORDER BY created_at DESC LIMIT :limit OFFSET :offset"
    with get_db_connection() as conn:
        result = conn.execute(text(sql), params)
        rows = result.mappings().all()
    return _rows_to_list(rows)


def update_task(task_id: int, **kwargs) -> Optional[dict]:
    if not kwargs:
        return get_task(task_id)
    col_map = {
        "name": "name", "description": "description", "expected_output": "expected_output",
        "agent_id": "agent_id",
        "context_from_async_tasks_ids": "context_from_async_tasks_ids",
        "context_from_sync_tasks_ids": "context_from_sync_tasks_ids",
        "async_execution": "async_execution", "is_completed": "is_completed",
        # Bug fix (2026-07-30): status was missing, so kanban drag-drop on
        # task cards was a no-op (PATCH accepted, DB ignored).
        "status": "status",
    }
    sets = []
    params: dict = {"id": task_id}
    for k, v in kwargs.items():
        if k in col_map:
            if k in ("context_from_async_tasks_ids", "context_from_sync_tasks_ids"):
                v = json.dumps(v if isinstance(v, list) else [])
            sets.append(f"{col_map[k]} = :{k}")
            params[k] = v
    if not sets:
        return get_task(task_id)
    sets.append("updated_at = CURRENT_TIMESTAMP")
    sql = f"UPDATE tasks SET {', '.join(sets)} WHERE id = :id RETURNING *"
    with get_db_connection() as conn:
        result = conn.execute(text(sql), params)
        conn.commit()
        row = result.mappings().first()
    return _row_to_dict(row) if row else None


def delete_task(task_id: int) -> bool:
    with get_db_connection() as conn:
        result = conn.execute(text("DELETE FROM tasks WHERE id = :id"), {"id": task_id})
        conn.commit()
        return result.rowcount > 0
# ═══════════════════════════════════════════════════════════════════════
# KANBAN (Phase 28, 2026-07-20)
# ═══════════════════════════════════════════════════════════════════════
# Real kanban with persisted boards, columns, cards.
# Position is an integer that orders cards/columns within a parent.
# Move endpoint reorders both source and target columns atomically.

# ── Board helpers ──
def _default_column_defs() -> list[dict]:
    return [
        {"title": "Backlog",     "color": "#6b7280"},
        {"title": "To Do",       "color": "#3b82f6"},
        {"title": "In Progress", "color": "#f59e0b"},
        {"title": "Review",      "color": "#8b5cf6"},
        {"title": "Done",        "color": "#10b981"},
    ]


def create_board(title: str, user_id: Optional[str] = None, **kwargs) -> dict:
    """Create a board. Auto-seeds 5 default columns."""
    fields = {
        "title": title,
        "description": kwargs.get("description"),
        "user_id": user_id,
        "is_default": bool(kwargs.get("is_default", False)),
        "color": kwargs.get("color", "#3b82f6"),
    }
    with get_db_connection() as conn:
        result = conn.execute(text("""
            INSERT INTO kanban_boards (title, description, user_id, is_default, color)
            VALUES (:title, :description, :user_id, :is_default, :color)
            RETURNING *
        """), fields)
        board = _row_to_dict(result.mappings().first())
        # Seed default columns
        for idx, col in enumerate(_default_column_defs()):
            conn.execute(text("""
                INSERT INTO kanban_columns (board_id, title, color, position)
                VALUES (:board_id, :title, :color, :position)
            """), {"board_id": board["id"], "title": col["title"], "color": col["color"], "position": idx})
        conn.commit()
    return board


def get_board(board_id: int) -> Optional[dict]:
    with get_db_connection() as conn:
        result = conn.execute(text("SELECT * FROM kanban_boards WHERE id = :id"), {"id": board_id})
        return _row_to_dict(result.mappings().first())


def list_boards(user_id: Optional[str] = None, limit: int = 100, offset: int = 0) -> list[dict]:
    params: dict = {"limit": limit, "offset": offset}
    where = ""
    if user_id is not None:
        where = "WHERE user_id = :uid"
        params["uid"] = user_id
    sql = f"SELECT * FROM kanban_boards {where} ORDER BY is_default DESC, created_at ASC LIMIT :limit OFFSET :offset"
    with get_db_connection() as conn:
        result = conn.execute(text(sql), params)
        return _rows_to_list(result.mappings().all())


def list_columns(board_id: int, limit: int = 200, offset: int = 0) -> list[dict]:
    """List all columns for a board, ordered by position."""
    sql = "SELECT * FROM kanban_columns WHERE board_id = :bid ORDER BY position ASC, id ASC LIMIT :limit OFFSET :offset"
    with get_db_connection() as conn:
        result = conn.execute(text(sql), {"bid": board_id, "limit": limit, "offset": offset})
        return _rows_to_list(result.mappings().all())


def list_cards(column_id: int, limit: int = 500, offset: int = 0) -> list[dict]:
    """List all cards in a column, ordered by position."""
    sql = "SELECT * FROM kanban_cards WHERE column_id = :cid ORDER BY position ASC, id ASC LIMIT :limit OFFSET :offset"
    with get_db_connection() as conn:
        result = conn.execute(text(sql), {"cid": column_id, "limit": limit, "offset": offset})
        return _rows_to_list(result.mappings().all())


def update_board(board_id: int, **kwargs) -> Optional[dict]:
    col_map = {"title": "title", "description": "description", "color": "color", "is_default": "is_default"}
    sets, params = [], {"id": board_id}
    for k, v in kwargs.items():
        if k in col_map and v is not None:
            sets.append(f"{col_map[k]} = :{k}")
            params[k] = v
    if not sets:
        return get_board(board_id)
    sets.append("updated_at = CURRENT_TIMESTAMP")
    sql = f"UPDATE kanban_boards SET {', '.join(sets)} WHERE id = :id RETURNING *"
    with get_db_connection() as conn:
        result = conn.execute(text(sql), params)
        conn.commit()
        row = result.mappings().first()
    return _row_to_dict(row) if row else None


def delete_board(board_id: int) -> bool:
    with get_db_connection() as conn:
        result = conn.execute(text("DELETE FROM kanban_boards WHERE id = :id"), {"id": board_id})
        conn.commit()
        return result.rowcount > 0


def get_board_full(board_id: int) -> Optional[dict]:
    """Board + columns (ordered by position) + cards per column (ordered by position)."""
    board = get_board(board_id)
    if not board:
        return None
    with get_db_connection() as conn:
        cols = conn.execute(text("""
            SELECT * FROM kanban_columns
            WHERE board_id = :id
            ORDER BY position ASC, id ASC
        """), {"id": board_id}).mappings().all()
        cards = conn.execute(text("""
            SELECT * FROM kanban_cards
            WHERE board_id = :id
            ORDER BY column_id ASC, position ASC, id ASC
        """), {"id": board_id}).mappings().all()
    board["columns"] = _rows_to_list(cols)
    cards_by_col: dict[int, list[dict]] = {}
    for c in _rows_to_list(cards):
        cards_by_col.setdefault(c["column_id"], []).append(c)
    for col in board["columns"]:
        col["cards"] = cards_by_col.get(col["id"], [])
    return board


# ── Column helpers ──
def create_column(board_id: int, title: str, color: str = "#6b7280",
                  position: Optional[int] = None, wip_limit: Optional[int] = None) -> dict:
    if position is None:
        with get_db_connection() as conn:
            max_pos = conn.execute(text(
                "SELECT COALESCE(MAX(position), -1) + 1 AS p FROM kanban_columns WHERE board_id = :b"
            ), {"b": board_id}).scalar()
        position = int(max_pos or 0)
    fields = {"board_id": board_id, "title": title, "color": color, "position": position, "wip_limit": wip_limit}
    with get_db_connection() as conn:
        result = conn.execute(text("""
            INSERT INTO kanban_columns (board_id, title, color, position, wip_limit)
            VALUES (:board_id, :title, :color, :position, :wip_limit)
            RETURNING *
        """), fields)
        conn.commit()
        return _row_to_dict(result.mappings().first())


def update_column(column_id: int, **kwargs) -> Optional[dict]:
    col_map = {"title": "title", "color": "color", "position": "position", "wip_limit": "wip_limit"}
    sets, params = [], {"id": column_id}
    for k, v in kwargs.items():
        if k in col_map:
            sets.append(f"{col_map[k]} = :{k}")
            params[k] = v
    if not sets:
        return get_card_column(column_id)  # not used; fallback below
    sql = f"UPDATE kanban_columns SET {', '.join(sets)} WHERE id = :id RETURNING *"
    with get_db_connection() as conn:
        result = conn.execute(text(sql), params)
        conn.commit()
        row = result.mappings().first()
    return _row_to_dict(row) if row else None


def delete_column(column_id: int) -> bool:
    with get_db_connection() as conn:
        result = conn.execute(text("DELETE FROM kanban_columns WHERE id = :id"), {"id": column_id})
        conn.commit()
        return result.rowcount > 0


# ── Card helpers ──
def create_card(board_id: int, column_id: int, title: str, **kwargs) -> dict:
    if kwargs.get("position") is None:
        with get_db_connection() as conn:
            max_pos = conn.execute(text(
                "SELECT COALESCE(MAX(position), -1) + 1 AS p FROM kanban_cards WHERE column_id = :c"
            ), {"c": column_id}).scalar()
        kwargs["position"] = int(max_pos or 0)
    fields = {
        "board_id": board_id,
        "column_id": column_id,
        "title": title,
        "description": kwargs.get("description"),
        "assignee": kwargs.get("assignee"),
        "assignee_id": kwargs.get("assignee_id"),
        "due_date": kwargs.get("due_date"),
        "priority": kwargs.get("priority", "medium"),
        "color": kwargs.get("color"),
        "position": kwargs["position"],
        "tags": json.dumps(kwargs.get("tags", [])),
        "metadata": json.dumps(kwargs.get("metadata", {})),
    }
    with get_db_connection() as conn:
        result = conn.execute(text("""
            INSERT INTO kanban_cards
                (board_id, column_id, title, description, assignee, assignee_id,
                 due_date, priority, color, position, tags, metadata)
            VALUES
                (:board_id, :column_id, :title, :description, :assignee, :assignee_id,
                 :due_date, :priority, :color, :position,
                 CAST(:tags AS JSONB), CAST(:metadata AS JSONB))
            RETURNING *
        """), fields)
        conn.commit()
        return _row_to_dict(result.mappings().first())


def get_card(card_id: int) -> Optional[dict]:
    with get_db_connection() as conn:
        result = conn.execute(text("SELECT * FROM kanban_cards WHERE id = :id"), {"id": card_id})
        row = result.mappings().first()
    return _row_to_dict(row) if row else None


def update_card(card_id: int, **kwargs) -> Optional[dict]:
    col_map = {
        "title": "title", "description": "description", "assignee": "assignee",
        "assignee_id": "assignee_id", "due_date": "due_date", "priority": "priority",
        "color": "color", "position": "position", "tags": "tags", "metadata": "metadata",
    }
    sets, params = [], {"id": card_id}
    for k, v in kwargs.items():
        if k in col_map and v is not None:
            if k in ("tags", "metadata"):
                v = json.dumps(v)
                sets.append(f"{col_map[k]} = CAST(:{k} AS JSONB)")
            else:
                sets.append(f"{col_map[k]} = :{k}")
            params[k] = v
    if not sets:
        return get_card(card_id)
    sets.append("updated_at = CURRENT_TIMESTAMP")
    sql = f"UPDATE kanban_cards SET {', '.join(sets)} WHERE id = :id RETURNING *"
    with get_db_connection() as conn:
        result = conn.execute(text(sql), params)
        conn.commit()
        row = result.mappings().first()
    return _row_to_dict(row) if row else None


def move_card(card_id: int, target_column_id: int, target_position: int) -> Optional[dict]:
    """Move a card to (target_column_id, target_position).

    Atomic reordering:
      1) make space in target column (shift cards >= target_position by +1)
      2) close the gap in source column (shift cards after old_position by -1)
      3) update card with new column_id + position
    """
    with get_db_connection() as conn:
        card = conn.execute(text("""
            SELECT id, column_id, position FROM kanban_cards WHERE id = :id FOR UPDATE
        """), {"id": card_id}).mappings().first()
        if not card:
            conn.rollback()
            return None
        old_col = int(card["column_id"])
        old_pos = int(card["position"])
        new_col = int(target_column_id)
        new_pos = max(0, int(target_position))

        if new_col == old_col and new_pos == old_pos:
            conn.rollback()
            return get_card(card_id)

        if new_col == old_col:
            if new_pos > old_pos:
                # shift down: cards in (old_pos, new_pos] -> -1
                conn.execute(text("""
                    UPDATE kanban_cards
                    SET position = position - 1
                    WHERE column_id = :col AND position > :old_pos AND position <= :new_pos
                      AND id != :id
                """), {"col": old_col, "old_pos": old_pos, "new_pos": new_pos, "id": card_id})
            else:
                # shift up: cards in [new_pos, old_pos) -> +1
                conn.execute(text("""
                    UPDATE kanban_cards
                    SET position = position + 1
                    WHERE column_id = :col AND position >= :new_pos AND position < :old_pos
                      AND id != :id
                """), {"col": old_col, "new_pos": new_pos, "old_pos": old_pos, "id": card_id})
        else:
            # close source column gap (cards > old_pos -> -1)
            conn.execute(text("""
                UPDATE kanban_cards
                SET position = position - 1
                WHERE column_id = :col AND position > :old_pos
            """), {"col": old_col, "old_pos": old_pos})
            # make space in target column (cards >= new_pos -> +1)
            conn.execute(text("""
                UPDATE kanban_cards
                SET position = position + 1
                WHERE column_id = :col AND position >= :new_pos
            """), {"col": new_col, "new_pos": new_pos})

        result = conn.execute(text("""
            UPDATE kanban_cards
            SET column_id = :col, position = :pos, updated_at = CURRENT_TIMESTAMP
            WHERE id = :id
            RETURNING *
        """), {"col": new_col, "pos": new_pos, "id": card_id})
        row = result.mappings().first()
        conn.commit()
    return _row_to_dict(row) if row else None


def delete_card(card_id: int) -> bool:
    with get_db_connection() as conn:
        result = conn.execute(text("DELETE FROM kanban_cards WHERE id = :id"), {"id": card_id})
        conn.commit()
        return result.rowcount > 0


def get_card_column(column_id: int) -> Optional[dict]:
    with get_db_connection() as conn:
        result = conn.execute(text("SELECT * FROM kanban_columns WHERE id = :id"), {"id": column_id})
        row = result.mappings().first()
    return _row_to_dict(row) if row else None


__all__ = [
    "create_crew", "get_crew", "list_crews", "update_crew", "delete_crew",
    "create_agent", "get_agent", "list_agents", "update_agent", "delete_agent",
    "create_task", "get_task", "list_tasks", "update_task", "delete_task",
    "create_board", "get_board", "list_boards", "update_board", "delete_board",
    "get_board_full",
    "create_column", "update_column", "delete_column",
    "create_card", "get_card", "update_card", "move_card", "delete_card",
]
