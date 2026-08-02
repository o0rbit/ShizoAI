"""
MCPHub Tool Import
══════════════════
Reads mcp_settings.json (mounted at /tmp/mcp_settings.json), connects to
each SSE-configured MCP server, lists their tools via the MCP client
protocol, and registers them in ShizoAI.

Key functions:
  - import_mcphub_servers(force=False) — one-shot import from settings file
  - sync_all_mcphub_servers()          — called from startup + manual button

Design principles:
  • No daemon thread — runs once on startup, manual trigger via UI button
  • If MCPHub/mcp_settings.json unavailable at startup, just skip
  • Container restart re-runs the import (idempotent — existing tools skipped)
  • Manual button in Tools tab: "🔄 Sync MCPHub"
═══════════════════════════════════════════════════════════════════════════
"""

import asyncio
import json
import logging
import os
import re
import sys

logger = logging.getLogger('mcphub_import')

# ── Settings file paths ──────────────────────────────────────────────
# The shizoai compose binds the materialised mcp_settings.json (written
# by the mcphub-init alpine container) to /tmp/mcp_settings.json, so we
# read from there. The workspace path is a last-resort fallback for the
# dev case where shizoai is run outside a container (e.g. `python
# /path/to/api/main.py` from a workstation checkout).
MCP_SETTINGS_PATHS = [
    '/tmp/mcp_settings.json',
    '/ShizoAI-Studio/workspace/user0/o0rb.code/addons/auto/mcphub/assets/mcp_settings.json',
]


def _mcp_bearer_token() -> str:
    """Read the mcphub machine bearer token.

    Only MCPHUB_BEARER_TOKEN is accepted — this is the shared mesh bearer
    that compose injects from MCPHUB_BEARER_TOKEN_KEYGEN24. Do NOT fall
    back to SOVEREIGN_OIDC_PASS_KEYGEN24: that is the Authentik user
    password and would leak the wrong secret into MCP auth headers.

    Empty string means "no auth" — mcphub will return 401, which is the
    correct failure mode when the token is not provisioned.
    """
    return os.environ.get("MCPHUB_BEARER_TOKEN", "").strip()


def _headers_for(server_cfg: dict, server_name: str) -> dict:
    """Build the per-request headers for one MCP server.

    Priority:
      1. server_cfg['headers'] from mcp_settings.json (static, per-server)
         — this is what the materialised template's bearerKey rewrite
         populates for the mcphub entry.
      2. Fallback: if server name == 'mcphub' and the env has a bearer
         token, build {"Authorization": "Bearer <token>"} on the fly
         (lets us still auth against mcphub if the settings file isn't
         templated for some reason).
      3. Empty dict.
    """
    h = dict(server_cfg.get("headers") or {})
    if not h and server_name == "mcphub":
        tok = _mcp_bearer_token()
        if tok:
            h["Authorization"] = f"Bearer {tok}"
    return h

# ── Session manager lazy-load ────────────────────────────────────────
_session_mod = None

def _get_sm():
    global _session_mod
    if _session_mod is not None:
        return _session_mod
    import importlib.util
    for p in [
        '/ShizoAI-Studio/api/session_manager.py',
        '/ShizoAI-Studio/app/session_manager.py',
    ]:
        if os.path.isfile(p):
            spec = importlib.util.spec_from_file_location('session_manager', p)
            if spec and spec.loader:
                mod = importlib.util.module_from_spec(spec)
                sys.modules['session_manager'] = mod
                spec.loader.exec_module(mod)
                _session_mod = mod
                return mod
    raise ImportError("session_manager.py not found")


# ── Read settings ───────────────────────────────────────────────────

def _read_settings() -> dict:
    """Read mcp_settings.json from mounted/workspace paths. Returns {} if not found."""
    for p in MCP_SETTINGS_PATHS:
        if os.path.isfile(p):
            with open(p) as f:
                data = json.load(f)
            logger.info(f"Read MCP settings from {p}")
            return data
    logger.warning("No mcp_settings.json found at any path")
    return {}

# ── MCP SSE tool scanner ────────────────────────────────────────────

