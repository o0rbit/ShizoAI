#!/usr/bin/env python3
"""
Seed Tools From Awesome Repos
==============================
Scans repos cloned under /ShizoAI-Studio/awesome-resources/ for Python files that
define CrewAI tool classes, and registers them idempotently in the tools table
with category 'Awesome CrewAI Tools'.

Uses AST-based parsing (no execution). Callable as seed_awesome_repo_tools()
or standalone via::

    python seed_tools_from_repos.py
"""

from __future__ import annotations

import ast
import logging
import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# ── Logging ──────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("seed_awesome_tools")

# ── Repo scan paths ─────────────────────────────────────────────────────
REPO_BASE = Path("/ShizoAI-Studio/awesome-resources")
REPO_DIRS: List[str] = [
    "crewAI-examples",
    "crewAI-tools",
    "marketplace-crew-template",
    "Awesome-AI-Agents-HUB-for-CrewAI",
]

CATEGORY_NAME = "Awesome CrewAI Tools"

# ── Session Manager lazy-loader ─────────────────────────────────────────
_session_manager = None


def _get_session_manager():
    """Lazy-import session_manager via importlib."""
    global _session_manager
    if _session_manager is not None:
        return _session_manager

    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "session_manager",
        "/ShizoAI-Studio/api/session_manager.py",
    )
    if spec is None or spec.loader is None:
        raise ImportError("Cannot load session_manager from /ShizoAI-Studio/api/session_manager.py")
    sm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sm)
    _session_manager = sm
    return _session_manager


# ── ensure_category (local, via raw SQL) ─────────────────────────────────
def ensure_category(name: str) -> int:
    """Ensure a tool_categories row exists (separate from template_categories). Return its id."""
    from sqlalchemy import text

    sm = _get_session_manager()
    engine = sm.engine

    with engine.connect() as conn:
        row = conn.execute(
            text("SELECT id FROM tool_categories WHERE name = :name"),
            {"name": name},
        ).fetchone()

        if row:
            return row[0]

        # Create the category
        result = conn.execute(
            text(
                "INSERT INTO tool_categories (name, description) "
                "VALUES (:name, :description) RETURNING id"
            ),
            {"name": name, "description": f"Tools sourced from {name} repos"},
        )
        cat_id = result.fetchone()[0]
        conn.commit()
        logger.info("Created category '%s' (id=%d)", name, cat_id)
        return cat_id


# ── Existing tools lookup (idempotency) ──────────────────────────────────
def _existing_tool_names() -> set:
    """Return set of tool names already in the tools table."""
    sm = _get_session_manager()
    try:
        tools = sm.list_tools()
        return {t.get("name") for t in tools if t.get("name")}
    except Exception:
        logger.warning("Could not list existing tools, assuming empty.")
        return set()


# ── AST-based tool class detection ───────────────────────────────────────
def _is_tool_class(node: ast.ClassDef) -> bool:
    """Determine if an AST class definition represents a CrewAI tool.

    Heuristics (conservative):
      1. Inherits from BaseTool (or a name containing 'BaseTool').
      2. Has 'tool' (case-insensitive) in the class name AND defines a
         method named `_run`.
    Both require a docstring or a 'description' class-level assignment to
    qualify — otherwise we skip the class (no metadata to register).
    """
    # Check base classes
    base_names: List[str] = []
    for base in node.bases:
        if isinstance(base, ast.Name):
            base_names.append(base.id)
        elif isinstance(base, ast.Attribute):
            base_names.append(base.attr)

    inherits_basetool = any("basetool" in b.lower() for b in base_names)

    # Check class name + _run method
    has_tool_in_name = "tool" in node.name.lower()
    has_run_method = any(
        isinstance(item, ast.FunctionDef) and item.name == "_run"
        for item in node.body
    )

    qualifies = (inherits_basetool or (has_tool_in_name and has_run_method))

    if not qualifies:
        return False

    # Must have a docstring or description class variable to be useful
    doc = ast.get_docstring(node)
    has_desc_attr = any(
        isinstance(item, ast.Assign)
        and any(
            isinstance(t, ast.Name) and t.id == "description"
            for t in item.targets
        )
        for item in node.body
    )

    return bool(doc or has_desc_attr)


