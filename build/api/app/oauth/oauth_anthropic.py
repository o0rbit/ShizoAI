"""
Anthropic/Claude OAuth (PKCE Browser-Redirect) — pure functions module.

Ported from Hermes Agent's anthropic_adapter.py for ShizoAI Studio. This
module is deliberately Streamlit-agnostic so it can be reused by both the
Streamlit UI and any future API/CLI path.

Auth flow:
    1. generate_pkce() -> (verifier, S256-challenge)
    2. build_authorize_url(state, challenge) -> URL user opens in browser
    3. user authorizes at claude.ai, redirected to a callback page that
       displays an "authorization code"
    4. user pastes the code into ShizoAI
    5. exchange_code(code, state, verifier) -> access + refresh tokens
    6. refresh_oauth_token(refresh_token) -> new access token

For Claude API calls, OAuth access tokens must be sent as
``Authorization: Bearer *** (NOT as ``x-api-key``), and the
``anthropic-beta: ...,claude-code-20250219,oauth-2025-04-20`` header plus
the Claude Code user-agent fingerprint are required — see
``anthropic_oauth_headers()``.

Note: The client_id and scopes here are Hermes-proprietary. Per user
instruction we reuse them for initial testing. Production deployments
should register an official ShizoAI client_id at
https://console.anthropic.com → Settings → OAuth.
"""

from __future__ import annotations

import base64
import hashlib
import json
import logging
import secrets
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, Optional, Tuple

logger = logging.getLogger(__name__)


# ── OAuth constants (Hermes-proprietary client_id; user said: reuse for testing) ──
OAUTH_CLIENT_ID = "9d1c250a-e61b-44d9-88ed-5944d1962f5e"
OAUTH_AUTHORIZE_URL = "https://claude.ai/oauth/authorize"
# Token endpoint — tried in order; first success wins
OAUTH_TOKEN_ENDPOINTS: Tuple[str, ...] = (
    "https://platform.claude.com/v1/oauth/token",
    "https://console.anthropic.com/v1/oauth/token",
)
OAUTH_REDIRECT_URI = "https://console.anthropic.com/oauth/code/callback"
OAUTH_SCOPES = "org:create_api_key user:profile user:inference"

# API base URL — langchain_anthropic appends /v1/messages itself
ANTHROPIC_API_BASE = "https://api.anthropic.com"

# Beta headers required for Claude API calls with OAuth tokens
# - interleaved-thinking-2025-05-14: thinking-block reasoning
# - fine-grained-tool-streaming-2025-05-14: streamed tool deltas
# - claude-code-20250219: identifies traffic as Claude Code
# - oauth-2025-04-20: unlocks OAuth-token routing
OAUTH_BETAS: Tuple[str, ...] = (
    "interleaved-thinking-2025-05-14",
    "fine-grained-tool-streaming-2025-05-14",
    "claude-code-20250219",
    "oauth-2025-04-20",
)

# Claude Code user-agent — required by Anthropic's routing layer to accept
# OAuth traffic. The version should be reasonably current or requests get
# intermittent 500s. 2.1.74 is Hermes' fallback constant.
CLAUDE_CODE_USER_AGENT = "claude-cli/2.1.74 (external, cli)"

# Authorization codes are short-lived (typically 5 minutes)
AUTH_CODE_TTL_SECONDS = 600


# ──────────────────────────────────────────────────────────────────────────────
# PKCE generation
# ──────────────────────────────────────────────────────────────────────────────

def generate_pkce() -> Tuple[str, str]:
    """Generate PKCE code_verifier and code_challenge (S256).

    Returns:
        (verifier, challenge) — both URL-safe base64 (no padding).
    """
    verifier = base64.urlsafe_b64encode(secrets.token_bytes(32)).rstrip(b"=").decode()
    challenge = base64.urlsafe_b64encode(
        hashlib.sha256(verifier.encode()).digest()
    ).rstrip(b"=").decode()
    return verifier, challenge


def generate_state() -> str:
    """Generate a random state value for CSRF protection."""
    return secrets.token_urlsafe(32)


# ──────────────────────────────────────────────────────────────────────────────
# Authorize URL
# ──────────────────────────────────────────────────────────────────────────────

