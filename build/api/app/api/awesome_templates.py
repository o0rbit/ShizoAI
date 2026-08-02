"""Idempotenter Importer für Awesome-CrewAI-Templates aus den 3 Git-Repos im Dockerfile.

Repos:
  - crewAI-examples / crews/*.md
  - marketplace-crew-template / crews/*.md
  - Awesome-AI-Agents-HUB-for-CrewAI / crews/*.md

Pfad im Container: /opt/staging/awesome-resources/<repo>/crews/<file>.md
"""
from __future__ import annotations
import re
from pathlib import Path
import yaml  # Bug #221-AWESOME-YAML: repos moved to yaml-based crewAI v2 schema
from fastapi import APIRouter, Depends, HTTPException
from app.api.deps import get_current_user
import logging
import json
import os
import psycopg2

logger = logging.getLogger("shizoai.api.awesome_templates")
router = APIRouter(prefix="/awesome-templates", tags=["awesome-templates"])

AWESOME_REPOS = [
    "crewAI-examples",
    "marketplace-crew-template",
    "Awesome-AI-Agents-HUB-for-CrewAI",
]
AWESOME_BASE = Path(os.environ.get("AWESOME_RESOURCES_DIR", "/opt/staging/awesome-resources"))


def _db_conn():
    return psycopg2.connect(
        host=os.environ.get("SHIZOAI_DB_HOST", "o0rb-global-db"),
        port=int(os.environ.get("SHIZOAI_DB_PORT", "5432")),
        dbname=os.environ.get("SHIZOAI_DB_NAME", "shizoai"),
        user=os.environ.get("SHIZOAI_DB_USER", "shizoai"),
        password=os.environ.get("SHIZOAI_DB_PASS_KEYGEN24", ""),
    )


def _ensure_template_category(conn, name: str) -> int:
    cur = conn.cursor()
    cur.execute("SELECT id FROM template_categories WHERE name = %s", (name,))
    row = cur.fetchone()
    if row:
        return row[0]
    cur.execute(
        "INSERT INTO template_categories(name, category_type) VALUES (%s, 'template') RETURNING id",
        (name,),
    )
    cat_id = cur.fetchone()[0]
    conn.commit()
    return cat_id


def _parse_crew_md(path: Path) -> dict | None:
    """Schema-A: # Title, **Crew Goal:** line, ### Agent, ### Task blocks."""
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return None
    h1 = re.search(r"^#\s+(.+)", text, re.MULTILINE)
    name = (h1.group(1).strip() if h1 else path.stem).lstrip("\U0001F300-\U0001FAFF\u2600-\u27BF").strip()
    goal_m = re.search(r"\*\*Crew Goal:\*\*\s*(.+)", text)
    goal = goal_m.group(1).strip()[:500] if goal_m else ""
    agents, tasks = [], []
    for block in re.split(r"\n###\s+", "\n" + text):
        head = block.splitlines()[0].strip().strip("`").strip()
        if not head:
            continue
        if ("**Role:**" in block or "**Tools:**" in block) and len(head) < 80:
            role_m = re.search(r"\*\*Role:\*\*\s*(.+)", block)
            tools_m = re.search(r"\*\*Tools:\*\*\s*(.+)", block)
            agents.append({
                "name": head[:80],
                "role": (role_m.group(1).strip() if role_m else head)[:200],
                "goal": goal[:200],
                "backstory": "",
                "tools": [t.strip() for t in (tools_m.group(1).replace(" and ", ",").split(",") if tools_m else []) if t.strip()],
            })
        elif not re.search(r"\*\*Role:\*\*|\*\*Tools:\*\*", block) and len(block) > 10:
            desc = " ".join(block.splitlines()[1:])[:500].strip()
            if desc:
                tasks.append({"name": head[:80], "description": desc})
    if not agents:
        return None
    return {"name": name[:200], "description": goal[:300], "goal": goal,
            "agents": agents, "tasks": tasks}


