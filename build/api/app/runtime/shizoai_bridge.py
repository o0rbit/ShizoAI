"""
ShizoAI Bridge — Real ShizoAI Integration for MCP Server / Runtime
==================================================================
Provides all methods to control Crews, Agents and Tasks via the real
``crewai`` library.

Originally: build/shared/shizoai_bridge.py
Runtime port changes:
  - ``from llms import create_ollama_llm`` → ``from app.llm.llms import create_ollama_llm``
  - ``sys.path.insert(0, '/ShizoAI-Studio/app')`` removed; we now
    import the SearXNG tool via the runtime package path
    (``app.runtime.my_tools``).
  - ``from mcphub_client import MCPHubProxyTool`` kept as-is; the
    module is part of the wider runtime.
"""
import logging
import json
from typing import Dict, List, Any, Optional, Callable
from contextlib import contextmanager
import io
import sys
import tempfile

logger = logging.getLogger("shizoai_bridge")


# ──────────────────────────────────────────────────────────────────────────
# CREDENTIALS FOR SHIZOAI (from Environment)
# ──────────────────────────────────────────────────────────────────────────
def get_shizoai_credentials() -> Dict[str, str]:
    """Get API keys from environment for ShizoAI."""
    return {
        "OPENAI_API_KEY": "",
        "ANTHROPIC_API_KEY": "",
        "GROQ_API_KEY": "",
        "OLLAMA_API_KEY": "",
        "AZURE_API_KEY": "",
    }


# ──────────────────────────────────────────────────────────────────────────
# CONSOLE OUTPUT CAPTURE (Context Manager)
# ──────────────────────────────────────────────────────────────────────────
@contextmanager
def capture_console_output():
    """Capture stdout/stderr during crew execution."""
    stdout_capture = io.StringIO()
    stderr_capture = io.StringIO()

    old_stdout = sys.stdout
    old_stderr = sys.stderr

    try:
        sys.stdout = stdout_capture
        sys.stderr = stderr_capture
        yield stdout_capture, stderr_capture
    finally:
        sys.stdout = old_stdout
        sys.stderr = old_stderr


