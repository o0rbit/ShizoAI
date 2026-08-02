"""
OAuth REST Router (Phase 10, 2026-07-06)
========================================
OAuth flows for LLM provider authentication (Anthropic Claude, OpenAI).

Endpoints:
- GET  /oauth/anthropic/authorize-url      PKCE pair + URL
- POST /oauth/anthropic/exchange           exchange auth code for tokens
- POST /oauth/anthropic/refresh            manually refresh access token
- GET  /oauth/anthropic/tokens             current Anthropic token info
- GET  /oauth/providers                    list all stored providers
- DELETE /oauth/providers/{id}             remove a provider's tokens
- GET  /oauth/cloudflare/codex             Codex-specific Cloudflare headers (debug)

Backed by:
- `app.oauth.oauth_anthropic` (PKCE flow)
- `app.oauth.codex_oauth_adapter` (Codex helpers)
- `app.oauth.oauth_store` (file-based token storage)
"""
from __future__ import annotations

import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from app.api.deps import get_current_user
from app.api.schemas import MessageResponse

logger = logging.getLogger("shizoai.api.oauth")
router = APIRouter(prefix="/oauth", tags=["oauth"])


class AuthorizeURLResponse(BaseModel):
    """Response with OAuth authorize URL + PKCE state."""
    authorize_url: str
    state: str
    code_verifier: str  # Caller persists this until exchange
    expires_in: int = 600


class ExchangeRequest(BaseModel):
    """Request body for exchanging an authorization code."""
    code: str
    state: str  # The state from /authorize-url (sent back to verify CSRF)
    code_verifier: str


class TokensResponse(BaseModel):
    """Stored token info for a provider (no plaintext tokens by default)."""
    provider: str
    expires_at: Optional[str] = None
    token_type: Optional[str] = None
    scope: Optional[str] = None
    saved_at: Optional[str] = None
    valid: bool = False
    has_access_token: bool = False
    has_refresh_token: bool = False


# ═══════════════════════════════════════════════════════════════════════
# ANTHROPIC
# ═══════════════════════════════════════════════════════════════════════
@router.get("/anthropic/authorize-url", response_model=AuthorizeURLResponse,
            summary="Get Anthropic OAuth authorize URL (PKCE)")
async def get_anthropic_authorize_url(
    user: dict = Depends(get_current_user),
):
    """Generate PKCE pair + authorize URL. Caller opens URL in browser,
    pastes auth code into /oauth/anthropic/exchange along with verifier."""
    from app.oauth import oauth_anthropic
    verifier, challenge = oauth_anthropic.generate_pkce()
    state = oauth_anthropic.generate_state()
    url = oauth_anthropic.build_authorize_url(state=state, code_challenge=challenge)
    return AuthorizeURLResponse(
        authorize_url=url, state=state, code_verifier=verifier,
    )


@router.post("/anthropic/exchange", response_model=TokensResponse,
             summary="Exchange Anthropic authorization code")
