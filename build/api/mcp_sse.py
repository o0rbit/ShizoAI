from typing import Optional, List
# ═══════════════════════════════════════════════════════════════════════════
# shizoapi MCP SSE SERVER
# Vollständiger SSE MCP Server für MCPHub Integration
# ═══════════════════════════════════════════════════════════════════════════
from fastapi import FastAPI, HTTPException
from sqlalchemy import create_engine, text
import os, json, logging, sys

sys.path.insert(0, '/ShizoAI')
sys.path.insert(0, '/ShizoAI-Studio/api')

engine = create_engine(os.getenv('DB_URL'))
logger = logging.getLogger('mcp_sse')

# ── FastMCP Setup ──
from mcp.server.fastmcp import FastMCP
from mcp.server.sse import SseServerTransport, TransportSecuritySettings

mcp = FastMCP('shizoapi-mcp')

# ── Register native MuM's (Multiple-unified-Master'Swarm) tools ──────────
# These are served from the SAME FastMCP instance as all the other 70+
# shizoai tools. No extra container, no extra DB — pure native integration.
try:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from mums.tools import register_mums_tools  # noqa: E402
    _mums_count = register_mums_tools(mcp)
    logger.info(f"🐝 MuM's tools registered: {_mums_count} (native)")
except Exception as e:
    logger.warning(f"⚠️ MuM's tool registration failed: {e}")

# ── JSON Serialization Helper ─────────────────────────────────────────────
from datetime import datetime, date

def _serialize(v):
    '''Serialize any value for JSON output.'''
    if isinstance(v, (datetime, date)):
        return v.isoformat()
    return v

def _serialize_row(row):
    return {k: _serialize(v) for k, v in dict(zip(row._fields, row)).items()}
# ────────────────────────────────────────────────────────────────────────────

# Transport Security für Docker Mesh
mcp.settings.transport_security = TransportSecuritySettings(
    enable_cors=True,
    allowed_hosts=['*'],
    enable_dns_rebinding_protection=False
)

# ── Summary helper for *_list functions on results (no full output/error) ──
def _result_summary(row):
    """Return a summary of a result row (no full output/error)."""
    output = row.get("output") or ""
    error = row.get("error") or ""
    return {
        "id": row.get("id"),
        "kickoff_id": row.get("kickoff_id"),
        "agent_id": row.get("agent_id"),
        "status": row.get("status"),
        "created_at": str(row.get("created_at")) if row.get("created_at") else None,
        "output_length": len(output),
        "output_preview": output[:200] + "..." if len(output) > 200 else output,
        "error_present": bool(error.strip()),
        "error_preview": error[:200] + "..." if len(error) > 200 else error,
    }


# ═══════════════════════════════════════════════════════════════════════════
# SYSTEM TOOLS
# ═══════════════════════════════════════════════════════════════════════════

@mcp.tool()
def how_to() -> str:
    """Onboarding guide for new agents using ShizoAI. READ THIS FIRST.

    ShizoAI is a multi-agent orchestration platform. This server exposes 70+ tools for
    managing crews, agents, tasks, knowledge, results, kickoffs, schedules, env vars, and
    external tools. Call this once at the start of a session to learn the conventions,
    then use mcp_status / list_tools / *_list for runtime introspection.
    """
    return json.dumps({
        "what_is_shizoai": (
            "ShizoAI = a multi-agent orchestration platform powered by CrewAI. "
            "You (the agent) call MCP tools to manage crews, run kickoffs, and fetch results. "
            "All data lives in a Postgres DB. This MCP server is at shizoapi:8080/sse."
        ),

        "core_concepts": {
            "crew":     "A team of agents working together on a shared goal.",
            "agent":    "An individual AI worker with a role, goal, and backstory.",
            "task":     "A unit of work assigned to an agent. Multiple tasks per crew.",
            "kickoff":  "One execution run of a crew. Has status, output, and results.",
            "result":   "The output of a single task during a kickoff (can be large).",
            "tool":     "A capability an agent can use (web search, code exec, MCP tool, custom).",
            "knowledge": "A RAG source (text content) attached to an agent for context.",
            "env":      "An encrypted secret variable (API keys, etc.) accessed via env_use.",
            "schedule": "A cron-like recurring kickoff trigger.",
            "template": "A reusable crew definition that can be imported/exported.",
        },

        "naming_convention": {
            "_list":         "Return ALL of an entity type. SUMMARY only (id, names, 200-char previews, counts).",
            "_status":       "Return ONE entity by ID. FULL values (no truncation).",
            "_list_by_*":    "Return filtered subset (e.g. result_list_by_kickoff, result_list_by_date).",
            "_create":       "Create a new entity. Returns {success, <entity>_id}.",
            "_update":       "Partial update of an entity. Pass only fields to change.",
            "_remove":       "Delete an entity. Cascades are documented per tool.",
            "_run":          "Execute (e.g. kickoff_run starts a kickoff).",
            "_stop":         "Halt an in-progress operation.",
            "_log":          "Audit/history log (e.g. env_log returns env var usage history).",
            "get_<meta>":    "Single-entity read (e.g. env_status returns one env var's metadata).",
        },

        "common_workflows": {
            "create_and_run_crew": [
                "1. crew_create(name, goal, process='sequential')          → returns crew_id",
                "2. agent_create(crew_id, name, role, goal, backstory)     → returns agent_id",
                "3. task_create(crew_id, name, description, agent_id)      → returns task_id",
                "4. kickoff_run(crew_id, inputs={'key': 'value'})          → returns kickoff_id",
                "5. kickoff_status(kickoff_id)                            → poll until status=completed/failed",
                "6. result_list_by_kickoff(kickoff_id)                    → list of all task results",
                "7. result_status(result_id)                              → full output of one result",
            ],
            "investigate_existing": [
                "1. crew_list                          → see all crews (summaries)",
                "2. crew_status(crew_id=N)             → full crew details",
                "3. agent_list(crew_id=N)             → all agents in that crew",
                "4. task_list(crew_id=N)               → all tasks",
                "5. kickoff_list                       → all past runs (with output_length)",
                "6. kickoff_status(kickoff_id=N)       → full run details",
            ],
            "search_past_results": [
                "1. result_list_by_date(start, end)    → results in date range",
                "2. result_list_by_kickoff(kid)        → results for one kickoff",
                "3. result_list_filtered(crew_id, agent_id) → filtered by crew/agent",
                "4. result_status(result_id)           → full content of one result",
            ],
            "manage_env_secrets": [
                "1. env_list()                         → all env vars (metadata only, NO values)",
                "2. env_create(name, value, desc, ...) → create encrypted secret",
                "3. env_status(name)                   → metadata + recent usage",
                "4. env_use(name, action, target)      → SAFE way to use secret (value never logged)",
                "5. env_log(name=, kickoff_id=)        → audit trail (who used what, when)",
            ],
        },

        "critical_rules": [
            "Lists ALWAYS return summaries. For full text, use the matching _status(id) tool.",
            "Result outputs can be HUGE (50KB+). Use kickoff_list's output_length + output_preview to triage BEFORE fetching result_status.",
            "Kickoffs are ASYNC. After kickoff_run, poll kickoff_status until status is in [completed, failed, stopped].",
            "Env values are ENCRYPTED. Never try to read them directly — use env_use to perform an action with the secret server-side.",
            "Tool registry is shared. tool_list() shows built-in + custom + MCPHub-imported tools (auto-imported on container start).",
            "Deprecated aliases (env_set, env_usage, env_get_meta, agents_status, results_*) still work but emit Python warnings — use the new names.",
        ],

        "tool_tiers": {
            "free":      ["mcp_status", "mcp_help", "list_tools", "how_to"],
            "cheap":     ["*_list", "*_status"],
            "medium":    ["*_create", "*_update", "*_remove", "tool_create"],
            "expensive": ["kickoff_run (uses LLM tokens)", "searxng_search (external HTTP)"],
        },

        "first_steps_for_new_agent": [
            "1. Call how_to()                          → read this guide",
            "2. Call list_tools()                      → see all 70+ tool names",
            "3. Call mcp_status()                      → system health check",
            "4. Call crew_list()                       → see what crews exist",
            "5. If empty: crew_create(...) + agent_create(...) + task_create(...) + kickoff_run(...)",
            "6. If non-empty: crew_status(crew_id)      → inspect a crew's full config",
        ],

        "error_handling": [
            "isError: 'Unknown tool'    → tool name typo, check list_tools",
            "isError: 'missing field'   → check required parameters in the tool's docstring",
            "isError: 'not found'       → the ID you passed doesn't exist, list first to get IDs",
            "isError: 'No fields to update' → your _update call had all params as None",
            "isError with stacktrace    → log the call args + the error, then fall back",
        ],

        "result_size_recommendation": (
            "When scanning many results, ALWAYS prefer list output (summaries) first. "
            "Fetch result_status only for the 1-2 interesting results based on output_preview. "
            "300 kickoffs/day × 50KB output = 15MB per list call if you ignore this rule."
        ),
    }, indent=2)


@mcp.tool()
def mcp_status() -> str:
    """Get system status and available tool count."""
    tool_count = len(mcp._tools) if hasattr(mcp, '_tools') else 0
    return json.dumps({"status": "MCP Server running", "version": "3.0.0", "tools_available": tool_count})

@mcp.tool()
def list_tools() -> str:
    """List all available MCP tools by name."""
    tools = []
    if hasattr(mcp, '_tools'):
        for name, tool in mcp._tools.items():
            tools.append({"name": name, "description": getattr(tool, '__doc__', '')})
    return json.dumps({"tools": tools})

# ═══════════════════════════════════════════════════════════════════════════
# CREW TOOLS
# ═══════════════════════════════════════════════════════════════════════════

@mcp.tool()
def crew_list() -> str:
    """List all crews from the database. Returns JSON array."""
    def serialize(v):
        from datetime import datetime, date
        if isinstance(v, (datetime, date)):
            return v.isoformat()
        return v
    with engine.connect() as conn:
        result = conn.execute(text("SELECT * FROM crews")).fetchall()
        crews = [{k: serialize(v) for k, v in dict(zip(row._fields, row)).items()} for row in result]
    return json.dumps({"crews": crews})

