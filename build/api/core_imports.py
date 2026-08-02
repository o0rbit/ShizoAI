#!/usr/bin/env python3
"""
Core Imports — Zentraler Modul-Loader mit Error Handling
Lädt alle API-Module und exponiert sie für main.py

Bei Import-Fehlern wird None zurückgegeben — API startet trotzdem (degraded).
"""
import logging
import sys
import os

# Füge /ShizoAI-Studio/api zum Python Path hinzu für relative imports
sys.path.insert(0, "/ShizoAI-Studio/api")

# ── Structured Logging Setup ──
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger("core_imports")


# ── Module Loader mit Fallbacks ──
llm_router = None
mcp_server = None


def _import_optional(module_name: str, fallback=None):
    """
    Importiert ein Modul optional — bei Fehler wird fallback zurückgegeben.
    Nutzt relative imports von /ShizoAI-Studio/api/
    """
    try:
        import importlib
        module = importlib.import_module(module_name)
        logger.info(f"[OK] {module_name} geladen")
        return module
    except ImportError as e:
        logger.warning(f"⚠️ {module_name} nicht verfügbar: {e}")
        return fallback
    except Exception as e:
        logger.warning(f"⚠️ {module_name} Fehler: {e}")
        return fallback


# ── LLM Provider API (OpenAI Emulation) ──
logger.info("="*50)
logger.info("🔄 Lade Core Module...")
logger.info("="*50)

llm_provider_api = _import_optional("llm_provider_api")
if llm_provider_api:
    llm_router = getattr(llm_provider_api, "router", None)
else:
    logger.warning("⚠️ LLM Provider API nicht verfügbar")

# ── MCP Server (FastMCP) ──
mcp_provider = _import_optional("mcp_server_api")
if mcp_provider:
    mcp_server = getattr(mcp_provider, "mcp", None)
    if mcp_server:
        logger.info("✅ MCP Server (FastMCP) geladen")
    else:
        logger.warning("⚠️ MCP Server hat kein 'mcp' Attribut")
else:
    logger.warning("⚠️ MCP Server Modul nicht verfügbar")

logger.info("="*50)
logger.info("✅ Core Imports abgeschlossen")
logger.info(f"   LLM Router: {'OK' if llm_router else 'DEGRADED'}")
logger.info(f"   MCP Server: {'OK' if mcp_server else 'DEGRADED'}")
logger.info("="*50)
