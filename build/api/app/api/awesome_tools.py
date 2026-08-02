"""Idempotenter Importer für Awesome-CrewAI-Tools aus den 3 Git-Repos im Dockerfile.

Scannt per AST nach Klassen die BaseTool erben oder "_run" definieren + description/docstring.
Kommt 1:1 aus shizoai-streamlit/shared/seed_tools_from_repos.py.

Repos: crewAI-examples, crewAI-tools, marketplace-crew-template, Awesome-AI-Agents-HUB-for-CrewAI
Pfad: /opt/staging/awesome-resources/<repo>/<...>.py
"""
from __future__ import annotations
import ast
import os
from pathlib import Path
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException
from app.api.deps import get_current_user
import logging
import psycopg2

logger = logging.getLogger("shizoai.api.awesome_tools")
router = APIRouter(prefix="/awesome-tools", tags=["awesome-tools"])

AWESOME_REPOS = [
    "crewAI-examples",
    "crewAI-tools",
    "marketplace-crew-template",
    "Awesome-AI-Agents-HUB-for-CrewAI",
]
AWESOME_BASE = Path(os.environ.get("AWESOME_RESOURCES_DIR", "/opt/staging/awesome-resources"))
CATEGORY = "Awesome CrewAI Tools"


def _db_conn():
    return psycopg2.connect(
        host=os.environ.get("SHIZOAI_DB_HOST", "o0rb-global-db"),
        port=int(os.environ.get("SHIZOAI_DB_PORT", "5432")),
        dbname=os.environ.get("SHIZOAI_DB_NAME", "shizoai"),
        user=os.environ.get("SHIZOAI_DB_USER", "shizoai"),
        password=os.environ.get("SHIZOAI_DB_PASS", "") or os.environ.get("SHIZOAI_DB_PASS_KEYGEN24", ""),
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


def _is_tool_class(node: ast.ClassDef) -> bool:
    base_names: List[str] = []
    for base in node.bases:
        if isinstance(base, ast.Name):
            base_names.append(base.id)
        elif isinstance(base, ast.Attribute):
            base_names.append(base.attr)
    inherits_basetool = any("basetool" in b.lower() for b in base_names)
    has_tool_in_name = "tool" in node.name.lower()
    has_run_method = any(
        isinstance(item, ast.FunctionDef) and item.name == "_run" for item in node.body
    )
    if not (inherits_basetool or (has_tool_in_name and has_run_method)):
        return False
    doc = ast.get_docstring(node)
    # Bug #138 fix: Pydantic v2 classes declare description as
    # `description: str = "..."` which AST parses as ast.AnnAssign, NOT ast.Assign.
    # Detect both forms so crewAI-tools BaseTool subclasses with `description: str = "..."`
    # are matched, not just old-style `description = "..."`.
    def _has_description(item) -> bool:
        if isinstance(item, ast.Assign):
            return any(isinstance(t, ast.Name) and t.id == "description" for t in item.targets)
        if isinstance(item, ast.AnnAssign):
            return isinstance(item.target, ast.Name) and item.target.id == "description"
        return False
    has_desc_attr = any(_has_description(item) for item in node.body)
    return bool(doc or has_desc_attr)


def _extract_description(node: ast.ClassDef) -> str:
    doc = ast.get_docstring(node)
    if doc:
        return doc.strip().splitlines()[0][:300]
    for item in node.body:
        if isinstance(item, ast.Assign):
            for target in item.targets:
                if isinstance(target, ast.Name) and target.id == "description":
                    if isinstance(item.value, ast.Constant) and isinstance(item.value.value, str):
                        return item.value.value.strip()[:300]
    return ""


def _importable_name(filepath: Path, class_name: str) -> str:
    try:
        rel = filepath.relative_to(AWESOME_BASE)
        parts = list(rel.parts)
        if parts[-1].endswith(".py"):
            parts[-1] = parts[-1][:-3]
        if parts[-1] == "__init__":
            parts = parts[:-1]
        return ".".join(parts) + "." + class_name
    except ValueError:
        return f"{filepath.stem}.{class_name}"


def _scan_file(filepath: Path) -> List[Dict[str, Any]]:
    """Bug #138 fix: also accept BaseTool subclasses without explicit description.

    Many crewAI-tools (e.g. PatronusEvalTool) declare `description: str = ""` and
    fill it at runtime via __init__. _extract_description returns "" for these.
    Instead of skipping them, use the class name + module path as a default
    description so the tool is still registered.
    """
    try:
        source = filepath.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return []
    try:
        tree = ast.parse(source, filename=str(filepath))
    except SyntaxError:
        return []
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef) and _is_tool_class(node):
            desc = _extract_description(node)
            if not desc:
                # Bug #138 fix: synthesize a description from class name
                desc = f"CrewAI tool: {node.name} (from {filepath.stem})"
            out.append({"name": node.name, "description": desc, "code": _importable_name(filepath, node.name)})
    return out