@mcp.tool()
def crew_create(name: str, goal: str = "", process: str = "sequential", max_rpm: int = 1000, planning: bool = False, manager_llm: str = "") -> str:
    """Create a new crew entry.

    Args:
        name: Crew name (1-200 chars, must be unique)
        goal: Crew goal description
        process: Execution process (sequential or hierarchical)
        max_rpm: Maximum requests per minute (1-10000)
        planning: Whether to enable planning step
        manager_llm: LLM model name for hierarchical manager (optional)
    """
    # ── Input validation ──
    if not name or not name.strip():
        return json.dumps({"success": False, "error": "name must not be empty"})
    if len(name) > 200:
        return json.dumps({"success": False, "error": "name must be ≤200 chars"})
    if process not in ("sequential", "hierarchical"):
        return json.dumps({"success": False, "error": f"process must be 'sequential' or 'hierarchical', got {process!r}"})
    if max_rpm < 1 or max_rpm > 10000:
        return json.dumps({"success": False, "error": f"max_rpm must be in 1..10000, got {max_rpm}"})

    with engine.connect() as conn:
        # Check for duplicate name (race-safe: rely on unique index if present)
        existing = conn.execute(
            text("SELECT id FROM crews WHERE name = :name LIMIT 1"),
            {"name": name.strip()}
        ).fetchone()
        if existing:
            return json.dumps({"success": False, "error": f"Crew name {name!r} already exists (id={existing[0]})", "duplicate": True, "existing_id": existing[0]})

        result = conn.execute(
            text("INSERT INTO crews (name, goal, process, max_rpm, planning, is_active, created_at) VALUES (:name, :goal, :process, :max_rpm, :planning, true, NOW()) RETURNING id"),
            {"name": name.strip(), "goal": goal, "process": process, "max_rpm": max_rpm, "planning": planning}
        )
        crew_id = result.fetchone()[0]
        conn.commit()
    return json.dumps({"success": True, "crew_id": crew_id})

# FEHLEND: crew_update
@mcp.tool()
def crew_update(crew_id: int, name: str = None, goal: str = None, process: str = None, planning: bool = None, manager_llm: str = None, max_rpm: int = None) -> str:
    """Update an existing crew by ID. Only provided fields are updated.

    Validates: process must be sequential/hierarchical, max_rpm in 1..10000,
    name non-empty if provided.
    """
    # ── Input validation ──
    if name is not None and (not name or not name.strip()):
        return json.dumps({"success": False, "error": "name must not be empty"})
    if name is not None and len(name) > 200:
        return json.dumps({"success": False, "error": "name must be ≤200 chars"})
    if process is not None and process not in ("sequential", "hierarchical"):
        return json.dumps({"success": False, "error": f"process must be 'sequential' or 'hierarchical', got {process!r}"})
    if max_rpm is not None and (max_rpm < 1 or max_rpm > 10000):
        return json.dumps({"success": False, "error": f"max_rpm must be in 1..10000, got {max_rpm}"})

    with engine.connect() as conn:
        # Verify crew exists
        existing = conn.execute(
            text("SELECT id FROM crews WHERE id = :id LIMIT 1"),
            {"id": crew_id}
        ).fetchone()
        if not existing:
            return json.dumps({"success": False, "error": f"Crew {crew_id} not found", "not_found": True, "crew_id": crew_id})

        # Check for duplicate name conflict (if name is being changed)
        if name is not None:
            dup = conn.execute(
                text("SELECT id FROM crews WHERE name = :name AND id != :id LIMIT 1"),
                {"name": name.strip(), "id": crew_id}
            ).fetchone()
            if dup:
                return json.dumps({"success": False, "error": f"Another crew already has name {name!r} (id={dup[0]})", "duplicate": True, "existing_id": dup[0]})

        fields = []
        params = {"crew_id": crew_id}
        if name is not None:
            fields.append("name=:name")
            params["name"] = name.strip()
        if goal is not None:
            fields.append("goal=:goal")
            params["goal"] = goal
        if process is not None:
            fields.append("process=:process")
            params["process"] = process
        if planning is not None:
            fields.append("planning=:planning")
            params["planning"] = planning
        if manager_llm is not None:
            fields.append("manager_llm=:manager_llm")
            params["manager_llm"] = manager_llm
        if max_rpm is not None:
            fields.append("max_rpm=:max_rpm")
            params["max_rpm"] = max_rpm
        if not fields:
            return json.dumps({"error": "No fields to update"})
        sql = "UPDATE crews SET " + ", ".join(fields) + ", updated_at=NOW() WHERE id=:crew_id"
        result = conn.execute(text(sql), params)
        updated = result.rowcount
        conn.commit()
    return json.dumps({"success": True, "message": f"Crew {crew_id} updated", "updated_count": updated})

@mcp.tool()
def crew_remove(crew_id: int) -> str:
    """Remove a crew by ID. Cascades to agents, tasks, and kickoff_history via FK constraints.

    Returns success=False with crew_id if no such crew exists.
    """
    with engine.connect() as conn:
        # First, verify the crew exists
        existing = conn.execute(
            text("SELECT id FROM crews WHERE id = :id LIMIT 1"),
            {"id": crew_id}
        ).fetchone()
        if not existing:
            return json.dumps({"success": False, "error": f"Crew {crew_id} not found", "not_found": True, "crew_id": crew_id})

        # 1. Remove dependent results (via kickoff_history FK)
        conn.execute(text("DELETE FROM results WHERE kickoff_id IN (SELECT id FROM kickoff_history WHERE crew_id = :id)"), {"id": crew_id})
        # 2. Remove human_input entries referencing this crew's kickoffs
        conn.execute(text("DELETE FROM human_input WHERE kickoff_id IN (SELECT id FROM kickoff_history WHERE crew_id = :id)"), {"id": crew_id})
        # 3. Remove kickoff_history
        conn.execute(text("DELETE FROM kickoff_history WHERE crew_id = :id"), {"id": crew_id})
        # 4. Remove tasks belonging to this crew
        conn.execute(text("DELETE FROM tasks WHERE crew_id = :id"), {"id": crew_id})
        # 5. Remove agents belonging to this crew
        conn.execute(text("DELETE FROM agents WHERE crew_id = :id"), {"id": crew_id})
        # 6. Remove entities JSON store entry
        conn.execute(text("DELETE FROM entities WHERE id=:id AND entity_type='crew'"), {"id": str(crew_id)})
        # 7. Remove crew itself
        result = conn.execute(text("DELETE FROM crews WHERE id=:id"), {"id": crew_id})
        deleted_count = result.rowcount
        conn.commit()
    return json.dumps({"success": True, "message": f"Crew {crew_id} removed", "deleted_count": deleted_count})

@mcp.tool()
def crew_status(crew_id: int) -> str:
    """Get crew details by ID."""
    with engine.connect() as conn:
        result = conn.execute(text("SELECT * FROM crews WHERE id=:id"), {"id": crew_id}).fetchone()
        if result:
            crew = _serialize_row(result)
            return json.dumps({"crew": crew})
        return json.dumps({"error": "Crew not found"})

# ═══════════════════════════════════════════════════════════════════════════
# AGENT TOOLS
# ═══════════════════════════════════════════════════════════════════════════

@mcp.tool()
def agent_list(crew_id: int = None) -> str:
    """List all agents. Optionally filter by crew_id."""
    with engine.connect() as conn:
        if crew_id:
            result = conn.execute(text("SELECT * FROM agents WHERE crew_id=:id"), {"id": crew_id}).fetchall()
        else:
            result = conn.execute(text("SELECT * FROM agents")).fetchall()
        agents = [_serialize_row(row) for row in result]
    return json.dumps({"agents": agents})

@mcp.tool()
def agent_create(crew_id: int, role: str, goal: str, backstory: str = "", name: str = "",
                  env_var_names: str = None) -> str:
    """Create a new agent for a crew.
    - env_var_names: JSON array of env var names to assign to this agent.
      Pass null/empty to inherit from crew's env_var_names at kickoff time.
      Example: '["MY_API_KEY","SLACK_TOKEN"]'
    Returns: {success, agent_id}"""
    # ── Input validation ──
    if not isinstance(crew_id, int) or crew_id <= 0:
        return json.dumps({"success": False, "error": f"crew_id must be a positive integer, got {crew_id!r}"})
    if not role or not role.strip():
        return json.dumps({"success": False, "error": "role must not be empty"})
    if not goal or not goal.strip():
        return json.dumps({"success": False, "error": "goal must not be empty"})
    if len(role) > 200:
        return json.dumps({"success": False, "error": "role must be ≤200 chars"})
    if name and len(name) > 200:
        return json.dumps({"success": False, "error": "name must be ≤200 chars"})
    if backstory and len(backstory) > 4000:
        return json.dumps({"success": False, "error": "backstory must be ≤4000 chars"})

    agent_name = name or role
    env_names = []
    if env_var_names:
        try:
            env_names = json.loads(env_var_names) if isinstance(env_var_names, str) else list(env_var_names)
        except Exception as e:
            return json.dumps({"success": False, "error": f"Invalid env_var_names JSON: {e}"})
        if not isinstance(env_names, list):
            return json.dumps({"success": False, "error": "env_var_names must be a list"})

    with engine.connect() as conn:
        # Verify crew exists
        crew_exists = conn.execute(
            text("SELECT id FROM crews WHERE id = :id LIMIT 1"),
            {"id": crew_id}
        ).fetchone()
        if not crew_exists:
            return json.dumps({"success": False, "error": f"Crew {crew_id} not found", "not_found": True, "crew_id": crew_id})

        # NOTE: agents table has no env_var_names column — env_vars are inherited
        # from crew at kickoff time. We store env_names in entities JSON store.
        result = conn.execute(
            text("""INSERT INTO agents (crew_id, name, role, goal, backstory, created_at)
                    VALUES (:crew_id, :name, :role, :goal, :backstory, NOW())
                    RETURNING id"""),
            {"crew_id": crew_id, "name": agent_name, "role": role,
             "goal": goal, "backstory": backstory}
        )
        agent_id = result.fetchone()[0]

        # Store env_var_names in entities JSON store (if provided)
        if env_names:
            try:
                conn.execute(text("""
                    INSERT INTO entities (id, entity_type, data, created_at)
                    VALUES (:id, 'agent_env', :data, NOW())
                    ON CONFLICT (id) DO UPDATE SET data = EXCLUDED.data
                """), {"id": str(agent_id), "data": json.dumps({"env_var_names": env_names})})
            except Exception as e:
                # entities table might not exist, log but don't fail
                pass
        conn.commit()
    return json.dumps({"success": True, "agent_id": agent_id, "env_var_names": env_names, "note": "env_var_names stored in entities JSON (not in agents table)"})

