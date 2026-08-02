"""Default-CrewAI-Tools vollständig seeden — 1:1 aus shizoai-streamlit/shared/my_tools.py + crewai_tools package.

Scannt /opt/venv/.../crewai_tools/tools/* via pkgutil und importiert alle Tools mit
default is_active=false (User aktiviert manuell).
"""
from __future__ import annotations
import os
import pkgutil
import importlib
import inspect
from typing import Any, Dict, List
from fastapi import APIRouter, Depends, HTTPException
from app.api.deps import get_current_user
import logging
import psycopg2

logger = logging.getLogger("shizoai.api.crewai_tools")
router = APIRouter(prefix="/crewai-tools", tags=["crewai-tools"])

CATEGORY = "Default CrewAI Tools"


def _db_conn():
    return psycopg2.connect(
        host=os.environ.get("SHIZOAI_DB_HOST", "o0rb-global-db"),
        port=int(os.environ.get("SHIZOAI_DB_PORT", "5432")),
        dbname=os.environ.get("SHIZOAI_DB_NAME", "shizoai"),
        user=os.environ.get("SHIZOAI_DB_USER", "shizoai"),
        password=os.environ.get("SHIZOAI_DB_PASS_KEYGEN24", ""),
    )


def _ensure_category(conn, name: str) -> int:
    cur = conn.cursor()
    cur.execute("SELECT id FROM tool_categories WHERE name = %s", (name,))
    row = cur.fetchone()
    if row:
        return row[0]
    cur.execute(
        "INSERT INTO tool_categories(name, description, created_at) "
        "VALUES (%s, %s, CURRENT_TIMESTAMP) RETURNING id",
        (name, f"Tools sourced from {name} repos"),
    )
    cat_id = cur.fetchone()[0]
    conn.commit()
    return cat_id


def _discover_crewai_tools() -> List[Dict[str, Any]]:
    """Discover all 74 modules in crewai_tools.tools package, extract name + description."""
    try:
        import crewai_tools.tools as t
    except ImportError as e:
        logger.error("crewai_tools not importable: %s", e)
        return []
    pkg_dir = os.path.dirname(t.__file__)
    out = []
    for m in pkgutil.iter_modules([pkg_dir]):
        if m.name.startswith("_"):
            continue
        try:
            mod = importlib.import_module(f"crewai_tools.tools.{m.name}")
        except Exception:
            continue
        # Module docstring = nice description
        doc = (mod.__doc__ or m.name.replace("_", " ").title()).strip().splitlines()[0][:300]
        # Tool name = module name (kebab-case)
        name = m.name.replace("_", "-")
        # Try to find a class-level description attribute as richer source
        desc_attr = ""
        for attr in dir(mod):
            if attr.startswith("_"):
                continue
            obj = getattr(mod, attr)
            if inspect.isclass(obj) and obj.__doc__:
                desc_attr = obj.__doc__.splitlines()[0][:200]
                break
        out.append({"name": name, "description": doc, "class_doc": desc_attr,
                    "code": f"from crewai_tools import {m.name.replace('_', ' ').title().replace(' ', '')}",
                    "module": m.name})
    return out


@router.post("/sync", summary="Seed all 74 default CrewAI tools from crewai_tools package (idempotent)")
async def sync_crewai_tools(user: dict = Depends(get_current_user)):
    tools = _discover_crewai_tools()
    registered = skipped = errors = 0
    try:
        with _db_conn() as conn:
            cat_id = _ensure_category(conn, CATEGORY)
            cur = conn.cursor()
            for t in tools:
                desc = t["class_doc"] or t["description"]
                try:
                    cur.execute(
                        """INSERT INTO tools(name, description, code, parameters, category, user_id, is_active)
                           VALUES (%s, %s, %s, '{}'::jsonb, %s, '0', false)
                           ON CONFLICT(name, user_id) DO UPDATE
                           SET description=EXCLUDED.description, code=EXCLUDED.code,
                               category=EXCLUDED.category, updated_at=CURRENT_TIMESTAMP""",
                        (t["name"][:200], desc, t["code"][:500], CATEGORY),
                    )
                    registered += 1
                except Exception as e:
                    errors += 1
                    logger.warning("Failed to register %s: %s", t["name"], e)
            conn.commit()
    except Exception as e:
        raise HTTPException(500, f"DB error: {e}")
    return {"success": True, "discovered": len(tools), "imported": registered,
            "skipped": skipped, "errors": errors, "category": CATEGORY}


@router.get("/status", summary="What default CrewAI tools exist in DB")
async def status(user: dict = Depends(get_current_user)):
    try:
        with _db_conn() as conn:
            cur = conn.cursor()
            cur.execute(
                "SELECT COUNT(*) FROM tools WHERE user_id='0' AND category=%s",
                (CATEGORY,),
            )
            count = cur.fetchone()[0]
        return {"category": CATEGORY, "in_db": count, "discovered": len(_discover_crewai_tools())}
    except Exception as e:
        raise HTTPException(500, str(e))