def build_authorize_url(
    state: str,
    code_challenge: str,
    client_id_override: str = "",
) -> str:
    """Build the URL the user opens in their browser to start OAuth.

    The URL is at https://claude.ai/oauth/authorize with all PKCE
    parameters required by the Anthropic OAuth flow.

    Args:
        state: CSRF token (must match what we receive back from the auth server).
        code_challenge: PKCE S256 code challenge derived from the verifier.
        client_id_override: If set, use this OAuth client_id instead of the
            module default. Empty / unset → use ``OAUTH_CLIENT_ID`` (Hermes-
            proprietary client, used for the bundled Hermes-style registration).
    """
    cid = client_id_override.strip() if client_id_override else ""
    params = {
        "code": "true",
        "client_id": cid or OAUTH_CLIENT_ID,
        "response_type": "code",
        "redirect_uri": OAUTH_REDIRECT_URI,
        "scope": OAUTH_SCOPES,
        "code_challenge": code_challenge,
        "code_challenge_method": "S256",
        "state": state,
    }
    return f"{OAUTH_AUTHORIZE_URL}?{urllib.parse.urlencode(params)}"


# ──────────────────────────────────────────────────────────────────────────────
# Token exchange (authorization_code -> access_token)
# ──────────────────────────────────────────────────────────────────────────────

def _http_post_json(url: str, payload: Dict[str, Any], headers: Dict[str, str], timeout: float) -> Dict[str, Any]:
    """POST JSON payload to URL. Returns parsed response dict. Raises on network/HTTP errors."""
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            **headers,
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        body = resp.read().decode("utf-8")
    return json.loads(body) if body else {}


def exchange_code(
    code: str,
    received_state: str,
    expected_state: str,
    code_verifier: str,
    timeout: float = 15.0,
) -> Dict[str, Any]:
    """Exchange the pasted authorization code for access + refresh tokens.

    Args:
        code: The authorization code (without the ``#state`` suffix).
        received_state: The state the user pasted (after the ``#``).
        expected_state: The state we generated when building the URL.
        code_verifier: The PKCE verifier we generated.
        timeout: HTTP timeout in seconds.

    Returns:
        dict with keys: access_token, refresh_token, expires_at_ms, expires_in

    Raises:
        ValueError: on state mismatch (CSRF) or missing access_token.
        RuntimeError: on network/HTTP error.
    """
    if received_state != expected_state:
        # RFC 6749 §10.12 — prevent CSRF
        raise ValueError(
            f"OAuth state mismatch (possible CSRF). "
            f"Expected {expected_state[:8]}… got {received_state[:8] or '(empty)'}…"
        )

    payload = {
        "grant_type": "authorization_code",
        "client_id": OAUTH_CLIENT_ID,
        "code": code,
        "state": received_state,
        "redirect_uri": OAUTH_REDIRECT_URI,
        "code_verifier": code_verifier,
    }
    headers = {
        "User-Agent": CLAUDE_CODE_USER_AGENT,
    }

    last_error: Optional[Exception] = None
    for endpoint in OAUTH_TOKEN_ENDPOINTS:
        try:
            result = _http_post_json(endpoint, payload, headers, timeout)
        except urllib.error.HTTPError as e:
            # 400 = bad code (expired/invalid/redeemed); 401 = bad client_id
            body = e.read().decode("utf-8", errors="replace")[:300] if e.fp else ""
            logger.debug("Anthropic token exchange failed at %s: %s %s", endpoint, e.code, body)
            last_error = RuntimeError(
                f"Anthropic token exchange failed: HTTP {e.code} {body}"
            )
            # Don't try the fallback on client-side errors — both endpoints
            # share the same client_id validation
            if e.code in (400, 401, 403):
                raise last_error from e
            continue
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            logger.debug("Anthropic token exchange network error at %s: %s", endpoint, e)
            last_error = e
            continue
        except Exception as e:  # json.JSONDecodeError etc.
            last_error = e
            continue

        access_token = result.get("access_token", "")
        if not access_token:
            raise ValueError("Anthropic exchange response was missing access_token")

        refresh_token = result.get("refresh_token", "")
        expires_in = int(result.get("expires_in", 3600) or 3600)
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "expires_in": expires_in,
            "expires_at_ms": int(time.time() * 1000) + (expires_in * 1000),
            "scope": result.get("scope", OAUTH_SCOPES),
            "token_type": result.get("token_type", "Bearer"),
        }

    if last_error is not None:
        raise RuntimeError(
            f"Anthropic token exchange failed on all endpoints: {last_error}"
        )
    raise RuntimeError("Anthropic token exchange failed for unknown reason")


# ──────────────────────────────────────────────────────────────────────────────
# Token refresh
# ──────────────────────────────────────────────────────────────────────────────

