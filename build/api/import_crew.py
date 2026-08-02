#!/usr/bin/env python3
"""
Import-Script — Parst Python-Files aus Git-Repos und importiert Crews in die DB
================================================================================
Sucht in /ShizoAI-Studio/crews nach Crew-Definitionen und importiert sie.
Idempotent: UPSERT Pattern, kann sicher mehrfach aufgerufen werden.
"""
import os
import re
import json
import logging
import importlib.util
from pathlib import Path
from sqlalchemy import text

# ── Structured Logging Setup ──
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger("import_crew")


# ── Load session_manager ──
spec = importlib.util.spec_from_file_location(
    "session_manager",
    "/ShizoAI-Studio/api/session_manager.py"
)
sm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sm)
engine = sm.engine


# ── Suchpfade für Git-Repos ──
BASE_PATHS = [
    # /tmp/awesome-resources/ is the path auto_seed_runner.py clones the 4
    # awesome-crewAI repos into at container start. /ShizoAI-Studio/awesome-resources/
    # was the legacy path from the streamlit build and never existed in the
    # react image, so we keep both for backward compat but prefer /tmp/...
    "/tmp/awesome-resources/crewAI-examples/crews",
    "/tmp/awesome-resources/crewAI-tools",
    "/tmp/awesome-resources/marketplace-crew-template",
    "/tmp/awesome-resources/Awesome-AI-Agents-HUB-for-CrewAI",
    "/opt/staging/awesome-resources/crewAI-examples/crews",
    "/opt/staging/awesome-resources/crewAI-tools",
    "/opt/staging/awesome-resources/marketplace-crew-template",
    "/opt/staging/awesome-resources/Awesome-AI-Agents-HUB-for-CrewAI",
    "/ShizoAI-Studio/crews",  # Unsere eigenen Crews
    # /tmp/asset_overlay/crews is the hotfix-writable copy (sandbox ASSETS_BASE
    # usually doesn't exist on the host, so the read-only mount at
    # /ShizoAI-Studio/crews is empty).
    "/tmp/asset_overlay/crews",
]


# ── Agent Parsing ──
def parse_agents_py(agents_path: Path) -> list:
    """
    Parst agents.py und extrahiert Agent-Definitionen.
    Regex sucht nach role=, goal=, backstory= in Methoden.
    """
    agents = []

    if not agents_path.exists():
        return agents

    content = agents_path.read_text()

    # Regex für Agent-Definitionen
    # pattern: def method_name(self): ... role="...", goal="...", backstory="..."
    method_pattern = re.compile(
        r'def\s+(\w+)\s*\([^)]*\):\s*.*?'
        r'role\s*=\s*["\']([^"\']+)["\']\s*,.*?'
        r'goal\s*=\s*["\']([^"\']+)["\']\s*,.*?'
        r'backstory\s*=\s*["\']([^"\']+)["\']',
        re.DOTALL
    )

    for match in method_pattern.finditer(content):
        method_name = match.group(1)
        role = match.group(2).strip()
        goal = match.group(3).strip()
        backstory = match.group(4).strip()

        # Clean backstory (remove dedent artifacts)
        backstory = backstory.replace('"""', '').replace("'''", '').strip()

        agents.append({
            "name": method_name.replace("_", " ").title(),
            "role": role,
            "goal": goal,
            "backstory": backstory[:500] if len(backstory) > 500 else backstory,
            "tools": [],
            "verbose": bool(2)
        })

    return agents


def parse_main_py(main_path: Path) -> str:
    """Parst main.py und extrahiert Crew-Namen."""
    if not main_path.exists():
        return main_path.parent.name

    content = main_path.read_text()

    # Suche nach class CustomCrew oder class <Name>Crew
    class_match = re.search(r'class\s+(\w*[Cc]rew\w*)', content)
    if class_match:
        return class_match.group(1).replace('Crew', '').replace('crew', '').strip()

    return main_path.parent.name.replace("_crew", "").replace("_", " ").title()