@mcp.tool()
def agent_update(agent_id: int, role: str = None, goal: str = None, backstory: str = None,
                  name: str = None, is_active: bool = None, env_var_names: str = None) -> str:
    """Update an existing agent. Pass only the fields you want to change.
    - env_var_names: JSON array of env var names. Pass '[]' to clear agent-specific
      env vars (agent will then inherit from crew). Pass null to leave unchanged.
    Returns: {success, agent_id, updated_fields}"""
    sets, params = [], {"id": agent_id}
    if role is not None:
        sets.append("role = :role"); params["role"] = role
    if goal is not None:
        sets.append("goal = :goal"); params["goal"] = goal
    if backstory is not None:
        sets.append("backstory = :backstory"); params["backstory"] = backstory
    if name is not None:
        sets.append("name = :name"); params["name"] = name
    if is_active is not None:
        sets.append("is_active = :is_active"); params["is_active"] = bool(is_active)
    if env_var_names is not None:
        try:
            envs = json.loads(env_var_names) if isinstance(env_var_names, str) else list(env_var_names)
        except Exception as e:
            return json.dumps({"success": False, "error": f"Invalid env_var_names JSON: {e}"})
        sets.append("env_var_names = :envs"); params["envs"] = envs
    if not sets:
        return json.dumps({"success": False, "error": "no fields to update"})
    sets.append("updated_at = NOW()")
    with engine.connect() as conn:
        res = conn.execute(
            text(f"UPDATE agents SET {', '.join(sets)} WHERE id = :id RETURNING id, name"),
            params
        ).fetchone()
        conn.commit()
    if not res:
        return json.dumps({"success": False, "error": "agent not found"})
    return json.dumps({"success": True, "agent_id": res[0], "name": res[1], "updated_fields": list(params.keys())})

@mcp.tool()
def agent_remove(agent_id: int) -> str:
    """Remove an agent by ID."""
    with engine.connect() as conn:
        conn.execute(text("DELETE FROM entities WHERE id=:id AND entity_type='agent'"), {"id": str(agent_id)})
        conn.execute(text("DELETE FROM agents WHERE id=:id"), {"id": agent_id})
        conn.commit()
    return json.dumps({"success": True, "message": f"Agent {agent_id} removed"})

# (agents_status removed — its functionality is now split between:
#  - agent_list(crew_id) for summaries (id, name, role, previews, counts)
#  - agent_status(agent_id) for ONE agent's full values
#  - env_list() + env_status(name) for env var metadata
# The env_var_names + env_vars_resolved + global_envs catalog concept is no longer
# exposed via a single tool — query env vars directly via env_status(name) and
# global_envs via env_list() with their own metadata.)


# ═══════════════════════════════════════════════════════════════════════════
# TASK TOOLS
# ═══════════════════════════════════════════════════════════════════════════

@mcp.tool()
def task_list(crew_id: int = None) -> str:
    """List all tasks. Optionally filter by crew_id."""
    with engine.connect() as conn:
        if crew_id:
            result = conn.execute(text("SELECT * FROM tasks WHERE crew_id=:id"), {"id": crew_id}).fetchall()
        else:
            result = conn.execute(text("SELECT * FROM tasks")).fetchall()
        tasks = [_serialize_row(row) for row in result]
    return json.dumps({"tasks": tasks})

@mcp.tool()
def task_create(crew_id: int, name: str, description: str, expected_output: str = "", agent_id: int = None) -> str:
    """Create a new task for a crew."""
    # ── Input validation ──
    if not isinstance(crew_id, int) or crew_id <= 0:
        return json.dumps({"success": False, "error": f"crew_id must be a positive integer, got {crew_id!r}"})
    if not name or not name.strip():
        return json.dumps({"success": False, "error": "name must not be empty"})
    if name and len(name) > 200:
        return json.dumps({"success": False, "error": "name must be ≤200 chars"})
    if description and len(description) > 4000:
        return json.dumps({"success": False, "error": "description must be ≤4000 chars"})
    if expected_output and len(expected_output) > 4000:
        return json.dumps({"success": False, "error": "expected_output must be ≤4000 chars"})
    if agent_id is not None and (not isinstance(agent_id, int) or agent_id <= 0):
        return json.dumps({"success": False, "error": f"agent_id must be a positive integer, got {agent_id!r}"})

    with engine.connect() as conn:
        # Verify crew exists
        crew_exists = conn.execute(
            text("SELECT id FROM crews WHERE id = :id LIMIT 1"),
            {"id": crew_id}
        ).fetchone()
        if not crew_exists:
            return json.dumps({"success": False, "error": f"Crew {crew_id} not found", "not_found": True, "crew_id": crew_id})

        # If agent_id given, verify agent exists
        if agent_id is not None:
            agent_exists = conn.execute(
                text("SELECT id FROM agents WHERE id = :id LIMIT 1"),
                {"id": agent_id}
            ).fetchone()
            if not agent_exists:
                return json.dumps({"success": False, "error": f"Agent {agent_id} not found", "not_found": True, "agent_id": agent_id})

        result = conn.execute(
            text("INSERT INTO tasks (crew_id, name, description, expected_output, agent_id, created_at) VALUES (:crew_id, :name, :desc, :out, :agent_id, NOW()) RETURNING id"),
            {"crew_id": crew_id, "name": name, "desc": description, "out": expected_output, "agent_id": agent_id}
        )
        task_id = result.fetchone()[0]
        conn.commit()
    return json.dumps({"success": True, "task_id": task_id})

@mcp.tool()
def task_remove(task_id: int) -> str:
    """Remove a task by ID."""
    with engine.connect() as conn:
        conn.execute(text("DELETE FROM entities WHERE id=:id AND entity_type='task'"), {"id": str(task_id)})
        conn.execute(text("DELETE FROM tasks WHERE id=:id"), {"id": task_id})
        conn.commit()
    return json.dumps({"success": True, "message": f"Task {task_id} removed"})

# ═══════════════════════════════════════════════════════════════════════════
# TOOL TOOLS
# ═══════════════════════════════════════════════════════════════════════════

@mcp.tool()
def tool_list() -> str:
    """List all registered tools (Bug #114 fix: correct import path)."""
    import sys, os
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "app", "runtime"))
    try:
        from my_tools import TOOL_CLASSES
    except (ImportError, ModuleNotFoundError):
        return json.dumps({"tools": [], "note": "TOOL_CLASSES not available"})
    tools = []
    for name, cls in TOOL_CLASSES.items():
        try:
            instance = cls()
            tools.append({"id": name, "name": instance.name, "description": instance.description})
        except Exception:
            tools.append({"id": name, "name": name, "description": "Tool"})
    return json.dumps({"tools": tools})

@mcp.tool()
def tool_status(name: str) -> str:
    """Get tool details by name (Bug #114 fix: correct import path)."""
    import sys, os
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "app", "runtime"))
    try:
        from my_tools import TOOL_CLASSES
    except (ImportError, ModuleNotFoundError):
        return json.dumps({"error": "TOOL_CLASSES not available"})
    if name not in TOOL_CLASSES:
        return json.dumps({"error": f"Tool {name} not found"})
    cls = TOOL_CLASSES[name]
    return json.dumps({"tool": {"name": name, "class": str(cls)}})

# ═══════════════════════════════════════════════════════════════════════════
# KICKOFF TOOLS
# ═══════════════════════════════════════════════════════════════════════════

@mcp.tool()
def kickoff_list() -> str:
    """List all kickoff executions."""
    # Bug #92: kickoff_history has no `agent_id` column. Use real columns only.
    with engine.connect() as conn:
        result = conn.execute(text(
            "SELECT id, crew_id, status, started_at, finished_at, duration_seconds "
            "FROM kickoff_history ORDER BY started_at DESC LIMIT 50"
        )).fetchall()
        kickoffs = [_serialize_row(row) for row in result]
    return json.dumps({"kickoffs": kickoffs})