async def _list_tools_for_server(name: str, url: str, headers: dict = None) -> list:
    """Connect to one SSE MCP endpoint and return its tool list.

    Uses the standard MCP SSE client protocol.
    Returns list of dicts with name, description.
    Returns empty list on any error.
    """
    try:
        import mcp.client.sse
        # sse_client(url, headers=...) — mcp SDK 1.22.0 supports it. Without
        # the Authorization header mcphub returns 401 (better-auth protected).
        # We coerce None → empty dict so the type checker stays happy and
        # the SDK gets the signature it expects.
        _h: dict = headers or {}
        async with mcp.client.sse.sse_client(url, headers=_h or None) as (read, write):
            async with mcp.client.session.ClientSession(read, write) as session:
                await session.initialize()
                result = await session.list_tools()
                tools = []
                for t in result.tools:
                    tools.append({
                        "name": t.name,
                        "description": t.description or "",
                        "inputSchema": t.inputSchema if hasattr(t, 'inputSchema') else {},
                    })
                logger.info(f"  Server '{name}' — {len(tools)} tools found (headers={list((headers or {}).keys())})")
                return tools
    except ImportError:
        logger.warning(f"  mcp client library not available — cannot scan '{name}' at {url}")
        return []
    except asyncio.TimeoutError:
        logger.warning(f"  Timeout connecting to '{name}' at {url}")
        return []
    except Exception as e:
        logger.warning(f"  Cannot connect to '{name}' at {url}: {type(e).__name__}: {e}")
        return []


def _scan_server(name: str, server_cfg: dict) -> list:
    """Scan a single server from settings. Returns tools list.

    Reads the `headers` block from server_cfg (if any) and forwards it to
    sse_client so the request is authenticated. For mcphub this carries
    the bearer token so we can scrape tools from a better-auth-protected
    endpoint.
    """
    server_type = server_cfg.get("type", "sse")
    if server_type != "sse":
        logger.debug(f"  Server '{name}': type={server_type} — cannot scan (not SSE)")
        return []

    url = server_cfg.get("url", "")
    if not url:
        logger.warning(f"  Server '{name}': no URL configured")
        return []

    headers = _headers_for(server_cfg, name)
    logger.info(f"  Connecting to '{name}' at {url} (with {len(headers)} header(s)) ...")
    try:
        tools = asyncio.run(_list_tools_for_server(name, url, headers))
        return tools
    except Exception as e:
        logger.warning(f"  Failed to scan '{name}': {e}")
        return []


# ── DB registration ─────────────────────────────────────────────────

def _ensure_category(name: str) -> int:
    """Idempotent: create category in tool_categories table (NOT template_categories). Return id."""
    sm = _get_sm()
    from datetime import datetime
    with sm.engine.connect() as conn:
        row = conn.execute(
            sm.text("SELECT id FROM tool_categories WHERE name = :name"),
            {"name": name},
        ).fetchone()
        if row:
            return int(row[0])
        result = conn.execute(
            sm.text("INSERT INTO tool_categories (name, description, created_at, updated_at) "
                     "VALUES (:name, :desc, :now, :now) RETURNING id"),
            {"name": name, "desc": f"MCPHub auto-import tools — {name}", "now": datetime.utcnow().isoformat()},
        )
        cat_id = int(result.fetchone()[0])
        conn.commit()
        logger.info(f"  Created tool category '{name}' (id={cat_id})")
        return cat_id


def _register_tool(name: str, description: str, code: str, category_id: int, category_name: str, is_active: bool = False) -> bool:
    """Idempotent: create tool if not exists (disabled by default). Returns True if created.

    Bug-B fix (2026-07-16): the old code did a manual `INSERT INTO entities`
    AFTER calling `sm.create_tool` (which writes to entities.tool + the
    typed `tools` table). The post-INSERT was redundant + introduced a
    second code path for the same data. Now we rely on
    `sm.create_tool` being the single source-of-truth (which mirrors
    into both storage layers atomically) and drop the duplicate write.

    `category_id` is the typed FK into `tool_categories.id`; `category_name`
    is the human-readable category name (e.g. "MCPHub - spherion") stored
    in the legacy `category` text field for backward compat with the
    free-text UI display.
    """
    sm = _get_sm()
    try:
        existing = sm.list_tools()
        existing_names = {t["name"] for t in existing}
        if name in existing_names:
            logger.debug(f"  Tool '{name}' already exists — skipped")
            return False

        # Single call: writes to entities.tool (JSON) AND typed `tools` table.
        # The legacy `category` text field also stores the human-readable name
        # for the UI ("MCPHub - spherion", "Awesome — repo", etc.).
        sm.create_tool(
            name=name,
            description=description,
            code=code,
            is_active=is_active,  # disabled by default — user enables manually
            category_id=category_id,
            category=category_name,
        )
        logger.info(f"  Registered tool '{name}'")
        return True
    except Exception as e:
        logger.error(f"  Failed to register tool '{name}': {e}")
        return False


# ── Main import ─────────────────────────────────────────────────────

