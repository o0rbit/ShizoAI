"""MCPHub sync + proxy — 1:1 portiert aus shizoai-streamlit mcphub_client.py.

Per-Server:
- Eigene Tool-Category: "MCPHub - <server-name>"
- Jedes Tool landet als Eintrag in tools mit name="mcp_<server>__<tool>" und der Server-Category
- Server selbst landet als Tool mit name="mcp_server_<server>" in derselben Category
"""
from __future__ import annotations
import json
import os
import urllib.request
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException
from app.api.deps import get_current_user
import logging
import psycopg2

logger = logging.getLogger("shizoai.api.mcphub")
router = APIRouter(prefix="/mcp", tags=["mcp"])

MCPHUB_URL = os.environ.get("MCPHUB_URL", "http://o0rb-mcphub:3000/api").rstrip("/")


def _mcp_bearer_token() -> str:
    """Read bearer token with Streamlit-style fallback.

    Priority:
      1. MCPHUB_BEARER_TOKEN env var (compose-injected from MCPHUB_BEARER_TOKEN_KEYGEN24)
      2. mcp_settings.json on shared volume (mcphub-init writes this on first start)
      3. Empty string -> mcphub returns 401 (correct failure mode)
    """
    tok = os.environ.get("MCPHUB_BEARER_TOKEN", "").strip()
    if tok:
        return tok
    settings_paths = [
        "/tmp/mcp_settings.json",
        "/ShizoAI/shared_data/mcp_settings.json",
        "/SYSTEM/core/app/mcp_settings.json",
    ]
    for sp in settings_paths:
        try:
            with open(sp) as f:
                settings = json.load(f)
            mcphub_cfg = (settings.get("mcpServers") or {}).get("mcphub") or {}
            headers = mcphub_cfg.get("headers") or {}
            auth = headers.get("Authorization") or headers.get("authorization") or ""
            if auth.lower().startswith("bearer "):
                return auth.split(" ", 1)[1].strip()
        except (OSError, ValueError):
            continue
    return ""


def _db_conn():
    pw = os.environ.get("SHIZOAI_DB_PASS_KEYGEN24", "")
    return psycopg2.connect(
        host=os.environ.get("SHIZOAI_DB_HOST", "o0rb-global-db"),
        port=int(os.environ.get("SHIZOAI_DB_PORT", "5432")),
        dbname=os.environ.get("SHIZOAI_DB_NAME", "shizoai"),
        user=os.environ.get("SHIZOAI_DB_USER", "shizoai"),
        password=pw,
    )


def _ensure_category(conn, name: str) -> int:
    cur = conn.cursor()
    cur.execute("SELECT id FROM tool_categories WHERE name = %s", (name,))
    row = cur.fetchone()
    if row:
        return row[0]
    cur.execute(
        "INSERT INTO tool_categories (name, description, created_at) "
        "VALUES (%s, %s, CURRENT_TIMESTAMP) RETURNING id",
        (name, f"Tools from {name}"),
    )
    cat_id = cur.fetchone()[0]
    conn.commit()
    logger.info("Created tool category '%s' (id=%d)", name, cat_id)
    return cat_id


def _register_tool(conn, name: str, description: str, code: str, category_id: int, category_name: str) -> bool:
    cur = conn.cursor()
    try:
        cur.execute(
            """INSERT INTO tools(name, description, code, parameters, category, user_id, is_active)
               VALUES (%s, %s, %s, '{}'::jsonb, %s, '0', true)
               ON CONFLICT(name, user_id) DO UPDATE
               SET description=EXCLUDED.description, code=EXCLUDED.code,
                   category=EXCLUDED.category, is_active=true, updated_at=CURRENT_TIMESTAMP""",
            (name, description[:1000], code[:500], category_name),
        )
        conn.commit()
        return True
    except Exception as e:
        logger.error("Failed to register tool '%s': %s", name, e)
        conn.rollback()
        return False


def _http_get(url: str, headers: Dict[str, str]) -> Optional[Dict]:
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=15) as r:
            return json.loads(r.read())
    except Exception as e:
        logger.warning("HTTP GET %s failed: %s", url, e)
        return None


@router.get("/servers", summary="List MCPHub servers (live)")
async def list_servers(user: dict = Depends(get_current_user)):
    r = _http_get(f"{MCPHUB_URL}/servers", {"Authorization": f"Bearer {_mcp_bearer_token()}"})
    if not r:
        raise HTTPException(503, "MCPHub unreachable")
    return r