# ── Core Import Function ──
def import_crew(crew_dir: Path, repo_name: str) -> str:
    """
    Importiert eine Crew aus einem Verzeichnis.
    Idempotent via ON CONFLICT DO UPDATE.
    """
    crew_name = parse_main_py(crew_dir / "main.py")
    agents = parse_agents_py(crew_dir / "agents.py")

    if not agents:
        # Fallback: Default Agent
        agents = [{
            "name": "Agent",
            "role": "Assistant",
            "goal": "Help with tasks",
            "backstory": "A helpful AI agent",
            "tools": [],
            "verbose": bool(2)
        }]

    crew_goal = f"Importiert aus {repo_name}"

    with engine.connect() as conn:
        # ── Insert into crews ──
        result = conn.execute(
            text("""
                INSERT INTO crews (name, goal, is_active)
                VALUES (:name, :goal, true)
                ON CONFLICT (name) DO UPDATE SET goal = :goal
                RETURNING id
            """),
            {"name": crew_name, "goal": crew_goal}
        )
        crew_id = result.fetchone()[0]
        conn.commit()

        # ── Insert agents and collect IDs ──
        agent_ids = []
        for agent in agents:
            params = {
                "crew_id": crew_id,
                "name": agent["name"],
                "role": agent["role"],
                "goal": agent["goal"],
                "backstory": agent["backstory"],
                "tool_ids": json.dumps(agent.get("tools", []) if isinstance(agent.get("tools", []), list) else []),
                "verbose": bool(agent.get("verbose", False)),
            }
            existing = conn.execute(
                text("SELECT id FROM agents WHERE name = :name AND crew_id = :crew_id LIMIT 1"),
                params,
            ).fetchone()
            if existing:
                agent_id = existing[0]
                conn.execute(
                    text("""
                        UPDATE agents
                        SET role = :role,
                            goal = :goal,
                            backstory = :backstory,
                            tool_ids = :tool_ids,
                            "verbose" = :verbose,
                            is_active = true
                        WHERE id = :agent_id
                    """),
                    {**params, "agent_id": agent_id},
                )
            else:
                base_name = params["name"]
                candidate = base_name
                suffix = 1
                while conn.execute(
                    text("SELECT id FROM agents WHERE name = :name LIMIT 1"),
                    {"name": candidate},
                ).fetchone():
                    candidate = f"{base_name}_{suffix}"
                    suffix += 1
                params["name"] = candidate
                result = conn.execute(
                    text("""
                        INSERT INTO agents (crew_id, name, role, goal, backstory, tool_ids, "verbose", is_active)
                        VALUES (:crew_id, :name, :role, :goal, :backstory, :tool_ids, :verbose, true)
                        RETURNING id
                    """),
                    params,
                )
                agent_id = result.fetchone()[0]
            agent_ids.append(str(agent_id))
        conn.commit()

        # ── Insert into entities (Studio UI format) ──
        entity_data = {
            "name": crew_name,
            "process": "Process.sequential",
            "verbose": True,
            "created_at": "2024-01-01T00:00:00",
            "memory": False,
            "cache": True,
            "planning": False,
            "planning_llm": None,
            "max_rpm": 1000,
            "manager_llm": None,
            "manager_agent_id": None,
            "agent_ids": agent_ids,
            "task_ids": [],
            "knowledge_source_ids": []
        }

        entity_id = f"crew_{crew_name.lower().replace(' ', '_')}"
        conn.execute(
            text("""
                INSERT INTO entities (id, entity_type, data)
                VALUES (:id, 'crew', :data)
                ON CONFLICT (id) DO UPDATE SET data = :data
            """),
            {
                "id": entity_id,
                "data": json.dumps(entity_data)
            }
        )
        conn.commit()

    logger.info(f"  ✅ '{crew_name}' ({len(agent_ids)} agents) imported")
    return crew_name


# ── Main ──
def main():
    """Main routine — sucht und importiert alle Crews."""
    logger.info("="*50)
    logger.info("🚀 Importiere Crews aus Git-Repos...")
    logger.info("="*50)

    imported_count = 0

    for base_path in BASE_PATHS:
        if not Path(base_path).exists():
            logger.warning(f"⚠️ Pfad nicht gefunden: {base_path}")
            continue

        repo_name = Path(base_path).name
        logger.info(f"\n📦 Repo: {repo_name}")

        # Finde alle Crew-Verzeichnisse
        for crew_dir in Path(base_path).iterdir():
            if not crew_dir.is_dir():
                continue

            # Skip non-crew directories
            name = crew_dir.name.lower()
            if name.startswith('.') or name == '__pycache__':
                continue

            # Check ob agents.py oder main.py existiert
            if not (crew_dir / "agents.py").exists() and not (crew_dir / "main.py").exists():
                # Vielleicht sub-directories?
                for sub_dir in crew_dir.rglob("*"):
                    if sub_dir.is_dir() and (sub_dir / "agents.py").exists():
                        try:
                            import_crew(sub_dir, repo_name)
                            imported_count += 1
                        except Exception as e:
                            logger.warning(f"  ❌ {sub_dir.name}: {e}")
                continue

            try:
                import_crew(crew_dir, repo_name)
                imported_count += 1
            except Exception as e:
                logger.warning(f"  ❌ {crew_dir.name}: {e}")

    logger.info(f"\n✨ Import abgeschlossen! {imported_count} Crews importiert.")

    # Summary
    try:
        with engine.connect() as conn:
            total = conn.execute(text("SELECT COUNT(*) FROM crews")).fetchone()[0]
            logger.info(f"📊 Gesamt in DB: {total} Crews")
    except Exception as e:
        logger.warning(f"⚠️ Konnte DB-Count nicht abfragen: {e}")


if __name__ == "__main__":
    main()