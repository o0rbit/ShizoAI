"""
OAuth / Device Auth flows for ShizoAI Studio.

This module supports three related flows:

1. Generic RFC 8628 Device Code Flow for providers that expose standard
   /device/code + /token endpoints.
2. OpenAI ChatGPT/Codex DeviceAuth flow, ported from Hermes Agent. This is
   the flow Hermes uses for `openai-codex` OAuth and avoids the Cloudflare
   403 seen with the wrong `/oauth/device/code` endpoint.
3. Anthropic Claude OAuth via PKCE browser-redirect (also ported from
   Hermes Agent): generate PKCE pair, user opens authorize URL in browser,
   authorizes, then pastes the resulting authorization code back.

The module is deliberately Streamlit-agnostic. The UI layer stores flow
state in st.session_state and calls poll_for_token() from a background thread.
"""

from __future__ import annotations

import time
from typing import Any, Dict, Optional

import httpx

from app.oauth.oauth_config import get_oauth_provider
from app.oauth.oauth_store import save_token


_JSON_HEADERS = {
    "Accept": "application/json",
    "Content-Type": "application/json",
    "User-Agent": "ShizoAI-Studio/1.0",
}
_FORM_HEADERS = {
    "Accept": "application/json",
    "Content-Type": "application/x-www-form-urlencoded",
    "User-Agent": "ShizoAI-Studio/1.0",
}


def _status_body(resp: httpx.Response, limit: int = 300) -> str:
    try:
        return resp.text[:limit]
    except Exception:
        return ""


# ──────────────────────────────────────────────────────────────────────────────
# Step 1: Request Device/User Code
# ──────────────────────────────────────────────────────────────────────────────

def request_device_code(
    provider_id: str,
    client_id: str = "",
    scopes: Optional[list[str]] = None,
    timeout: float = 15.0,
) -> Dict[str, Any]:
    """Request a device/user code for an OAuth provider."""
    provider = get_oauth_provider(provider_id)
    if not provider:
        raise ValueError(f"Unknown OAuth provider: {provider_id}")

    if provider.flow_type == "chatgpt_codex_device":
        return _request_chatgpt_codex_user_code(provider_id, client_id=client_id, timeout=timeout)

    if provider.flow_type != "device_code":
        raise ValueError(f"Provider {provider_id} does not support device_code flow")

    cid = client_id or provider.client_id
    scope_list = scopes or provider.default_scopes
    url = f"{provider.auth_server.rstrip('/')}{provider.device_code_endpoint}"

    data: dict[str, str] = {}
    if cid:
        data["client_id"] = cid
    if scope_list:
        data["scope"] = " ".join(scope_list)

    try:
        resp = httpx.post(url, data=data, timeout=timeout, headers={"Accept": "application/json"})
        resp.raise_for_status()
    except httpx.HTTPStatusError as e:
        body = _status_body(e.response)
        if e.response.status_code == 403 and ("cloudflare" in body.lower() or "just a moment" in body.lower()):
            raise RuntimeError(
                "OpenAI blocked this request (Cloudflare). The generic device-code endpoint "
                "is not accepted for this app/client. Use the ChatGPT/Codex DeviceAuth flow "
                "or register an official ShizoAI OAuth client_id."
            ) from e
        raise RuntimeError(f"Device code request failed: {e.response.status_code} {body}") from e
    except httpx.RequestError as e:
        raise RuntimeError(f"Device code request failed: {e}") from e

    data = resp.json()
    required = ["device_code", "user_code", "verification_uri", "expires_in", "interval"]
    missing = [f for f in required if f not in data]
    if missing:
        raise RuntimeError(f"Device code response missing fields: {', '.join(missing)}")

    return {
        "device_code": data["device_code"],
        "user_code": data["user_code"],
        "verification_uri": data["verification_uri"],
        "verification_uri_complete": data.get("verification_uri_complete", data["verification_uri"]),
        "expires_in": int(data["expires_in"]),
        "interval": max(1, int(data["interval"])),
        "provider_id": provider_id,
        "client_id": cid,
    }


