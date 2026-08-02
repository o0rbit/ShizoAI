#!/usr/bin/env python3
"""
Seed Builtin Templates — Seeds Markdown- und YAML-based Templates in crew_templates
===================================================================================
Laueft beim API-Start (start_studio.py) und kann manuell ausgefuehrt werden.
Idempotent: UPSERT via ON CONFLICT (name) mit Duplikat-Suffix.

Sources
-------
1. Markdown-Templates: assets/crews/**/*.md (recursive)
     - Top-level *.md → category = "uncategorized"
     - Sub-folder X/*.md → category = X
     Schema support: see ``markdown_template_parser.parse_crew_markdown``.
2. YAML-Repos (legacy Helge v1): /ShizoAI-Studio/awesome-resources/*/
     agents.yaml + tasks.yaml werden geparst → Crew-Definitionen.
     category = repo_name (unchanged from previous behaviour).

The same parser is reused by the UI import endpoint
(/api/templates/import_markdown) so manual imports and auto-imports use
the exact same schema.
"""
import json
import logging
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import importlib.util
from sqlalchemy import text
# Local stub: template_engine.py was never ported from shizoai-streamlit.
# The function just normalizes the dict for DB storage; for our purposes
# passing the raw payload through works because the INSERT statement below
# picks exactly the fields it needs. Keep the import path for future
# parity when/if template_engine.py is ported over.
def normalize_template_payload(payload: Dict[str, Any], template_name: Optional[str] = None) -> Dict[str, Any]:
    """Local no-op stub replacing the streamlit template_engine.normalize_template_payload.

    The shizoai-react build doesn't ship template_engine.py (only the streamlit
    sibling does), so this stub returns the payload unchanged. The downstream
    INSERT picks the exact fields it needs from the dict, so a no-op is safe.
    """
    return payload

# Reuse the unified parser (shared with UI import endpoint)
sys.path.insert(0, str(Path(__file__).parent))
from markdown_template_parser import (  # noqa: E402
    parse_crew_markdown as _parse_crew_markdown_full,
    parse_crew_markdown_file as _parse_crew_markdown_file_full,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s", datefmt="%Y-%m-%d %H:%M:%S")
logger = logging.getLogger("seed_builtin_templates")


def get_engine():
    spec = importlib.util.spec_from_file_location("session_manager", "/ShizoAI-Studio/api/session_manager.py")
    sm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sm)
    return sm.engine


# ── Re-exports for backward compatibility ────────────────────────────────────
# The previous module exposed parse_markdown_template and parse_markdown_file
# directly. Re-export them with the same signature so any external caller
# (and the UI endpoint) keeps working.