def _parse_crew_yaml(crew_dir: Path, agents_yaml: Path, tasks_yaml: Path) -> dict | None:
    """Bug #221-AWESOME-YAML: schema-B — CrewAI v2 crew projects put agents/tasks
    in YAML files under <crew>/src/<crew>/config/. Parse them into the same
    shape that _parse_crew_md returns so the rest of the import pipeline
    (crew_data JSON, agent/task normalisation) works unchanged.
    """
    try:
        agents_raw = yaml.safe_load(agents_yaml.read_text(encoding="utf-8", errors="ignore")) or {}
        tasks_raw = yaml.safe_load(tasks_yaml.read_text(encoding="utf-8", errors="ignore")) or {}
    except Exception as e:
        logger.warning("YAML parse failed for %s: %s", crew_dir, e)
        return None
    if not isinstance(agents_raw, dict):
        return None
    agents = []
    for agent_key, agent_def in agents_raw.items():
        if not isinstance(agent_def, dict):
            continue
        role = (agent_def.get("role") or "").strip() if isinstance(agent_def.get("role"), str) else str(agent_def.get("role", ""))
        goal = (agent_def.get("goal") or "").strip() if isinstance(agent_def.get("goal"), str) else str(agent_def.get("goal", ""))
        backstory = (agent_def.get("backstory") or "").strip() if isinstance(agent_def.get("backstory"), str) else ""
        agents.append({
            "name": agent_key[:80],
            "role": role[:200] or agent_key[:200],
            "goal": goal[:200] or role[:200] or agent_key[:200],
            "backstory": backstory[:500],
            "tools": [],
        })
    if not agents:
        return None
    tasks = []
    if isinstance(tasks_raw, dict):
        for task_key, task_def in tasks_raw.items():
            if not isinstance(task_def, dict):
                continue
            desc = task_def.get("description") or ""
            if isinstance(desc, list):
                desc = " ".join(str(d) for d in desc)
            desc = str(desc).strip()
            tasks.append({
                "name": task_key[:80],
                "description": desc[:500],
                "expected_output": str(task_def.get("expected_output", ""))[:300],
            })
    # README for description
    readme = crew_dir / "README.md"
    description = ""
    if readme.is_file():
        try:
            txt = readme.read_text(encoding="utf-8", errors="ignore")
            import re as _re
            h1 = _re.search(r"^#\s+(.+)", txt, _re.MULTILINE)
            description = (h1.group(1).strip() if h1 else crew_dir.name)[:300]
        except Exception:
            pass
    return {
        "name": crew_dir.name[:200],
        "description": description,
        "goal": description,
        "agents": agents,
        "tasks": tasks,
    }