def _request_chatgpt_codex_user_code(provider_id: str, client_id: str = "", timeout: float = 15.0) -> Dict[str, Any]:
    """Request a ChatGPT/Codex DeviceAuth user code.

    Mirrors Hermes Agent's `_codex_device_code_login()` request phase:
    POST https://auth.openai.com/api/accounts/deviceauth/usercode
    JSON {"client_id": CODEX_OAUTH_CLIENT_ID}
    """
    provider = get_oauth_provider(provider_id)
    if not provider:
        raise ValueError(f"Unknown OAuth provider: {provider_id}")

    cid = client_id or provider.client_id
    if not cid:
        raise RuntimeError("No OpenAI/Codex OAuth client_id configured.")

    issuer = provider.auth_server.rstrip("/")
    url = f"{issuer}{provider.device_code_endpoint}"
    try:
        resp = httpx.post(url, json={"client_id": cid}, timeout=timeout, headers=_JSON_HEADERS)
    except httpx.RequestError as e:
        raise RuntimeError(f"Failed to request ChatGPT/Codex device code: {e}") from e

    if resp.status_code != 200:
        body = _status_body(resp)
        raise RuntimeError(f"ChatGPT/Codex device code request failed: {resp.status_code} {body}")

    data = resp.json()
    user_code = data.get("user_code", "")
    device_auth_id = data.get("device_auth_id", "")
    interval = max(3, int(data.get("interval") or 5))
    if not user_code or not device_auth_id:
        raise RuntimeError("ChatGPT/Codex device code response missing user_code/device_auth_id")

    verification_uri = f"{issuer}/codex/device"
    return {
        "device_code": device_auth_id,          # stored as device_code for UI compatibility
        "device_auth_id": device_auth_id,
        "user_code": user_code,
        "verification_uri": verification_uri,
        "verification_uri_complete": verification_uri,
        "expires_in": 15 * 60,
        "interval": interval,
        "provider_id": provider_id,
        "client_id": cid,
        "flow_type": provider.flow_type,
    }


# ──────────────────────────────────────────────────────────────────────────────
# Step 2: Poll for Token
# ──────────────────────────────────────────────────────────────────────────────

def poll_for_token(
    provider_id: str,
    device_code: str,
    expires_in: int,
    poll_interval: int = 5,
    client_id: str = "",
    timeout: float = 15.0,
    user_code: str = "",
) -> Dict[str, Any]:
    """Blocking token polling. Call from a background thread, not Streamlit main loop."""
    provider = get_oauth_provider(provider_id)
    if not provider:
        raise ValueError(f"Unknown OAuth provider: {provider_id}")

    if provider.flow_type == "chatgpt_codex_device":
        return _poll_chatgpt_codex_for_token(
            provider_id=provider_id,
            device_auth_id=device_code,
            user_code=user_code,
            expires_in=expires_in,
            poll_interval=poll_interval,
            client_id=client_id,
            timeout=timeout,
        )

    cid = client_id or provider.client_id
    url = f"{provider.auth_server.rstrip('/')}{provider.token_endpoint}"
    deadline = time.monotonic() + max(1, expires_in)
    current_interval = max(1, min(poll_interval, 30))

    while time.monotonic() < deadline:
        try:
            resp = httpx.post(
                url,
                data={
                    "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
                    "client_id": cid,
                    "device_code": device_code,
                },
                timeout=timeout,
                headers={"Accept": "application/json"},
            )
        except httpx.RequestError:
            time.sleep(current_interval)
            continue

        if resp.status_code == 200:
            payload = resp.json()
            return _save_and_return_token(provider_id, payload, cid)

        try:
            error_data = resp.json()
        except Exception:
            time.sleep(current_interval)
            continue

        error_code = error_data.get("error", "")
        if error_code == "authorization_pending":
            time.sleep(current_interval)
            continue
        if error_code == "slow_down":
            current_interval = min(current_interval + 2, 30)
            time.sleep(current_interval)
            continue
        if error_code == "expired_token":
            raise TimeoutError("Device code expired — user did not authorize in time")
        if error_code == "access_denied":
            raise RuntimeError("User denied the authorization request")

        description = error_data.get("error_description", "Unknown authentication error")
        raise RuntimeError(f"OAuth error: {error_code}: {description}")

    raise TimeoutError("Timed out waiting for device authorization")