# ──────────────────────────────────────────────────────────────────────────
# SHIZOAI IMPORTS (with fallbacks)
# ──────────────────────────────────────────────────────────────────────────
class ShizoAIBridge:
    """
    Real ShizoAI Integration Bridge

    Stellt echte shizoai.Crew, shizoai.Agent, shizoai.Task Objekte bereit
    und ermöglicht die Steuerung über MCP.
    """

    def __init__(self):
        self._crew_instances = {}
        self._mcp_tools = {}
        self._builtin_tool_factories = {}
        self._shizoai_crew = None
        self._shizoai_agents = []
        self._shizoai_tasks = []

        # Import ShizoAI
        try:
            from crewai import Crew, Agent, Task, Process, LLM
            self.Crew = Crew
            self.Agent = Agent
            self.Task = Task
            self.Process = Process
            self.LLM = LLM
            logger.info("✅ ShizoAI imported successfully")
        except ImportError as e:
            logger.warning(f"⚠️ ShizoAI not available: {e}")
            self.Crew = None
            self.Agent = None
            self.Task = None
            self.LLM = None

        # Register built-in tools (no Streamlit dependencies)
        self._register_builtin_tools()

    def _register_builtin_tools(self):
        """Register built-in tools that don't require Streamlit (UI-only)."""
        try:
            from app.runtime.my_tools import SearXNGSearchTool
            self._builtin_tool_factories['SearXNGSearchTool'] = (
                lambda: SearXNGSearchTool(base_url='http://searxng:8080')
            )
            logger.info("✅ SearXNG tool registered for API")
        except Exception as e:
            logger.debug(f"SearXNG tool registration skipped: {e}")

    # ═════════════════════════════════════════════════════════════════════
    # AGENT CREATION
    # ═════════════════════════════════════════════════════════════════════

    def create_agent(
        self,
        name: str,
        role: str,
        goal: str,
        backstory: str,
        tools: List[str] = None,
        verbose: int = 2,
        allow_delegation: bool = False,
        llm=None,
    ):
        """Create a ShizoAI Agent."""
        if self.Agent is None:
            logger.error("ShizoAI Agent not available")
            return None

        agent_tools = self._get_mcp_tools(tools) if tools else []

        # ShizoAI v1.5.0 expects verbose as bool
        verbose_bool = bool(verbose) if verbose else False

        kwargs = dict(
            role=role,
            goal=goal,
            backstory=backstory,
            tools=agent_tools,
            verbose=verbose_bool,
            allow_delegation=allow_delegation
        )
        if llm is not None:
            kwargs["llm"] = llm
        else:
            # If no LLM given, try Ollama default (to avoid OpenAI errors)
            logger.info("No LLM provided, trying default Ollama LLM")
            try:
                from app.llm.llms import create_ollama_llm
                default_llm = create_ollama_llm("gemma4:latest", temperature=0.15)
                kwargs["llm"] = default_llm
            except Exception as e:
                logger.error(f"Cannot create default LLM: {e}")
                # ShizoAI will fail without an llm, but we propagate the error

        agent = self.Agent(**kwargs)
        return agent

    def _get_mcp_tools(self, tool_names: List[str]) -> List[Any]:
        """Get MCP tools by name. Returns actual ShizoAI-compatible tool instances."""
        tools = []
        for name in tool_names:
            if not name:
                continue
            # 1) Try built-in tool factories (no Streamlit dependency)
            if name in self._builtin_tool_factories:
                try:
                    tool_instance = self._builtin_tool_factories[name]()
                    if tool_instance:
                        tools.append(tool_instance)
                    continue
                except Exception as e:
                    logger.warning(f"  Built-in tool '{name}' failed: {e}")

            # 2) Try MCPHub proxy tools (mcphub_* prefix)
            if name.startswith('mcphub_'):
                try:
                    from mcphub_client import MCPHubProxyTool
                    server_name = name.replace('mcphub_', '')
                    tool_instance = MCPHubProxyTool(server_name=server_name)
                    tools.append(tool_instance)
                    logger.info(f"  MCPHub proxy tool '{name}' loaded for server '{server_name}'")
                    continue
                except Exception as e:
                    logger.warning(f"  MCPHub tool '{name}' failed: {e}")

            # 3) Try registered MCP tools dict
            if name in self._mcp_tools:
                info = self._mcp_tools[name]
                tools.append(info)
        return tools

    # ═════════════════════════════════════════════════════════════════════
    # TASK CREATION
    # ═════════════════════════════════════════════════════════════════════

    def create_task(
        self,
        description: str,
        agent: Any,
        expected_output: str,
        tools: List[str] = None,
        context: List[Any] = None
    ):
        """Create a ShizoAI Task."""
        if self.Task is None:
            logger.error("ShizoAI Task not available")
            return None

        task_tools = self._get_mcp_tools(tools) if tools else []
        context_tasks = context if context else []

        task = self.Task(
            description=description,
            agent=agent,
            expected_output=expected_output,
            tools=task_tools,
            context=context_tasks
        )
        return task

    # ═════════════════════════════════════════════════════════════════════
    # CREW CREATION
    # ═════════════════════════════════════════════════════════════════════

    def create_crew(
        self,
        name: str,
        agents: List[Any],
        tasks: List[Any],
        process: str = "sequential",
        verbose: int = 2,
        max_rpm: int = 1000,
        manager_llm: str = None,
        planning: bool = False
    ):
        """Create a ShizoAI Crew."""
        if self.Crew is None:
            logger.error("ShizoAI Crew not available")
            return None

        # Process mapping
        process_map = {
            "sequential": self.Process.sequential,
            "hierarchical": self.Process.hierarchical
        }
        process_type = process_map.get(process, self.Process.sequential)

        # ShizoAI v1.5.0 expects verbose as bool
        verbose_bool = bool(verbose) if verbose else False

        crew_kwargs = dict(
            agents=agents,
            tasks=tasks,
            process=process_type,
            verbose=verbose_bool,
            max_rpm=max_rpm,
            planning=planning,
        )
        if manager_llm is not None:
            crew_kwargs["manager_llm"] = manager_llm

        crew = self.Crew(**crew_kwargs)

        return crew

    # ═════════════════════════════════════════════════════════════════════
    # KICKOFF EXECUTION
    # ═════════════════════════════════════════════════════════════════════

    def kickoff_crew(
        self,
        crew: Any,
        inputs: Dict[str, Any] = None,
        on_task_start: Callable = None,
        on_task_finish: Callable = None
    ):
        """
        Execute crew and capture console output + results.

        Returns:
            tuple: (console_output, results, status)
        """
        if crew is None:
            return ("❌ Crew instance not provided", None, "error")

        try:
            with capture_console_output() as (stdout, stderr):
                # Bug #96: `crew` is a MyCrew wrapper (custom class), not a
                # CrewAI Crew. MyCrew has no `.kickoff()` method. The actual
                # CrewAI Crew is built via `crew.get_shizoai_crew()`. Detect
                # MyCrew by duck-typing: if it has get_shizoai_crew(), use it,
                # otherwise treat it as a CrewAI Crew.
                if hasattr(crew, "get_shizoai_crew"):
                    real_crew = crew.get_shizoai_crew()
                else:
                    real_crew = crew

                # Bug fix (2026-07-30): capture LLM token usage via the
                # CrewAI event bus. CrewAI's LLMCallCompletedEvent fires
                # after each LLM call inside the BaseLLM.call() stack and
                # the emitting LLM instance is passed as `source`. The LLM
                # has just stored its own usage via _track_token_usage_internal()
                # before the event fires, so source.get_token_usage_summary()
                # returns the cumulative tokens for that call.
                #
                # This works regardless of whether agent.llm is a BaseLLM
                # instance or a string (the latter broke the previous
                # calculate_usage_metrics() path).
                try:
                    from crewai.events.event_bus import crewai_event_bus
                    from crewai.events.types.llm_events import LLMCallCompletedEvent
                    from crewai.llms.base_llm import BaseLLM
                except Exception as _ie:
                    logger.warning("crewai event bus import failed: %s", _ie)
                    crewai_event_bus = None
                    LLMCallCompletedEvent = None
                    BaseLLM = None

                usage_holder = {"prompt": 0, "completion": 0, "total": 0,
                                "cached": 0, "requests": 0,
                                "provider": None, "model": None}

                _llm_completed_handler = None
                if crewai_event_bus is not None and LLMCallCompletedEvent is not None:
                    def _on_llm_completed(source, event):
                        try:
                            # `source` is the BaseLLM that emitted. After
                            # its call, the internal usage tracker holds
                            # the cumulative numbers for THIS call.
                            llm = source
                            if BaseLLM is not None and isinstance(llm, BaseLLM):
                                usage = llm.get_token_usage_summary()
                                if usage is not None:
                                    pt = int(getattr(usage, "prompt_tokens", 0) or 0)
                                    ct = int(getattr(usage, "completion_tokens", 0) or 0)
                                    tt = int(getattr(usage, "total_tokens", 0) or 0)
                                    cd = int(getattr(usage, "cached_prompt_tokens", 0) or 0)
                                    # `get_token_usage_summary()` returns a
                                    # UUsageMetrics object whose fields are
                                    # cumulative across all calls on this LLM.
                                    # Use the max so we don't accidentally
                                    # downgrade when wrapping.
                                    if tt > usage_holder["total"]:
                                        usage_holder["prompt"] = pt
                                        usage_holder["completion"] = ct
                                        usage_holder["total"] = tt
                                        usage_holder["cached"] = cd
                                    usage_holder["requests"] += 1
                                    if usage_holder["provider"] is None:
                                        usage_holder["provider"] = getattr(llm, "provider", None)
                                    if usage_holder["model"] is None:
                                        usage_holder["model"] = (
                                            getattr(llm, "model", None)
                                            or getattr(llm, "model_name", None)
                                            or getattr(event, "model", None)
                                        )
                        except Exception as _ue:
                            logger.warning("LLMCallCompletedEvent handler failed: %s", _ue)

                    crewai_event_bus.on(LLMCallCompletedEvent)(_on_llm_completed)
                    _llm_completed_handler = _on_llm_completed

                try:
                    results = real_crew.kickoff(inputs=inputs or {})
                finally:
                    # Unsubscribe so we don't leak handlers across kickoffs.
                    if crewai_event_bus is not None and _llm_completed_handler is not None:
                        try:
                            crewai_event_bus.off(LLMCallCompletedEvent)(_llm_completed_handler)
                        except Exception:
                            try:
                                crewai_event_bus._sync_handlers.get(LLMCallCompletedEvent, set()).discard(
                                    _llm_completed_handler
                                )
                            except Exception:
                                pass

                # Stash captured usage on the wrapper so _run_crew can
                # pick it up after kickoff returns.
                crew._shizoai_usage = usage_holder

                console_output = stdout.getvalue()
                stderr_output = stderr.getvalue()

                if console_output:
                    logger.info(f"Console output captured: {console_output[:200]}...")

                return console_output + stderr_output, results, "success"

        except Exception as e:
            error_output = f"❌ Crew execution failed: {str(e)}"
            logger.error(error_output)
            return error_output, None, "error"

    # ═════════════════════════════════════════════════════════════════════
    # TASK EXECUTION (single task mode)
    # ═════════════════════════════════════════════════════════════════════

    def execute_task(
        self,
        task: Any,
        inputs: Dict[str, Any] = None
    ):
        """Execute a single task."""
        if task is None:
            return "❌ Task instance not provided", None, "error"

        try:
            with capture_console_output() as (stdout, stderr):
                result = task.execute()

                console_output = stdout.getvalue()
                stderr_output = stderr.getvalue()

                return console_output + stderr_output, result, "success"

        except Exception as e:
            error_output = f"❌ Task execution failed: {str(e)}"
            logger.error(error_output)
            return error_output, None, "error"

    # ═════════════════════════════════════════════════════════════════════
    # RESULTS PROCESSING
    # ═════════════════════════════════════════════════════════════════════

    def parse_results(
        self,
        results: Any
    ) -> Dict[str, Any]:
        """Parse crew results into usable format."""
        if results is None:
            return {"error": "No results to parse"}

        try:
            if hasattr(results, 'to_dict'):
                return results.to_dict()
            elif hasattr(results, '__dict__'):
                return {
                    "direct_output": str(results),
                    "raw_type": str(type(results))
                }
            else:
                return {"output": str(results)}

        except Exception as e:
            logger.error(f"Failed to parse results: {e}")
            return {"error": str(e)}

    # ═════════════════════════════════════════════════════════════════════
    # TOOL REGISTRATION
    # ═════════════════════════════════════════════════════════════════════

    def register_mcp_tool(
        self,
        name: str,
        func: Callable,
        description: str = ""
    ):
        """Register a function as MCP tool for ShizoAI."""
        self._mcp_tools[name] = {
            "func": func,
            "description": description,
            "name": name
        }
        logger.info(f"Registered MCP tool: {name}")