@mcp.tool()
def kickoff_run(crew_id: int, agent_id: int = None, task_id: int = None, inputs: str = "{}") -> str:
    """Start a new kickoff for the given crew. Returns kickoff_id for status tracking.

    Idempotency: blocks duplicate kickoffs for the same crew within 5 seconds
    to prevent accidental double-clicks creating 5 parallel runs.
    """
    import session_manager as _sm
    from datetime import datetime, timezone, timedelta

    # ── Input validation ──
    if not isinstance(crew_id, int) or crew_id <= 0:
        return json.dumps({"success": False, "error": f"crew_id must be a positive integer, got {crew_id!r}"})

    # Parse inputs JSON safely — accept str or dict (scheduler passes dict)
    if isinstance(inputs, dict):
        inputs_dict = inputs
    elif isinstance(inputs, str) and inputs:
        try:
            inputs_dict = json.loads(inputs)
        except json.JSONDecodeError as e:
            return json.dumps({"success": False, "error": f"inputs must be valid JSON: {e}"})
    else:
        inputs_dict = {}

    # Idempotency: check for a recent running/pending kickoff for the same crew
    with engine.connect() as conn:
        cutoff = datetime.now(timezone.utc) - timedelta(seconds=5)
        recent = conn.execute(text("""
            SELECT id, status, created_at
            FROM kickoff_history
            WHERE crew_id = :cid
              AND status IN ('pending', 'running')
              AND created_at >= :cutoff
            ORDER BY created_at DESC
            LIMIT 1
        """), {"cid": crew_id, "cutoff": cutoff}).fetchone()
        if recent:
            return json.dumps({
                "success": False,
                "error": f"Duplicate kickoff blocked — kickoff #{recent[0]} for this crew is {recent[1]} (started < 5s ago)",
                "duplicate": True,
                "existing_kickoff_id": recent[0],
            })

        # Verify crew exists
        crew_exists = conn.execute(
            text("SELECT id FROM crews WHERE id = :id LIMIT 1"),
            {"id": crew_id}
        ).fetchone()
        if not crew_exists:
            return json.dumps({"success": False, "error": f"Crew {crew_id} not found", "not_found": True, "crew_id": crew_id})

    try:
        # Step 1: Create the kickoff record (returns kickoff_id)
        kickoff_id = _sm.create_kickoff(
            crew_id=crew_id,
            user_id=None,
            inputs=inputs_dict,
            metadata={"agent_id": agent_id, "task_id": task_id} if (agent_id or task_id) else None,
        )
    except Exception as e:
        return json.dumps({"success": False, "error": f"create_kickoff failed: {e}"})

    # Step 2: Start the actual background execution
    # Bug #221-SCHEDULED-KICKOFF-NO-EXEC: previously this function only
    # queued the kickoff and returned — actual execution was "picked up
    # by the next scheduler/worker tick" which never materialised inside
    # an MCP tool call. Schedule run-now therefore left kickoffs in
    # status=pending forever.
    # Fix: kick the execution off in a background thread via the
    # FastAPI sync-wrapped path that resolves the crew runtime and calls
    # the underlying shizoai_bridge. We mirror what /api/kickoffs does
    # but without the asyncio dependency (mcp tool runs sync).
    try:
        import threading
        from app.api.kickoffs import _resolve_crew_runtime
        from app.runtime.shizoai_bridge import kickoff_crew as _kickoff_crew
        from app.db.session import update_kickoff_status

        crew_runtime = _resolve_crew_runtime(crew_id)

        def _run_in_thread():
            try:
                update_kickoff_status(kickoff_id, "running")
                result = _kickoff_crew(crew_runtime, inputs_dict)
                # Persist result via save_result so /api/results returns the
                # LLM's final answer instead of truncated console.
                try:
                    from app.db.session import _save_kickoff_result as save_result
                    save_result(kickoff_id, inputs_dict, result)
                except Exception as e:
                    logger.warning("save_result failed for kickoff %s: %s", kickoff_id, e)
                    try:
                        console_out = result[0] if isinstance(result, tuple) and len(result) > 0 else ""
                        update_kickoff_status(
                            kickoff_id, "completed",
                            output_summary=(console_out or "")[:10000],
                        )
                    except Exception:
                        pass
            except Exception as exec_err:
                update_kickoff_status(
                    kickoff_id, "failed", error=f"{type(exec_err).__name__}: {exec_err}"[:2000],
                )

        threading.Thread(target=_run_in_thread, daemon=True).start()
    except Exception as e:
        # Don't fail the kickoff creation — the row exists. Mark it failed
        # so the user sees something happened.
        try:
            from app.db.session import update_kickoff_status
            update_kickoff_status(
                kickoff_id, "failed", error=f"execution dispatch failed: {e}"[:2000],
            )
        except Exception:
            pass

    return json.dumps({
        "success": True,
        "kickoff_id": kickoff_id,
        "status": "running",
        "crew_id": crew_id,
        "message": f"Kickoff {kickoff_id} dispatched for execution",
    })

@mcp.tool()
def kickoff_stop(kickoff_id: int) -> str:
    """Stop a running kickoff."""
    import session_manager
    result = session_manager.stop_kickoff(kickoff_id)
    return json.dumps(result)

@mcp.tool()
def kickoff_status(kickoff_id: int) -> str:
    """Get kickoff status and results."""
    with engine.connect() as conn:
        result = conn.execute(text("SELECT * FROM kickoff_history WHERE id=:id"), {"id": kickoff_id}).fetchone()
        if result:
            kickoff = _serialize_row(result)
            return json.dumps({"kickoff": kickoff})
    return json.dumps({"error": "Kickoff not found"})

@mcp.tool()
def kickoff_update(kickoff_id: int, action: str, answer: str = "") -> str:
    """Update a running kickoff. Actions: provide_human_input, pause, resume, stop."""
    if action == "provide_human_input":
        import db_utils
        db_utils.answer_human_input(kickoff_id=kickoff_id, answer=answer)
        return json.dumps({"success": True, "message": "Human input provided"})
    elif action == "pause":
        import session_manager
        result = session_manager.pause_kickoff(kickoff_id)
        return json.dumps(result)
    elif action == "resume":
        import session_manager
        result = session_manager.resume_kickoff(kickoff_id)
        return json.dumps(result)
    elif action == "stop":
        import session_manager
        result = session_manager.stop_kickoff(kickoff_id)
        return json.dumps(result)
    return json.dumps({"error": f"Unknown action: {action}"})

# ═══════════════════════════════════════════════════════════════════════════
# SCHEDULE TOOLS
# ═══════════════════════════════════════════════════════════════════════════

@mcp.tool()
def schedule_list() -> str:
    """List all crew schedules with full details (id, name, crew_ids, start_at,
    interval_value, interval_unit, enabled, last_run_at, next_run_at,
    last_status, run_count). Use this to inspect current schedules.
    Bug #120 fix: import from correct path app/scheduler/scheduler."""
    try:
        from app.scheduler.scheduler import list_schedules as _list_sched
        return json.dumps({"schedules": _list_sched()})
    except Exception as e:
        return json.dumps({"error": str(e), "note": "Bug #120: scheduler module unavailable"})

@mcp.tool()
def schedule_create(name: str, crew_ids: List[int], start_at: str,
                     interval_value: int = 0, interval_unit: str = "minutes",
                     enabled: bool = True, inputs: str = "{}") -> str:
    """Create a new crew schedule.
    - name: human-friendly schedule name
    - crew_ids: list of crew IDs to run on each tick
    - start_at: ISO 8601 datetime (e.g. '2026-06-12T10:00:00Z' or '2026-06-12T10:00:00+02:00')
    - interval_value: 0 or negative for ONE-SHOT, positive integer for recurring
    - interval_unit: 'minutes' | 'hours' | 'days' | 'weeks'
    - enabled: set false to create paused
    - inputs: JSON string of inputs to pass to the crew (e.g. '{"topic":"ai"}')
    Returns: {success, schedule_id, next_run_at}"""
    try:
        import app.scheduler.scheduler as _sched
        new_id = _sched.create_schedule(
            name=name, crew_ids=list(crew_ids), start_at=start_at,
            interval_value=int(interval_value), interval_unit=interval_unit,
            enabled=enabled, inputs_json=inputs or "{}",
        )
        s = _sched.get_schedule(new_id)
        return json.dumps({
            "success": True,
            "schedule_id": new_id,
            "next_run_at": s["next_run_at"] if s else None,
        })
    except Exception as e:
        return json.dumps({"success": False, "error": str(e)})

@mcp.tool()
def schedule_update(schedule_id: int, name: str = None, crew_ids: str = None,
                    start_at: str = None, interval_value: int = None,
                    interval_unit: str = None, enabled: bool = None,
                    inputs: str = None) -> str:
    """Update an existing schedule. Pass only the fields you want to change.
    - crew_ids: JSON-encoded list string e.g. '[1,2,3]'
    - start_at: ISO 8601 datetime string
    - enabled: true/false to toggle
    Returns: {success, updated_fields}"""
    try:
        import app.scheduler.scheduler as _sched
        fields = {}
        if name is not None:
            fields["name"] = name
        if crew_ids is not None:
            try:
                fields["crew_ids"] = json.loads(crew_ids) if isinstance(crew_ids, str) else list(crew_ids)
            except Exception:
                return json.dumps({"success": False, "error": f"Invalid crew_ids JSON: {crew_ids}"})
        if start_at is not None:
            fields["start_at"] = start_at
        if interval_value is not None:
            fields["interval_value"] = int(interval_value)
        if interval_unit is not None:
            fields["interval_unit"] = interval_unit
        if enabled is not None:
            fields["enabled"] = bool(enabled)
        if inputs is not None:
            fields["inputs_json"] = inputs
        ok = _sched.update_schedule(schedule_id, **fields)
        return json.dumps({"success": ok, "updated_fields": list(fields.keys())})
    except Exception as e:
        return json.dumps({"success": False, "error": str(e)})

@mcp.tool()
def schedule_remove(schedule_id: int) -> str:
    """Delete a schedule and stop its jobs. Returns {success, removed_id}."""
    try:
        import app.scheduler.scheduler as _sched
        ok = _sched.remove_schedule(schedule_id)
        return json.dumps({"success": ok, "removed_id": schedule_id if ok else None})
    except Exception as e:
        return json.dumps({"success": False, "error": str(e)})

@mcp.tool()
def schedule_toggle(schedule_id: int, enabled: bool) -> str:
    """Enable or disable a schedule without deleting it. Returns {success, enabled}."""
    try:
        import app.scheduler.scheduler as _sched
        ok = _sched.toggle_schedule(schedule_id, bool(enabled))
        return json.dumps({"success": ok, "enabled": bool(enabled)})
    except Exception as e:
        return json.dumps({"success": False, "error": str(e)})

@mcp.tool()
def schedule_trigger(schedule_id: int) -> str:
    """Manually trigger a schedule run NOW (useful for testing). Returns {success, kickoff_id}."""
    try:
        import app.scheduler.scheduler as _sched
        kid = _sched.trigger_now(schedule_id)
        return json.dumps({"success": True, "kickoff_id": kid})
    except Exception as e:
        return json.dumps({"success": False, "error": str(e)})

# ═══════════════════════════════════════════════════════════════════════════
# ENVIRONMENT VARIABLE TOOLS  (LLM-Safe Secret Store)
# ═══════════════════════════════════════════════════════════════════════════