def parse_markdown_template(
    md_text: str,
    fallback_name: str,
    source_label: str,
    category: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """Back-compat shim around markdown_template_parser.parse_crew_markdown."""
    return _parse_crew_markdown_full(
        md_text=md_text,
        fallback_name=fallback_name,
        source_label=source_label,
        category=category,
    )


def parse_markdown_file(
    md_path: Path,
    category: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """Back-compat shim around markdown_template_parser.parse_crew_markdown_file."""
    return _parse_crew_markdown_file_full(md_path, category=category)


# ── Folder-as-category discovery ────────────────────────────────────────────

UNCATEGORIZED = "uncategorized"

# Search roots in priority order. First one that exists is used.
CREW_MD_ROOTS = [
    Path("/ShizoAI-Studio/crews"),
    Path("/ShizoAI-Studio/assets/crews"),
    Path("/ShizoAI-Studio/workspace/user0/o0rb.code/addons/agent/shizoai-react/assets/crews"),
    Path("/ShizoAI-Studio/workspace/user0/o0rb.code/addons/agent/crewai/assets/crews"),
    Path("/workspace/user0/o0rb.code/addons/agent/shizoai-react/assets/crews"),
    Path("/workspace/user0/o0rb.code/addons/agent/shizoai-react/assets/crews"),
]


def discover_crew_markdown_files(
    base: Path,
) -> List[Tuple[Path, str]]:
    """Walk base recursively and return (path, category) tuples.

    Rules (per user directive 2026-07-11):
      - file is directly under base/        → category = "uncategorized"
      - file is under base/<sub>/           → category = sub
      - file is under base/<sub>/<sub2>/    → category = sub  (top-level sub only)
        (deeper nesting flattens to the top-level sub-folder)
    """
    if not base.exists():
        return []
    results: List[Tuple[Path, str]] = []
    for md_file in sorted(base.rglob("*.md")):
        rel = md_file.relative_to(base)
        parts = rel.parts
        if len(parts) == 1:
            category = UNCATEGORIZED
        else:
            category = parts[0]
        results.append((md_file, category))
    return results


# ── YAML Repo Parser (legacy Helge v1 support) ─────────────────────────────

def _cv(v: str) -> str:
    if not v:
        return ""
    v = re.sub(r'^>\s*\n?', '', v, flags=re.MULTILINE)
    return re.sub(r'\s+', ' ', v.strip().strip('"').strip("'")).strip()


def parse_yaml_repo(crew_dir: Path, repo_name: str) -> Optional[Dict[str, Any]]:
    agents_yaml = crew_dir / "agents.yaml"
    tasks_yaml = crew_dir / "tasks.yaml"
    if not agents_yaml.exists():
        return None
    try:
        import yaml
    except ImportError:
        logger.warning("  ⚠️ PyYAML nicht installiert")
        return None
    try:
        with open(agents_yaml) as f:
            agents_data = yaml.safe_load(f) or {}
        tasks_data = {}
        if tasks_yaml.exists():
            with open(tasks_yaml) as f:
                tasks_data = yaml.safe_load(f) or {}
    except Exception as e:
        logger.warning(f"  ⚠️ YAML-Fehler in {crew_dir.name}: {e}")
        return None
    if not agents_data:
        return None
    if crew_dir.name == "config" and crew_dir.parent:
        src_parent = crew_dir.parent.parent
        crew_name = crew_dir.parent.name if src_parent and src_parent.name == "src" else crew_dir.parent.name
    else:
        crew_name = crew_dir.name
    full_name = f"{crew_name.replace('_', ' ').replace('-', ' ').title()} ({repo_name})"
    agents = []
    for ak, ad in agents_data.items():
        if not isinstance(ad, dict):
            continue
        an = ad.get("name", ak.replace("_", " ").replace("-", " ").title())
        role = _cv(ad.get("role", ""))
        goal = _cv(ad.get("goal", ""))
        back = _cv(ad.get("backstory", ""))
        tools = ad.get("tools", []) if isinstance(ad.get("tools", []), list) else []
        v = ad.get("verbose", 2)
        agents.append({"name": an, "role": role or an, "goal": goal or f"Als {role} arbeite ich im Team.", "backstory": back, "tools": tools, "verbose": v if isinstance(v, int) else 2})
    tasks = []
    for tk, td in tasks_data.items():
        if not isinstance(td, dict):
            continue
        ar = td.get("agent")
        aname = ar.replace("_", " ").replace("-", " ").title() if isinstance(ar, str) else (ar.get("name") if isinstance(ar, dict) else None)
        tasks.append({"id": tk, "name": tk.replace("_", " ").replace("-", " ").title(), "description": _cv(td.get("description", "")), "expected_output": _cv(td.get("expected_output", "")), "agent_id": ar if isinstance(ar, str) else None, "agent_name": aname, "async_execution": bool(td.get("async_execution", False)), "context": td.get("context", [])})
    if not agents:
        return None
    return {"name": full_name, "description": f"Template aus {repo_name}", "goal": f"Template aus {repo_name}", "agents": agents, "tasks": tasks, "source": f"yaml:{repo_name}", "category": repo_name}


# ── DB Seeding ───────────────────────────────────────────────────────────────

def seed_template_to_db(template: Dict[str, Any], engine) -> bool:
    name = template["name"]
    description = template.get("description", "")
    category_name = template.get("category", "uncategorized")

    # Bug #127 fix: do NOT auto-rename to _1, _2 on conflict.
    # The existing UPSERT logic below (SELECT then UPDATE-or-INSERT) handles
    # idempotent re-seeding correctly without polluting the template name.

    crew_data = normalize_template_payload({
        "name": name, "description": description, "goal": template.get("goal", ""),
        "agents": template.get("agents", []), "tasks": template.get("tasks", []),
        "tools": template.get("tools", []), "knowledge_sources": template.get("knowledge_sources", []) or template.get("knowledge", []),
        "source": template.get("source", ""), "category": category_name,
        "process": "Process.sequential", "verbose": True, "memory": False,
        "cache": True, "planning": False, "planning_llm": None, "max_rpm": 1000, "manager_llm": None, "manager_agent_id": None,
    })

    with engine.connect() as conn:
        category_id = None
        if category_name:
            row = conn.execute(text("SELECT id FROM template_categories WHERE name = :n"), {"n": category_name}).fetchone()
            if row:
                category_id = row[0]
            else:
                conn.execute(text("INSERT INTO template_categories (name, description, created_at, updated_at) VALUES (:n, '', NOW(), NOW())"), {"n": category_name})
                conn.commit()
                row = conn.execute(text("SELECT id FROM template_categories WHERE name = :n"), {"n": category_name}).fetchone()
                category_id = row[0] if row else None

        params = {"name": name, "desc": description, "data": json.dumps(crew_data, ensure_ascii=False), "cat": category_id}
        # Bug #127 fix: also match the original name (without _1, _2 suffix).
        # If a previous buggy run created 'Foo_1', we want to find it and update
        # it in-place under its original name 'Foo'.
        existing = conn.execute(text("SELECT id FROM crew_templates WHERE (name = :name OR name LIKE :name_pattern) AND user_id IS NULL ORDER BY name LIMIT 1"), {"name": name, "name_pattern": f"{name}_%"}).fetchone()
        if existing:
            conn.execute(text("""UPDATE crew_templates SET name=:name, description=:desc, crew_data=:data, category_id=:cat, is_builtin=true, is_active=true, updated_at=NOW() WHERE id=:id"""), {**params, "id": existing[0]})
        else:
            conn.execute(text("""INSERT INTO crew_templates (name, description, crew_data, category_id, source_crew_id, user_id, is_builtin, is_active, created_at, updated_at) VALUES (:name, :desc, :data, :cat, NULL, NULL, true, true, NOW(), NOW())"""), params)
        conn.commit()
    logger.info(f"  ⭐ '{name}' ({len(template.get('agents', []))} agents, cat={category_name})")
    return True


# ── Main ─────────────────────────────────────────────────────────────────────

def main():
    logger.info("=" * 70)
    logger.info("🌱 Seed Builtin Templates (Markdown recursive + YAML legacy)")
    logger.info("=" * 70)
    try:
        engine = get_engine()
    except Exception as e:
        logger.error(f"❌ Engine Fehler: {e}")
        return
    seeded = 0
    errors = 0

    # ── 1) Markdown templates (recursive) ────────────────────────────────
    md_base = next((p for p in CREW_MD_ROOTS if p.exists()), None)
    if md_base:
        discovered = discover_crew_markdown_files(md_base)
        # Group by category for nicer logging
        from collections import defaultdict
        grouped: Dict[str, List[Path]] = defaultdict(list)
        for path, cat in discovered:
            grouped[cat].append(path)

        logger.info(f"\n📄 Markdown-Templates aus {md_base} ({len(discovered)} files)")
        for cat in sorted(grouped):
            files = grouped[cat]
            tag = "uncategorized" if cat == UNCATEGORIZED else f"category='{cat}'"
            logger.info(f"   📂 {tag}: {len(files)} file(s)")
            for md_file in files:
                try:
                    tmpl = parse_markdown_file(md_file, category=cat)
                    if tmpl and seed_template_to_db(tmpl, engine):
                        seeded += 1
                except Exception as e:
                    logger.warning(f"     ❌ {md_file.name}: {e}")
                    errors += 1
    else:
        logger.warning("⚠️ Kein assets/crews Pfad gefunden")

    # ── 2) YAML repos (legacy Helge v1) ───────────────────────────────────
    awesome_base = Path("/ShizoAI-Studio/awesome-resources")
    if awesome_base.exists():
        logger.info(f"\n📦 YAML-Repos aus awesome-resources/")
        for repo_dir in sorted(awesome_base.iterdir()):
            if not repo_dir.is_dir():
                continue
            rname = repo_dir.name
            logger.info(f"  📂 Repo: {rname}")
            seen = set()
            for agents_yaml in sorted(repo_dir.rglob("agents.yaml")):
                cdir = agents_yaml.parent
                if str(cdir) in seen:
                    continue
                seen.add(str(cdir))
                try:
                    tmpl = parse_yaml_repo(cdir, rname)
                    if tmpl:
                        if seed_template_to_db(tmpl, engine):
                            seeded += 1
                except Exception as e:
                    logger.warning(f"    ❌ {cdir.name}: {e}")
                    errors += 1
    logger.info(f"\n✅ Seeding abgeschlossen: {seeded} neu/aktualisiert, {errors} Fehler")