def refresh_oauth_token(refresh_token: str, timeout: float = 15.0) -> Dict[str, Any]:
    """Refresh an expired Claude OAuth access token.

    Returns:
        dict with keys: access_token, refresh_token, expires_at_ms, expires_in

    Raises:
        ValueError: on missing refresh_token or response without access_token.
        RuntimeError: on network/HTTP error.
    """
    if not refresh_token:
        raise ValueError("refresh_token is required")

    payload = {
        "grant_type": "refresh_token",
        "refresh_token": refresh_token,
        "client_id": OAUTH_CLIENT_ID,
    }
    headers = {
        "User-Agent": CLAUDE_CODE_USER_AGENT,
    }
    data = json.dumps(payload).encode("utf-8")

    last_error: Optional[Exception] = None
    for endpoint in OAUTH_TOKEN_ENDPOINTS:
        req = urllib.request.Request(
            endpoint,
            data=data,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
                **headers,
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                result = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace")[:300] if e.fp else ""
            logger.debug("Anthropic token refresh failed at %s: %s %s", endpoint, e.code, body)
            last_error = RuntimeError(
                f"Anthropic token refresh failed: HTTP {e.code} {body}"
            )
            # 400/401 = refresh token invalid/revoked — don't try fallback
            if e.code in (400, 401):
                raise last_error from e
            continue
        except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as e:
            logger.debug("Anthropic token refresh error at %s: %s", endpoint, e)
            last_error = e
            continue

        access_token = result.get("access_token", "")
        if not access_token:
            raise ValueError("Anthropic refresh response was missing access_token")

        # Many OAuth providers rotate refresh tokens; default to the input
        next_refresh = result.get("refresh_token", refresh_token)
        expires_in = int(result.get("expires_in", 3600) or 3600)
        return {
            "access_token": access_token,
            "refresh_token": next_refresh,
            "expires_in": expires_in,
            "expires_at_ms": int(time.time() * 1000) + (expires_in * 1000),
            "scope": result.get("scope", OAUTH_SCOPES),
            "token_type": result.get("token_type", "Bearer"),
        }

    if last_error is not None:
        raise RuntimeError(
            f"Anthropic token refresh failed on all endpoints: {last_error}"
        )
    raise RuntimeError("Anthropic token refresh failed for unknown reason")


# ──────────────────────────────────────────────────────────────────────────────
# Token-format detection
# ──────────────────────────────────────────────────────────────────────────────

def is_oauth_token(key: str) -> bool:
    """Check if the given key/token is an Anthropic OAuth/setup token.

    Positively identifies Anthropic OAuth tokens by their key format:
        - ``sk-ant-`` prefix (but NOT ``sk-ant-api``) → setup tokens, managed keys
        - ``eyJ`` prefix → JWTs from the Anthropic OAuth flow
        - ``cc-`` prefix → Claude Code OAuth access tokens (from CLAUDE_CODE_OAUTH_TOKEN)

    Non-Anthropic keys (MiniMax, Alibaba, etc.) don't match any pattern
    and correctly return False.

    Returns True for OAuth-eligible tokens, False for regular Console API keys.
    """
    if not key or not isinstance(key, str):
        return False
    # Regular Anthropic Console API keys — x-api-key auth, never OAuth
    if key.startswith("sk-ant-api"):
        return False
    # Anthropic-issued tokens (setup-tokens sk-ant-oat-*, managed keys)
    if key.startswith("sk-ant-"):
        return True
    # JWTs from Anthropic OAuth flow
    if key.startswith("eyJ"):
        return True
    # Claude Code OAuth access tokens (opaque)
    if key.startswith("cc-"):
        return True
    return False


# ──────────────────────────────────────────────────────────────────────────────
# API-call headers
# ──────────────────────────────────────────────────────────────────────────────

def anthropic_oauth_headers() -> Dict[str, str]:
    """Return HTTP headers required for Claude API calls with OAuth tokens.

    These headers identify the request as Claude Code traffic and enable
    the OAuth routing. Without them, Anthropic's infrastructure returns
    intermittent 500s for OAuth-authenticated requests.
    """
    return {
        "anthropic-beta": ",".join(OAUTH_BETAS),
        "User-Agent": CLAUDE_CODE_USER_AGENT,
        "x-app": "cli",
    }


# ──────────────────────────────────────────────────────────────────────────────
# Convenience: complete flow (for CLI/testing)
# ──────────────────────────────────────────────────────────────────────────────

def start_browser_redirect_flow() -> Dict[str, str]:
    """Initialize a new browser-redirect PKCE flow. Returns state to track.

    The caller should:
        1. Show auth_url to the user
        2. Wait for user to paste the authorization code
        3. Call exchange_code(code, state, expected_state, verifier)

    Returns:
        dict with: auth_url, state, code_verifier, started_at (ISO-ish float)
    """
    verifier, challenge = generate_pkce()
    state = generate_state()
    return {
        "auth_url": build_authorize_url(state, challenge),
        "state": state,
        "code_verifier": verifier,
        "started_at": str(time.time()),
        "expires_at": str(time.time() + AUTH_CODE_TTL_SECONDS),
    }