def _poll_chatgpt_codex_for_token(
    provider_id: str,
    device_auth_id: str,
    user_code: str,
    expires_in: int,
    poll_interval: int = 5,
    client_id: str = "",
    timeout: float = 15.0,
) -> Dict[str, Any]:
    """Poll ChatGPT/Codex DeviceAuth and exchange authorization_code for tokens."""
    provider = get_oauth_provider(provider_id)
    if not provider:
        raise ValueError(f"Unknown OAuth provider: {provider_id}")

    cid = client_id or provider.client_id
    if not cid:
        raise RuntimeError("No OpenAI/Codex OAuth client_id configured.")
    if not user_code:
        raise RuntimeError("Missing user_code for ChatGPT/Codex polling.")

    issuer = provider.auth_server.rstrip("/")
    poll_url = f"{issuer}/api/accounts/deviceauth/token"
    deadline = time.monotonic() + max(1, expires_in)
    current_interval = max(3, min(poll_interval, 30))
    code_payload: dict[str, Any] | None = None

    with httpx.Client(timeout=httpx.Timeout(timeout)) as client:
        while time.monotonic() < deadline:
            time.sleep(current_interval)
            resp = client.post(
                poll_url,
                json={"device_auth_id": device_auth_id, "user_code": user_code},
                headers=_JSON_HEADERS,
            )

            if resp.status_code == 200:
                code_payload = resp.json()
                break
            if resp.status_code in {403, 404}:
                continue  # user has not completed browser auth yet
            raise RuntimeError(f"ChatGPT/Codex polling failed: {resp.status_code} {_status_body(resp)}")

    if code_payload is None:
        raise TimeoutError("Login timed out after 15 minutes.")

    authorization_code = code_payload.get("authorization_code", "")
    code_verifier = code_payload.get("code_verifier", "")
    if not authorization_code or not code_verifier:
        raise RuntimeError("Device auth response missing authorization_code/code_verifier.")

    redirect_uri = f"{issuer}/deviceauth/callback"
    token_url = provider.token_endpoint
    if not token_url.startswith("http"):
        token_url = f"{issuer}{token_url}"

    try:
        token_resp = httpx.post(
            token_url,
            data={
                "grant_type": "authorization_code",
                "code": authorization_code,
                "redirect_uri": redirect_uri,
                "client_id": cid,
                "code_verifier": code_verifier,
            },
            timeout=timeout,
            headers=_FORM_HEADERS,
        )
    except httpx.RequestError as e:
        raise RuntimeError(f"Token exchange failed: {e}") from e

    if token_resp.status_code != 200:
        raise RuntimeError(f"Token exchange failed: {token_resp.status_code} {_status_body(token_resp)}")

    payload = token_resp.json()
    return _save_and_return_token(provider_id, payload, cid)


def _save_and_return_token(provider_id: str, payload: dict[str, Any], client_id: str) -> Dict[str, Any]:
    if "access_token" not in payload:
        raise RuntimeError("Token response did not include access_token")

    save_token(
        provider_id=provider_id,
        access_token=payload["access_token"],
        refresh_token=payload.get("refresh_token", ""),
        expires_in=int(payload.get("expires_in", 0) or 0),
        token_type=payload.get("token_type", "Bearer"),
        client_id=client_id,
    )

    return {
        "access_token": payload["access_token"],
        "refresh_token": payload.get("refresh_token", ""),
        "expires_in": int(payload.get("expires_in", 0) or 0),
        "token_type": payload.get("token_type", "Bearer"),
    }


# ──────────────────────────────────────────────────────────────────────────────
# Convenience: Full Flow (blocking, for CLI / testing)
# ──────────────────────────────────────────────────────────────────────────────

def run_device_code_flow(
    provider_id: str,
    client_id: str = "",
    scopes: Optional[list[str]] = None,
    on_user_code: Optional[callable] = None,
) -> Dict[str, Any]:
    """Run complete request + poll flow. Mostly useful for CLI/manual testing."""
    device_info = request_device_code(provider_id, client_id, scopes)
    if on_user_code:
        on_user_code(device_info)
    return poll_for_token(
        provider_id=provider_id,
        device_code=device_info["device_code"],
        expires_in=device_info["expires_in"],
        poll_interval=device_info["interval"],
        client_id=client_id or device_info.get("client_id", ""),
        user_code=device_info.get("user_code", ""),
    )


# ──────────────────────────────────────────────────────────────────────────────
# Step 3: Anthropic Claude PKCE Browser-Redirect Flow (ported from Hermes)
# ──────────────────────────────────────────────────────────────────────────────