@mcp.tool()
def env_list() -> str:
    """List all environment variables with metadata (name, description, category,
    allowed_actions, enabled, last_used_at). Plaintext values are NEVER returned.
    Bug #119 fix: import from correct path app/env/env_store."""
    try:
        from app.env.env_store import list_env_vars as _list_env
        return json.dumps({"env_vars": _list_env()})
    except Exception as e:
        return json.dumps({"error": str(e), "note": "Bug #119: env_store module unavailable"})

@mcp.tool()
def env_status(name: str) -> str:
    """Get the full status of ONE env var by name (no plaintext). Returns description,
    category, allowed_actions, last_used_at, and recent usage entries.
    Use env_list() to see all env vars, or env_log() for the full audit trail."""
    try:
        import env_store as _es
        row = _es.get_env_var(name)
        if not row:
            return json.dumps({"error": f"env var '{name}' not found"})
        usage = _es.get_usage_log(env_var_id=row["id"], limit=10)
        return json.dumps({"env_var": row, "recent_usage": usage})
    except Exception as e:
        return json.dumps({"error": str(e)})


# ── Deprecated alias (Python-level, not registered as MCP tool) ──
def env_get_meta(name: str) -> str:
    """DEPRECATED alias — use env_status instead."""
    import warnings
    warnings.warn("env_get_meta is deprecated, use env_status", DeprecationWarning, stacklevel=2)
    return env_status(name=name)

@mcp.tool()
def env_create(name: str, value: str, description: str = "",
               category: str = None, allowed_actions: str = None) -> str:
    """Create a new encrypted environment variable.
    - name: UPPERCASE_WITH_UNDERSCORES (e.g. MY_API_KEY)
    - value: the secret (will be Fernet-encrypted at rest)
    - description: human-readable description (visible to LLM)
    - category: optional grouping tag
    - allowed_actions: JSON array string e.g. '["fetch_description","use_for_http_get"]'.
      Allowed: fetch_description, use_for_http_get, use_for_http_post, fetch_value (unsafe).
      Default: fetch_description + use_for_http_get + use_for_http_post.
    Returns: {success, id, name, masked_value}"""
    try:
        import env_store as _es
        actions = None
        if allowed_actions:
            actions = json.loads(allowed_actions) if isinstance(allowed_actions, str) else list(allowed_actions)
        return json.dumps(_es.create_env_var(
            name=name, value=value, description=description,
            category=category, allowed_actions=actions,
        ))
    except Exception as e:
        return json.dumps({"success": False, "error": str(e)})


# ── Deprecated alias (Python-level, not registered as MCP tool) ──
def env_set(name: str, value: str, description: str = "",
            category: str = None, allowed_actions: str = None) -> str:
    """DEPRECATED alias — use env_create instead."""
    import warnings
    warnings.warn("env_set is deprecated, use env_create", DeprecationWarning, stacklevel=2)
    return env_create(name=name, value=value, description=description,
                      category=category, allowed_actions=allowed_actions)

@mcp.tool()
def env_update(name: str, value: str = None, description: str = None,
               category: str = None, allowed_actions: str = None,
               enabled: bool = None) -> str:
    """Update an existing env var. Pass only fields you want to change.
    Returns {success, id, name}."""
    try:
        import env_store as _es
        actions = None
        if allowed_actions is not None:
            actions = json.loads(allowed_actions) if isinstance(allowed_actions, str) else list(allowed_actions)
        return json.dumps(_es.update_env_var(
            name, value=value, description=description,
            category=category, allowed_actions=actions, enabled=enabled,
        ))
    except Exception as e:
        return json.dumps({"success": False, "error": str(e)})

@mcp.tool()
def env_remove(name: str) -> str:
    """Delete an env var (cascades to audit log). Returns {success, id, name}."""
    try:
        import env_store as _es
        return json.dumps(_es.remove_env_var(name))
    except Exception as e:
        return json.dumps({"success": False, "error": str(e)})

@mcp.tool()
def env_use(name: str, action: str = "fetch_description",
            target: str = None, body: str = None,
            header_name: str = "Authorization") -> str:
    """Execute a permitted action for an env var (the safe way for an agent to
    use a secret without ever seeing the value). The value is sent as a header
    on the server-side HTTP call. Returns {success, action, result, audit_id}."""
    try:
        import env_store as _es
        return json.dumps(_es.execute_action(
            name=name, action=action, target=target, body=body, header_name=header_name,
        ))
    except Exception as e:
        return json.dumps({"success": False, "error": str(e)})

@mcp.tool()
def env_log(name: str = None, kickoff_id: int = None, limit: int = 50) -> str:
    """Return the audit log of env var usage (who used what, when). Filter by name
    (env var name) or kickoff_id. No values in the log — only who/when/action/target/success."""
    try:
        import env_store as _es
        env_var_id = None
        if name:
            row = _es.get_env_var(name)
            if row:
                env_var_id = row["id"]
        return json.dumps({"log": _es.get_usage_log(env_var_id=env_var_id, kickoff_id=kickoff_id, limit=limit)})
    except Exception as e:
        return json.dumps({"error": str(e)})


# ── Deprecated alias (Python-level, not registered as MCP tool) ──
def env_usage(name: str = None, kickoff_id: int = None, limit: int = 50) -> str:
    """DEPRECATED alias — use env_log instead."""
    import warnings
    warnings.warn("env_usage is deprecated, use env_log", DeprecationWarning, stacklevel=2)
    return env_log(name=name, kickoff_id=kickoff_id, limit=limit)

# ═══════════════════════════════════════════════════════════════════════════
# KNOWLEDGE TOOLS
# ═══════════════════════════════════════════════════════════════════════════

@mcp.tool()
def knowledge_list() -> str:
    """List all knowledge bases."""
    with engine.connect() as conn:
        result = conn.execute(text("SELECT id, name, description, created_at FROM knowledge ORDER BY created_at DESC")).fetchall()
        rows = [_serialize_row(row) for row in result]
    return json.dumps({"knowledge": rows})

@mcp.tool()
def knowledge_create(name: str, content: str = "", source_type: str = "text", source_path: str = "") -> str:
    """Create a new knowledge base entry."""
    with engine.connect() as conn:
        result = conn.execute(
            text("INSERT INTO knowledge (name, content, source_type, source_path, created_at) VALUES (:name, :content, :source_type, :source_path, NOW()) RETURNING id"),
            {"name": name, "content": content, "source_type": source_type, "source_path": source_path}
        )
        kid = result.fetchone()[0]
        conn.commit()
    return json.dumps({"success": True, "knowledge_id": kid})

@mcp.tool()
def knowledge_remove(knowledge_id: int) -> str:
    """Remove a knowledge base by ID."""
    with engine.connect() as conn:
        conn.execute(text("DELETE FROM knowledge WHERE id=:id"), {"id": knowledge_id})
        conn.commit()
    return json.dumps({"success": True, "message": f"Knowledge {knowledge_id} removed"})

@mcp.tool()
def knowledge_status(knowledge_id: int) -> str:
    """Get knowledge base details by ID."""
    with engine.connect() as conn:
        result = conn.execute(text("SELECT * FROM knowledge WHERE id=:id"), {"id": knowledge_id}).fetchone()
        if result:
            return json.dumps({"knowledge": _serialize_row(result)})
    return json.dumps({"error": "Not found"})

@mcp.tool()
def knowledge_update(knowledge_id: int, name: str = None, description: str = None, content: str = None) -> str:
    """Update a knowledge base."""
    fields = []
    params = {"id": knowledge_id}
    if name is not None:
        fields.append("name=:name")
        params["name"] = name
    if description is not None:
        fields.append("description=:desc")
        params["desc"] = description
    if content is not None:
        fields.append("content=:content")
        params["content"] = content
    if not fields:
        return json.dumps({"error": "No fields to update"})
    with engine.connect() as conn:
        conn.execute(text(f"UPDATE knowledge SET {', '.join(fields)} WHERE id=:id"), params)
        conn.commit()
    return json.dumps({"success": True, "message": f"Knowledge {knowledge_id} updated"})

# ═══════════════════════════════════════════════════════════════════════════
# RESULT TOOLS (ERWEITERT)
# ═══════════════════════════════════════════════════════════════════════════

@mcp.tool()
def result_status(result_id: int) -> str:
    """Get result details by ID."""
    with engine.connect() as conn:
        result = conn.execute(text("SELECT * FROM results WHERE id=:id"), {"id": result_id}).fetchone()
        if result:
            return json.dumps({"result": _serialize_row(result)})
    return json.dumps({"error": "Result not found"})

@mcp.tool()
def result_list_by_kickoff(kickoff_id: int) -> str:
    """List results for a specific kickoff — summary only (no full output content).

    Returns one row per result with id, status, dates, output_length, output_preview, error_present.
    Use result_status(result_id) to fetch the full output of one result."""
    import db_utils
    rows = db_utils.get_results_by_kickoff(kickoff_id=kickoff_id)
    return json.dumps({"kickoff_id": kickoff_id, "count": len(rows), "results": [_result_summary(r) for r in rows]})


# ── Deprecated alias (Python-level, not registered as MCP tool) ──
def results_by_kickoff(kickoff_id: int) -> str:
    """DEPRECATED alias — use result_list_by_kickoff instead."""
    import warnings
    warnings.warn("results_by_kickoff is deprecated, use result_list_by_kickoff", DeprecationWarning, stacklevel=2)
    return result_list_by_kickoff(kickoff_id=kickoff_id)


@mcp.tool()
def result_list_filtered(crew_id: int = None, agent_id: int = None, limit: int = 50,
                          date_from: str = None, date_to: str = None) -> str:
    """List results filtered by crew_id, agent_id, and/or date range — summary only.

    Returns one row per result with id, status, dates, output_length, output_preview, error_present.
    Use result_status(result_id) to fetch the full output of one result.

    date_from and date_to accept YYYY-MM-DD strings (inclusive lower bound /
    exclusive upper bound). Either or both may be supplied.
    """
    import db_utils
    rows = db_utils.get_results_filtered(
        crew_id=crew_id, agent_id=agent_id, limit=limit,
        date_from=date_from, date_to=date_to,
    )
    return json.dumps({"count": len(rows), "results": [_result_summary(r) for r in rows]})


