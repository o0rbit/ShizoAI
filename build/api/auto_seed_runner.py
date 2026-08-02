"""Auto-Seed beim Container-Start — 1:1 portiert von shizoai-streamlit.

Reihenfolge:
1. Default CrewAI-Tools (74)
2. Awesome-CrewAI-Templates (3 Git-Repos, .md-Scan)
3. Awesome-CrewAI-Tools (3 Git-Repos, AST-Scan)
4. MCPHub-Server + Tools syncen

Alle Seeder sind IDEMPOTENT (UPSERT). Kein Duplikat-Risiko.
"""
import json
import os
import sys
import asyncio
import subprocess
import logging
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("shizoai.auto_seed")

AWESOME_REPOS = [
    "crewAI-examples",
    "crewAI-tools",  # Bug #126: was missing from auto-clone list
    "marketplace-crew-template",
    "Awesome-AI-Agents-HUB-for-CrewAI",
]
REPO_URLS = {
    "crewAI-examples": "https://github.com/crewAIInc/crewAI-examples.git",
    "crewAI-tools": "https://github.com/crewAIInc/crewAI-tools.git",  # Bug #126: also add URL
    "marketplace-crew-template": "https://github.com/crewAIInc/marketplace-crew-template.git",
    "Awesome-AI-Agents-HUB-for-CrewAI": "https://github.com/OneDuckyBoy/Awesome-AI-Agents-HUB-for-CrewAI.git",
}


def _ensure_awesome_resources(base_dir: Path) -> Path:
    """Make sure base_dir has the 4 repos cloned (idempotent).

    Bug #131 fix: log exit codes + missing repos at the end so the operator
    can see WHY a seeder later failed. We also report missing repos instead
    of silently returning an empty directory.
    """
    base_dir.mkdir(parents=True, exist_ok=True)
    for repo in AWESOME_REPOS:
        rd = base_dir / repo
        if rd.is_dir() and any(rd.iterdir()):
            continue
        url = REPO_URLS.get(repo, "")
        if not url:
            logger.warning("No URL configured for repo %s", repo)
            continue
        logger.info("Cloning %s ...", repo)
        try:
            result = subprocess.run(
                ["git", "clone", "--depth=1", "--single-branch", "--filter=blob:none", url, str(rd)],
                check=False, timeout=180, capture_output=True,
            )
            if result.returncode != 0:
                err = (result.stderr or b"").decode("utf-8", errors="replace").strip().splitlines()[-3:]
                logger.warning("Clone %s exited %d: %s", repo, result.returncode, err)
        except Exception as e:
            logger.warning("Clone %s failed: %s", repo, e)
    # Bug #131 fix: report any missing repos so the operator can see them
    missing = [r for r in AWESOME_REPOS if not (base_dir / r).is_dir() or not any((base_dir / r).iterdir())]
    if missing:
        logger.warning("awesome-resources missing repos: %s (in %s)", missing, base_dir)
    return base_dir