@router.get("/settings", summary="Read MCPHub settings.json")
async def read_settings(user: dict = Depends(get_current_user)):
    paths = ["/tmp/mcp_settings.json", "/ShizoAI/shared_data/mcp_settings.json",
             "/SYSTEM/core/app/mcp_settings.json"]
    for p in paths:
        if os.path.exists(p):
            try:
                with open(p) as f:
                    return json.load(f)
            except Exception as e:
                logger.warning("Failed to read %s: %s", p, e)
    return {"mcpServers": {}, "error": "mcp_settings.json not found"}


@router.post("/sync", summary="Sync MCPHub servers + tools into tools table (Streamlit parity)")
async def sync_servers(user: dict = Depends(get_current_user)):
    """Streamlit run_startup_import() parity:
    - Each server gets category 'MCPHub - <name>'
    - Each server gets a tool entry 'mcp_server_<name>'
    - Each tool gets 'mcp_<server>__<tool>' under that server's category
    - Idempotent UPSERT.
    """
    settings = None
    for p in ["/tmp/mcp_settings.json", "/ShizoAI/shared_data/mcp_settings.json",
              "/SYSTEM/core/app/mcp_settings.json"]:
        if os.path.exists(p):
            try:
                with open(p) as f:
                    settings = json.load(f)
                break
            except Exception:
                pass
    if settings and settings.get("mcpServers"):
        servers = settings["mcpServers"]
        servers_iter = list(servers.items())
    else:
        live = _http_get(f"{MCPHUB_URL}/servers", {"Authorization": f"Bearer {_mcp_bearer_token()}"})
        if not live:
            return {"success": False, "error": "MCPHub unreachable and no settings.json",
                    "servers": 0, "tools": 0}
        servers_iter = [(s["name"], s) for s in live.get("data", [])]

    result = {"success": True, "servers_found": 0, "servers_online": 0, "servers_offline": 0,
              "tools_created": 0, "tools_skipped": 0, "errors": []}
    try:
        with _db_conn() as conn:
            for server_name, server_cfg in servers_iter:
                result["servers_found"] += 1
                category_name = f"MCPHub - {server_name}"
                desc = ""
                if isinstance(server_cfg, dict):
                    desc = (server_cfg.get("config", {}) or {}).get("description", "")
                    desc = desc or (server_cfg.get("description", "") or "")
                try:
                    cat_id = _ensure_category(conn, category_name)
                except Exception as e:
                    result["errors"].append(f"category '{category_name}': {e}")
                    continue
                server_tool_name = f"mcp_server_{server_name}"
                server_desc = desc[:300] or f"MCPHub server: {server_name}"
                if _register_tool(conn, server_tool_name, server_desc, f"mcp://{server_name}", cat_id, category_name):
                    result["tools_created"] += 1
                else:
                    result["tools_skipped"] += 1
                live_srv = _http_get(f"{MCPHUB_URL}/servers", {"Authorization": f"Bearer {_mcp_bearer_token()}"})
                tools_for_server = []
                if live_srv and live_srv.get("data"):
                    for s in live_srv["data"]:
                        if s.get("name") == server_name:
                            tools_for_server = s.get("tools", [])
                            if s.get("status") == "connected":
                                result["servers_online"] += 1
                            else:
                                result["servers_offline"] += 1
                            break
                for tool in tools_for_server:
                    tname = tool.get("name", "unnamed")
                    tdesc = tool.get("description", "")[:300]
                    tool_entry_name = f"mcp_{server_name}__{tname}"
                    if _register_tool(conn, tool_entry_name, tdesc or tname,
                                      f"mcp://{server_name}/{tname}", cat_id, category_name):
                        result["tools_created"] += 1
                    else:
                        result["tools_skipped"] += 1
    except Exception as e:
        result["success"] = False
        result["errors"].append(str(e))
    return result


@router.post("/servers/{name}/enable")
async def enable_server(name: str, user: dict = Depends(get_current_user)):
    r = _http_get(f"{MCPHUB_URL}/servers/{name}/enable",
                  {"Authorization": f"Bearer {_mcp_bearer_token()}"})
    return r or {"success": False, "error": "MCPHub unreachable"}


@router.post("/servers/{name}/disable")
async def disable_server(name: str, user: dict = Depends(get_current_user)):
    r = _http_get(f"{MCPHUB_URL}/servers/{name}/disable",
                  {"Authorization": f"Bearer {_mcp_bearer_token()}"})
    return r or {"success": False, "error": "MCPHub unreachable"}
