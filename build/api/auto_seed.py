#!/usr/bin/env python3
"""
Auto-Seed — Seeds default crews und agents in die PostgreSQL DB
Läuft beim API-Start (start_api.py) und kann manuell ausgeführt werden.

Format: entities Tabelle (Studio UI kompatibel)
"""
import logging
import importlib.util
import json
from pathlib import Path
from sqlalchemy import text

# ── Structured Logging Setup ──
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger("auto_seed")


def get_engine():
    """Load session_manager engine."""
    spec = importlib.util.spec_from_file_location(
        "session_manager",
        "/ShizoAI-Studio/api/session_manager.py"
    )
    sm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sm)
    return sm.engine, sm.text


# ── Default Crew Definitions ──
DEFAULT_CREWS = [
    {
        "name": "Research Crew",
        "goal": "Forschung und Analyse von Markttrends und Daten",
        "process": "Process.sequential",
        "agents": [
            {
                "name": "Researcher",
                "role": "Senior Research Analyst",
                "goal": "Finde und analysiere relevante Datenquellen",
                "backstory": "Du bist ein erfahrener Analyst mit Fokus auf Marktforschung.",
                "tools": [],
                "verbose": True
            },
            {
                "name": "Analyzer",
                "role": "Data Scientist",
                "goal": "Extrahiere Insights aus Rohdaten",
                "backstory": "Du bist spezialisiert auf statistische Analyse und Visualisierung.",
                "tools": [],
                "verbose": True
            }
        ]
    },
    {
        "name": "Marketing Crew",
        "goal": "Erstellung von Marketing-Strategien und Content",
        "process": "Process.sequential",
        "agents": [
            {
                "name": "Strategy Planner",
                "role": "Marketing Strategist",
                "goal": "Entwickle effektive Marketing-Strategien",
                "backstory": "Du bist ein kreativer Stratege mit Erfahrung in digitalem Marketing.",
                "tools": [],
                "verbose": True
            },
            {
                "name": "Content Creator",
                "role": "Copywriter",
                "goal": "Schreibe überzeugende Texte und Kampagnen",
                "backstory": "Du verwandelst komplexe Themen in klare, ansprechende Inhalte.",
                "tools": [],
                "verbose": True
            }
        ]
    }
]


def seed_crew_to_entities(crew_data: dict, engine, text_func):
    """
    Seedet eine Crew + Agents in die entities Tabelle (Studio UI Format).
    Verwendet UPSERT (ON CONFLICT) für Idempotenz.
    """
    crew_name = crew_data["name"]
    crew_goal = crew_data["goal"]
    process = crew_data.get("process", "Process.sequential")
    agents = crew_data.get("agents", [])

    with engine.connect() as conn:
        # ── 1. Insert/Update Crew in `crews` Tabelle ──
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

        # ── 2. Insert/Update Agents in `agents` Tabelle ──
        agent_ids = []
        for agent in agents:
            params = {
                "crew_id": crew_id,
                "name": agent["name"],
                "role": agent["role"],
                "goal": agent["goal"],
                "backstory": agent.get("backstory", ""),
                "tool_ids": json.dumps(agent.get("tools", []) if isinstance(agent.get("tools", []), list) else []),
                "verbose": agent.get("verbose", True),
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

        # ── 3. Insert/Update Crew Entity in `entities` Tabelle ──
        # Format: Studio UI erwartet name, process, agent_ids
        entity_id = f"crew_{crew_name.lower().replace(' ', '_')}"
        entity_data = {
            "name": crew_name,
            "process": process,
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

        conn.execute(
            text("""
                INSERT INTO entities (id, entity_type, data)
                VALUES (:id, 'crew', :data)
                ON CONFLICT (id) DO UPDATE SET data = :data
            """),
            {
                "id": entity_id,
                "data": __import__("json").dumps(entity_data)
            }
        )
        conn.commit()

    logger.info(f"  ✅ Crew '{crew_name}' ({len(agent_ids)} agents) seeded")
    return crew_id


def main():
    """Main seeding routine."""
    logger.info("="*50)
    logger.info("🌱 Auto-Seed: Default Crews werden geladen...")
    logger.info("="*50)

    try:
        engine, text_func = get_engine()

        # DB Connection Check
        with engine.connect() as conn:
            conn.execute(text_func("SELECT 1"))
        logger.info("✅ DB-Verbindung OK")

        # Seed each crew
        for crew_data in DEFAULT_CREWS:
            try:
                seed_crew_to_entities(crew_data, engine, text_func)
            except Exception as e:
                logger.warning(f"⚠️ Crew '{crew_data['name']}' Fehler: {e}")
                continue

        logger.info("✨ Auto-Seed abgeschlossen!")

    except Exception as e:
        logger.error(f"❌ Auto-Seed fehlgeschlagen: {e}")
        # Non-fatal: API kann trotzdem starten
        logger.warning("⚠️  Starte API trotz Seed-Fehler (degraded mode)")


if __name__ == "__main__":
    main()