def _scan_repo(conn, repo_dir: Path, default_cat: str) -> tuple[int, int]:
    imported = skipped = 0
    cat_id = _ensure_template_category(conn, default_cat)
    cur = conn.cursor()
    seen_names = set()
    # Bug #221-AWESOME-YAML: scan YAML crewAI v2 projects first
    for agents_yaml in sorted(repo_dir.rglob("agents.yaml")):
        if "/docs/" in str(agents_yaml) or "/.github/" in str(agents_yaml):
            continue
        tasks_yaml = agents_yaml.parent / "tasks.yaml"
        if not tasks_yaml.is_file():
            continue
        # Bug #221-AWESOME-YAML: detect crew dir from agents.yaml layout.
        # Layout A: <repo>/crews/<name>/src/<name>/config/agents.yaml (depth 5)
        # Layout B: <repo>/crews/<name>/config/agents.yaml          (depth 3)
        rel = agents_yaml.relative_to(repo_dir)
        if len(rel.parts) >= 5:
            crew_dir = agents_yaml.parent.parent.parent.parent
        elif len(rel.parts) >= 3:
            crew_dir = agents_yaml.parent.parent
        else:
            continue
        if not crew_dir.is_dir() or crew_dir == repo_dir.parent:
            continue
        parsed = _parse_crew_yaml(crew_dir, agents_yaml, tasks_yaml)
        if not parsed:
            continue
        # Bug #221-AWESOME-CATEGORY-BUG: previously sub_cat was the first
        # subdirectory of repo_dir (e.g. "crews" for crewAI-examples), so all
        # 11 crewAI-examples crews got bucketed into the catch-all "crews"
        # category instead of the awesome-templates default category.
        # Always use default_cat — that's what the operator expects.
        sub_cat_id = cat_id
        crew_data = json.dumps({"agents": parsed["agents"], "tasks": parsed["tasks"], "goal": parsed["goal"]})
        try:
            cur.execute(
                """INSERT INTO crew_templates(name, description, crew_data, category_id, user_id, is_builtin, is_active)
                   VALUES (%s, %s, %s::jsonb, %s, '0', true, true)
                   ON CONFLICT(name, user_id) DO UPDATE
                   SET description=EXCLUDED.description, crew_data=EXCLUDED.crew_data,
                       category_id=EXCLUDED.category_id, is_active=true, updated_at=CURRENT_TIMESTAMP""",
                (parsed["name"], parsed["description"], crew_data, sub_cat_id),
            )
            imported += 1
            seen_names.add(parsed["name"])
        except Exception as e:
            logger.warning("Failed to import %s: %s", crew_dir, e)
            skipped += 1
    # Original md-based scan (schema-A)
    for md in sorted(repo_dir.rglob("*.md")):
        if "/docs/" in str(md) or "/.github/" in str(md):
            continue
        parsed = _parse_crew_md(md)
        if not parsed:
            continue
        # Bug #221-AWESOME-CATEGORY-BUG: same fix as the YAML pass — always
        # bucket under default_cat so awesome-templates imports don't leak
        # into the catch-all "crews"/"integrations" categories.
        sub_cat_id = cat_id
        crew_data = json.dumps({"agents": parsed["agents"], "tasks": parsed["tasks"], "goal": parsed["goal"]})
        try:
            cur.execute(
                """INSERT INTO crew_templates(name, description, crew_data, category_id, user_id, is_builtin, is_active)
                   VALUES (%s, %s, %s::jsonb, %s, '0', true, true)
                   ON CONFLICT(name, user_id) DO UPDATE
                   SET description=EXCLUDED.description, crew_data=EXCLUDED.crew_data,
                       category_id=EXCLUDED.category_id, is_active=true, updated_at=CURRENT_TIMESTAMP""",
                (parsed["name"], parsed["description"], crew_data, sub_cat_id),
            )
            imported += 1
        except Exception as e:
            logger.warning("Failed to import %s: %s", md, e)
            skipped += 1
    conn.commit()
    # Return imported/skipped counts (dedup by name happens via ON CONFLICT)
    return imported, skipped


@router.post("/sync", summary="Scan awesome-resources repos + import crews as templates (idempotent)")
async def sync_awesome_templates(user: dict = Depends(get_current_user)):
    if not AWESOME_BASE.is_dir():
        return {"success": False, "error": f"{AWESOME_BASE} not found — repos not cloned",
                "imported": 0, "skipped": 0, "total": 0}
    files_total = sum(1 for _ in AWESOME_BASE.rglob("*.md")) + sum(1 for _ in AWESOME_BASE.rglob("agents.yaml"))
    total_imported = total_skipped = 0
    by_repo: Dict[str, Dict[str, int]] = {}
    try:
        with _db_conn() as conn:
            for repo in AWESOME_REPOS:
                repo_dir = AWESOME_BASE / repo / "crews"
                if not repo_dir.is_dir():
                    # Fallback: maybe top-level *.md or different layout
                    alt = AWESOME_BASE / repo
                    if alt.is_dir():
                        md_files = list(alt.rglob("*.md"))
                        if not md_files:
                            by_repo[repo] = {"imported": 0, "skipped": 0, "note": "no .md files found"}
                            continue
                        repo_dir = alt
                    else:
                        by_repo[repo] = {"imported": 0, "skipped": 0, "note": "repo dir missing"}
                        continue
                imp, skp = _scan_repo(conn, repo_dir, f"Awesome — {repo}")
                by_repo[repo] = {"imported": imp, "skipped": skp}
                total_imported += imp
                total_skipped += skp
    except Exception as e:
        raise HTTPException(500, f"DB error: {e}")
    return {"success": True, "imported": total_imported, "skipped": total_skipped,
            "files_scanned": files_total, "by_repo": by_repo}


@router.get("/status", summary="What awesome repos are present")
async def status(user: dict = Depends(get_current_user)):
    out = {"base": str(AWESOME_BASE), "exists": AWESOME_BASE.is_dir(), "repos": {}}
    for repo in AWESOME_REPOS:
        repo_dir = AWESOME_BASE / repo
        md_count = len(list(repo_dir.rglob("*.md"))) if repo_dir.is_dir() else 0
        out["repos"][repo] = {"exists": repo_dir.is_dir(), "md_count": md_count}
    return out
