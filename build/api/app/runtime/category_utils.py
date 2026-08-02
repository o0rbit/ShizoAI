"""Shared category helpers for ShizoAI entities.

Categories are intentionally shared across Templates, Crews, Agents, and Tasks via
`template_categories`. Agents/Tasks persist category_id in the JSON `entities`
store and, when relational API tables exist, mirror it to `agents.category_id`
/ `tasks.category_id` for API/reporting consistency.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import text

from app.db import operations as db_utils


ENTITY_TABLES = {
    "crew": "crews",
    "agent": "agents",
    "task": "tasks",
}


def ensure_entity_category_columns() -> None:
    """Add category_id to live entity tables when they exist.

    This is intentionally idempotent and safe to call from Streamlit page render.
    """
    statements = [
        "ALTER TABLE IF EXISTS crews ADD COLUMN IF NOT EXISTS category_id INTEGER REFERENCES template_categories(id) ON DELETE SET NULL",
        "ALTER TABLE IF EXISTS agents ADD COLUMN IF NOT EXISTS category_id INTEGER REFERENCES template_categories(id) ON DELETE SET NULL",
        "ALTER TABLE IF EXISTS tasks ADD COLUMN IF NOT EXISTS category_id INTEGER REFERENCES template_categories(id) ON DELETE SET NULL",
        "CREATE INDEX IF NOT EXISTS idx_crews_category_id ON crews(category_id)",
        "CREATE INDEX IF NOT EXISTS idx_agents_category_id ON agents(category_id)",
        "CREATE INDEX IF NOT EXISTS idx_tasks_category_id ON tasks(category_id)",
    ]
    with db_utils.get_db_connection() as conn:
        for stmt in statements:
            conn.execute(text(stmt))
        conn.commit()


def load_categories() -> List[Tuple[Any, str]]:
    try:
        ensure_entity_category_columns()
        with db_utils.get_db_connection() as conn:
            rows = conn.execute(text("SELECT id, name FROM template_categories ORDER BY name")).fetchall()
        return [(row[0], row[1]) for row in rows]
    except Exception:
        return []


def category_label_map(categories: List[Tuple[Any, str]]) -> Dict[Any, str]:
    labels: Dict[Any, str] = {0: "— None —"}
    for cat_id, cat_name in categories:
        labels[cat_id] = cat_name
    return labels


def category_name(category_id: Any, categories: List[Tuple[Any, str]]) -> str:
    if not category_id:
        return ""
    return next((name for cid, name in categories if str(cid) == str(category_id)), "")


def _coerce_relational_id(raw_id: Any) -> Optional[int]:
    try:
        value = db_utils._coerce_id(raw_id)
        return int(value) if str(value).isdigit() else None
    except Exception:
        return None


def update_relational_category(entity_type: str, entity_id: Any, category_id: Any) -> None:
    """Mirror category_id into relational tables if possible.

    Random Streamlit IDs (e.g. A_xxx/T_xxx) do not map to integer API table IDs;
    in that case we skip the relational mirror and rely on the JSON entity store.
    """
    table = ENTITY_TABLES.get(entity_type)
    rel_id = _coerce_relational_id(entity_id)
    if not table or rel_id is None:
        return
    ensure_entity_category_columns()
    with db_utils.get_db_connection() as conn:
        conn.execute(
            text(f"UPDATE {table} SET category_id = :category_id WHERE id = :id"),
            {"category_id": category_id if category_id else None, "id": rel_id},
        )
        conn.commit()


def persist_object_category(entity: Any, entity_type: str, category_id: Any) -> None:
    normalized = category_id if category_id else None
    setattr(entity, "category_id", normalized)
    if entity_type == "agent":
        db_utils.save_agent(entity)
    elif entity_type == "task":
        db_utils.save_task(entity)
    elif entity_type == "crew":
        db_utils.save_crew(entity)
    update_relational_category(entity_type, getattr(entity, "id", None), normalized)


def unlink_category_everywhere(category_id: Any) -> None:
    """Remove a category assignment from all live/template stores before delete."""
    ensure_entity_category_columns()
    with db_utils.get_db_connection() as conn:
        conn.execute(text("UPDATE crew_templates SET category_id = NULL, updated_at = NOW() WHERE category_id = :id"), {"id": category_id})
        for table in ("crews", "agents", "tasks"):
            conn.execute(text(f"UPDATE {table} SET category_id = NULL WHERE category_id = :id"), {"id": category_id})
        # JSON entity mirror.
        rows = conn.execute(text("SELECT id, entity_type, data FROM entities WHERE entity_type IN ('crew','agent','task')")).mappings().all()
        for row in rows:
            import json
            data = json.loads(row["data"] or "{}")
            if str(data.get("category_id")) == str(category_id):
                data["category_id"] = None
                conn.execute(text("UPDATE entities SET data = :data WHERE id = :id"), {"id": row["id"], "data": json.dumps(data)})
        conn.commit()
