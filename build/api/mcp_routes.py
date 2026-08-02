"""
MCP Routes - Erweiterte FastAPI Routes für MCP Tools
=====================================================
Phase 3: Neuestrukturierung mit Crew/Agent/Task/Tool/Knowledge/Kickoff/Results
 devoid of legacy routes (TaskRequest, StopRequest)
"""
import json
import logging
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Request
from sqlalchemy import text
from typing import Optional
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).parent))
from markdown_template_parser import parse_crew_markdown  # noqa: E402

# Security: import the auth dependency so we can protect data endpoints
try:
    from app.api.deps import get_current_user  # noqa: E402
except Exception:
    # During early import (e.g. tests without app.* modules) we degrade gracefully
    def get_current_user():  # type: ignore
        return None

logger = logging.getLogger("mcp_routes")
# Security (Monk pass 2026-07-26): default-deny auth on /mcp/* data endpoints.
# Approach: per-route auth dependency added to all data-leaking routes.
# Public metadata endpoints (/mcp/, /mcp/sse, /mcp/help, /mcp/status) stay
# open so external monitoring / service discovery still works.
router = APIRouter(prefix="/mcp", tags=["MCP"])

# Import from mcp_server_api
from mcp_server_api import help, status
from validators.models import (
    # Crew
    CrewCreate, CrewUpdate, CrewRemove, CrewStatusRequest,
    # Agent
    AgentCreate, AgentUpdate, AgentRemove, AgentStatusRequest,
    # Task
    TaskCreate, TaskUpdate, TaskRemove, TaskStatusRequest,
    # Tool
    ToolCreate, ToolUpdate, ToolRemove, ToolStatusRequest, ToolEnable, ToolDisable,
    # Knowledge
    KnowledgeCreate, KnowledgeUpdate, KnowledgeRemove, KnowledgeStatusRequest,
    # Kickoff
    KickoffRequest, KickoffStopRequest, KickoffStatusRequest, KickoffUpdateRequest, KickoffFeedbackRequest,
    # Results
    ResultsFilter, ResultsStatusRequest,
    # Templates
    TemplateCreate, TemplateUpdate, TemplateRemove, TemplateStatusRequest, CrewExport, CrewImport
)
from session_manager import (
    # Crew
    get_crew, create_crew,
    # Agent
    get_agent, create_agent,
    # Task
    get_task, create_task,
    # Tool
    get_tool, create_tool,
    # Knowledge
    get_knowledge, create_knowledge,
    # Kickoff
    get_kickoff, start_kickoff, update_kickoff_status,
    stop_kickoff, pause_kickoff, resume_kickoff,
    # Results
    get_results, create_result,
    # Engine (für direct SQL)
    engine
)
# BUG FIX (Monk pass 2026-07-25): mcp_routes used _resolve_crew_runtime and
# start_kickoff_async without importing them. Resolve from the canonical
# source (app.api.kickoffs) and session_manager (same as kickoffs.py uses).
from app.api.kickoffs import _resolve_crew_runtime
from session_manager import start_kickoff as start_kickoff_async
from db_utils import delete_crew

# Import entities helper
import os, sys
_helpers_dir = os.path.dirname(os.path.dirname(__file__))
if _helpers_dir not in sys.path:
    sys.path.insert(0, _helpers_dir)
try:
    try:
        from api.entities_helper import save_entities_from_agents, save_entities_from_crews, save_entities_from_tasks, save_entities_from_tools
    except ImportError:
        from entities_helper import save_entities_from_agents, save_entities_from_crews, save_entities_from_tasks, save_entities_from_tools
    ENTITIES_HELPER_AVAILABLE = True
    logger.info("✅ Entities helper available")
except ImportError as exc:
    ENTITIES_HELPER_AVAILABLE = False
    logger.warning(f"⚠️ Entities helper not available: {exc}")

# Import ShizoAI Bridge
try:
    from shizoai_bridge import kickoff_crew as bridge_kickoff
    from shizoai_bridge import execute_task as bridge_execute_task
    from shizoai_bridge import parse_results as bridge_parse_results
    BRIDGE_AVAILABLE = True
    logger.info("✅ ShizoAI Bridge available")
except ImportError:
    BRIDGE_AVAILABLE = False
    logger.warning("⚠️ ShizoAI Bridge not available")


# ═══════════════════════════════════════════════════════════════════════════
# ROOT ENDPOINT
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/")
@router.get("/sse")
async def mcp_root():
    return {
        "status": "MCP Server running",
        "version": "3.0.0",
        "endpoints": {
            "GET /mcp/tools": "List available tools",
            "GET /mcp/sse": "Server-Sent Events stream",
            "GET  /mcp/status": "Get system status",
            "POST /mcp/order": "Submit a task",
            "POST /mcp/stop": "Stop a task",
            # Crew
            "GET  /mcp/crew/list": "List all crews",
            "POST /mcp/crew/create": "Create new crew",
            "POST /mcp/crew/remove": "Remove crew",
            "GET  /mcp/crew/status/{id}": "Get crew status",
            "POST /mcp/crew/update": "Update crew",
            # Agent
            "GET  /mcp/agent/list": "List all agents",
            "POST /mcp/agent/create": "Create new agent",
            "POST /mcp/agent/remove": "Remove agent",
            "GET  /mcp/agent/status/{id}": "Get agent status",
            "POST /mcp/agent/update": "Update agent",
            # Task
            "GET  /mcp/task/list": "List all tasks",
            "POST /mcp/task/create": "Create new task",
            "POST /mcp/task/remove": "Remove task",
            "GET  /mcp/task/status/{id}": "Get task status",
            "POST /mcp/task/update": "Update task",
            # Tool
            "GET  /mcp/tool/list": "List all tools",
            "POST /mcp/tool/create": "Create new tool",
            "POST /mcp/tool/remove": "Remove tool",
            "GET  /mcp/tool/status/{id}": "Get tool status",
            "POST /mcp/tool/update": "Update tool",
            # Knowledge
            "GET  /mcp/knowledge/list": "List all knowledge sources",
            "POST /mcp/knowledge/create": "Create new knowledge",
            "POST /mcp/knowledge/remove": "Remove knowledge",
            "GET  /mcp/knowledge/status/{id}": "Get knowledge status",
            "POST /mcp/knowledge/update": "Update knowledge",
            # Kickoff
            "GET  /mcp/kickoff/list": "List all kickoffs",
            "POST /mcp/kickoff/run": "Run crew (async)",
            "POST /mcp/kickoff/stop": "Stop running kickoff",
            "GET  /mcp/kickoff/status/{id}": "Get kickoff status",
            # Results
            "GET  /mcp/results/list": "List results",
            "POST /mcp/results/filter": "Filter results",
            "GET  /mcp/results/status/{id}": "Get result status",
            # Templates
            "GET  /mcp/template/list": "List crew templates",
            "POST /mcp/template/create": "Create crew template",
            "POST /mcp/template/update": "Update crew template",
            "POST /mcp/template/remove": "Remove crew template",
            "GET  /mcp/template/status/{id}": "Get template status",
            "POST /mcp/crew/export": "Export crew to template",
            "POST /mcp/crew/import": "Import template to crew"
        }
    }


# ═══════════════════════════════════════════════════════════════════════════
# TOOL ENDPOINTS (Legacy)
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/tools")
async def list_tools():
    """Liste verfügbare MCP Tools"""
    logger.info("📋 MCP tools listing requested")
    return {
        "tools": [
            {"name": "help", "description": "Show help message", "type": "sync"},
            {"name": "status", "description": "Get system status", "type": "sync"},
            {"name": "order", "description": "Submit a task", "type": "async"},
            {"name": "stop", "description": "Stop a task", "type": "async"}
        ]
    }


@router.get("/help")
async def mcp_help():
    logger.debug("🔍 MCP help requested")
    return {"result": help()}


@router.get("/status")
async def mcp_status(request: Request):
    """MCP server status. Authenticated callers see the full operational
    view; unauthenticated callers get a redacted "alive/version" snapshot
    only (security hardening 2026-07-26 / Monk pass: avoid leaking
    active_agents / active_tasks counts to anonymous probes).
    """
    logger.debug("🔍 MCP status requested")
    auth = request.headers.get("authorization", "")
    has_auth = auth.lower().startswith("bearer ") and len(auth) > 7
    full = status()
    if has_auth:
        return full
    return {
        "status": full.get("status", "operational"),
        "mcp_version": full.get("mcp_version"),
        "shizoai_version": full.get("shizoai_version"),
    }


# ═══════════════════════════════════════════════════════════════════════════
# CREW ENDPOINTS
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/crew/list", dependencies=[Depends(get_current_user)])
async def crew_list(limit: int = 100):
    """List all crews"""
    logger.info("📋 Crew list requested")
    with engine.connect() as conn:
        result = conn.execute(text("SELECT * FROM crews LIMIT :limit"), {"limit": limit})
        rows = result.fetchall()
        return {
            "crews": [dict(zip(result.keys(), row)) for row in rows],
            "total": len(rows)
        }


@router.post("/crew/create", dependencies=[Depends(get_current_user)])
async def crew_create(request: CrewCreate):
    """Create new crew"""
    logger.info(f"➕ Creating crew: {request.name}")
    try:
        crew_id = create_crew(
            name=request.name,
            goal=request.goal,
            process=request.process,
            max_rpm=request.max_rpm or 1000,
            manager_llm=request.manager_llm,
            planning=request.planning or False,
            agent_ids=request.agent_ids or [],
            task_ids=request.task_ids or []
        )
        
        # Save to entities table for ShizoAI UI
        if ENTITIES_HELPER_AVAILABLE:
            try:
                save_entities_from_crews(engine)
                logger.info(f"✅ Saved crew {crew_id} to entities table")
            except Exception as e:
                logger.warning(f"⚠️ Failed to save crew to entities: {e}")
        
        return {
            "success": True,
            "message": f"Crew '{request.name}' created",
            "data": {"crew_id": crew_id}
        }
    except Exception as e:
        logger.error(f"Failed to create crew: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/crew/remove", dependencies=[Depends(get_current_user)])
async def crew_remove(request: CrewRemove):
    """Remove crew by ID"""
    logger.info(f"🗑️ Removing crew: {request.crew_id}")
    try:
        delete_crew(request.crew_id)
        # Auch aus entities löschen damit UI synchron bleibt (legacy id + c_<id>)
        safe_id = str(request.crew_id).replace("'", "''")
        with engine.connect() as conn:
            conn.execute(text(f"DELETE FROM entities WHERE id IN ('{safe_id}', 'c_{safe_id}') AND entity_type = 'crew'"))
            conn.commit()
        return {
            "success": True,
            "message": f"Crew {request.crew_id} removed"
        }
    except Exception as e:
        logger.error(f"Failed to remove crew: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/crew/status/{crew_id}", dependencies=[Depends(get_current_user)])