def _extract_description(node: ast.ClassDef) -> str:
    """Extract description from docstring or 'description' class variable."""
    doc = ast.get_docstring(node)
    if doc:
        return doc.strip()

    for item in node.body:
        if isinstance(item, ast.Assign):
            for target in item.targets:
                if isinstance(target, ast.Name) and target.id == "description":
                    if isinstance(item.value, ast.Constant) and isinstance(item.value.value, str):
                        return item.value.value.strip()
    return ""


def _resolve_importable_name(filepath: Path, class_name: str) -> str:
    """Resolve an importable dotted path like 'crewai_tools.tool_name.ClassName'.

    Tries module-relative first, falls back to absolute-style path.
    """
    # Try to find a meaningful module path relative to a known root.
    # For tools in the repos, the most useful representation is the
    # relative file path with the .py extension dropped, joined by dots.
    try:
        # Look for the repo-root-relative path
        rel = filepath.relative_to(REPO_BASE)
        parts = list(rel.parts)
        # Remove the .py extension from the last part
        if parts[-1].endswith(".py"):
            parts[-1] = parts[-1][:-3]
        # If it was __init__, use the parent directory name
        if parts[-1] == "__init__":
            parts = parts[:-1]
        module_path = ".".join(parts)
        return f"{module_path}.{class_name}"
    except ValueError:
        pass

    # Fallback: use filename (stem) + class
    return f"{filepath.stem}.{class_name}"


def scan_python_file(filepath: Path) -> List[Dict[str, Any]]:
    """Scan a single Python file and return discovered tool definitions.

    Returns list of dicts with keys: name, description, code, filepath.
    """
    try:
        source = filepath.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        logger.debug("Skipping %s: %s", filepath, exc)
        return []

    try:
        tree = ast.parse(source, filename=str(filepath))
    except SyntaxError as exc:
        logger.debug("Skipping %s (syntax error): %s", filepath, exc)
        return []

    results: List[Dict[str, Any]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef) and _is_tool_class(node):
            name = node.name
            description = _extract_description(node)
            # If no description found after all heuristics, skip
            if not description:
                logger.debug("Skipping class %s in %s (no description)", name, filepath)
                continue

            importable = _resolve_importable_name(filepath, name)
            results.append({
                "name": name,
                "description": description,
                "code": importable,
                "filepath": str(filepath),
            })

    return results


# ── Repo scanning ────────────────────────────────────────────────────────
def scan_repos(repo_dirs: Optional[List[str]] = None) -> List[Dict[str, Any]]:
    """Walk all repo directories and collect tool definitions.

    Returns a flat list of discovered tool dicts.
    """
    if repo_dirs is None:
        repo_dirs = REPO_DIRS

    if not REPO_BASE.is_dir():
        logger.warning("Repo base not found: %s — repos may not be cloned yet.", REPO_BASE)
        return []

    all_tools: List[Dict[str, Any]] = []
    scanned_files = 0

    for repo_name in repo_dirs:
        repo_path = REPO_BASE / repo_name
        if not repo_path.is_dir():
            logger.debug("Repo dir not found: %s", repo_path)
            continue

        logger.info("Scanning %s ...", repo_path)
        py_files = sorted(repo_path.rglob("*.py"))
        for py_file in py_files:
            # Skip __pycache__, .venv, site-packages, test files
            if any(
                part in str(py_file)
                for part in ("__pycache__", ".venv", "site-packages", "node_modules")
            ):
                continue
            # Skip obvious non-tool files
            if py_file.name in ("setup.py", "setup.cfg", "conftest.py"):
                continue

            tools = scan_python_file(py_file)
            if tools:
                logger.info("  Found %d tool(s) in %s", len(tools), py_file)
                all_tools.extend(tools)
            scanned_files += 1

    logger.info(
        "Scanned %d Python files across %d repos, found %d tool candidates",
        scanned_files,
        len(repo_dirs),
        len(all_tools),
    )
    return all_tools