# ── Deprecated alias (Python-level, not registered as MCP tool) ──
def results_filter(crew_id: int = None, agent_id: int = None, limit: int = 50) -> str:
    """DEPRECATED alias — use result_list_filtered instead."""
    import warnings
    warnings.warn("results_filter is deprecated, use result_list_filtered", DeprecationWarning, stacklevel=2)
    return result_list_filtered(crew_id=crew_id, agent_id=agent_id, limit=limit)


@mcp.tool()
def result_list_by_date(start_date: str = None, end_date: str = None,
                        date_from: str = None, date_to: str = None,
                        crew_id: int = None) -> str:
    """List results in a date range — summary only (no full output).

    start_date/end_date (YYYY-MM-DD) and date_from/date_to are both
    accepted as aliases. Inclusive lower bound, exclusive upper bound.
    Use result_status(result_id) for full content."""
    import db_utils
    rows = db_utils.get_results_by_date(
        start_date=start_date, end_date=end_date,
        date_from=date_from, date_to=date_to,
        crew_id=crew_id,
    )
    return json.dumps({"count": len(rows), "results": [_result_summary(r) for r in rows]})


# ── Deprecated alias (Python-level, not registered as MCP tool) ──
def results_list_by_date(start_date: str, end_date: str, crew_id: int = None) -> str:
    """DEPRECATED alias — use result_list_by_date instead."""
    import warnings
    warnings.warn("results_list_by_date is deprecated, use result_list_by_date", DeprecationWarning, stacklevel=2)
    return result_list_by_date(start_date=start_date, end_date=end_date, crew_id=crew_id)


@mcp.tool()
def kickoff_pending_inputs(kickoff_id: int = None) -> str:
    """Get pending human inputs for a kickoff. If kickoff_id is omitted, returns
    all pending inputs across all kickoffs."""
    import db_utils
    pending = db_utils.get_pending_human_inputs(kickoff_id=kickoff_id)
    return json.dumps({"kickoff_id": kickoff_id, "pending_inputs": pending})

@mcp.tool()
def kickoff_feedback(kickoff_id: int, feedback: str, rating: int = None) -> str:
    """Send feedback for a completed kickoff."""
    with engine.connect() as conn:
        conn.execute(
            text("INSERT INTO kickoff_feedback (kickoff_id, feedback, rating, created_at) VALUES (:kid, :fb, :rating, NOW())"),
            {"kid": kickoff_id, "fb": feedback, "rating": rating}
        )
        conn.commit()
    return json.dumps({"success": True, "message": "Feedback recorded"})

# ═══════════════════════════════════════════════════════════════════════════
# SYSTEM / META TOOLS
# ═══════════════════════════════════════════════════════════════════════════

@mcp.tool()
def mcp_help() -> str:
    """Display available MCP tools."""
    tools = ["crew_list", "crew_create", "crew_remove", "crew_status", "crew_update",
             "agent_list", "agent_create", "agent_remove", "agent_status", "agent_update",
             "task_list", "task_create", "task_remove", "task_status", "task_update",
             "tool_list", "tool_status", "tool_create", "tool_update", "tool_enable", "tool_disable",
             "knowledge_list", "knowledge_create", "knowledge_status", "knowledge_update", "knowledge_remove",
             "kickoff_list", "kickoff_run", "kickoff_stop", "kickoff_status", "kickoff_update", "kickoff_pending_inputs", "kickoff_feedback",
             "result_list", "result_status", "results_filter", "results_by_kickoff", "results_list_by_date",
             "searxng_search"]
    return json.dumps({"tools": tools, "count": len(tools)})

@mcp.tool()
def agent_status(agent_id: int) -> str:
    """Get agent details by ID."""
    with engine.connect() as conn:
        result = conn.execute(text("SELECT * FROM agents WHERE id=:id"), {"id": agent_id}).fetchone()
        if result:
            return json.dumps({"agent": _serialize_row(result)})
    return json.dumps({"error": "Agent not found"})

# ═══════════════════════════════════════════════════════════════════════════
# TASK STATUS + UPDATE (fehlend)
# ═══════════════════════════════════════════════════════════════════════════

@mcp.tool()
def task_status(task_id: int) -> str:
    """Get task details by ID."""
    with engine.connect() as conn:
        result = conn.execute(text("SELECT * FROM tasks WHERE id=:id"), {"id": task_id}).fetchone()
        if result:
            return json.dumps({"task": _serialize_row(result)})
    return json.dumps({"error": "Task not found"})

@mcp.tool()
def task_update(task_id: int, name: str = None, description: str = None, expected_output: str = None, agent_id: int = None) -> str:
    """Update an existing task."""
    fields = []
    params = {"id": task_id}
    if name is not None:
        fields.append("name=:name")
        params["name"] = name
    if description is not None:
        fields.append("description=:desc")
        params["desc"] = description
    if expected_output is not None:
        fields.append("expected_output=:out")
        params["out"] = expected_output
    if agent_id is not None:
        fields.append("agent_id=:agent_id")
        params["agent_id"] = agent_id
    if not fields:
        return json.dumps({"error": "No fields to update"})
    with engine.connect() as conn:
        conn.execute(text(f"UPDATE tasks SET {', '.join(fields)} WHERE id=:id"), params)
        conn.commit()
    return json.dumps({"success": True, "message": f"Task {task_id} updated"})

# ═══════════════════════════════════════════════════════════════════════════
# TOOL CREATE / UPDATE / ENABLE / DISABLE (fehlend)
# ═══════════════════════════════════════════════════════════════════════════

@mcp.tool()
def tool_create(name: str, description: str = "", code: str = "", is_active: bool = True) -> str:
    """Create/register a new custom tool."""
    import session_manager
    try:
        tool_id = session_manager.create_tool(name=name, description=description, code=code, is_active=is_active)
        return json.dumps({"success": True, "tool_id": tool_id})
    except Exception as e:
        return json.dumps({"success": False, "error": str(e)})

@mcp.tool()
def tool_update(tool_id: int, name: str = None, description: str = None, code: str = None, is_active: bool = None) -> str:
    """Update an existing custom tool."""
    fields = []
    params = {"id": tool_id}
    if name is not None:
        fields.append("name=:name")
        params["name"] = name
    if description is not None:
        fields.append("description=:desc")
        params["desc"] = description
    if code is not None:
        fields.append("code=:code")
        params["code"] = code
    if is_active is not None:
        fields.append("is_active=:is_active")
        params["is_active"] = is_active
    if not fields:
        return json.dumps({"error": "No fields to update"})
    with engine.connect() as conn:
        conn.execute(text(f"UPDATE tools SET {', '.join(fields)} WHERE id=:id"), params)
        conn.commit()
    return json.dumps({"success": True, "message": f"Tool {tool_id} updated"})

@mcp.tool()
def tool_enable(tool_id: int) -> str:
    """Enable a custom tool."""
    with engine.connect() as conn:
        conn.execute(text("UPDATE tools SET is_active=true WHERE id=:id"), {"id": tool_id})
        conn.commit()
    return json.dumps({"success": True, "message": f"Tool {tool_id} enabled"})

@mcp.tool()
def tool_disable(tool_id: int) -> str:
    """Disable a custom tool."""
    with engine.connect() as conn:
        conn.execute(text("UPDATE tools SET is_active=false WHERE id=:id"), {"id": tool_id})
        conn.commit()
    return json.dumps({"success": True, "message": f"Tool {tool_id} disabled"})

@mcp.tool()
def tool_activate(tool_name: str) -> str:
    """Activate a built-in tool from the registry (wrapper for enable)."""
    with engine.connect() as conn:
        row = conn.execute(text("SELECT id FROM tools WHERE name=:name"), {"name": tool_name}).mappings().fetchone()
        if not row:
            return json.dumps({"success": False, "error": f"Tool {tool_name} not found"})
        return tool_enable(row["id"])

@mcp.tool()
def tool_deactivate(tool_name: str) -> str:
    """Deactivate a built-in tool (wrapper for disable)."""
    with engine.connect() as conn:
        row = conn.execute(text("SELECT id FROM tools WHERE name=:name"), {"name": tool_name}).mappings().fetchone()
        if not row:
            return json.dumps({"success": False, "error": f"Tool {tool_name} not found"})
        return tool_disable(row["id"])



# (tool_mcphub_list + tool_mcphub_import removed — tool_list shows all tools
#  (built-in + custom + MCPHub-imported, grouped by category). MCPHub auto-imports
#  on container start via run_startup_import() in start_studio.py — no manual tool needed.)


# (tool_mcphub_list + tool_mcphub_import removed — tool_list shows all tools
#  (built-in + custom + MCPHub-imported, grouped by category). MCPHub auto-imports
#  on container start via run_startup_import() in start_studio.py — no manual tool needed.)


# ═══════════════════════════════════════════════════════════════════════════
# CREW TEMPLATE TOOLS (Export / Import / Management)
# ═══════════════════════════════════════════════════════════════════════════

def _json_load_template(value, default=None):
    if value is None:
        return default
    if isinstance(value, (dict, list)):
        return value
    try:
        return json.loads(value)
    except Exception:
        return default

def _unique_table_name(conn, table_name: str, desired: str, suffix: str) -> str:
    base = (desired or table_name.rstrip('s').title()).strip() or table_name.rstrip('s').title()
    row = conn.execute(text(f"SELECT id FROM {table_name} WHERE name = :name LIMIT 1"), {"name": base}).fetchone()
    if not row:
        return base
    candidate = f"{base}_{suffix}"
    i = 2
    while conn.execute(text(f"SELECT id FROM {table_name} WHERE name = :name LIMIT 1"), {"name": candidate}).fetchone():
        candidate = f"{base}_{suffix}_{i}"
        i += 1
    return candidate