# ──────────────────────────────────────────────────────────────────────────
# SINGLETON INSTANCE
# ──────────────────────────────────────────────────────────────────────────
_bridge = ShizoAIBridge()

# Expose public API
create_agent = _bridge.create_agent
create_task = _bridge.create_task
create_crew = _bridge.create_crew
kickoff_crew = _bridge.kickoff_crew
execute_task = _bridge.execute_task
parse_results = _bridge.parse_results
register_mcp_tool = _bridge.register_mcp_tool


# ──────────────────────────────────────────────────────────────────────────
# UTILITY: Create default agents (for seeding)
# ──────────────────────────────────────────────────────────────────────────
def create_research_agent(crew_id: int = None):
    """Create a default Research Agent."""
    return create_agent(
        name="Researcher",
        role="Senior Research Analyst",
        goal="Find and analyze relevant data sources",
        backstory="You are an experienced analyst with focus on market research.",
        tools=[],
        verbose=2
    )


def create_trading_agent(crew_id: int = None):
    """Create a default Trading Agent."""
    return create_agent(
        name="Trader",
        role="Trading Strategist",
        goal="Develop and execute trading strategies",
        backstory="You are a quantitative trader with 10 years experience.",
        tools=[],
        verbose=2
    )


def create_marketing_agent(crew_id: int = None):
    """Create a default Marketing Agent."""
    return create_agent(
        name="(marketer",
        role="Marketing Strategist",
        goal="Develop effective marketing strategies",
        backstory="You are a creative strategist with digital marketing experience.",
        tools=[],
        verbose=2
    )


# Mark module as loaded
logger.info("ShizoAI Bridge loaded with real integration")