@router.post("/sync", summary="AST-scan awesome repos + register tools (idempotent, Streamlit parity)")
async def sync_awesome_tools(user: dict = Depends(get_current_user)):
    if not AWESOME_BASE.is_dir():
        return {"success": False, "error": f"{AWESOME_BASE} not found — repos not cloned",
                "imported": 0, "skipped": 0, "scanned": 0}
    scanned = 0
    candidates: List[Dict[str, Any]] = []
    for repo in AWESOME_REPOS:
        repo_dir = AWESOME_BASE / repo
        if not repo_dir.is_dir():
            continue
        for py in sorted(repo_dir.rglob("*.py")):
            if any(p in str(py) for p in ("__pycache__", ".venv", "site-packages", "node_modules", "/tests/", "/test_")):
                continue
            if py.name in ("setup.py", "setup.cfg", "conftest.py"):
                continue
            tools = _scan_file(py)
            scanned += 1
            if tools:
                candidates.extend(tools)
    registered = skipped = errors = 0
    try:
        with _db_conn() as conn:
            cat_id = _ensure_category(conn, CATEGORY)
            cur = conn.cursor()
            for t in candidates:
                try:
                    cur.execute(
                        """INSERT INTO tools(name, description, code, parameters, category, user_id, is_active)
                           VALUES (%s, %s, %s, '{}'::jsonb, %s, '0', false)
                           ON CONFLICT(name, user_id) DO UPDATE
                           SET description=EXCLUDED.description, code=EXCLUDED.code,
                               category=EXCLUDED.category, updated_at=CURRENT_TIMESTAMP""",
                        (t["name"][:200], t["description"], t["code"][:500], CATEGORY),
                    )
                    conn.commit()  # Bug #125 fix: commit per-row so one FK violation does not abort the rest
                    registered += 1
                except Exception as e:
                    # Bug #125 fix: rollback the failed statement so the cursor can continue
                    try:
                        conn.rollback()
                    except Exception:
                        pass
                    errors += 1
                    logger.warning("Failed to register %s: %s", t["name"], e)
    except Exception as e:
        raise HTTPException(500, f"DB error: {e}")
    return {"success": True, "scanned_files": scanned, "candidates": len(candidates),
            "imported": registered, "skipped": skipped, "errors": errors, "category": CATEGORY}


@router.get("/status", summary="Status of awesome repos")
async def status(user: dict = Depends(get_current_user)):
    out = {"base": str(AWESOME_BASE), "exists": AWESOME_BASE.is_dir(), "repos": {}}
    for repo in AWESOME_REPOS:
        repo_dir = AWESOME_BASE / repo
        py_count = len([p for p in repo_dir.rglob("*.py") if all(x not in str(p) for x in ("__pycache__", ".venv", "site-packages"))]) if repo_dir.is_dir() else 0
        out["repos"][repo] = {"exists": repo_dir.is_dir(), "py_count": py_count}
    return out
