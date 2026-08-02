"""
Tool Categories — dedicated table (NOT template_categories)
================================================================
Tool categories are stored in `tool_categories` table, separate from
crew/template categories in `template_categories`.

Key functions:
  - ensure_tool_category(name, description) → id
  - get_tool_categories() → list[dict]
  - get_native_category_id() → id
  - get_or_create_awesome_category() → id
  - get_or_create_mcphub_category(server_name) → id
================================================================
"""

import logging
import os
import sys

logger = logging.getLogger('tool_categories')

_session_mod = None

def _get_sm():
    global _session_mod
    if _session_mod is not None:
        return _session_mod
    import importlib.util
    for p in [
        '/ShizoAI-Studio/api/session_manager.py',
        '/ShizoAI-Studio/app/session_manager.py',
    ]:
        if os.path.isfile(p):
            spec = importlib.util.spec_from_file_location('session_manager', p)
            if spec and spec.loader:
                mod = importlib.util.module_from_spec(spec)
                sys.modules['session_manager'] = mod
                spec.loader.exec_module(mod)
                _session_mod = mod
                return mod
    raise ImportError("session_manager.py not found")


def ensure_tool_category(name: str, description: str = "") -> int:
    """Idempotent: create or get tool_categories row. Returns id."""
    sm = _get_sm()
    from datetime import datetime
    now = datetime.utcnow().isoformat()
    with sm.engine.connect() as conn:
        row = conn.execute(
            sm.text("SELECT id FROM tool_categories WHERE name = :name"),
            {"name": name},
        ).fetchone()
        if row:
            return int(row[0])
        result = conn.execute(
            sm.text("INSERT INTO tool_categories (name, description, created_at, updated_at) "
                     "VALUES (:name, :desc, :now, :now) RETURNING id"),
            {"name": name, "desc": description or name, "now": now},
        )
        cat_id = int(result.fetchone()[0])
        conn.commit()
        logger.info(f"Created tool category '{name}' (id={cat_id})")
        return cat_id


def get_tool_categories() -> list:
    """Return all tool categories as list of dicts."""
    sm = _get_sm()
    with sm.engine.connect() as conn:
        rows = conn.execute(
            sm.text("SELECT id, name, description FROM tool_categories ORDER BY name")
        ).fetchall()
        return [{"id": r[0], "name": r[1], "description": r[2]} for r in rows]


def get_native_category_id() -> int:
    """Return id for 'ShizoAI Native'."""
    return ensure_tool_category("ShizoAI Native", "Default ShizoAI tools")


def get_or_create_awesome_category() -> int:
    """Return id for 'Awesome CrewAI Tools'."""
    return ensure_tool_category("Awesome CrewAI Tools", "Tools from awesome-resources repos")


def get_or_create_mcphub_category(server_name: str) -> int:
    """Return id for 'MCPHub - {server_name}'."""
    return ensure_tool_category(
        f"MCPHub - {server_name}",
        f"MCPHub auto-import tools — {server_name}",
    )


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print(get_tool_categories())