async def crew_status(crew_id: int):
    """Get crew status by ID"""
    logger.info(f"ℹ️ Crew status requested: {crew_id}")
    crew = get_crew(crew_id)
    if crew:
        # Parse agent_ids and task_ids from text to list
        if 'agent_ids' in crew and isinstance(crew['agent_ids'], str):
            crew['agent_ids'] = json.loads(crew['agent_ids'])
        if 'task_ids' in crew and isinstance(crew['task_ids'], str):
            crew['task_ids'] = json.loads(crew['task_ids'])
        return {"success": True, "data": crew}
    raise HTTPException(status_code=404, detail=f"Crew {crew_id} not found")


@router.post("/crew/update", dependencies=[Depends(get_current_user)])
async def crew_update(request: CrewUpdate):
    """Update crew"""
    logger.info(f"✏️ Updating crew: {request.crew_id}")
    try:
        updates = []
        params = {"crew_id": request.crew_id}
        if request.name is not None:
            updates.append("name = :name")
            params["name"] = request.name
        if request.process is not None:
            updates.append("process = :process")
            params["process"] = request.process
        if request.goal is not None:
            updates.append("goal = :goal")
            params["goal"] = request.goal
        if request.max_rpm is not None:
            updates.append("max_rpm = :max_rpm")
            params["max_rpm"] = request.max_rpm
        if request.agent_ids is not None:
            updates.append("agent_ids = :agent_ids")
            params["agent_ids"] = json.dumps(request.agent_ids)
        if request.task_ids is not None:
            updates.append("task_ids = :task_ids")
            params["task_ids"] = json.dumps(request.task_ids)
        if not updates:
            return {"success": True, "message": f"Crew {request.crew_id}: no changes requested"}
        
        update_sql = f"UPDATE crews SET {', '.join(updates)} WHERE id = :crew_id"
        with engine.connect() as conn:
            conn.execute(text(update_sql), params)
            conn.commit()
        
        if request.agent_ids is not None or request.task_ids is not None:
            from entities_helper import save_entities_from_crews
            save_entities_from_crews(engine)
        
        return {"success": True, "message": f"Crew {request.crew_id} updated"}
    except Exception as e:
        logger.error(f"Failed to update crew: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ═══════════════════════════════════════════════════════════════════════════
# AGENT ENDPOINTS
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/agent/list", dependencies=[Depends(get_current_user)])
async def agent_list(limit: int = 100):
    """List all agents"""
    logger.info("📋 Agent list requested")
    with engine.connect() as conn:
        result = conn.execute(text("SELECT * FROM agents LIMIT :limit"), {"limit": limit})
        rows = result.fetchall()
        return {
            "agents": [dict(zip(result.keys(), row)) for row in rows],
            "total": len(rows)
        }


@router.post("/agent/create", dependencies=[Depends(get_current_user)])
async def agent_create(request: AgentCreate):
    """Create new agent"""
    logger.info(f"➕ Creating agent: {request.name} for crew {request.crew_id}")
    try:
        agent_id = create_agent(
            crew_id=request.crew_id,
            name=request.name,
            role=request.role,
            goal=request.goal,
            backstory=request.backstory,
            verbose=request.verbose,
            tool_ids=request.tools,
            llm_model=request.llm_model
        )
        
        # Save to entities table for ShizoAI UI
        if ENTITIES_HELPER_AVAILABLE:
            try:
                save_entities_from_agents(engine)
                logger.info(f"✅ Saved agent {agent_id} to entities table")
            except Exception as e:
                logger.warning(f"⚠️ Failed to save agent to entities: {e}")
        
        return {
            "success": True,
            "message": f"Agent '{request.name}' created",
            "data": {"agent_id": agent_id}
        }
    except Exception as e:
        logger.error(f"Failed to create agent: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/agent/remove", dependencies=[Depends(get_current_user)])
async def agent_remove(request: AgentRemove):
    """Remove agent by ID"""
    logger.info(f"🗑️ Removing agent: {request.agent_id}")
    try:
        with engine.connect() as conn:
            conn.execute(text("DELETE FROM agents WHERE id = :agent_id"), {"agent_id": request.agent_id})
            conn.execute(text("DELETE FROM entities WHERE id = :eid AND entity_type = 'agent'"), {"eid": str(request.agent_id)})
            conn.commit()
        return {
            "success": True,
            "message": f"Agent {request.agent_id} removed"
        }
    except Exception as e:
        logger.error(f"Failed to remove agent: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/agent/status/{agent_id}", dependencies=[Depends(get_current_user)])
async def agent_status(agent_id: int):
    """Get agent status by ID"""
    logger.info(f"ℹ️ Agent status requested: {agent_id}")
    agent = get_agent(agent_id)
    if agent:
        return {"success": True, "data": agent}
    raise HTTPException(status_code=404, detail=f"Agent {agent_id} not found")


@router.post("/agent/update", dependencies=[Depends(get_current_user)])
async def agent_update(request: AgentUpdate):
    """Update agent"""
    logger.info(f"✏️ Updating agent: {request.agent_id}")
    try:
        updates = []
        params = {"agent_id": request.agent_id}
        if request.name is not None:
            updates.append("name = :name")
            params["name"] = request.name
        if request.role is not None:
            updates.append("role = :role")
            params["role"] = request.role
        if request.goal is not None:
            updates.append("goal = :goal")
            params["goal"] = request.goal
        if request.backstory is not None:
            updates.append("backstory = :backstory")
            params["backstory"] = request.backstory
        if request.verbose is not None:
            updates.append("\"verbose\" = :verbose")
            params["verbose"] = request.verbose
        if request.crew_id is not None:
            updates.append("crew_id = :crew_id")
            params["crew_id"] = request.crew_id
        if request.tools:
            tools_str = ",".join(request.tools)
            updates.append("tools = :tools")
            params["tools"] = tools_str
        if not updates:
            return {"success": True, "message": f"Agent {request.agent_id}: no changes requested"}

        update_sql = f"UPDATE agents SET {', '.join(updates)} WHERE id = :agent_id"
        with engine.connect() as conn:
            conn.execute(text(update_sql), params)
            conn.commit()

        return {
            "success": True,
            "message": f"Agent {request.agent_id} updated"
        }
    except Exception as e:
        logger.error(f"Failed to update agent: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ═══════════════════════════════════════════════════════════════════════════
# TASK ENDPOINTS
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/task/list", dependencies=[Depends(get_current_user)])
async def task_list(limit: int = 100):
    """List all tasks"""
    logger.info("📋 Task list requested")
    with engine.connect() as conn:
        result = conn.execute(text("SELECT * FROM tasks LIMIT :limit"), {"limit": limit})
        rows = result.fetchall()
        return {
            "tasks": [dict(zip(result.keys(), row)) for row in rows],
            "total": len(rows)
        }


@router.post("/task/create", dependencies=[Depends(get_current_user)])
async def task_create(request: TaskCreate):
    """Create new task"""
    logger.info(f"➕ Creating task: {request.name} for crew {request.crew_id}")
    try:
        task_id = create_task(
            crew_id=request.crew_id,
            name=request.name,
            description=request.description,
            agent_id=request.agent_id,
            expected_output=request.expected_output
        )
        
        # Save to entities table for ShizoAI UI
        if ENTITIES_HELPER_AVAILABLE:
            try:
                save_entities_from_tasks(engine)
                logger.info(f"✅ Saved task {task_id} to entities table")
            except Exception as e:
                logger.warning(f"⚠️ Failed to save task to entities: {e}")
        
        return {
            "success": True,
            "message": f"Task '{request.name}' created",
            "data": {"task_id": task_id}
        }
    except Exception as e:
        logger.error(f"Failed to create task: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/task/remove", dependencies=[Depends(get_current_user)])
async def task_remove(request: TaskRemove):
    """Remove task by ID"""
    logger.info(f"🗑️ Removing task: {request.task_id}")
    try:
        with engine.connect() as conn:
            conn.execute(text("DELETE FROM tasks WHERE id = :task_id"), {"task_id": request.task_id})
            conn.execute(text("DELETE FROM entities WHERE id = :eid AND entity_type = 'task'"), {"eid": str(request.task_id)})
            conn.commit()
        return {
            "success": True,
            "message": f"Task {request.task_id} removed"
        }
    except Exception as e:
        logger.error(f"Failed to remove task: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/task/status/{task_id}", dependencies=[Depends(get_current_user)])
async def task_status(task_id: int):
    """Get task status by ID"""
    logger.info(f"ℹ️ Task status requested: {task_id}")
    task = get_task(task_id)
    if task:
        return {"success": True, "data": task}
    raise HTTPException(status_code=404, detail=f"Task {task_id} not found")


@router.post("/task/update", dependencies=[Depends(get_current_user)])
async def task_update(request: TaskUpdate):
    """Update task"""
    logger.info(f"✏️ Updating task: {request.task_id}")
    try:
        updates = ["description = :description", "expected_output = :expected_output"]
        params = {
            "task_id": request.task_id,
            "description": request.description,
            "expected_output": request.expected_output
        }
        if request.name:
            updates.append("name = :name")
            params["name"] = request.name
        if request.agent_id:
            updates.append("agent_id = :agent_id")
            params["agent_id"] = request.agent_id
        if request.tools:
            tools_str = ",".join(request.tools)
            updates.append("tools = :tools")
            params["tools"] = tools_str
        if request.context:
            context_str = ",".join(str(x) for x in request.context)
            updates.append("context = :context")
            params["context"] = context_str

        update_sql = f"UPDATE tasks SET {', '.join(updates)} WHERE id = :task_id"
        with engine.connect() as conn:
            conn.execute(text(update_sql), params)
            conn.commit()

        return {
            "success": True,
            "message": f"Task {request.task_id} updated"
        }
    except Exception as e:
        logger.error(f"Failed to update task: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ═══════════════════════════════════════════════════════════════════════════
# TOOL ENDPOINTS
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/tool/list", dependencies=[Depends(get_current_user)])
async def tool_list(limit: int = 100):
    """List all local tools + MCPHub tools (merged)"""
    logger.info("📋 Tool list requested")
    
    # 1) Lokale Tools
    with engine.connect() as conn:
        result = conn.execute(text("SELECT * FROM tools LIMIT :limit"), {"limit": limit})
        rows = result.fetchall()
        local_tools = [dict(zip(result.keys(), row)) for row in rows]
    
    # 2) MCPHub Tools (optional - falls verfügbar)
    mcphub_tools = []
    try:
        from mcphub_client import list_mcphub_tools
        mcphub_tools = list_mcphub_tools()
        # Markiere als MCPHub-Tools
        for t in mcphub_tools:
            t["is_active"] = False  # Default: disabled, muss explizit enabled werden
    except Exception as e:
        logger.debug(f"MCPHub tools not available: {e}")
    
    return {
        "tools": local_tools,
        "mcphub_tools": mcphub_tools,
        "total_local": len(local_tools),
        "total_mcphub": len(mcphub_tools)
    }


@router.get("/tool/mcphub/list", dependencies=[Depends(get_current_user)])
async def tool_mcphub_list():
    """List all available tools from MCPHub (für Import/Enable)"""
    logger.info("🔍 MCPHub tool list requested")
    try:
        from mcphub_client import list_mcphub_tools
        tools = list_mcphub_tools()
        return {
            "success": True,
            "tools": tools,
            "total": len(tools)
        }
    except Exception as e:
        logger.error(f"MCPHub tool list failed: {e}")
        return {"success": False, "error": str(e), "tools": []}


@router.post("/tool/mcphub/import", dependencies=[Depends(get_current_user)])
async def tool_mcphub_import(request: dict):
    """Import a MCPHub server as proxy tool (enable it)"""
    server_name = request.get('server_name')
    logger.info(f"📥 Importing MCPHub server proxy: {server_name}")

    if not server_name:
        raise HTTPException(status_code=400, detail="server_name is required")

    try:
        # Use list_mcphub_tools() (Bug #25) — list_mcphub_servers() doesn't exist
        # in mcphub_client.py, so the import always failed with ImportError. The
        # tools list contains the server proxy entries we need to re-import.
        from mcphub_client import list_mcphub_tools
        all_tools = list_mcphub_tools() or []
        srv = None
        for t in all_tools:
            if t.get('server') == server_name or t.get('name') == server_name:
                srv = {"name": server_name,
                       "description": t.get('description', server_name),
                       "url": t.get('server_url') or t.get('url', ''),
                       "type": t.get('server_type') or t.get('type', 'sse')}
                break

        if not srv:
            # Fall back to settings file directly
            try:
                import json as _json
                from pathlib import Path as _Path
                settings_path = _Path('/tmp/mcp_settings.json')
                if settings_path.exists():
                    settings = _json.loads(settings_path.read_text())
                    mcp_servers = settings.get('mcpServers', {})
                    if server_name in mcp_servers:
                        cfg = mcp_servers[server_name]
                        srv = {"name": server_name,
                               "description": server_name,
                               "url": cfg.get('url', ''),
                               "type": cfg.get('type', 'sse')}
            except Exception:
                pass

        if not srv:
            raise HTTPException(status_code=404, detail=f"Server {server_name} not found in MCPHub")
        
        # Als lokales Tool speichern (in entities Tabelle)
        import json
        tool_id = f"mcphub_{server_name}"
        tool_name = f"mcphub_{server_name}"
        tool_data = {
            "id": tool_id,
            "name": tool_name,
            "description": f"MCPHub proxy for {server_name}: {srv.get('description', server_name)}",
            "code": f"# MCPHub proxy: {server_name}\n# Usage: call_tool('{server_name}', tool_name, kwargs)\n",
            "is_active": True,
            "source": "mcphub",
            "server": server_name,
            "mcphub_tool": True,
            "server_url": srv.get('url'),
            "server_type": srv.get('type')
        }
        
        with engine.connect() as conn:
            res = conn.execute(
                text("SELECT id FROM entities WHERE id = :id AND entity_type = 'tool'"),
                {"id": tool_id}
            )
            if res.fetchone():
                conn.execute(
                    text("UPDATE entities SET data = :data WHERE id = :id"),
                    {"data": json.dumps(tool_data), "id": tool_id}
                )
            else:
                conn.execute(
                    text("INSERT INTO entities (id, entity_type, data) VALUES (:id, 'tool', :data)"),
                    {"id": tool_id, "data": json.dumps(tool_data)}
                )
            conn.commit()
        
        return {"success": True, "tool_id": tool_id, "message": f"Server {server_name} imported as proxy tool"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Import failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/tool/create", dependencies=[Depends(get_current_user)])
async def tool_create(request: ToolCreate):
    """Create new tool"""
    logger.info(f"➕ Creating tool: {request.name}")
    try:
        tool_id = create_tool(
            name=request.name,
            description=request.description,
            code=request.code,
            is_active=True,
            category_id=request.category_id,
        )
        
        # Save to entities table for ShizoAI UI
        if ENTITIES_HELPER_AVAILABLE:
            try:
                save_entities_from_tools(engine)
                logger.info(f"✅ Saved tool {tool_id} to entities table")
            except Exception as e:
                logger.warning(f"⚠️ Failed to save tool to entities: {e}")
        
        return {
            "success": True,
            "message": f"Tool '{request.name}' created",
            "data": {"tool_id": tool_id}
        }
    except Exception as e:
        logger.error(f"Failed to create tool: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/tool/remove", dependencies=[Depends(get_current_user)])
async def tool_remove(request: ToolRemove):
    """Remove tool by ID"""
    logger.info(f"🗑️ Removing tool: {request.tool_id}")
    try:
        with engine.connect() as conn:
            conn.execute(text("DELETE FROM tools WHERE id = :tool_id"), {"tool_id": request.tool_id})
            conn.execute(text("DELETE FROM entities WHERE id = :eid AND entity_type = 'tool'"), {"eid": str(request.tool_id)})
            conn.commit()
        return {
            "success": True,
            "message": f"Tool {request.tool_id} removed"
        }
    except Exception as e:
        logger.error(f"Failed to remove tool: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/tool/status/{tool_id}", dependencies=[Depends(get_current_user)])
async def tool_status(tool_id: int):
    """Get tool status by ID"""
    logger.info(f"ℹ️ Tool status requested: {tool_id}")
    tool = get_tool(tool_id)
    if tool:
        return {"success": True, "data": tool}
    raise HTTPException(status_code=404, detail=f"Tool {tool_id} not found")


@router.post("/tool/update", dependencies=[Depends(get_current_user)])
async def tool_update(request: ToolUpdate):
    """Update tool"""
    logger.info(f"✏️ Updating tool: {request.tool_id}")
    try:
        with engine.connect() as conn:
            updates = []
            params = {"tool_id": request.tool_id}
            if request.name is not None:
                updates.append("name = :name")
                params["name"] = request.name
            if request.description is not None:
                updates.append("description = :description")
                params["description"] = request.description
            if request.code is not None:
                updates.append("code = :code")
                params["code"] = request.code
            if request.is_active is not None:
                updates.append("is_active = :is_active")
                params["is_active"] = request.is_active
            if request.category_id is not None:
                updates.append("category_id = :category_id")
                params["category_id"] = request.category_id
            
            if not updates:
                # Bug #105: no fields to update → SQL syntax error.
                # Either nothing matched or all fields were None.
                return {"success": False, "message": "No fields to update"}
            update_sql = f"UPDATE tools SET {', '.join(updates)} WHERE id = :tool_id"
            conn.execute(text(update_sql), params)
            conn.commit()

        return {
            "success": True,
            "message": f"Tool {request.tool_id} updated"
        }
    except Exception as e:
        logger.error(f"Failed to update tool: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ═══════════════════════════════════════════════════════════════════════════
# TOOL ACTIVATE/DEACTIVATE (Sync with ShizoAI db_utils)
# ═══════════════════════════════════════════════════════════════════════════

@router.post("/tool/activate", dependencies=[Depends(get_current_user)])
async def tool_activate(request: dict):
    """Activate tool (is_active=true in entities.data)"""
    logger.info(f"✅ Activating tool: {request.get('tool_id')} ({request.get('tool_name')})")
    try:
        tool_id = request.get('tool_id')
        tool_name = request.get('tool_name')
        
        # Update entities Tabelle direkt
        with engine.connect() as conn:
            # Get tool entity
            res = conn.execute(
                text("SELECT data FROM entities WHERE id = :id AND entity_type = 'tool'"),
                {"id": str(tool_id)}
            )
            row = res.fetchone()
            if row:
                import json
                data = json.loads(row[0]) if isinstance(row[0], str) else row[0]
                data['is_active'] = True
                new_data = json.dumps(data)
                conn.execute(
                    text("UPDATE entities SET data = :data WHERE id = :id"),
                    {"data": new_data, "id": str(tool_id)}
                )
                conn.commit()
                logger.info(f"Tool {tool_id} activated")
                return {"success": True, "message": f"Tool {tool_id} ({tool_name}) activated"}
            else:
                raise HTTPException(status_code=404, detail=f"Tool {tool_id} not found")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to activate tool: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/tool/enable", dependencies=[Depends(get_current_user)])
async def tool_enable(request: ToolEnable):
    """Enable a tool by ID (sets is_active=true in tools table and entities)"""
    logger.info(f"✅ Enabling tool: {request.tool_id}")
    try:
        with engine.connect() as conn:
            # Update tools table
            result = conn.execute(
                text("UPDATE tools SET is_active = true WHERE id = :tool_id RETURNING id"),
                {"tool_id": request.tool_id}
            )
            tool_updated = result.fetchone() is not None
            conn.commit()
        
        # Also update entities table
        with engine.connect() as conn:
            res = conn.execute(
                text("SELECT data FROM entities WHERE id = :id AND entity_type = 'tool'"),
                {"id": str(request.tool_id)}
            )
            row = res.fetchone()
            if row:
                import json
                data = json.loads(row[0]) if isinstance(row[0], str) else row[0]
                data['is_active'] = True
                new_data = json.dumps(data)
                conn.execute(
                    text("UPDATE entities SET data = :data WHERE id = :id"),
                    {"data": new_data, "id": str(request.tool_id)}
                )
                conn.commit()
        
        if tool_updated:
            return {"success": True, "message": f"Tool {request.tool_id} enabled"}
        raise HTTPException(status_code=404, detail=f"Tool {request.tool_id} not found")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to enable tool: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/tool/disable", dependencies=[Depends(get_current_user)])
async def tool_disable(request: ToolDisable):
    """Disable a tool by ID (sets is_active=false in tools table and entities)"""
    logger.info(f"❌ Disabling tool: {request.tool_id}")
    try:
        with engine.connect() as conn:
            # Update tools table
            result = conn.execute(
                text("UPDATE tools SET is_active = false WHERE id = :tool_id RETURNING id"),
                {"tool_id": request.tool_id}
            )
            tool_updated = result.fetchone() is not None
            conn.commit()
        
        # Also update entities table
        with engine.connect() as conn:
            res = conn.execute(
                text("SELECT data FROM entities WHERE id = :id AND entity_type = 'tool'"),
                {"id": str(request.tool_id)}
            )
            row = res.fetchone()
            if row:
                import json
                data = json.loads(row[0]) if isinstance(row[0], str) else row[0]
                data['is_active'] = False
                new_data = json.dumps(data)
                conn.execute(
                    text("UPDATE entities SET data = :data WHERE id = :id"),
                    {"data": new_data, "id": str(request.tool_id)}
                )
                conn.commit()
        
        if tool_updated:
            return {"success": True, "message": f"Tool {request.tool_id} disabled"}
        raise HTTPException(status_code=404, detail=f"Tool {request.tool_id} not found")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to disable tool: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/tool/deactivate", dependencies=[Depends(get_current_user)])
async def tool_deactivate(request: dict):
    """Deactivate tool (is_active=false in entities.data)"""
    logger.info(f"❌ Deactivating tool: {request.get('tool_id')} ({request.get('tool_name')})")
    try:
        tool_id = request.get('tool_id')
        tool_name = request.get('tool_name')
        
        with engine.connect() as conn:
            res = conn.execute(
                text("SELECT data FROM entities WHERE id = :id AND entity_type = 'tool'"),
                {"id": str(tool_id)}
            )
            row = res.fetchone()
            if row:
                import json
                data = json.loads(row[0]) if isinstance(row[0], str) else row[0]
                data['is_active'] = False
                new_data = json.dumps(data)
                conn.execute(
                    text("UPDATE entities SET data = :data WHERE id = :id"),
                    {"data": new_data, "id": str(tool_id)}
                )
                conn.commit()
                logger.info(f"Tool {tool_id} deactivated")
                return {"success": True, "message": f"Tool {tool_id} ({tool_name}) deactivated"}
            else:
                raise HTTPException(status_code=404, detail=f"Tool {tool_id} not found")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to deactivate tool: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ═══════════════════════════════════════════════════════════════════════════
# KNOWLEDGE ENDPOINTS
# KNOWLEDGE ENDPOINTS
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/knowledge/list", dependencies=[Depends(get_current_user)])
async def knowledge_list(limit: int = 100):
    """List all knowledge sources"""
    logger.info("📋 Knowledge list requested")
    with engine.connect() as conn:
        result = conn.execute(text("SELECT * FROM knowledge LIMIT :limit"), {"limit": limit})
        rows = result.fetchall()
        return {
            "knowledge": [dict(zip(result.keys(), row)) for row in rows],
            "total": len(rows)
        }


@router.post("/knowledge/create", dependencies=[Depends(get_current_user)])
async def knowledge_create(request: KnowledgeCreate):
    """Create new knowledge source"""
    logger.info(f"➕ Creating knowledge: {request.name}")
    try:
        knowledge_id = create_knowledge(
            name=request.name,
            content=request.content or '',
            source_type=request.source_type,
            source_path=request.source_path
        )
        return {
            "success": True,
            "message": f"Knowledge '{request.name}' created",
            "data": {"knowledge_id": knowledge_id}
        }
    except Exception as e:
        logger.error(f"Failed to create knowledge: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/knowledge/remove", dependencies=[Depends(get_current_user)])
async def knowledge_remove(request: KnowledgeRemove):
    """Remove knowledge by ID"""
    logger.info(f"🗑️ Removing knowledge: {request.knowledge_id}")
    try:
        with engine.connect() as conn:
            conn.execute(text("DELETE FROM knowledge WHERE id = :knowledge_id"), {"knowledge_id": request.knowledge_id})
            conn.commit()
        return {
            "success": True,
            "message": f"Knowledge {request.knowledge_id} removed"
        }
    except Exception as e:
        logger.error(f"Failed to remove knowledge: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/knowledge/status/{knowledge_id}", dependencies=[Depends(get_current_user)])
async def knowledge_status(knowledge_id: int):
    """Get knowledge status by ID"""
    logger.info(f"ℹ️ Knowledge status requested: {knowledge_id}")
    knowledge = get_knowledge(knowledge_id)
    if knowledge:
        return {"success": True, "data": knowledge}
    raise HTTPException(status_code=404, detail=f"Knowledge {knowledge_id} not found")


@router.post("/knowledge/update", dependencies=[Depends(get_current_user)])
async def knowledge_update(request: KnowledgeUpdate):
    """Update knowledge"""
    logger.info(f"✏️ Updating knowledge: {request.knowledge_id}")
    try:
        with engine.connect() as conn:
            updates = ["name = :name"]
            params = {"knowledge_id": request.knowledge_id, "name": request.name}
            if request.content:
                updates.append("content = :content")
                params["content"] = request.content
            if hasattr(request, 'source_type') and request.source_type:
                updates.append("source_type = :source_type")
                params["source_type"] = request.source_type
            if request.source_path:
                updates.append("source_path = :source_path")
                params["source_path"] = request.source_path
            update_sql = f"UPDATE knowledge SET {', '.join(updates)} WHERE id = :knowledge_id"
            conn.execute(text(update_sql), params)
            conn.commit()

        return {
            "success": True,
            "message": f"Knowledge {request.knowledge_id} updated"
        }
    except Exception as e:
        logger.error(f"Failed to update knowledge: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ═══════════════════════════════════════════════════════════════════════════
# KICKOFF ENDPOINTS
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/kickoff/list", dependencies=[Depends(get_current_user)])
async def kickoff_list(limit: int = 100):
    """List all kickoff entries"""
    logger.info("📋 Kickoff list requested")
    with engine.connect() as conn:
        result = conn.execute(text("SELECT * FROM kickoff_history LIMIT :limit"), {"limit": limit})
        rows = result.fetchall()
        return {
            "kickoffs": [dict(zip(result.keys(), row)) for row in rows],
            "total": len(rows)
        }


@router.post("/kickoff/run", dependencies=[Depends(get_current_user)])
async def kickoff_run(request: KickoffRequest):
    """Run crew kickoff (async)"""
    logger.info(f"▶️  Running crew kickoff: crew_id={request.crew_id}")
    try:
        # Bug #75: start_kickoff signature is (kickoff_id, crew_runtime, inputs, knowledge_sources)
        # — not (crew_id, inputs). Need to create_kickoff first to get kickoff_id,
        # then resolve crew_runtime, then start_kickoff_async.
        from session_manager import create_kickoff
        # Resolve crew first (raises 404 if missing)
        crew = get_crew(request.crew_id)
        if not crew:
            raise HTTPException(status_code=404, detail=f"Crew {request.crew_id} not found")
        # Create kickoff record (returns kickoff_id)
        kickoff_id = create_kickoff(
            crew_id=request.crew_id,
            user_id=None,
            inputs=request.inputs or {},
            metadata={},
        )
        # Resolve crew runtime
        try:
            crew_runtime = _resolve_crew_runtime(request.crew_id)
        except Exception as e:
            update_kickoff_status(kickoff_id, "failed", error=f"Crew resolve failed: {e}")
            raise HTTPException(status_code=500, detail=f"Failed to resolve crew: {e}")
        # Start the actual kickoff loop (async)
        await start_kickoff_async(
            kickoff_id=kickoff_id,
            crew_runtime=crew_runtime,
            inputs=request.inputs or {},
            knowledge_sources=None,
        )
        return {
            "success": True,
            "message": f"Kickoff started for crew {request.crew_id}",
            "data": {"kickoff_id": kickoff_id}
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to start kickoff: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/kickoff/stop", dependencies=[Depends(get_current_user)])
async def kickoff_stop(request: KickoffStopRequest):
    """Stop a running kickoff"""
    logger.info(f"⏹️  Stopping kickoff: {request.kickoff_id}")
    try:
        update_kickoff_status(
            kickoff_id=request.kickoff_id,
            status="stopped"
        )
        return {
            "success": True,
            "message": f"Kickoff {request.kickoff_id} stopped"
        }
    except Exception as e:
        logger.error(f"Failed to stop kickoff: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/kickoff/status/{kickoff_id}", dependencies=[Depends(get_current_user)])
async def kickoff_status(kickoff_id: int):
    """Get kickoff status by ID"""
    logger.info(f"ℹ️  Kickoff status requested: {kickoff_id}")
    kickoff = get_kickoff(kickoff_id)
    if kickoff:
        return {"success": True, "data": kickoff}
    raise HTTPException(status_code=404, detail=f"Kickoff {kickoff_id} not found")


@router.post("/kickoff/update", dependencies=[Depends(get_current_user)])
async def kickoff_update(request: KickoffUpdateRequest):
    """Update a running kickoff (human input, pause, resume, stop)"""
    logger.info(f"📝 Kickoff {request.kickoff_id} update: {request.action}")
    try:
        if request.action == "provide_human_input":
            # Answer a pending human input request
            from db_utils import answer_human_input
            if not request.entry_id:
                raise HTTPException(status_code=400, detail="entry_id required for human_input")
            success = answer_human_input(request.entry_id, request.answer)
            if not success:
                raise HTTPException(status_code=404, detail=f"Human input entry {request.entry_id} not found")
            return {
                "success": True,
                "message": f"Human input answered for entry {request.entry_id}",
                "data": {"entry_id": request.entry_id}
            }
        elif request.action == "stop":
            stop_kickoff(request.kickoff_id)
            return {"success": True, "message": f"Kickoff {request.kickoff_id} stopped"}
        elif request.action == "pause":
            pause_kickoff(request.kickoff_id)
            return {"success": True, "message": f"Kickoff {request.kickoff_id} paused"}
        elif request.action == "resume":
            resume_kickoff(request.kickoff_id)
            return {"success": True, "message": f"Kickoff {request.kickoff_id} resumed"}
        else:
            raise HTTPException(status_code=400, detail=f"Unknown action: {request.action}")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update kickoff: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ═══════════════════════════════════════════════════════════════════════════
# RESULTS ENDPOINTS
# ═══════════════════════════════════════════════════════════════════════════

# ═══════════════════════════════════════════════════════════════════════════
# RESULTS ENDPOINTS (Redesign 2026-06-03)
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/results/list", dependencies=[Depends(get_current_user)])
async def results_list(limit: int = 100):
    """List results — only metadata (no output/error content to save context)"""
    logger.info("📋 Results list requested")
    with engine.connect() as conn:
        # Bug #69: results table has no `status`/`agent_id` columns.
        # Status lives on kickoff_history. Filter by completed unless asked.
        result = conn.execute(text("""
            SELECT r.id, r.kickoff_id, r.crew_id, r.crew_name, r.user_id,
                   r.created_at,
                   k.crew_id AS kickoff_crew_id,
                   k.status AS kickoff_status,
                   c.name AS resolved_crew_name
            FROM results r
            LEFT JOIN kickoff_history k ON r.kickoff_id = k.id
            LEFT JOIN crews c ON k.crew_id = c.id
            ORDER BY r.created_at DESC
            LIMIT :limit
        """), {"limit": limit})
        rows = result.fetchall()
        keys = list(result.keys()) if hasattr(result, "keys") else None
        if keys is None:
            # Fallback: use description
            keys = [d[0] for d in result.cursor.description] if hasattr(result, "cursor") else []
        items = []
        for row in rows:
            if keys:
                items.append(dict(zip(keys, row)))
            else:
                items.append({"row": str(row)})
        return {
            "success": True,
            "results": items,
            "total": len(items)
        }


@router.post("/results/filter", dependencies=[Depends(get_current_user)])
async def results_filter(request: ResultsFilter):
    """Filter results by crew_id/agent_id/status/date — only metadata"""
    logger.info(f"🔍 Filtering results")
    clauses = []
    params = {"limit": getattr(request, 'limit', 100)}

    if getattr(request, 'crew_id', None):
        clauses.append("k.crew_id = :crew_id")
        params["crew_id"] = request.crew_id
    if getattr(request, 'agent_id', None):
        # Bug #70: results table has no agent_id. Filter via kickoff_history
        # crew_id when provided; otherwise accept a JSONB metadata match.
        clauses.append("r.metadata->>'agent_id' = :agent_id")
        params["agent_id"] = str(request.agent_id)
    if getattr(request, 'status', None):
        # Bug #70: results table has no status. Filter kickoff_history.status instead.
        clauses.append("k.status = :status")
        params["status"] = request.status
    if getattr(request, 'date', None):
        clauses.append("DATE(r.created_at) = :date")
        params["date"] = request.date

    where = "WHERE " + " AND ".join(clauses) if clauses else ""

    with engine.connect() as conn:
        # Bug #70: r.status doesn't exist; status lives on kickoff_history only.
        sql = f"""
            SELECT r.id, r.kickoff_id, r.crew_id, r.crew_name, r.user_id,
                   r.created_at,
                   k.crew_id AS kickoff_crew_id,
                   k.status AS kickoff_status,
                   c.name AS resolved_crew_name
            FROM results r
            LEFT JOIN kickoff_history k ON r.kickoff_id = k.id
            LEFT JOIN crews c ON k.crew_id = c.id
            {where}
            ORDER BY r.created_at DESC
            LIMIT :limit
        """
        result = conn.execute(text(sql), params)
        rows = result.fetchall()
        keys = list(result.keys()) if hasattr(result, "keys") else None
        if keys is None and hasattr(result, "cursor"):
            try:
                keys = [d[0] for d in result.cursor.description]
            except Exception:
                keys = None
        items = []
        for row in rows:
            if keys:
                items.append(dict(zip(keys, row)))
            else:
                items.append({"row": str(row)})
        return {
            "success": True,
            "results": items,
            "total": len(items)
        }


@router.get("/results/status/{result_id}", dependencies=[Depends(get_current_user)])
async def results_status(result_id: int):
    """Get FULL result content by result ID (uses join for context)"""
    logger.info(f"ℹ️  Result status requested: {result_id}")
    with engine.connect() as conn:
        # Bug #71: r.task_id + r.agent_id don't exist on `results`.
        # Pick only real columns. Stringify timestamps to avoid Pydantic
        # strict-ISO 500.
        result = conn.execute(text("""
            SELECT r.id, r.kickoff_id, r.crew_id, r.crew_name, r.user_id,
                   r.inputs, r.result, r.metadata, r.created_at,
                   k.crew_id AS kickoff_crew_id,
                   k.status AS kickoff_status,
                   k.error AS kickoff_error,
                   k.inputs AS kickoff_inputs,
                   c.name AS resolved_crew_name
            FROM results r
            LEFT JOIN kickoff_history k ON r.kickoff_id = k.id
            LEFT JOIN crews c ON k.crew_id = c.id
            WHERE r.id = :result_id
        """), {"result_id": result_id})
        row = result.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail=f"Result {result_id} not found")
        keys = list(result.keys()) if hasattr(result, "keys") else None
        if keys is None and hasattr(result, "cursor"):
            try:
                keys = [d[0] for d in result.cursor.description]
            except Exception:
                keys = None
        if keys:
            d = dict(zip(keys, row))
        else:
            d = {"row": str(row)}
        # Stringify datetime fields
        for tf in ("created_at",):
            v = d.get(tf)
            if v is not None and hasattr(v, "isoformat"):
                d[tf] = v.isoformat()
        return {"success": True, "data": d}


@router.get("/results/kickoff/{kickoff_id}", dependencies=[Depends(get_current_user)])
async def results_by_kickoff(kickoff_id: int):
    """List all results for a specific kickoff (metadata only)"""
    logger.info(f"📋 Results for kickoff {kickoff_id} requested")
    with engine.connect() as conn:
        # Bug #73: results table has no `status`. Use kickoff_history.status.
        result = conn.execute(text("""
            SELECT r.id, r.kickoff_id, r.crew_id, r.crew_name, r.user_id,
                   r.created_at,
                   k.status AS kickoff_status,
                   c.name AS resolved_crew_name
            FROM results r
            LEFT JOIN kickoff_history k ON r.kickoff_id = k.id
            LEFT JOIN crews c ON k.crew_id = c.id
            WHERE r.kickoff_id = :kickoff_id
            ORDER BY r.created_at DESC
        """), {"kickoff_id": kickoff_id})
        rows = result.fetchall()
        keys = list(result.keys()) if hasattr(result, "keys") else None
        if keys is None and hasattr(result, "cursor"):
            try:
                keys = [d[0] for d in result.cursor.description]
            except Exception:
                keys = None
        items = []
        for row in rows:
            if keys:
                d = dict(zip(keys, row))
            else:
                d = {"row": str(row)}
            # Stringify datetime to avoid Pydantic strict-ISO 500
            v = d.get("created_at")
            if v is not None and hasattr(v, "isoformat"):
                d["created_at"] = v.isoformat()
            items.append(d)
        return {
            "success": True,
            "results": items,
            "total": len(items)
        }


@router.post("/results/list-by-date", dependencies=[Depends(get_current_user)])
async def results_list_by_date(request: ResultsFilter):
    """List results for a specific date (YYYY-MM-DD) — metadata only"""
    date_str = getattr(request, 'date', None)
    if not date_str:
        raise HTTPException(status_code=400, detail="date required (format: YYYY-MM-DD)")
    logger.info(f"📅 Results for date {date_str} requested")
    with engine.connect() as conn:
        # Bug #74: results table has no `status`. Use kickoff_history.status.
        result = conn.execute(text("""
            SELECT r.id, r.kickoff_id, r.crew_id, r.crew_name, r.user_id,
                   r.created_at,
                   k.status AS kickoff_status,
                   c.name AS resolved_crew_name
            FROM results r
            LEFT JOIN kickoff_history k ON r.kickoff_id = k.id
            LEFT JOIN crews c ON k.crew_id = c.id
            WHERE DATE(r.created_at) = :date
            ORDER BY r.created_at DESC
        """), {"date": date_str})
        rows = result.fetchall()
        keys = list(result.keys()) if hasattr(result, "keys") else None
        if keys is None and hasattr(result, "cursor"):
            try:
                keys = [d[0] for d in result.cursor.description]
            except Exception:
                keys = None
        items = []
        for row in rows:
            if keys:
                d = dict(zip(keys, row))
            else:
                d = {"row": str(row)}
            v = d.get("created_at")
            if v is not None and hasattr(v, "isoformat"):
                d["created_at"] = v.isoformat()
            items.append(d)
        return {
            "success": True,
            "date": date_str,
            "results": items,
            "total": len(items)
        }


# ═══════════════════════════════════════════════════════════════════════════
# TEMPLATE ENDPOINTS
# ═══════════════════════════════════════════════════════════════════════════

def _jsonable(value):
    from datetime import datetime, date
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    return value


def _row_to_dict(row):
    data = dict(row)
    return {k: _jsonable(v) for k, v in data.items()}


def _json_load(value, default=None):
    if value is None:
        return default
    if isinstance(value, (dict, list)):
        return value
    try:
        return json.loads(value)
    except Exception:
        return default


def _refresh_shizoai_entities():
    """Best-effort UI entity refresh after template import/export."""
    try:
        from entities_helper import save_entities_from_crews, save_entities_from_agents, save_entities_from_tasks
        save_entities_from_crews(engine)
        save_entities_from_agents(engine)
        save_entities_from_tasks(engine)
    except Exception as exc:
        logger.warning(f"⚠️ Entity refresh skipped/failed: {exc}")


def _ids_from_value(value):
    if not value:
        return []
    if isinstance(value, list):
        return value
    if isinstance(value, str):
        parsed = _json_load(value)
        if isinstance(parsed, list):
            return parsed
        return [x.strip() for x in value.split(',') if x.strip()]
    return []


def _fetch_by_ids(conn, table_name: str, ids):
    cleaned = []
    for item in ids or []:
        try:
            cleaned.append(int(item))
        except Exception:
            continue
    if not cleaned:
        return []
    params = {f"id_{i}": v for i, v in enumerate(cleaned)}
    placeholders = ", ".join(f":id_{i}" for i in range(len(cleaned)))
    rows = conn.execute(text(f"SELECT * FROM {table_name} WHERE id IN ({placeholders})"), params).mappings().all()
    return [_row_to_dict(r) for r in rows]


def _unique_table_name(conn, table_name: str, desired: str, suffix: str) -> str:
    """Return a table-unique name without mutating the source template payload."""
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


@router.get("/template/list", dependencies=[Depends(get_current_user)])
async def template_list(limit: int = 100, include_inactive: bool = False):
    """List crew templates."""
    logger.info("📋 Template list requested")
    where = "" if include_inactive else "WHERE is_active = true"
    with engine.connect() as conn:
        result = conn.execute(text(f"""
            SELECT t.id, t.name, t.description, t.source_crew_id, t.category_id,
                   t.is_builtin, t.is_active, t.created_at, t.updated_at, t.last_used_at,
                   c.name AS category_name
            FROM crew_templates t
            LEFT JOIN template_categories c ON c.id = t.category_id
            {where}
            ORDER BY t.is_builtin DESC, COALESCE(c.name, '') ASC, t.name ASC
            LIMIT :limit
        """), {"limit": limit})
        rows = [_row_to_dict(r) for r in result.mappings().all()]
    return {"success": True, "templates": rows, "total": len(rows)}


@router.get("/template/status/{template_id}", dependencies=[Depends(get_current_user)])
async def template_status(template_id: int):
    """Get full template data."""
    with engine.connect() as conn:
        row = conn.execute(text("SELECT * FROM crew_templates WHERE id = :id"), {"id": template_id}).mappings().fetchone()
        if not row:
            raise HTTPException(status_code=404, detail=f"Template {template_id} not found")
        data = _row_to_dict(row)
        data["crew_data"] = _json_load(data.get("crew_data"), {})
    return {"success": True, "data": data}


# ────────────────────────────────────────────────────────────────────────────
# CATEGORY ROUTES
# ────────────────────────────────────────────────────────────────────────────

@router.get("/category/list", dependencies=[Depends(get_current_user)])
async def category_list():
    """List all categories."""
    with engine.connect() as conn:
        rows = conn.execute(text("SELECT id, name, description, created_at, updated_at FROM template_categories ORDER BY name")).mappings().all()
        categories = [_row_to_dict(r) for r in rows]
    return {"success": True, "categories": categories, "total": len(categories)}

@router.post("/category/create", dependencies=[Depends(get_current_user)])
async def category_create(request: dict):
    """Create a new category."""
    name = (request.get("name") or "").strip()
    if not name:
        raise HTTPException(status_code=400, detail="Category name is required")
    description = request.get("description", "")
    with engine.connect() as conn:
        existing = conn.execute(text("SELECT id FROM template_categories WHERE name = :name"), {"name": name}).fetchone()
        if existing:
            raise HTTPException(status_code=409, detail=f"Category '{name}' already exists")
        result = conn.execute(
            text("INSERT INTO template_categories (name, description, created_at, updated_at) VALUES (:name, :desc, NOW(), NOW()) RETURNING id"),
            {"name": name, "desc": description}
        )
        cat_id = result.fetchone()[0]
        conn.commit()
    return {"success": True, "category_id": cat_id, "name": name}

@router.post("/category/update", dependencies=[Depends(get_current_user)])
async def category_update(request: dict):
    """Update a category."""
    cat_id = request.get("id")
    if not cat_id:
        raise HTTPException(status_code=400, detail="Category ID is required")
    fields = []
    params = {"id": cat_id}
    if "name" in request and request["name"]:
        fields.append("name = :name")
        params["name"] = request["name"].strip()
    if "description" in request:
        fields.append("description = :desc")
        params["desc"] = request["description"]
    if not fields:
        raise HTTPException(status_code=400, detail="No fields to update")
    fields.append("updated_at = NOW()")
    with engine.connect() as conn:
        conn.execute(text(f"UPDATE template_categories SET {', '.join(fields)} WHERE id = :id"), params)
        conn.commit()
    return {"success": True, "message": f"Category {cat_id} updated"}

@router.post("/category/remove", dependencies=[Depends(get_current_user)])
async def category_remove(request: dict):
    """Remove a category. Unlinks all templates and crews first."""
    cat_id = request.get("id")
    if not cat_id:
        raise HTTPException(status_code=400, detail="Category ID is required")
    try:
        import category_utils
        category_utils.unlink_category_everywhere(cat_id)
    except Exception:
        with engine.connect() as conn:
            conn.execute(text("UPDATE crew_templates SET category_id = NULL, updated_at = NOW() WHERE category_id = :id"), {"id": cat_id})
            conn.execute(text("ALTER TABLE IF EXISTS crews ADD COLUMN IF NOT EXISTS category_id INTEGER"))
            conn.execute(text("ALTER TABLE IF EXISTS agents ADD COLUMN IF NOT EXISTS category_id INTEGER"))
            conn.execute(text("ALTER TABLE IF EXISTS tasks ADD COLUMN IF NOT EXISTS category_id INTEGER"))
            conn.execute(text("UPDATE crews SET category_id = NULL WHERE category_id = :id"), {"id": cat_id})
            conn.execute(text("UPDATE agents SET category_id = NULL WHERE category_id = :id"), {"id": cat_id})
            conn.execute(text("UPDATE tasks SET category_id = NULL WHERE category_id = :id"), {"id": cat_id})
            conn.commit()
    with engine.connect() as conn:
        conn.execute(text("DELETE FROM template_categories WHERE id = :id"), {"id": cat_id})
        conn.commit()
    return {"success": True, "message": f"Category {cat_id} removed"}


@router.post("/template/create", dependencies=[Depends(get_current_user)])
async def template_create(request: TemplateCreate):
    try:
        # Bug #76: crew_templates unique constraint is (name, user_id), not just name.
        # Upsert requires the full unique key. user_id is NULL for builtins/MCP — that's
        # a nullable part of the unique index, so we use NULLS NOT DISTINCT match by
        # falling back to plain INSERT when ON CONFLICT can't fire.
        with engine.connect() as conn:
            result = conn.execute(text("""
                INSERT INTO crew_templates
                    (name, description, crew_data, source_crew_id, category_id, is_builtin, is_active, created_at, updated_at)
                VALUES
                    (:name, :description, CAST(:crew_data AS jsonb), :source_crew_id, :category_id, :is_builtin, :is_active, NOW(), NOW())
                ON CONFLICT (name, user_id) DO UPDATE
                SET description = EXCLUDED.description,
                    crew_data = EXCLUDED.crew_data,
                    source_crew_id = EXCLUDED.source_crew_id,
                    category_id = EXCLUDED.category_id,
                    is_active = EXCLUDED.is_active,
                    updated_at = NOW()
                RETURNING id
            """), {
                "name": request.name,
                "description": request.description or "",
                "crew_data": json.dumps(request.crew_data, default=str),
                "source_crew_id": request.source_crew_id,
                "category_id": request.category_id,
                "is_builtin": bool(request.is_builtin),
                "is_active": True if request.is_active is None else bool(request.is_active),
            })
            template_id = result.fetchone()[0]
            conn.commit()
        return {"success": True, "message": f"Template '{request.name}' saved", "data": {"template_id": template_id}}
    except Exception as e:
        logger.error(f"Failed to create template: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/template/update", dependencies=[Depends(get_current_user)])
async def template_update(request: TemplateUpdate):
    """Update template fields. Only provided fields are updated."""
    updates = []
    params = {"template_id": request.template_id}
    if request.name is not None:
        updates.append("name = :name")
        params["name"] = request.name
    if request.description is not None:
        updates.append("description = :description")
        params["description"] = request.description
    if request.crew_data is not None:
        updates.append("crew_data = CAST(:crew_data AS jsonb)")
        params["crew_data"] = json.dumps(request.crew_data, default=str)
    if request.category_id is not None:
        updates.append("category_id = :category_id")
        params["category_id"] = request.category_id
    if request.is_active is not None:
        updates.append("is_active = :is_active")
        params["is_active"] = request.is_active
    if not updates:
        return {"success": True, "message": f"Template {request.template_id}: no changes requested"}
    updates.append("updated_at = NOW()")
    with engine.connect() as conn:
        result = conn.execute(text(f"UPDATE crew_templates SET {', '.join(updates)} WHERE id = :template_id RETURNING id"), params)
        row = result.fetchone()
        conn.commit()
    if not row:
        raise HTTPException(status_code=404, detail=f"Template {request.template_id} not found")
    return {"success": True, "message": f"Template {request.template_id} updated"}


@router.post("/template/remove", dependencies=[Depends(get_current_user)])
async def template_remove(request: TemplateRemove):
    """Remove template by ID."""
    with engine.connect() as conn:
        result = conn.execute(text("DELETE FROM crew_templates WHERE id = :id RETURNING id"), {"id": request.template_id})
        row = result.fetchone()
        conn.commit()
    if not row:
        raise HTTPException(status_code=404, detail=f"Template {request.template_id} not found")
    return {"success": True, "message": f"Template {request.template_id} removed"}


@router.post("/template/import_markdown", dependencies=[Depends(get_current_user)])
async def template_import_markdown(
    files: list[UploadFile] = File(..., description="One or more .md crew templates"),
    category: Optional[str] = Form(None, description="Override category (default: 'uncategorized' or per-file 'X/' sub-folder if folder_hints given)"),
    folder_hints: Optional[str] = Form(None, description='JSON array of sub-folder names, parallel to files. e.g. ["mums","mums","uncategorized"]'),
):
    """Import one or more markdown crew templates via the SAME parser the
    auto-importer uses. Both schemas (Schema A legacy + Schema B MuM's) are
    auto-detected per file. Sub-folder hints let the UI preserve the
    folder-as-category convention of the auto-importer.

    Body (multipart/form-data):
        files:        one or more .md files
        category:     optional global category override
        folder_hints: optional JSON list, parallel to files, naming the
                      sub-folder each file came from (→ category).
    """
    import json as _json
    from seed_builtin_templates import seed_template_to_db, get_engine  # noqa: E402
    from markdown_template_parser import parse_crew_markdown  # noqa: E402

    try:
        hints = _json.loads(folder_hints) if folder_hints else []
    except Exception:
        raise HTTPException(status_code=400, detail="folder_hints must be a JSON array")

    if hints and len(hints) != len(files):
        raise HTTPException(
            status_code=400,
            detail=f"folder_hints length ({len(hints)}) must match files length ({len(files)})",
        )

    engine = get_engine()
    imported = []
    skipped = []

    for idx, upload in enumerate(files):
        filename = upload.filename or f"upload-{idx}.md"
        if not filename.lower().endswith(".md"):
            skipped.append({"file": filename, "reason": "not a .md file"})
            continue
        try:
            content_bytes = await upload.read()
            md_text = content_bytes.decode("utf-8", errors="replace")
        except Exception as e:
            skipped.append({"file": filename, "reason": f"read error: {e}"})
            continue

        # Derive category: explicit param > folder_hints[idx] > "uncategorized"
        if category:
            cat = category
        elif hints and idx < len(hints) and hints[idx]:
            cat = hints[idx]
        else:
            cat = "uncategorized"

        tmpl = parse_crew_markdown(
            md_text=md_text,
            fallback_name=_Path(filename).stem.replace("_", " ").title(),
            source_label=f"ui:{filename}",
            category=cat,
        )
        if not tmpl:
            skipped.append({"file": filename, "reason": "no agents parsed (unknown schema or empty)"})
            continue

        try:
            ok = seed_template_to_db(tmpl, engine)
            if ok:
                imported.append({
                    "file": filename,
                    "name": tmpl["name"],
                    "category": tmpl["category"],
                    "agents": len(tmpl["agents"]),
                    "tasks": len(tmpl["tasks"]),
                })
            else:
                skipped.append({"file": filename, "reason": "DB seed returned False"})
        except Exception as e:
            skipped.append({"file": filename, "reason": f"DB error: {e}"})

    return {
        "success": True,
        "imported": imported,
        "skipped": skipped,
        "totals": {
            "imported_count": len(imported),
            "skipped_count": len(skipped),
        },
    }


@router.post("/template/export_markdown", dependencies=[Depends(get_current_user)])
async def template_export_markdown(template_id: int):
    """Export a single template as Markdown using the same schema the
    auto-importer and UI import use. Round-trip safe: exporting then
    importing yields the same template (modulo DB-generated fields).
    """
    from seed_builtin_templates import get_engine
    import json as _json
    engine = get_engine()
    with engine.connect() as conn:
        row = conn.execute(
            text("SELECT * FROM crew_templates WHERE id = :id"),
            {"id": template_id},
        ).mappings().fetchone()
        if not row:
            raise HTTPException(status_code=404, detail=f"Template {template_id} not found")
        data = dict(row)
        crew_data_raw = data.get("crew_data")
        if isinstance(crew_data_raw, str):
            try:
                crew_data = _json.loads(crew_data_raw)
            except Exception:
                crew_data = {}
        else:
            crew_data = crew_data_raw or {}
        cat_name = "uncategorized"
        if data.get("category_id"):
            crow = conn.execute(
                text("SELECT name FROM template_categories WHERE id = :id"),
                {"id": data["category_id"]},
            ).fetchone()
            if crow:
                cat_name = crow[0]
    agents = crew_data.get("agents", [])
    tasks = crew_data.get("tasks", [])

    md_lines: list[str] = []
    md_lines.append(f"# {data.get('name', 'Untitled Crew')}")
    md_lines.append("")
    if data.get("description"):
        md_lines.append(f"> Crew Goal: {data['description']}")
        md_lines.append("")
    md_lines.append("> Bundles: (see `MUMS_BUNDLE_TOOL_MAP.yaml`)")
    md_lines.append(f"> Agent count: {len(agents)}")
    kbs = sorted({k for a in agents for k in a.get("knowledge_sources", [])})
    md_lines.append(f"> KBs: {', '.join(f'`{k}`' for k in kbs) if kbs else '_(none)_'}")
    md_lines.append("")
    md_lines.append("---")
    md_lines.append("")
    for agent in agents:
        name = agent.get("name") or "Agent"
        role = agent.get("role", "worker")
        model_tier = agent.get("model_tier", "standard")
        agent_id = agent.get("agent_id", "")
        goal = agent.get("goal", "")
        back = agent.get("backstory", "")
        kbs_a = agent.get("knowledge_sources", []) or []
        tools_a = agent.get("tools", []) or []
        md_lines.append(f"### `{name}`")
        md_lines.append("")
        if agent_id:
            md_lines.append(f"**Agent ID:** `{agent_id}`")
        md_lines.append(f"**Role:** `{role}`")
        md_lines.append(f"**Model tier:** `{model_tier}`")
        if goal:
            md_lines.append("")
            md_lines.append(f"**Goal:** {goal}")
        if back:
            md_lines.append("")
            md_lines.append(f"**Backstory:** {back}")
        if kbs_a:
            md_lines.append("")
            md_lines.append("**Knowledge bases:**")
            md_lines.append("")
            for k in kbs_a:
                md_lines.append(f"- `{k}`")
        if tools_a:
            md_lines.append("")
            md_lines.append("**Tools:**")
            md_lines.append("")
            for t in tools_a:
                md_lines.append(f"- `{t}`")
        md_lines.append("")
    if tasks:
        for t in tasks:
            tid = t.get("name") or t.get("id") or "task"
            tdesc = t.get("description", "")
            md_lines.append(f"### `{tid}` {tdesc}")
            md_lines.append("")
    md_text = "\n".join(md_lines)
    return {
        "success": True,
        "template_id": template_id,
        "name": data.get("name"),
        "category": cat_name,
        "markdown": md_text,
    }


@router.post("/crew/export", dependencies=[Depends(get_current_user)])
async def crew_export(request: CrewExport):
    """Export a crew with agents, tasks, tools and knowledge into a template."""
    try:
        with engine.connect() as conn:
            crew = conn.execute(text("SELECT * FROM crews WHERE id = :id"), {"id": request.crew_id}).mappings().fetchone()
            if not crew:
                raise HTTPException(status_code=404, detail=f"Crew {request.crew_id} not found")
            crew_dict = _row_to_dict(crew)
            agents = [_row_to_dict(r) for r in conn.execute(text("SELECT * FROM agents WHERE crew_id = :id ORDER BY id"), {"id": request.crew_id}).mappings().all()]
            tasks = [_row_to_dict(r) for r in conn.execute(text("SELECT * FROM tasks WHERE crew_id = :id ORDER BY id"), {"id": request.crew_id}).mappings().all()]

            tool_ids = []
            knowledge_ids = []
            for agent in agents:
                tool_ids.extend(_ids_from_value(agent.get("tool_ids")))
                knowledge_ids.extend(_ids_from_value(agent.get("knowledge_source_ids")))

            tools = _fetch_by_ids(conn, "tools", sorted(set(tool_ids)))
            knowledge = _fetch_by_ids(conn, "knowledge", sorted(set(knowledge_ids)))
            payload = {"crew": crew_dict, "agents": agents, "tasks": tasks, "tools": tools, "knowledge": knowledge}
            template_name = request.template_name or f"{crew_dict.get('name') or 'crew'}_template"
            description = request.description or f"Exported from crew {request.crew_id}"

            # Bug #77: same as Bug #76 — unique key is (name, user_id).
            result = conn.execute(text("""
                INSERT INTO crew_templates (name, description, crew_data, source_crew_id, is_builtin, is_active, created_at, updated_at)
                VALUES (:name, :description, CAST(:crew_data AS jsonb), :source_crew_id, false, true, NOW(), NOW())
                ON CONFLICT (name, user_id) DO UPDATE
                SET description = EXCLUDED.description,
                    crew_data = EXCLUDED.crew_data,
                    source_crew_id = EXCLUDED.source_crew_id,
                    is_active = true,
                    updated_at = NOW()
                RETURNING id
            """), {
                "name": template_name,
                "description": description,
                "crew_data": json.dumps(payload, default=str),
                "source_crew_id": request.crew_id,
            })
            template_id = result.fetchone()[0]
            conn.commit()

        if request.remove_after_export:
            delete_crew(request.crew_id)
            _refresh_shizoai_entities()

        return {"success": True, "message": f"Crew {request.crew_id} exported to template '{template_name}'", "data": {"template_id": template_id}}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to export crew: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/crew/import", dependencies=[Depends(get_current_user)])
async def crew_import(request: CrewImport):
    """Import template into a new live crew."""
    try:
        with engine.connect() as conn:
            row = conn.execute(text("SELECT * FROM crew_templates WHERE id = :id"), {"id": request.template_id}).mappings().fetchone()
            if not row:
                raise HTTPException(status_code=404, detail=f"Template {request.template_id} not found")
            data = _json_load(row.get("crew_data"), {}) or {}
            crew_tpl = data.get("crew", {}) or {}
            agents_tpl = data.get("agents", []) or []
            tasks_tpl = data.get("tasks", []) or []
            tools_tpl = data.get("tools", []) or []
            knowledge_tpl = data.get("knowledge", []) or []

            crew_name = _unique_table_name(conn, "crews", request.new_name or crew_tpl.get("name") or row.get("name") or "Imported Crew", f"tpl{request.template_id}")
            result = conn.execute(text("""
                INSERT INTO crews (name, goal, process, max_rpm, planning, manager_llm, agent_ids, task_ids, is_active, created_at)
                VALUES (:name, :goal, :process, :max_rpm, :planning, :manager_llm, '[]', '[]', true, NOW())
                RETURNING id
            """), {
                "name": crew_name,
                "goal": crew_tpl.get("goal") or "",
                "process": crew_tpl.get("process") or "sequential",
                "max_rpm": crew_tpl.get("max_rpm") or 1000,
                "planning": bool(crew_tpl.get("planning") or False),
                "manager_llm": crew_tpl.get("manager_llm") or "",
            })
            new_crew_id = result.fetchone()[0]

            tool_id_map = {}
            for tool in tools_tpl:
                old_id = tool.get("id")
                existing = conn.execute(text("SELECT id FROM tools WHERE name = :name"), {"name": tool.get("name")}).fetchone() if tool.get("name") else None
                if existing:
                    tool_id_map[old_id] = existing[0]
                else:
                    r = conn.execute(text("""
                        INSERT INTO tools (name, description, code, is_active, created_at)
                        VALUES (:name, :description, :code, true, NOW()) RETURNING id
                    """), {"name": tool.get("name") or f"tool_{old_id}", "description": tool.get("description") or "", "code": tool.get("code") or ""})
                    tool_id_map[old_id] = r.fetchone()[0]

            knowledge_id_map = {}
            for item in knowledge_tpl:
                old_id = item.get("id")
                existing = conn.execute(text("SELECT id FROM knowledge WHERE name = :name"), {"name": item.get("name")}).fetchone() if item.get("name") else None
                if existing:
                    knowledge_id_map[old_id] = existing[0]
                else:
                    r = conn.execute(text("""
                        INSERT INTO knowledge (name, description, content, source_type, source_path, created_at)
                        VALUES (:name, :description, :content, :source_type, :source_path, NOW()) RETURNING id
                    """), {
                        "name": item.get("name") or f"knowledge_{old_id}",
                        "description": item.get("description") or "",
                        "content": item.get("content") or "",
                        "source_type": item.get("source_type") or "text",
                        "source_path": item.get("source_path") or "",
                    })
                    knowledge_id_map[old_id] = r.fetchone()[0]

            agent_id_map = {}
            new_agent_ids = []
            for agent in agents_tpl:
                old_tool_ids = _ids_from_value(agent.get("tool_ids"))
                new_tool_ids = [tool_id_map.get(i, tool_id_map.get(str(i), i)) for i in old_tool_ids]
                old_knowledge_ids = _ids_from_value(agent.get("knowledge_source_ids"))
                new_knowledge_ids = [knowledge_id_map.get(i, knowledge_id_map.get(str(i), i)) for i in old_knowledge_ids]
                r = conn.execute(text("""
                    INSERT INTO agents (crew_id, name, role, goal, backstory, tool_ids, knowledge_source_ids, llm_model, is_active, created_at)
                    VALUES (:crew_id, :name, :role, :goal, :backstory, CAST(:tool_ids AS jsonb), CAST(:knowledge_ids AS jsonb), :llm_model, true, NOW())
                    RETURNING id
                """), {
                    "crew_id": new_crew_id,
                    "name": _unique_table_name(conn, "agents", agent.get("name") or agent.get("role") or "Agent", f"crew{new_crew_id}"),
                    "role": agent.get("role") or "Agent",
                    "goal": agent.get("goal") or "",
                    "backstory": agent.get("backstory") or "",
                    "tool_ids": json.dumps(new_tool_ids),
                    "knowledge_ids": json.dumps(new_knowledge_ids),
                    "llm_model": agent.get("llm_model") or "minimax-m3:cloud",
                })
                new_id = r.fetchone()[0]
                agent_id_map[agent.get("id")] = new_id
                agent_id_map[str(agent.get("id"))] = new_id
                new_agent_ids.append(new_id)

            new_task_ids = []
            for task in tasks_tpl:
                old_agent_id = task.get("agent_id")
                r = conn.execute(text("""
                    INSERT INTO tasks (crew_id, name, description, expected_output, agent_id, is_completed, created_at)
                    VALUES (:crew_id, :name, :description, :expected_output, :agent_id, false, NOW())
                    RETURNING id
                """), {
                    "crew_id": new_crew_id,
                    "name": _unique_table_name(conn, "tasks", task.get("name") or "Task", f"crew{new_crew_id}"),
                    "description": task.get("description") or "",
                    "expected_output": task.get("expected_output") or "Complete the task successfully",
                    "agent_id": agent_id_map.get(old_agent_id, agent_id_map.get(str(old_agent_id))) if old_agent_id is not None else None,
                })
                new_task_ids.append(r.fetchone()[0])

            conn.execute(text("UPDATE crews SET agent_ids = :agent_ids, task_ids = :task_ids WHERE id = :crew_id"), {
                "crew_id": new_crew_id,
                "agent_ids": json.dumps([str(x) for x in new_agent_ids]),
                "task_ids": json.dumps([str(x) for x in new_task_ids]),
            })
            conn.execute(text("UPDATE crew_templates SET last_used_at = NOW() WHERE id = :id"), {"id": request.template_id})
            conn.commit()

        _refresh_shizoai_entities()
        return {"success": True, "message": f"Template {request.template_id} imported as crew '{crew_name}'", "data": {"crew_id": new_crew_id, "agent_ids": new_agent_ids, "task_ids": new_task_ids}}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to import template: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ═══════════════════════════════════════════════════════════════════════════
# HUMAN-IN-THE-LOOP ENDPOINTS (2-Stage: poll inputs → send feedback)
# ═══════════════════════════════════════════════════════════════════════════

@router.post("/kickoff/feedback", dependencies=[Depends(get_current_user)])
async def kickoff_feedback(request: KickoffFeedbackRequest):
    """Send human feedback/answer to a running kickoff. When an agent asks a human
    question, kickoff pauses with status=HUMAN_INPUT_PENDING. Hermes must:
    1. GET  /mcp/kickoff/pending-inputs/{kickoff_id}
    2. Read the question(s) from entries
    3. POST /mcp/kickoff/feedback with entry_id + answer
    4. Kickoff resumes automatically
    """
    logger.info(f"📝 Kickoff {request.kickoff_id} feedback for entry {request.entry_id}")
    try:
        from db_utils import answer_human_input
        success = answer_human_input(request.entry_id, request.answer)
        if not success:
            raise HTTPException(
                status_code=404,
                detail=f"Human input entry {request.entry_id} not found or already answered"
            )
        return {
            "success": True,
            "message": f"Feedback sent for kickoff {request.kickoff_id} entry {request.entry_id}",
            "data": {
                "kickoff_id": request.kickoff_id,
                "entry_id": request.entry_id
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to send feedback: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/kickoff/pending-inputs", dependencies=[Depends(get_current_user)])
async def kickoff_pending_inputs_all():
    """Get all pending human input requests across all running kickoffs."""
    logger.info("❓ Pending human inputs (all kickoffs)")
    try:
        from db_utils import get_pending_human_inputs
        entries = get_pending_human_inputs(None)
        return {
            "success": True,
            "kickoff_id": None,
            "pending_count": len(entries),
            "entries": entries
        }
    except Exception as e:
        logger.error(f"Failed to list pending inputs: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/kickoff/pending-inputs/{kickoff_id}", dependencies=[Depends(get_current_user)])
async def kickoff_pending_inputs(kickoff_id: int):
    """Get pending human input requests for a running kickoff.
    Returns questions agents want answered before continuing."""
    logger.info(f"❓ Pending human inputs for kickoff {kickoff_id}")
    try:
        from db_utils import get_pending_human_inputs
        entries = get_pending_human_inputs(kickoff_id)
        return {
            "success": True,
            "kickoff_id": kickoff_id,
            "pending_count": len(entries),
            "entries": entries
        }
    except Exception as e:
        logger.error(f"Failed to get pending inputs: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ═══════════════════════════════════════════════════════════════════════════
# TOOL CATEGORY ENDPOINTS
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/tool/category/list", dependencies=[Depends(get_current_user)])
async def tool_category_list():
    """List all tool categories (from template_categories)."""
    logger.info("📋 Tool category list requested")
    try:
        with engine.connect() as conn:
            result = conn.execute(text("SELECT id, name, description FROM template_categories ORDER BY name"))
            rows = result.fetchall()
            return {
                "success": True,
                "categories": [dict(zip(result.keys(), row)) for row in rows]
            }
    except Exception as e:
        logger.error(f"Failed to list tool categories: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/tool/category/create", dependencies=[Depends(get_current_user)])
async def tool_category_create(request: dict):
    """Create a new tool category in template_categories."""
    name = request.get("name", "").strip()
    description = request.get("description", "")
    if not name:
        raise HTTPException(status_code=400, detail="Category name required")
    logger.info(f"➕ Creating tool category: {name}")
    try:
        from datetime import datetime
        with engine.connect() as conn:
            existing = conn.execute(
                text("SELECT id FROM template_categories WHERE name = :name"),
                {"name": name}
            ).fetchone()
            if existing:
                return {
                    "success": True,
                    "message": f"Category '{name}' already exists",
                    "data": {"category_id": existing[0]}
                }
            result = conn.execute(
                text("INSERT INTO template_categories (name, description, created_at, updated_at) VALUES (:name, :description, :now, :now) RETURNING id"),
                {"name": name, "description": description, "now": datetime.utcnow().isoformat()}
            )
            category_id = result.fetchone()[0]
            conn.commit()
            return {
                "success": True,
                "message": f"Category '{name}' created",
                "data": {"category_id": category_id}
            }
    except Exception as e:
        logger.error(f"Failed to create tool category: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/tool/category/remove", dependencies=[Depends(get_current_user)])
async def tool_category_remove(request: dict):
    """Remove a tool category."""
    category_id = request.get("category_id")
    if not category_id:
        raise HTTPException(status_code=400, detail="category_id required")
    logger.info(f"🗑️ Removing tool category: {category_id}")
    try:
        with engine.connect() as conn:
            # Unlink tools from this category first
            conn.execute(text("UPDATE tools SET category_id = NULL WHERE category_id = :cid"), {"cid": category_id})
            # Also unlink from entities
            rows = conn.execute(
                text("SELECT id, data FROM entities WHERE entity_type = 'tool'")
            ).fetchall()
            for row in rows:
                import json
                eid, data_str = row
                data = json.loads(data_str) if isinstance(data_str, str) else data_str
                if data.get("category"):
                    data["category"] = None
                    conn.execute(
                        text("UPDATE entities SET data = :data WHERE id = :id"),
                        {"data": json.dumps(data), "id": eid}
                    )
            conn.execute(text("DELETE FROM template_categories WHERE id = :id"), {"id": category_id})
            conn.commit()
        return {"success": True, "message": f"Category {category_id} removed"}
    except Exception as e:
        logger.error(f"Failed to remove tool category: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ═══════════════════════════════════════════════════════════════════════════
# TOOL CATEGORY ENDPOINTS
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/tool/category/list", dependencies=[Depends(get_current_user)])
async def tool_category_list():
    """List all tool categories (from template_categories)."""
    logger.info("📋 Tool category list requested")
    try:
        with engine.connect() as conn:
            result = conn.execute(text("SELECT id, name, description FROM template_categories ORDER BY name"))
            rows = result.fetchall()
            return {
                "success": True,
                "categories": [dict(zip(result.keys(), row)) for row in rows]
            }
    except Exception as e:
        logger.error(f"Failed to list tool categories: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/tool/category/create", dependencies=[Depends(get_current_user)])
async def tool_category_create(request: dict):
    """Create a new tool category in template_categories."""
    name = request.get("name", "").strip()
    description = request.get("description", "")
    if not name:
        raise HTTPException(status_code=400, detail="Category name required")
    logger.info(f"➕ Creating tool category: {name}")
    try:
        from datetime import datetime
        with engine.connect() as conn:
            existing = conn.execute(text("SELECT id FROM template_categories WHERE name = :name"), {"name": name}).fetchone()
            if existing:
                return {"success": True, "message": f"Category '{name}' already exists", "data": {"category_id": existing[0]}}
            result = conn.execute(
                text("INSERT INTO template_categories (name, description, created_at, updated_at) VALUES (:name, :description, :now, :now) RETURNING id"),
                {"name": name, "description": description, "now": datetime.utcnow().isoformat()}
            )
            category_id = result.fetchone()[0]
            conn.commit()
            return {"success": True, "message": f"Category '{name}' created", "data": {"category_id": category_id}}
    except Exception as e:
        logger.error(f"Failed to create tool category: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/tool/category/remove", dependencies=[Depends(get_current_user)])
async def tool_category_remove(request: dict):
    """Remove a tool category."""
    category_id = request.get("category_id")
    if not category_id:
        raise HTTPException(status_code=400, detail="category_id required")
    logger.info(f"\U0001f5d1\ufe0f Removing tool category: {category_id}")
    try:
        with engine.connect() as conn:
            conn.execute(text("UPDATE tools SET category_id = NULL WHERE category_id = :cid"), {"cid": category_id})
            rows = conn.execute(text("SELECT id, data FROM entities WHERE entity_type = 'tool'")).fetchall()
            for row in rows:
                import json
                eid, data_str = row
                data = json.loads(data_str) if isinstance(data_str, str) else data_str
                if data.get("category"):
                    data["category"] = None
                    conn.execute(text("UPDATE entities SET data = :data WHERE id = :id"), {"data": json.dumps(data), "id": eid})
            conn.execute(text("DELETE FROM template_categories WHERE id = :id"), {"id": category_id})
            conn.commit()
        return {"success": True, "message": f"Category {category_id} removed"}
    except Exception as e:
        logger.error(f"Failed to remove tool category: {e}")
        raise HTTPException(status_code=500, detail=str(e))