def run_all_seeds():
    # Bug #129 fix: set AWESOME_RESOURCES_DIR=/tmp/awesome-resources BEFORE any
    # `from app.api.awesome_tools import ...` runs. Otherwise those modules
    # default to /opt/staging/awesome-resources which is empty in the image.
    os.environ.setdefault("AWESOME_RESOURCES_DIR", "/tmp/awesome-resources")
    try:
        # === 0) Ensure system user ('0') exists for FK constraints ===
        # crew_templates.user_id, knowledge.user_id, tools.user_id, etc. all
        # FK-reference users(id) — without a '0' row, every insert fails.
        try:
            from app.api.crewai_tools import _db_conn  # reuse the same conn helper
            with _db_conn() as conn:
                cur = conn.cursor()
                cur.execute(
                    """INSERT INTO users(id, username, display_name, role, "is_active")
                       VALUES ('0', 'system', 'System (Auto-Seed)', 'admin', TRUE)
                       ON CONFLICT(id) DO NOTHING"""
                )
                conn.commit()
        except Exception as _e:
            logger.warning("⚠️ System-User ensure skipped: %s", _e)

        # === 1) Default CrewAI-Tools (74) ===
        try:
            from app.api.crewai_tools import _discover_crewai_tools, _db_conn, _ensure_category, CATEGORY
            with _db_conn() as conn:
                _ensure_category(conn, CATEGORY)
                tools = _discover_crewai_tools()
                cur = conn.cursor()
                imp = skp = 0
                for t in tools:
                    desc = t.get("class_doc") or t["description"]
                    try:
                        cur.execute(
                            """INSERT INTO tools(name,description,code,parameters,category,user_id,is_active)
                               VALUES (%s,%s,%s,'{}'::jsonb,%s,'0',false)
                               ON CONFLICT(name,user_id) DO UPDATE
                               SET description=EXCLUDED.description, code=EXCLUDED.code,
                                   category=EXCLUDED.category, updated_at=CURRENT_TIMESTAMP""",
                            (t["name"][:200], desc, t["code"][:500], CATEGORY),
                        )
                        imp += 1
                    except Exception:
                        skp += 1
                conn.commit()
                logger.info("✅ Default CrewAI Tools: %d imported, %d skipped (of %d found)", imp, skp, len(tools))
        except Exception as e:
            logger.warning("⚠️ Default CrewAI Tools: %s", e)

        # === 2) Awesome-CrewAI-Templates (3 Git-Repos, .md-Scan) ===
        try:
            from app.api.awesome_templates import (
                _db_conn, _scan_repo, _ensure_template_category, AWESOME_REPOS as _TPL_REPOS,
            )
            base = _ensure_awesome_resources(Path("/tmp/awesome-resources"))
            with _db_conn() as conn:
                total_imp = total_skp = 0
                for repo in _TPL_REPOS:
                    repo_dir = base / repo
                    if not repo_dir.is_dir():
                        continue
                    default_cat = f"Awesome — {repo}"
                    imp, skp = _scan_repo(conn, repo_dir, default_cat)
                    total_imp += imp
                    total_skp += skp
                    logger.info("  · %s: %d imported, %d skipped", repo, imp, skp)
                logger.info("✅ Awesome Templates: %d imported, %d skipped (total)", total_imp, total_skp)
        except Exception as e:
            logger.warning("⚠️ Awesome Templates: %s", e)

        # === 3) Awesome-CrewAI-Tools (3 Git-Repos, AST-Scan) ===
        try:
            from app.api.awesome_tools import _db_conn, _scan_file, _ensure_category, CATEGORY as AWESOME_CAT, AWESOME_REPOS as _T_REPOS
            base = Path("/tmp/awesome-resources")
            scanned = 0
            cands = []
            for repo in _T_REPOS:
                rd = base / repo
                if not rd.is_dir():
                    continue
                for py in rd.rglob("*.py"):
                    if any(s in str(py) for s in ("__pycache__", ".venv", "site-packages", "node_modules", "/tests/", "/test_")):
                        continue
                    if py.name in ("setup.py", "setup.cfg", "conftest.py"):
                        continue
                    scanned += 1
                    cands.extend(_scan_file(py))
            with _db_conn() as conn:
                _ensure_category(conn, AWESOME_CAT)
                cur = conn.cursor()
                imp = skp = 0
                for t in cands:
                    try:
                        cur.execute(
                            """INSERT INTO tools(name,description,code,parameters,category,user_id,is_active)
                               VALUES (%s,%s,%s,'{}'::jsonb,%s,'0',false)
                               ON CONFLICT(name,user_id) DO UPDATE
                               SET description=EXCLUDED.description, code=EXCLUDED.code,
                                   category=EXCLUDED.category, updated_at=CURRENT_TIMESTAMP""",
                            (t["name"][:200], t["description"], t["code"][:500], AWESOME_CAT),
                        )
                        conn.commit()  # Bug #130 fix: per-row commit so FK violations don't abort the rest
                        imp += 1
                    except Exception as e:
                        try:
                            conn.rollback()  # Bug #130 fix: rollback failed statement so cursor can continue
                        except Exception:
                            pass
                        skp += 1
                        logger.debug("  skip %s: %s", t.get("name", "?"), e)
                logger.info("✅ Awesome Tools: %d imported, %d skipped (scanned %d files)", imp, skp, scanned)
        except Exception as e:
            logger.warning("⚠️ Awesome Tools: %s", e)

        # === 4) MCPHub-Sync ===
        try:
            from app.api.mcphub import sync_servers
            result = asyncio.run(sync_servers(user={"id": "system", "is_admin": True}))
            logger.info("✅ MCPHub sync: %s", result)
        except Exception as e:
            logger.warning("⚠️ MCPHub sync: %s", e)

        # === 5) Bug #132: LLM providers aus env-vars seeden ===
        try:
            from seed_llm_providers import seed_llm_providers_from_env
            seed_llm_providers_from_env()
        except Exception as e:
            logger.warning("⚠️ LLM providers seed: %s", e)

        # === 6) Bug #132: default Kanban board seeden ===
        try:
            from seed_kanban_default import seed_default_kanban_board
            seed_default_kanban_board()
        except Exception as e:
            logger.warning("⚠️ Kanban default seed: %s", e)

        logger.info("✨ Auto-Seed abgeschlossen!")
    except Exception as e:
        logger.exception("Auto-Seed fatal: %s", e)


if __name__ == "__main__":
    run_all_seeds()
