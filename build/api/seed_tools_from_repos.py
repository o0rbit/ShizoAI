"""Idempotent awesome-tools seeder — runtime entry point.

Called by start_studio.py at container startup. Walks the 4 cloned awesome-*
repos under /opt/staging/awesome-resources, AST-scans for BaseTool subclasses,
and upserts each as a row in the `tools` table (category "Awesome CrewAI Tools").

This file is the legacy streamlit seed_tools_from_repos.py — ported 1:1.
It MUST live at /ShizoAI-Studio/api/seed_tools_from_repos.py (start_studio
imports it via importlib from that hard-coded path).
"""
from __future__ import annotations
import logging
import os
import sys
from pathlib import Path

# Make /ShizoAI-Studio/api importable so we can reach app.api.awesome_tools.
_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

logger = logging.getLogger("seed_tools_from_repos")


def _walk_repo(repo_dir: Path):
    """Yield AST-scanned tool dicts from every .py file under repo_dir.

    Mirrors the internal _scan_file helper used by awesome_tools.sync_awesome_tools.
    Skips files that fail to parse (SyntaxError / binary / huge).
    """
    from app.api.awesome_tools import _scan_file  # noqa: E402
    for py in repo_dir.rglob("*.py"):
        for tool in _scan_file(py):
            yield tool


def seed_awesome_repo_tools() -> int:
    """Run the AST-scan import and return the number of NEW tools registered.

    Returns 0 if the awesome-resources directory is missing or empty so the
    seeder is a no-op rather than crashing the whole startup sequence.
    """
    try:
        from app.api.awesome_tools import (  # noqa: E402
            AWESOME_BASE, AWESOME_REPOS, _db_conn, _ensure_category,
        )
    except Exception as e:
        logger.warning("awesome_tools module unavailable: %s", e)
        return 0

    if not AWESOME_BASE.exists():
        logger.info("awesome-resources dir missing at %s — skipping seed", AWESOME_BASE)
        return 0

    new_count = 0
    try:
        with _db_conn() as conn:
            cat_id = _ensure_category(conn, "Awesome CrewAI Tools")
            cur = conn.cursor()
            for repo in AWESOME_REPOS:
                repo_dir = AWESOME_BASE / repo
                if not repo_dir.is_dir():
                    continue
                for tool_def in _walk_repo(repo_dir):
                    name = tool_def["name"]
                    try:
                        cur.execute(
                            """INSERT INTO tools(name, description, code, parameters, category, user_id, is_active)
                               VALUES (%s, %s, %s, '{}'::jsonb, %s, '0', true)
                               ON CONFLICT(name, user_id) DO NOTHING""",
                            (name[:200], tool_def.get("description", "")[:1000],
                             tool_def.get("code", "")[:2000], "Awesome CrewAI Tools"),
                        )
                        if cur.rowcount > 0:
                            new_count += 1
                    except Exception as e:
                        logger.debug("tool insert skipped %s: %s", name, e)
                        conn.rollback()
            conn.commit()
    except Exception as e:
        logger.warning("seed_awesome_repo_tools failed: %s", e)
        return 0

    logger.info("Awesome CrewAI Tools: %d new rows registered", new_count)
    return new_count


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s")
    print(seed_awesome_repo_tools())