def start_browser_redirect_pkce(
    provider_id: str,
    client_id: str = "",
    scopes: Optional[list[str]] = None,
) -> Dict[str, Any]:
    """Generate a PKCE pair and authorize URL for the browser-redirect flow.

    Returns a dict that the UI displays to the user:
        {
          "provider_id": "anthropic",
          "client_id": "9d1c250a-…",
          "auth_url": "https://claude.ai/oauth/authorize?...",
          "state": "<csrf-token>",
          "code_verifier": "<pkce-verifier>",
          "expires_in": 600,  # seconds until the auth code expires
          "flow_type": "browser_redirect_pkce",
          "scopes": ["org:create_api_key", "user:inference", ...],
        }

    The UI opens `auth_url` in the browser, the user authorizes with their
    Claude Pro/Max subscription, then pastes the resulting authorization code
    back. The UI then calls exchange_pkce_code(...) with the same state and
    code_verifier to obtain the OAuth tokens.

    Importing oauth_anthropic is deferred to the function body so this
    module loads cleanly even if the anthropic PKCE module is not present
    in older builds.
    """
    provider = get_oauth_provider(provider_id)
    if not provider:
        raise ValueError(f"Unknown OAuth provider: {provider_id}")
    if provider.flow_type != "browser_redirect_pkce":
        raise ValueError(
            f"Provider {provider_id} does not support browser_redirect_pkce flow "
            f"(flow_type={provider.flow_type!r})"
        )

    # Deferred import: oauth_anthropic only exists when this feature is built in.
    try:
        from oauth_anthropic import (
            generate_pkce,
            generate_state,
            build_authorize_url,
            OAUTH_AUTHORIZE_URL,
            OAUTH_REDIRECT_URI,
            OAUTH_SCOPES,
            OAUTH_CLIENT_ID,
            AUTH_CODE_TTL_SECONDS,
        )
    except ImportError as e:
        raise RuntimeError(
            "oauth_anthropic module not available — ShizoAI image may be outdated. "
            "Rebuild the shizoai addon to include Claude OAuth support."
        ) from e

    cid = client_id or OAUTH_CLIENT_ID or provider.client_id
    verifier, challenge = generate_pkce()
    state = generate_state()
    # OAUTH_SCOPES from oauth_anthropic is a single space-joined string
    # (the form Anthropic expects in the URL). Split it for the UI list.
    raw_scopes = scopes or OAUTH_SCOPES
    if isinstance(raw_scopes, str):
        effective_scopes = raw_scopes.split()
    else:
        effective_scopes = list(raw_scopes)

    auth_url = build_authorize_url(
        state=state,
        code_challenge=challenge,
        client_id_override=cid,
    )

    return {
        "provider_id": provider_id,
        "client_id": cid,
        "auth_url": auth_url,
        "state": state,
        "code_verifier": verifier,
        "expires_in": int(AUTH_CODE_TTL_SECONDS),
        "flow_type": provider.flow_type,
        "scopes": list(effective_scopes),
        "redirect_uri": OAUTH_REDIRECT_URI,
    }


def exchange_pkce_code(
    provider_id: str,
    code: str,
    expected_state: str,
    code_verifier: str,
    client_id: str = "",
    state_from_flow: str = "",
    scopes: Optional[list[str]] = None,
    timeout: float = 30.0,
) -> Dict[str, Any]:
    """Exchange the user-pasted authorization code for OAuth tokens.

    Performs CSRF check (state_from_flow must match expected_state), then
    calls oauth_anthropic.exchange_code() which tries each configured token
    endpoint in order until one returns 200. Persists the resulting tokens
    via oauth_store.save_token() and returns them.

    Raises:
        ValueError: state mismatch (CSRF), empty inputs, or unknown provider.
        RuntimeError: token endpoint returned non-2xx or no access_token in body.
    """
    provider = get_oauth_provider(provider_id)
    if not provider:
        raise ValueError(f"Unknown OAuth provider: {provider_id}")
    if provider.flow_type != "browser_redirect_pkce":
        raise ValueError(
            f"Provider {provider_id} does not support browser_redirect_pkce flow "
            f"(flow_type={provider.flow_type!r})"
        )

    code = (code or "").strip()
    if not code:
        raise ValueError("Authorization code is required")
    if not code_verifier:
        raise ValueError("code_verifier is required (PKCE)")
    if not expected_state:
        raise ValueError("expected_state is required for CSRF check")
    if state_from_flow and state_from_flow != expected_state:
        raise ValueError("OAuth state mismatch (possible CSRF attack)")

    try:
        from oauth_anthropic import (
            exchange_code as _exchange,
            OAUTH_CLIENT_ID,
            OAUTH_SCOPES,
            OAUTH_TOKEN_ENDPOINTS,
        )
    except ImportError as e:
        raise RuntimeError(
            "oauth_anthropic module not available — ShizoAI image may be outdated."
        ) from e

    cid = client_id or OAUTH_CLIENT_ID or provider.client_id
    # OAUTH_SCOPES is a space-joined string; normalize for the OAuth payload.
    raw_scopes = scopes or OAUTH_SCOPES
    if isinstance(raw_scopes, str):
        effective_scopes = raw_scopes.split()
    else:
        effective_scopes = list(raw_scopes)

    payload = _exchange(
        code=code,
        received_state=expected_state,
        expected_state=expected_state,
        code_verifier=code_verifier,
        timeout=timeout,
    )

    # Persist and return — same helper as device-code path.
    return _save_and_return_token(provider_id, payload, cid)