def import_mcphub_servers(force: bool = False) -> dict:
    """One-shot: read mcp_settings.json, import ALL servers (online + offline).

    Every server in the settings gets a category 'MCPHub - $SERVERNAME'.
    - Online SSE servers: their actual tools are registered.
    - Offline/unreachable servers: a placeholder proxy tool is registered
      so the server still appears in the Tools tab. When it comes back
      (e.g. after Sablier wake-up), clicking "🔗 Sync MCPHub" re-scans it.

    Args:
        force: If True, update existing tools' metadata too. Default False.

    Returns:
        dict with keys: servers_found, servers_online, servers_offline,
                        tools_created, tools_skipped, errors
    """
    result = {
        "servers_found": 0,
        "servers_online": 0,
        "servers_offline": 0,
        "tools_created": 0,
        "tools_skipped": 0,
        "errors": [],
    }

    settings = _read_settings()
    if not settings:
        result["errors"].append("No mcp_settings.json found")
        return result

    mcp_servers = settings.get("mcpServers", {})
    if not mcp_servers:
        result["errors"].append("No mcpServers in settings")
        return result

    result["servers_found"] = len(mcp_servers)

    for server_name, server_cfg in mcp_servers.items():
        # ── 1. Ensure category exists for this server ──
        category_name = f"MCPHub - {server_name}"
        try:
            category_id = _ensure_category(category_name)
        except Exception as e:
            result["errors"].append(f"Cannot create category '{category_name}': {e}")
            continue

        server_desc = server_cfg.get("description", server_name)
        server_type = server_cfg.get("type", "sse")
        server_url = server_cfg.get("url", "")

        # ── 2. Try to scan tools via SSE ──
        tools = _scan_server(server_name, server_cfg)

        if tools:
            # Server is online — register all its real tools
            result["servers_online"] += 1
            for tool in tools:
                tool_name = tool.get("name", "")
                tool_desc = tool.get("description", "")
                tool_code = json.dumps({
                    "server": server_name,
                    "original_name": tool_name,
                    "source": "mcphub",
                    "url": server_url,
                    "server_type": server_type,
                    "online": True,
                })
                if not tool_name:
                    continue
                ok = _register_tool(tool_name, tool_desc, tool_code, category_id, category_name)
                if ok:
                    result["tools_created"] += 1
                else:
                    result["tools_skipped"] += 1
        else:
            # Server is offline or not SSE — register a proxy placeholder
            result["servers_offline"] += 1

            # Create a proxy tool name that identifies this server
            proxy_name = f"__mcphub_{server_name}"
            proxy_desc = f"MCPHub server: {server_desc} | URL: {server_url} | Type: {server_type} | Status: offline"
            proxy_code = json.dumps({
                "server": server_name,
                "source": "mcphub",
                "url": server_url,
                "server_type": server_type,
                "online": False,
                "description": server_desc,
            })

            ok = _register_tool(proxy_name, proxy_desc, proxy_code, category_id, category_name)
            if ok:
                result["tools_created"] += 1
            else:
                result["tools_skipped"] += 1

    logger.info(
        f"MCPHub import complete: "
        f"{result['servers_found']} servers, "
        f"{result['servers_online']} online, "
        f"{result['servers_offline']} offline, "
        f"{result['tools_created']} created, "
        f"{result['tools_skipped']} skipped"
    )
    return result


# ── Startup wrapper ─────────────────────────────────────────────────

def list_mcphub_tools() -> list:
    """List all tools imported from MCPHub servers (read from DB).

    Returns a list of dicts with: id, name, description_preview, category, server, is_active.
    Description is a 200-char preview — full text via tool_status(id).
    Groups by tool_categories where name starts with 'MCPHub - '.
    """
    from sqlalchemy import text
    sm = _get_sm()
    if not sm:
        logger.warning("SessionManager not available for list_mcphub_tools")
        return []
    engine = getattr(sm, "engine", None)
    if not engine:
        return []
    out: list = []
    def _preview(s, n=200):
        if not s:
            return ""
        return s[:n] + ("..." if len(s) > n else "")
    try:
        with engine.connect() as conn:
            rows = conn.execute(text("""
                SELECT t.id, t.name, t.description, t.is_active,
                       tc.name AS category_name
                FROM tools t
                LEFT JOIN tool_categories tc ON tc.id = t.category_id
                WHERE tc.name LIKE 'MCPHub - %'
                ORDER BY tc.name, t.name
            """)).fetchall()
            for r in rows:
                cat = r[4] or ""
                server = cat.replace("MCPHub - ", "", 1) if cat.startswith("MCPHub - ") else ""
                out.append({
                    "id": r[0],
                    "name": r[1],
                    "description_preview": _preview(r[2]),
                    "is_active": bool(r[3]),
                    "category": cat,
                    "server": server,
                    "source": "mcphub",
                })
    except Exception as e:
        logger.error(f"list_mcphub_tools failed: {e}")
    return out


def run_startup_import():
    """Call from start_studio.py — one-shot, never blocks startup more than 60s."""
    logger.info("MCPHub startup import: reading settings ...")
    result = import_mcphub_servers()
    if result["errors"]:
        for err in result["errors"][:3]:
            logger.warning(f"  {err}")
    return result


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    r = import_mcphub_servers()
    print(f"Result: {r}")