@mcp.tool()
def template_list() -> str:
    """List all crew templates (user-created and built-in)."""
    with engine.connect() as conn:
        result = conn.execute(text("SELECT id, name, description, created_at, updated_at, last_used_at, is_builtin, is_active, source_crew_id FROM crew_templates WHERE is_active=true ORDER BY is_builtin DESC, name")).fetchall()
        templates = []
        for row in result:
            templates.append({
                "id": row[0], "name": row[1], "description": row[2],
                "created_at": _serialize(row[3]), "updated_at": _serialize(row[4]),
                "last_used_at": _serialize(row[5]), "is_builtin": row[6],
                "is_active": row[7], "source_crew_id": row[8]
            })
    return json.dumps({"templates": templates, "count": len(templates)})

@mcp.tool()
def template_status(template_id: int) -> str:
    """Get full template data including serialized crew configuration."""
    with engine.connect() as conn:
        row = conn.execute(text("SELECT * FROM crew_templates WHERE id=:id"), {"id": template_id}).mappings().fetchone()
        if not row:
            return json.dumps({"error": "Template not found"})
        data = dict(row)
        data["crew_data"] = _json_load_template(data.get("crew_data"), {})
        for k in ["created_at", "updated_at", "last_used_at"]:
            data[k] = _serialize(data[k])
    return json.dumps({"template": data})

@mcp.tool()
def template_create(name: str, crew_data: str, description: str = "", source_crew_id: int = None) -> str:
    """Create a new crew template from JSON crew_data.
    crew_data format: JSON string with {crew: {...}, agents: [...], tasks: [...], tool_ids: [...], knowledge_ids: [...]}
    """
    with engine.connect() as conn:
        # Check unique name
        existing = conn.execute(text("SELECT id FROM crew_templates WHERE name=:name"), {"name": name}).fetchone()
        if existing:
            return json.dumps({"success": False, "error": f"Template '{name}' already exists"})
        result = conn.execute(
            text("INSERT INTO crew_templates (name, description, crew_data, source_crew_id, created_at, updated_at) VALUES (:name, :desc, :data, :src, NOW(), NOW()) RETURNING id"),
            {"name": name, "desc": description, "data": crew_data, "src": source_crew_id}
        )
        tid = result.fetchone()[0]
        conn.commit()
    return json.dumps({"success": True, "template_id": tid})

@mcp.tool()
def template_update(template_id: int, name: str = None, description: str = None, crew_data: str = None) -> str:
    """Update an existing template. Only provided fields are updated."""
    fields = []; params = {"id": template_id}
    if name is not None:
        fields.append("name=:name"); params["name"] = name
    if description is not None:
        fields.append("description=:desc"); params["desc"] = description
    if crew_data is not None:
        fields.append("crew_data=:data"); params["data"] = crew_data
    if not fields:
        return json.dumps({"error": "No fields to update"})
    fields.append("updated_at=NOW()")
    with engine.connect() as conn:
        conn.execute(text(f"UPDATE crew_templates SET {', '.join(fields)} WHERE id=:id"), params)
        conn.commit()
    return json.dumps({"success": True, "message": f"Template {template_id} updated"})

@mcp.tool()
def template_remove(template_id: int) -> str:
    """Remove a template by ID."""
    with engine.connect() as conn:
        conn.execute(text("DELETE FROM crew_templates WHERE id=:id"), {"id": template_id})
        conn.commit()
    return json.dumps({"success": True, "message": f"Template {template_id} removed"})

# ═══════════════════════════════════════════════════════════════════════════
# CATEGORY TOOLS
# ═══════════════════════════════════════════════════════════════════════════

@mcp.tool()
def category_list() -> str:
    """List all categories."""
    with engine.connect() as conn:
        rows = conn.execute(text("SELECT id, name, description, created_at, updated_at FROM template_categories ORDER BY name")).mappings().all()
        categories = [{k: _serialize(v) for k, v in dict(r).items()} for r in rows]
    return json.dumps({"categories": categories, "count": len(categories)})

@mcp.tool()
def category_create(name: str, description: str = "") -> str:
    """Create a new category."""
    with engine.connect() as conn:
        existing = conn.execute(text("SELECT id FROM template_categories WHERE name=:name"), {"name": name}).fetchone()
        if existing:
            return json.dumps({"error": f"Category '{name}' already exists"})
        result = conn.execute(
            text("INSERT INTO template_categories (name, description, created_at, updated_at) VALUES (:name, :desc, NOW(), NOW()) RETURNING id"),
            {"name": name, "desc": description}
        )
        cat_id = result.fetchone()[0]
        conn.commit()
    return json.dumps({"success": True, "category_id": cat_id, "name": name})

@mcp.tool()
def category_update(category_id: int, name: str = None, description: str = None) -> str:
    """Update a category. Only provided fields are updated."""
    fields = []
    params = {"id": category_id}
    if name is not None:
        fields.append("name = :name")
        params["name"] = name
    if description is not None:
        fields.append("description = :desc")
        params["desc"] = description
    if not fields:
        return json.dumps({"error": "No fields to update"})
    fields.append("updated_at = NOW()")
    with engine.connect() as conn:
        conn.execute(text(f"UPDATE template_categories SET {', '.join(fields)} WHERE id = :id"), params)
        conn.commit()
    return json.dumps({"success": True, "message": f"Category {category_id} updated"})

@mcp.tool()
def category_remove(category_id: int) -> str:
    """Remove a category. Unlinks all templates and crews in this category first."""
    try:
        import category_utils
        category_utils.unlink_category_everywhere(category_id)
    except Exception:
        with engine.connect() as conn:
            conn.execute(text("UPDATE crew_templates SET category_id = NULL, updated_at = NOW() WHERE category_id = :id"), {"id": category_id})
            conn.execute(text("ALTER TABLE IF EXISTS crews ADD COLUMN IF NOT EXISTS category_id INTEGER"))
            conn.execute(text("ALTER TABLE IF EXISTS agents ADD COLUMN IF NOT EXISTS category_id INTEGER"))
            conn.execute(text("ALTER TABLE IF EXISTS tasks ADD COLUMN IF NOT EXISTS category_id INTEGER"))
            conn.execute(text("UPDATE crews SET category_id = NULL WHERE category_id = :id"), {"id": category_id})
            conn.execute(text("UPDATE agents SET category_id = NULL WHERE category_id = :id"), {"id": category_id})
            conn.execute(text("UPDATE tasks SET category_id = NULL WHERE category_id = :id"), {"id": category_id})
            conn.commit()
    with engine.connect() as conn:
        conn.execute(text("DELETE FROM template_categories WHERE id = :id"), {"id": category_id})
        conn.commit()
    return json.dumps({"success": True, "message": f"Category {category_id} removed"})

@mcp.tool()
def crew_export(crew_id: int, template_name: str = None) -> str:
    """Export an existing crew (with agents, tasks, linked tools/knowledge) into a template.
    If template_name not provided, uses crew name + '_template'.
    """
    with engine.connect() as conn:
        # Fetch crew
        crew = conn.execute(text("SELECT * FROM crews WHERE id=:id"), {"id": crew_id}).mappings().fetchone()
        if not crew:
            return json.dumps({"error": "Crew not found"})
        crew_dict = {k: _serialize(v) for k, v in dict(crew).items()}
        
        # Fetch agents
        agents_rows = conn.execute(text("SELECT * FROM agents WHERE crew_id=:id"), {"id": crew_id}).fetchall()
        agents = [_serialize_row(r) for r in agents_rows]
        
        # Fetch tasks
        tasks_rows = conn.execute(text("SELECT * FROM tasks WHERE crew_id=:id"), {"id": crew_id}).fetchall()
        tasks = [_serialize_row(r) for r in tasks_rows]
        
        # Resolve tool_ids from agents
        tool_ids = set()
        for a in agents:
            tids = a.get("tool_ids")
            if tids:
                tool_ids.update(tids if isinstance(tids, list) else (_json_load_template(tids, []) or []))
        
        # Resolve knowledge_source_ids from agents
        knowledge_ids = set()
        for a in agents:
            kids = a.get("knowledge_source_ids")
            if kids:
                knowledge_ids.update(kids if isinstance(kids, list) else (_json_load_template(kids, []) or []))
        
        # Fetch full tool records
        tools = []
        if tool_ids:
            tools_rows = conn.execute(text("SELECT * FROM tools WHERE id = ANY(:ids)"), {"ids": list(tool_ids)}).fetchall()
            tools = [_serialize_row(r) for r in tools_rows]
        
        # Fetch full knowledge records
        knowledge = []
        if knowledge_ids:
            know_rows = conn.execute(text("SELECT * FROM knowledge WHERE id = ANY(:ids)"), {"ids": list(knowledge_ids)}).fetchall()
            knowledge = [_serialize_row(r) for r in know_rows]
        
        # Build payload
        payload = {
            "crew": crew_dict,
            "agents": agents,
            "tasks": tasks,
            "tools": tools,
            "knowledge": knowledge
        }
        
        tname = template_name or f"{crew_dict.get('name', 'crew')}_template"
        
        # Upsert: if name exists, update it (this crew IS the template now)
        existing = conn.execute(text("SELECT id FROM crew_templates WHERE name=:name"), {"name": tname}).fetchone()
        if existing:
            conn.execute(
                text("UPDATE crew_templates SET crew_data=:data, source_crew_id=:sid, updated_at=NOW() WHERE id=:id"),
                {"data": json.dumps(payload), "sid": crew_id, "id": existing[0]}
            )
            tid = existing[0]
            msg = f"Template '{tname}' updated from crew {crew_id}"
        else:
            result = conn.execute(
                text("INSERT INTO crew_templates (name, description, crew_data, source_crew_id, created_at, updated_at) VALUES (:name, :desc, :data, :sid, NOW(), NOW()) RETURNING id"),
                {"name": tname, "desc": f"Exported from crew {crew_id}", "data": json.dumps(payload), "sid": crew_id}
            )
            tid = result.fetchone()[0]
            msg = f"Template '{tname}' created from crew {crew_id}"
        conn.commit()
    return json.dumps({"success": True, "template_id": tid, "message": msg})

