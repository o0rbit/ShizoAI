"""
shizoai Tools via MCP - Built with FastMCP (modern mcp library)
==============================================================
Exposes local shizoai agent/crew management as MCP tools so external
AI agents (via MCPHub) can control crew execution.

FastMCP handles SSE transport internally - no manual SSE handling needed.
"""
import logging

# ── Structured Logging Setup ──
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger("mcp_server")

import os
import json
import uuid
from typing import Any

# FastMCP - the modern mcp server approach
try:
    from mcp.server.fastmcp import FastMCP
    logger.info("FastMCP available ✓")
except ImportError:
    logger.warning("FastMCP not available, MCP tools will be disabled")
    FastMCP = None

try:
    from crewai import Crew
except ImportError:
    Crew = None

try:
    from shizoai_bridge import create_research_agent, create_trading_agent
except ImportError:
    create_research_agent = None
    create_trading_agent = None


# ── FastMCP Instance ──────────────────────────────────────────────────────────
mcp = FastMCP("shizoai-bridge") if FastMCP else None

# ── Register native MuM's (Multiple-unified-Master'Swarm) tools ──────────
# Adds mums_initiation_kickoff, mums_bootstrap_validate, mums_status to
# the SAME FastMCP instance that all the other 70+ shizoai tools use.
if mcp:
    try:
        from mums.tools import register_mums_tools  # noqa: E402
        _mums_n = register_mums_tools(mcp)
        logger.info(f"🐝 MuM's tools registered: {_mums_n} (native, on shizoai-bridge)")
    except Exception as e:
        logger.warning(f"⚠️ MuM's tool registration failed: {e}")

# ── In-memory state ───────────────────────────────────────────────────────────
_active_agents = {}
_task_results = {}
_task_queue = []


# ═══════════════════════════════════════════════════════════════════════════
# MCP TOOLS - Exposed to external agents via MCPHub
# ═══════════════════════════════════════════════════════════════════════════

if mcp:
    @mcp.tool()
    def help() -> str:
        """
        Display available shizoai MCP tools and their usage.
        """
        logger.debug("MCP tool: help() called")
        return """
╔══════════════════════════════════════════════════════╗
║      shizoai Studio MCP Tools (FastMCP)            ║
╠══════════════════════════════════════════════════════╣
║  help()      - Show this help message              ║
║  status()    - Get system & active crew status      ║
║  order(task) - Submit a research/trading task       ║
║  stop(id)    - Stop a running task                 ║
╚══════════════════════════════════════════════════════╝

Example: order("Analyze BTC trend and suggest a trade")
"""

    @mcp.tool()
    def status() -> dict:
        """
        Get current system status including active agents and pending tasks.
        """
        logger.debug("MCP tool: status() called")
        return {
            "status": "operational",
            "mcp_version": "1.22.0",
            "shizoai_version": "1.5.0",
            "active_agents": len(_active_agents),
            "active_tasks": len(_task_results),
            "pending_tasks": len(_task_queue),
            "agents": list(_active_agents.keys()),
        }

    @mcp.tool()
    def order(task: str) -> str:
        """
        Submit a research or trading analysis task to the crew.

        Args:
            task: Natural language task description (e.g. "Analyze BTC trend")

        Returns:
            Task ID for tracking the result
        """
        task_id = str(uuid.uuid4())[:8]
        _task_queue.append({"id": task_id, "task": task, "status": "queued"})
        _task_results[task_id] = {"status": "processing", "task": task}
        logger.info(f"MCP tool: order() created task {task_id}")
        
        return (
            f"✅ Task received: [{task_id}]\n"
            f"   Task: {task}\n"
            f"   Status: queued for processing\n"
            f"   Use status() to check progress"
        )

    @mcp.tool()
    def stop(task_id: str) -> str:
        """
        Stop a running task by ID.

        Args:
            task_id: The task ID to stop
        """
        if task_id in _task_results:
            _task_results[task_id]["status"] = "stopped"
            logger.info(f"MCP tool: stop() halted task {task_id}")
            return f"⏹️  Task [{task_id}] stopped."
        logger.warning(f"MCP tool: stop() called for unknown task {task_id}")
        return f"⚠️  Task [{task_id}] not found."

else:
    # No-op stubs when FastMCP is not available
    def help() -> str:
        return "MCP tools disabled (FastMCP not available)"
    def status() -> dict:
        return {"status": "disabled"}
    def order(task: str) -> str:
        return "MCP tools disabled"
    def stop(task_id: str) -> str:
        return "MCP tools disabled"


# ═══════════════════════════════════════════════════════════════════════════
# ASGI APP EXPORTER - For uvicorn
# ═══════════════════════════════════════════════════════════════════════════
def get_mcp_app():
    """Return the FastMCP ASGI app for uvicorn mounting."""
    if mcp:
        return mcp.streamable_http_app()
    return None


logger.info("MCP Server API geladen")