# ── Registration ─────────────────────────────────────────────────────────
def register_tools(tools: List[Dict[str, Any]], dry_run: bool = False) -> int:
    """Register discovered tools in the database idempotently.

    Args:
        tools: List of tool dicts from scan_repos().
        dry_run: If True, only log what would be done (no DB writes).

    Returns:
        Number of new tools registered.
    """
    sm = _get_session_manager()
    existing_names = _existing_tool_names()
    category_id = ensure_category(CATEGORY_NAME)

    registered = 0
    skipped = 0

    for tool in tools:
        name = tool["name"]
        description = tool["description"]
        code = tool["code"]

        if name in existing_names:
            logger.debug("Tool '%s' already exists, skipping", name)
            skipped += 1
            continue

        if dry_run:
            logger.info("[DRY RUN] Would register tool '%s': %s", name, code)
            continue

        try:
            tool_id = sm.create_tool(
                name=name,
                description=tool_desc,
                code=code,
                is_active=False,  # disabled by default — user enables manually
                category_id=category_id,
            )
            # Also upsert into entities table for UI visibility
            import json
            _entities = {"name": name, "description": description, "parameters": {},
                         "is_active": False, "category": CATEGORY_NAME}
            _sm = _get_session_manager()
            with _sm.engine.connect() as conn:
                conn.execute(
                    _sm.text("INSERT INTO entities (id, entity_type, data) VALUES (:id, 'tool', :data) "
                             "ON CONFLICT (id) DO NOTHING"),  # preserve existing is_active state
                    {"id": str(tool_id), "data": json.dumps(_entities)},
                )
                conn.commit()
            logger.info("Registered tool '%s' (category_id=%d, code=%s)", name, category_id, code)
            registered += 1
        except Exception as exc:
            logger.error("Failed to register tool '%s': %s", name, exc)

    logger.info(
        "Registration complete: %d new, %d skipped, category_id=%d",
        registered,
        skipped,
        category_id,
    )
    return registered


# ── Main entry point ─────────────────────────────────────────────────────
def seed_awesome_repo_tools(dry_run: bool = False) -> int:
    """Seed all tool definitions found in awesome-resources repos.

    This is the primary API entry point. Call it from startup scripts::

        from seed_tools_from_repos import seed_awesome_repo_tools
        seed_awesome_repo_tools()

    Returns the number of newly registered tools.
    """
    tools = scan_repos()
    if not tools:
        logger.info("No tool definitions found to register.")
        return 0
    return register_tools(tools, dry_run=dry_run)


def main():
    """Standalone CLI entry point."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Seed CrewAI tool definitions from awesome-resources repos",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Scan and log discovered tools without registering them",
    )
    parser.add_argument(
        "--repos",
        nargs="*",
        default=REPO_DIRS,
        help=f"Repo subdirectories to scan (default: {REPO_DIRS})",
    )
    args = parser.parse_args()

    logger.info("Starting seed_tools_from_repos (dry_run=%s)", args.dry_run)

    if not REPO_BASE.is_dir():
        logger.error(
            "Repo base directory %s does not exist. "
            "Repos must be cloned first (e.g. via Dockerfile).",
            REPO_BASE,
        )
        sys.exit(1)

    tools = scan_repos(args.repos)
    if not tools:
        logger.info("No tool definitions found. Nothing to do.")
        sys.exit(0)

    count = register_tools(tools, dry_run=args.dry_run)
    logger.info("Done. Registered %d new tools.", count)


if __name__ == "__main__":
    main()