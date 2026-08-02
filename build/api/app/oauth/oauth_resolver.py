"""
OAuth Runtime Credential Resolver for ShizoAI Studio.

Resolves OAuth tokens at runtime and injects them into the environment
so that llm_providers.py / crewai.LLM can use them transparently.

Usage:
    from app.oauth.oauth_resolver import resolve_oauth_credentials, inject_oauth_env

    creds = resolve_oauth_credentials("openai")
    if creds:
        inject_oauth_env("openai", creds)
        # Now os.environ["OPENAI_API_KEY"] is set to the OAuth access_token
"""

from __future__ import annotations

import os
from typing import Any, Dict, Optional

from app.oauth.oauth_config import get_oauth_provider, is_oauth_capable
from app.oauth.oauth_store import get_token, is_token_valid


# Mapping: provider_id → env var name that the LLM factory reads
_PROVIDER_ENV_MAP: dict[str, str] = {
    "openai": "OPENAI_API_KEY",
    "anthropic": "ANTHROPIC_API_KEY",
    # Future providers:
    # "deepseek": "DEEPSEEK_API_KEY",
    # "google": "GOOGLE_API_KEY",
}

# Mapping: provider_id → env var for API base URL override
# langchain_anthropic reads ANTHROPIC_API_BASE; langchain_openai reads OPENAI_API_BASE.
# Empty string = don't set any base URL override.
_PROVIDER_BASE_ENV_MAP: dict[str, str] = {
    "openai": "OPENAI_API_BASE",
    "anthropic": "ANTHROPIC_API_BASE",
}


def resolve_oauth_credentials(provider_id: str) -> Optional[Dict[str, Any]]:
    """
    Resolve OAuth credentials for a provider.

    Returns a dict with:
        access_token, refresh_token, expires_at, token_type, api_base_url
    or None if no valid token is stored.
    """
    if not is_oauth_capable(provider_id):
        return None

    if not is_token_valid(provider_id):
        return None

    token = get_token(provider_id)
    if not token:
        return None

    provider = get_oauth_provider(provider_id)

    return {
        "access_token": token.get("access_token", ""),
        "refresh_token": token.get("refresh_token", ""),
        "expires_at": token.get("expires_at", ""),
        "token_type": token.get("token_type", "Bearer"),
        "api_base_url": provider.api_base_url if provider else "",
    }


def inject_oauth_env(provider_id: str, creds: Optional[Dict[str, Any]] = None) -> bool:
    """
    Inject OAuth credentials into os.environ so LLM factories can use them.

    Returns True if injection succeeded.
    """
    if creds is None:
        creds = resolve_oauth_credentials(provider_id)

    if not creds or not creds.get("access_token"):
        return False

    env_key = _PROVIDER_ENV_MAP.get(provider_id)
    if not env_key:
        return False

    os.environ[env_key] = creds["access_token"]

    # Also set base URL env var if available AND this provider has a known
    # base-env-var mapping. For providers without a mapping (e.g. ollama) we
    # skip the override so we don't pollute the wrong env var.
    api_base = creds.get("api_base_url", "")
    base_env = _PROVIDER_BASE_ENV_MAP.get(provider_id, "")
    if api_base and base_env:
        os.environ[base_env] = api_base

    return True


def get_oauth_api_key(provider_id: str) -> str:
    """Return the OAuth access token as a usable API key string, or empty."""
    creds = resolve_oauth_credentials(provider_id)
    return creds.get("access_token", "") if creds else ""


def get_oauth_status(provider_id: str) -> Dict[str, Any]:
    """Return a status dict for UI display."""
    provider = get_oauth_provider(provider_id)
    token = get_token(provider_id)
    valid = is_token_valid(provider_id)

    status = {
        "provider_id": provider_id,
        "display_name": provider.display_name if provider else provider_id,
        "configured": is_oauth_capable(provider_id),
        "has_token": token is not None,
        "valid": valid,
        "expired": token is not None and not valid,
        "expires_at": (token or {}).get("expires_at", ""),
        "saved_at": (token or {}).get("saved_at", ""),
        "masked_token": "",
    }

    if token and token.get("access_token"):
        at = token["access_token"]
        status["masked_token"] = f"…{at[-8:]}" if len(at) > 8 else "••••"

    return status
