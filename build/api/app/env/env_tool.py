"""
ShizoAI Environment Tool — CrewAI BaseTool that exposes env vars to agents.

The tool DOES NOT return raw values. It executes permitted actions and
returns only the action result (e.g. HTTP response body).

Agent sees:
  - The tool's docstring (describes what env vars are available and how to use them)
  - Action results (e.g. "API responded 200: ...")
Agent does NOT see:
  - Plaintext values
  - The Fernet key
  - Other env vars' values

Ported from OLD shizoai (build/shared/env_tool.py) — Phase 9 rebuild.
Streamlit-free; no sys.path hacks; uses app-relative imports.
"""
from __future__ import annotations

from typing import Any, Optional, Type

# Pydantic v1/v2 compat
try:
    from pydantic.v1 import BaseModel, Field
except ImportError:
    from pydantic import BaseModel, Field

from app.env import env_store

try:
    from crewai.tools import BaseTool
    _HAVE_CREWAI = True
except ImportError:
    _HAVE_CREWAI = False
    BaseTool = object  # type: ignore


# ─── Input schema ─────────────────────────────────────────────────────
class EnvVarToolInput(BaseModel):
    name: str = Field(..., description="Name of the env var (UPPERCASE, e.g. MY_API_KEY)")
    action: str = Field(
        default="fetch_description",
        description="Action to perform: fetch_description, use_for_http_get, use_for_http_post, fetch_value (rare/unsafe)"
    )
    target: Optional[str] = Field(
        default=None,
        description="For http_get/http_post: the URL to call. The value will be sent as Authorization header."
    )
    body: Optional[str] = Field(
        default=None,
        description="For http_post: optional request body (JSON string)"
    )
    header_name: Optional[str] = Field(
        default="Authorization",
        description="HTTP header name to use for the value (default: Authorization)"
    )


# ─── Tool class ───────────────────────────────────────────────────────
if _HAVE_CREWAI:
    class EnvVarTool(BaseTool):
        """Use environment variables stored in ShizoAI's secret store.

        The tool performs a permitted action (http_get, http_post, fetch_description)
        and returns the result. The plaintext value is NEVER returned to the LLM.

        Common use:
          - use_env_var(name="MY_API_KEY", action="use_for_http_get", target="https://api.example.com/me")
        """
        name: str = "use_env_var"
        description: str = (
            "Use a ShizoAI-stored environment variable (API key, password, token). "
            "The value is never returned directly — only action results. "
            "Actions: 'fetch_description' (returns description), "
            "'use_for_http_get' (performs HTTP GET, returns response body), "
            "'use_for_http_post' (performs HTTP POST, returns response body), "
            "'fetch_value' (returns raw value, only when explicitly allowed — avoid)."
        )
        args_schema: Type[BaseModel] = EnvVarToolInput
        _agent_id: Optional[int] = None
        _crew_id: Optional[int] = None
        _kickoff_id: Optional[int] = None

        def __init__(self, *, agent_id: Optional[int] = None,
                      crew_id: Optional[int] = None,
                      kickoff_id: Optional[int] = None,
                      **kwargs):
            super().__init__(**kwargs)
            self._agent_id = agent_id
            self._crew_id = crew_id
            self._kickoff_id = kickoff_id

        def _run(self, name: str, action: str = "fetch_description",
                  target: Optional[str] = None, body: Optional[str] = None,
                  header_name: str = "Authorization", **kwargs) -> str:
            import json
            try:
                # Trim name to avoid LLM typo leakage
                name = (name or "").strip()
                if not name:
                    return json.dumps({"success": False, "error": "name is required"})

                result = env_store.execute_action(
                    name=name,
                    action=action,
                    agent_id=self._agent_id,
                    crew_id=self._crew_id,
                    kickoff_id=self._kickoff_id,
                    target=target,
                    body=body,
                    header_name=header_name,
                )
                # Result is JSON-serializable; return as string
                return json.dumps(result, default=str, ensure_ascii=False)
            except Exception as e:
                return json.dumps({"success": False, "error": str(e)})

else:
    # Stub for environments without crewai (e.g. unit tests)
    class EnvVarTool:  # type: ignore
        name = "use_env_var"
        def __init__(self, *args, **kwargs): pass
        def _run(self, *args, **kwargs):
            return '{"success": false, "error": "crewai not available"}'


# ─── Factory ──────────────────────────────────────────────────────────
def make_env_tool_for_var(name: str, *, agent_id: int = None,
                           crew_id: int = None, kickoff_id: int = None):
    """Build a single-purpose EnvVarTool bound to one specific var name.
    The agent can ONLY call this tool with this exact name, which is even
    more LLM-safe than the generic EnvVarTool."""
    if not _HAVE_CREWAI:
        return None

    class _Bound(EnvVarTool):
        args_schema = EnvVarToolInput  # reuse schema
    # Override _run to inject the name
    bound = _Bound(agent_id=agent_id, crew_id=crew_id, kickoff_id=kickoff_id)
    bound.name = f"use_env_{name}"
    bound.description = (
        f"Use the env var '{name}' stored in ShizoAI secret store. "
        f"The value is never returned directly. Actions: fetch_description, "
        f"use_for_http_get, use_for_http_post. Example: "
        f'{{"action": "use_for_http_get", "target": "https://api.example.com/me"}}'
    )

    def _bound_run(name_: str = name, action: str = "fetch_description",
                     target: Optional[str] = None, body: Optional[str] = None,
                     header_name: str = "Authorization", **kwargs):
        return EnvVarTool._run(bound, name_, action, target, body, header_name, **kwargs)
    bound._run = _bound_run  # type: ignore
    return bound
