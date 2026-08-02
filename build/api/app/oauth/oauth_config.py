"""
OAuth Provider Configuration for ShizoAI Studio.

OpenAI/ChatGPT OAuth currently uses the same ChatGPT/Codex DeviceAuth flow
that Hermes Agent uses for its `openai-codex` provider. This is not the
standard RFC 8628 `/oauth/device/code` endpoint — that endpoint Cloudflare-
blocks our ShizoAI container without a registered app. The Codex flow returns
ChatGPT/Codex OAuth tokens and is suitable for testing until ShizoAI has its
own registered OpenAI OAuth application.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass(frozen=True)
class OAuthProviderConfig:
    """Configuration for a single OAuth-capable provider."""

    provider_id: str
    display_name: str
    flow_type: str  # "device_code" | "chatgpt_codex_device" | "browser_redirect_pkce"
    auth_server: str
    device_code_endpoint: str = ""
    token_endpoint: str = ""
    authorize_endpoint: str = ""
    redirect_port_range: tuple[int, int] = (8085, 8099)
    client_id: str = ""
    default_scopes: List[str] = field(default_factory=list)
    api_base_url: str = ""
    api_key_prefix: str = ""
    notes: str = ""


OAUTH_PROVIDERS: dict[str, OAuthProviderConfig] = {
    "openai": OAuthProviderConfig(
        provider_id="openai",
        display_name="OpenAI / ChatGPT",
        flow_type="chatgpt_codex_device",
        auth_server="https://auth.openai.com",
        device_code_endpoint="/api/accounts/deviceauth/usercode",
        token_endpoint="https://auth.openai.com/oauth/token",
        # Hermes Agent's OpenAI/Codex OAuth client ID. This is for TESTING.
        # Production ShizoAI should register its own client_id at OpenAI.
        client_id="app_EMoamEEZ73f0CkXaXp7hrann",
        # ChatGPT/Codex backend used by Hermes. Note: this is not the normal
        # https://api.openai.com/v1 API; LLM runtime may need a Codex adapter.
        api_base_url="https://chatgpt.com/backend-api/codex",
        api_key_prefix="oauth-",
        notes=(
            "OpenAI ChatGPT/Codex DeviceAuth flow ported from Hermes Agent. "
            "Open https://auth.openai.com/codex/device, enter the code, then ShizoAI polls "
            "for authorization_code and exchanges it for tokens. This avoids the Cloudflare "
            "403 from the generic /oauth/device/code endpoint. For production, register an "
            "official ShizoAI OAuth app/client_id."
        ),
    ),
    "anthropic": OAuthProviderConfig(
        provider_id="anthropic",
        display_name="Anthropic / Claude",
        # PKCE browser-redirect flow: user opens authorize URL in browser,
        # authorizes Claude Pro/Max subscription, then pastes the resulting
        # authorization code back into ShizoAI. No local server, no polling.
        flow_type="browser_redirect_pkce",
        auth_server="https://claude.ai",
        authorize_endpoint="/oauth/authorize",
        # Token endpoint tried in order by oauth_anthropic.exchange_code
        token_endpoint="https://console.anthropic.com/v1/oauth/token",
        # Hermes Agent's Anthropic OAuth client_id. Per user instruction we
        # reuse it for initial testing. Production deployments should register
        # an official ShizoAI client_id at console.anthropic.com.
        client_id="9d1c250a-e61b-44d9-88ed-5944d1962f5e",
        # langchain_anthropic.ChatAnthropic appends /v1/messages itself
        api_base_url="https://api.anthropic.com",
        api_key_prefix="oauth-",
        notes=(
            "Anthropic Claude OAuth (PKCE browser-redirect) ported from Hermes Agent. "
            "ShizoAI generates a PKCE pair, opens https://claude.ai/oauth/authorize in "
            "your browser, you authorize with your Claude Pro/Max subscription, then paste "
            "the authorization code back. The code is exchanged for access + refresh "
            "tokens. Refresh tokens are valid ~10 minutes — manual re-login is currently "
            "required when they expire (auto-refresh is a v2 TODO). For production, "
            "register an official ShizoAI OAuth app at console.anthropic.com."
        ),
    ),
}

_PROVIDER_BY_DISPLAY: dict[str, OAuthProviderConfig] = {
    p.display_name: p for p in OAUTH_PROVIDERS.values()
}


def get_oauth_provider(provider_id: str) -> Optional[OAuthProviderConfig]:
    return OAUTH_PROVIDERS.get(provider_id)


def list_oauth_providers() -> list[OAuthProviderConfig]:
    return list(OAUTH_PROVIDERS.values())


def is_oauth_capable(provider_id: str) -> bool:
    return provider_id in OAUTH_PROVIDERS


def provider_id_from_display(display_name: str) -> Optional[str]:
    cfg = _PROVIDER_BY_DISPLAY.get(display_name)
    return cfg.provider_id if cfg else None
