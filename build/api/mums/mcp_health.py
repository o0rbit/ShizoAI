"""
mums/mcp_health.py — Cascade MCP health probe for the MuM's validator.

Tries a few known endpoints per MCP server type:
  - FastMCP 2.x: GET /health, GET /mcp
  - Legacy SSE:   GET /sse, GET /tools
Returns the first 2xx it finds, with tool-count if the body is JSON.
"""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

import httpx

log = logging.getLogger("mums.mcp_health")


class MCPServerHealth:
    def __init__(self, server_id: str, reachable: bool, tool_count: int = 0,
                 missing_tools: Optional[List[str]] = None,
                 latency_ms: int = 0, error: Optional[str] = None):
        self.server_id = server_id
        self.reachable = reachable
        self.tool_count = tool_count
        self.missing_tools = missing_tools or []
        self.latency_ms = latency_ms
        self.error = error

    def to_dict(self) -> Dict[str, Any]:
        return {
            "server_id": self.server_id,
            "reachable": self.reachable,
            "tool_count": self.tool_count,
            "missing_tools": self.missing_tools,
            "latency_ms": self.latency_ms,
            "error": self.error,
        }


class MCPHealthProbe:
    """Probes a map of server_id → base_url for reachability + tool count."""

    def __init__(self, urls: Dict[str, str], timeout_s: float = 5.0):
        self.urls = urls
        self.timeout_s = timeout_s

    async def probe(self, server_id: str,
                    expected_tools: Optional[List[str]] = None) -> MCPServerHealth:
        url = self.urls.get(server_id, "")
        if not url:
            return MCPServerHealth(
                server_id=server_id, reachable=False,
                error=f"no URL configured for {server_id}",
            )
        # Strip trailing /sse, /mcp, or / so we can try multiple paths
        base = url.rstrip("/sse").rstrip("/").rstrip("/mcp")
        candidates = [
            f"{base}/health",
            f"{base}/",
            url,
            f"{base}/tools",
        ]
        last_error = ""
        latency_ms = 0
        for path in candidates:
            try:
                async with httpx.AsyncClient(timeout=self.timeout_s) as client:
                    resp = await client.get(path)
                    latency_ms = int(resp.elapsed.total_seconds() * 1000)
                    if resp.status_code < 400:
                        tool_count = 0
                        try:
                            data = resp.json()
                            tools = data.get("tools", [])
                            tool_count = len(tools) if isinstance(tools, list) else 0
                        except Exception:
                            pass
                        return MCPServerHealth(
                            server_id=server_id,
                            reachable=True,
                            tool_count=tool_count,
                            missing_tools=expected_tools or [],
                            latency_ms=latency_ms,
                        )
                    last_error = f"{path} -> {resp.status_code}"
            except Exception as e:
                last_error = f"{path}: {type(e).__name__}: {str(e)[:100]}"
        return MCPServerHealth(
            server_id=server_id, reachable=False,
            missing_tools=expected_tools or [],
            latency_ms=latency_ms,
            error=last_error or "no probe candidate succeeded",
        )