@mcp.tool()
def crew_import(template_id: int, new_name: str = None) -> str:
    """Import a template into a live crew. Creates crew + agents + tasks + re-links tools/knowledge.
    If new_name provided, crew gets that name instead of template's crew name.
    """
    import session_manager
    with engine.connect() as conn:
        row = conn.execute(text("SELECT * FROM crew_templates WHERE id=:id"), {"id": template_id}).mappings().fetchone()
        if not row:
            return json.dumps({"error": "Template not found"})
        data = _json_load_template(row["crew_data"], {})
        crew_tpl = data.get("crew", {})
        agents_tpl = data.get("agents", [])
        tasks_tpl = data.get("tasks", [])
        tools_tpl = data.get("tools", [])
        knowledge_tpl = data.get("knowledge", [])
        
        # Create crew
        cname = _unique_table_name(conn, "crews", new_name or crew_tpl.get("name", "Imported Crew"), f"tpl{template_id}")
        result = conn.execute(
            text("INSERT INTO crews (name, goal, process, max_rpm, planning, manager_llm, is_active, created_at) VALUES (:name, :goal, :process, :max_rpm, :planning, :manager_llm, true, NOW()) RETURNING id"),
            {
                "name": cname, "goal": crew_tpl.get("goal", ""), "process": crew_tpl.get("process", "sequential"),
                "max_rpm": crew_tpl.get("max_rpm", 1000), "planning": crew_tpl.get("planning", False),
                "manager_llm": crew_tpl.get("manager_llm", "")
            }
        )
        new_crew_id = result.fetchone()[0]
        
        # Create tools if they don't exist (by name)
        tool_id_map = {}  # old_id -> new_id
        for t in tools_tpl:
            existing = conn.execute(text("SELECT id FROM tools WHERE name=:name"), {"name": t.get("name")}).fetchone()
            if existing:
                tool_id_map[t.get("id")] = existing[0]
            else:
                r = conn.execute(
                    text("INSERT INTO tools (name, description, code, is_active, created_at) VALUES (:name, :desc, :code, true, NOW()) RETURNING id"),
                    {"name": t.get("name"), "desc": t.get("description", ""), "code": t.get("code", "")}
                )
                tool_id_map[t.get("id")] = r.fetchone()[0]
        
        # Create knowledge if they don't exist (by name)
        knowledge_id_map = {}
        for k in knowledge_tpl:
            existing = conn.execute(text("SELECT id FROM knowledge WHERE name=:name"), {"name": k.get("name")}).fetchone()
            if existing:
                knowledge_id_map[k.get("id")] = existing[0]
            else:
                r = conn.execute(
                    text("INSERT INTO knowledge (name, content, source_type, source_path, description, created_at) VALUES (:name, :content, :stype, :spath, :desc, NOW()) RETURNING id"),
                    {"name": k.get("name"), "content": k.get("content", ""), "stype": k.get("source_type", "text"), "spath": k.get("source_path", "/tmp"), "desc": k.get("description", "")}
                )
                knowledge_id_map[k.get("id")] = r.fetchone()[0]
        
        # Create agents
        agent_id_map = {}
        for a in agents_tpl:
            old_tool_ids = a.get("tool_ids")
            if old_tool_ids and isinstance(old_tool_ids, str):
                old_tool_ids = _json_load_template(old_tool_ids, [])
            new_tool_ids = [tool_id_map.get(oid, oid) for oid in (old_tool_ids or [])]
            
            old_kids = a.get("knowledge_source_ids")
            if old_kids and isinstance(old_kids, str):
                old_kids = _json_load_template(old_kids, [])
            new_kids = [knowledge_id_map.get(oid, oid) for oid in (old_kids or [])]
            
            r = conn.execute(
                text("INSERT INTO agents (crew_id, name, role, goal, backstory, tool_ids, knowledge_source_ids, llm_model, is_active, created_at) VALUES (:crew_id, :name, :role, :goal, :backstory, :tool_ids, :knowledge_ids, :llm_model, true, NOW()) RETURNING id"),
                {
                    "crew_id": new_crew_id, "name": _unique_table_name(conn, "agents", a.get("name", a.get("role", "Agent")), f"crew{new_crew_id}"),
                    "role": a.get("role", ""), "goal": a.get("goal", ""), "backstory": a.get("backstory", ""),
                    "tool_ids": json.dumps(new_tool_ids),
                    "knowledge_ids": json.dumps(new_kids),
                    "llm_model": a.get("llm_model") or "minimax-m3:cloud"
                }
            )
            agent_id_map[a.get("id")] = r.fetchone()[0]
        
        # Create tasks
        for t in tasks_tpl:
            old_agent_id = t.get("agent_id")
            new_agent_id = agent_id_map.get(old_agent_id) if old_agent_id else None
            conn.execute(
                text("INSERT INTO tasks (crew_id, name, description, expected_output, agent_id, is_completed, created_at) VALUES (:crew_id, :name, :desc, :expected, :agent_id, false, NOW())"),
                {
                    "crew_id": new_crew_id, "name": _unique_table_name(conn, "tasks", t.get("name", "Task"), f"crew{new_crew_id}"), "desc": t.get("description", ""),
                    "expected": t.get("expected_output") or "Complete the task successfully", "agent_id": new_agent_id
                }
            )
        
        # Update crew links and template last_used_at
        new_agent_ids = list(agent_id_map.values())
        new_task_ids = [r[0] for r in conn.execute(text("SELECT id FROM tasks WHERE crew_id=:crew_id ORDER BY id"), {"crew_id": new_crew_id}).fetchall()]
        conn.execute(text("UPDATE crews SET agent_ids=:agent_ids, task_ids=:task_ids WHERE id=:crew_id"), {
            "crew_id": new_crew_id,
            "agent_ids": json.dumps([str(x) for x in new_agent_ids]),
            "task_ids": json.dumps([str(x) for x in new_task_ids]),
        })
        conn.execute(text("UPDATE crew_templates SET last_used_at=NOW() WHERE id=:id"), {"id": template_id})
        conn.commit()
    
    return json.dumps({"success": True, "crew_id": new_crew_id, "message": f"Crew '{cname}' imported from template {template_id}"})


# ═══════════════════════════════════════════════════════════════════════════
# SSE APP FACTORY - Für FastAPI Integration (NICHT als Mount!)
# ═══════════════════════════════════════════════════════════════════════════

@mcp.tool()
def searxng_search(query: str, max_results: int = 5) -> str:
    """Search the web using SearXNG meta search engine. Returns URLs and snippets.

    Validates query is non-empty and not too long. Handles 403/404/network
    errors gracefully (returns structured error, doesn't crash).
    """
    import urllib.request, urllib.parse

    # ── Input validation ──
    if not query or not query.strip():
        return json.dumps({"error": "query must not be empty", "results": []})
    query = query.strip()
    if len(query) > 200:
        return json.dumps({"error": "query must be ≤200 chars", "results": []})
    if max_results < 1 or max_results > 50:
        max_results = min(max(max_results, 1), 50)

    # Build the URL. SearXNG may not support format=json depending on config —
    # try JSON first, fall back to HTML scraping if 403.
    base = "http://searxng:8080/search"
    try:
        url = f"{base}?q={urllib.parse.quote(query)}&format=json&max_results={max_results}"
        req = urllib.request.Request(url, headers={'User-Agent': 'ShizoAI-Agent/1.0', 'Accept': 'application/json'})
        with urllib.request.urlopen(req, timeout=10) as r:
            data = json.loads(r.read().decode())
            results = data.get('results', [])[:max_results]
            out = [f"- {res.get('title', 'no title')}: {res.get('url', 'no url')}\n  {res.get('content', 'no content')[:300]}" for res in results]
            return json.dumps({"query": query, "results": out, "count": len(out), "source": "searxng"})
    except urllib.error.HTTPError as e:
        if e.code == 403:
            # SearXNG instance doesn't allow JSON format (often rate-limited or admin-disabled)
            return json.dumps({
                "error": f"SearXNG instance returned 403 Forbidden — JSON format may be disabled in SearXNG config. Use the HTML UI at /search?q={urllib.parse.quote(query)}",
                "results": [],
                "status": 403,
                "hint": "Ask admin to enable 'json' in searxng's settings.yml (search: formats: ['html', 'json'])",
            })
        elif e.code == 404:
            return json.dumps({"error": "SearXNG search endpoint not found", "results": [], "status": 404})
        else:
            return json.dumps({"error": f"SearXNG HTTP error: {e.code}", "results": [], "status": e.code})
    except Exception as e:
        return json.dumps({"error": f"Search failed: {e}", "results": []})


# ═══════════════════════════════════════════════════════════════════════════
# SSE APP FACTORY - Für FastAPI Integration (NICHT als Mount!)
# ═══════════════════════════════════════════════════════════════════════════

# Die Starlette App mit mount_path erzeugt absolute Pfade.
# MCPHub Client POSTet auf <host>/messages/ (ohne mount prefix).
# Fix: Wir verwenden mount_path='/' und fügen direkte FastAPI Routen hinzu.

def get_sse_app():
    """Return SSE Starlette app mit korrekten Pfaden."""
    # WICHTIG: mount_path='/' damit messages unter /messages/ erreichbar ist
    app = mcp.sse_app(mount_path='/')
    return app


def add_sse_routes(fastapi_app):
    """Add SSE routes directly to FastAPI app (preferred over mount)."""
    from starlette.routing import Route
    sse_starlette = mcp.sse_app(mount_path='/')
    
    # Register all routes from Starlette app into FastAPI
    for route in sse_starlette.routes:
        if isinstance(route, Route):
            # Add as API route with GET method
            fastapi_app.add_api_route(
                path=route.path,
                endpoint=route.endpoint,
                methods=["GET"],
                include_in_schema=False
            )
        else:
            # For Mount objects (sub-apps)
            fastapi_app.mount(route.path, route.app)
    
    logger.info(f"✅ SSE routes added: /sse, /messages/")
    return fastapi_app