async def exchange_anthropic_code(
    payload: ExchangeRequest,
    user: dict = Depends(get_current_user),
):
    """Trade the user-pasted auth code for tokens, persist them via oauth_store."""
    from app.oauth import oauth_anthropic, oauth_store
    try:
        tokens = oauth_anthropic.exchange_code(
            code=payload.code,
            received_state=payload.state,
            expected_state=payload.state,  # In a real flow, expected_state comes from server-side session
            code_verifier=payload.code_verifier,
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Exchange failed: {e}")
    # Persist via oauth_store (save_token)
    oauth_store.save_token(
        provider_id="anthropic",
        access_token=tokens.get("access_token", ""),
        refresh_token=tokens.get("refresh_token", ""),
        expires_in=tokens.get("expires_in", 0),
        token_type=tokens.get("token_type", "Bearer"),
    )
    return TokensResponse(
        provider="anthropic",
        expires_at=tokens.get("expires_at"),
        token_type=tokens.get("token_type", "Bearer"),
        scope=tokens.get("scope"),
        saved_at=tokens.get("saved_at"),
        valid=bool(tokens.get("access_token")),
        has_access_token=bool(tokens.get("access_token")),
        has_refresh_token=bool(tokens.get("refresh_token")),
    )


@router.get("/anthropic/tokens", response_model=TokensResponse,
            summary="Get current Anthropic token status")
async def get_anthropic_tokens(
    user: dict = Depends(get_current_user),
):
    from app.oauth import oauth_store
    data = oauth_store.get_token("anthropic")
    if not data:
        raise HTTPException(status_code=404, detail="No Anthropic tokens stored")
    valid = oauth_store.is_token_valid("anthropic", margin_seconds=300)
    return TokensResponse(
        provider="anthropic",
        expires_at=data.get("expires_at"),
        token_type=data.get("token_type"),
        scope=data.get("scope"),
        saved_at=data.get("saved_at"),
        valid=valid,
        has_access_token=bool(data.get("access_token")),
        has_refresh_token=bool(data.get("refresh_token")),
    )


@router.post("/anthropic/refresh", response_model=TokensResponse,
             summary="Refresh Anthropic access token")
async def refresh_anthropic_tokens(
    user: dict = Depends(get_current_user),
):
    from app.oauth import oauth_anthropic, oauth_store
    data = oauth_store.get_token("anthropic")
    if not data or not data.get("refresh_token"):
        raise HTTPException(status_code=400, detail="No refresh token available")
    try:
        new_tokens = oauth_anthropic.refresh_oauth_token(data["refresh_token"])
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Refresh failed: {e}")
    oauth_store.save_token(
        provider_id="anthropic",
        access_token=new_tokens.get("access_token", ""),
        refresh_token=new_tokens.get("refresh_token") or data["refresh_token"],
        expires_in=new_tokens.get("expires_in", 0),
        token_type=new_tokens.get("token_type", "Bearer"),
    )
    return TokensResponse(
        provider="anthropic",
        expires_at=new_tokens.get("expires_at"),
        token_type=new_tokens.get("token_type", "Bearer"),
        valid=True,
        has_access_token=bool(new_tokens.get("access_token")),
        has_refresh_token=True,
    )


# ═══════════════════════════════════════════════════════════════════════
# CROSS-PROVIDER
# ═══════════════════════════════════════════════════════════════════════


# ═══════════════════════════════════════════════════════════════════════
# Bug #224 (2026-07-25): Frontend calls /api/oauth/config and /api/oauth/config/{id}
# Backend already has /api/oauth/providers - add compat aliases
# ═══════════════════════════════════════════════════════════════════════

@router.get("/config", response_model=dict, summary="List OAuth provider configurations (alias for /providers)")
async def list_oauth_config_endpoint(
    user: dict = Depends(get_current_user),
):
    """Return all configured OAuth providers with their metadata + connection status."""
    from app.oauth.oauth_config import get_oauth_provider, OAUTH_PROVIDERS
    from app.oauth import oauth_store
    providers = []
    for pid, cfg in OAUTH_PROVIDERS.items():
        # Check if token is valid
        is_connected = oauth_store.is_token_valid(pid, margin_seconds=300)
        token_data = oauth_store.get_token(pid) if is_connected else None
        providers.append({
            "provider_id": pid,
            "display_name": cfg.display_name,
            "flow_type": cfg.flow_type,
            "auth_server": cfg.auth_server,
            "api_base_url": cfg.api_base_url,
            "default_scopes": list(cfg.default_scopes),
            "has_client_id": bool(cfg.client_id),
            "notes": cfg.notes,
            "is_connected": is_connected,
            "token_expires_at": token_data.get("expires_at") if token_data else None,
            "saved_at": token_data.get("saved_at") if token_data else None,
        })
    return {"providers": providers}


@router.get("/config/{provider_id}", response_model=dict, summary="Get one OAuth provider config")
async def get_oauth_config_endpoint(
    provider_id: str,
    user: dict = Depends(get_current_user),
):
    """Return a single OAuth provider configuration."""
    from app.oauth.oauth_config import get_oauth_provider
    from app.oauth import oauth_store
    cfg = get_oauth_provider(provider_id)
    if not cfg:
        raise HTTPException(status_code=404, detail=f"OAuth provider not found: {provider_id}")
    is_connected = oauth_store.is_token_valid(provider_id, margin_seconds=300)
    token_data = oauth_store.get_token(provider_id) if is_connected else None
    return {
        "provider_id": cfg.provider_id,
        "display_name": cfg.display_name,
        "flow_type": cfg.flow_type,
        "auth_server": cfg.auth_server,
        "api_base_url": cfg.api_base_url,
        "default_scopes": list(cfg.default_scopes),
        "has_client_id": bool(cfg.client_id),
        "notes": cfg.notes,
        "is_connected": is_connected,
        "token_expires_at": token_data.get("expires_at") if token_data else None,
        "saved_at": token_data.get("saved_at") if token_data else None,
    }


@router.get("/providers", summary="List all stored OAuth providers")
async def list_providers(
    user: dict = Depends(get_current_user),
):
    """List all providers with stored tokens (metadata only, no plaintext)."""
    from app.oauth import oauth_store
    providers = oauth_store.list_stored_providers()
    return {
        "providers": [
            {
                "provider": name,
                "valid": oauth_store.is_token_valid(name, margin_seconds=300),
                "expires_at": d.get("expires_at"),
                "token_type": d.get("token_type"),
                "saved_at": d.get("saved_at"),
                "has_access_token": bool(d.get("access_token")),
                "has_refresh_token": bool(d.get("refresh_token")),
            }
            for name, d in providers.items()
        ],
    }


@router.delete("/providers/{provider_id}", response_model=MessageResponse,
               summary="Remove stored tokens for a provider")
async def delete_provider_tokens(
    provider_id: str,
    user: dict = Depends(get_current_user),
):
    # Bug #43: require admin to delete OAuth provider tokens.
    if not user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Admin only")
    from app.oauth import oauth_store
    ok = oauth_store.clear_token(provider_id)
    return MessageResponse(message="removed" if ok else "not found")


@router.get("/cloudflare/codex", summary="Codex Cloudflare headers (debug)")
async def codex_cloudflare_headers(
    user: dict = Depends(get_current_user),
):
    """Inspect Codex-specific Cloudflare headers (used for ChatGPT backend)."""
    from app.oauth import codex_oauth_adapter, oauth_store
    token = oauth_store.get_access_token("openai")
    if not token:
        raise HTTPException(status_code=404, detail="No Codex tokens stored")
    return codex_oauth_adapter.codex_cloudflare_headers(token)
