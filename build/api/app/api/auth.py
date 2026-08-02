"""Auth REST endpoints (BetterAuth Pattern — Phase 7, 2026-07-06).

Routes:
  POST /api/auth/login              — native username+password (bcrypt)
  GET  /api/auth/me                 — current user (cookie OR bearer)
  GET  /api/auth/logout             — clear session cookie
  GET  /api/auth/oidc/start         — initiate OIDC (302 → Authentik)
  GET  /api/auth/oidc/callback      — OIDC code exchange + 3-path provision
  GET  /api/auth/oidc/discovery     — diag (no secrets): resolved endpoints
  GET  /api/auth/status             — public: native_enabled / oidc_enabled

All 11 pitfalls from betterauth-oidc skill applied. See core/auth.py docstring.
"""

from __future__ import annotations

import logging
import secrets
from typing import Optional

import httpx
from fastapi import APIRouter, Cookie, HTTPException, Query, Request, Response, Header
from fastapi.responses import JSONResponse, RedirectResponse
from pydantic import BaseModel, Field

from app.core import auth as core
from rate_limiter import rate_limit

logger = logging.getLogger(__name__)
router = APIRouter()


# ============================================================================
# Models
# ============================================================================

class NativeLoginRequest(BaseModel):
    username: str
    password: str
    ttl_sec: int = Field(default=3600, ge=60, le=86400)


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    subject: str
    username: str
    is_admin: bool


class UserResponse(BaseModel):
    id: int
    username: str
    email: Optional[str] = None
    display_name: Optional[str] = None
    is_admin: bool


# ============================================================================
# Cookie helpers
# ============================================================================

SESSION_COOKIE = "shizoai_session"
OIDC_STATE_COOKIE = "oidc_state"
OIDC_NONCE_COOKIE = "oidc_nonce"


def _set_session_cookie(response: Response, token: str, ttl_sec: int = 3600) -> None:
    """Set httpOnly session cookie (P5 — secure, samesite=lax, httponly)."""
    response.set_cookie(
        key=SESSION_COOKIE,
        value=token,
        max_age=ttl_sec,
        httponly=True,
        samesite="lax",
        secure=True,            # require HTTPS in production
        path="/",
    )


def _clear_session_cookie(response: Response) -> None:
    response.delete_cookie(SESSION_COOKIE, path="/")


def _read_session_token(
    request: Request,
    authorization: Optional[str] = Header(None),
) -> Optional[str]:
    """Read session token from cookie or Authorization header."""
    if authorization and authorization.startswith("Bearer "):
        return authorization[7:]
    return request.cookies.get(SESSION_COOKIE)


# ============================================================================
# Routes
# ============================================================================

@router.post("/api/auth/login", response_model=LoginResponse)
@rate_limit("auth")  # Phase 8E: 5/min per-IP brute-force protection
async def login(req: NativeLoginRequest, request: Request, response: Response):
    """Native login: admin only (DB-backed users via /api/users POST)."""
    user = None
    # Admin path (env-configured)
    if req.username == core.SHIZOAI_ADMIN_USER:
        if not core.SHIZOAI_ADMIN_PASSWORD:
            raise HTTPException(401, "Admin password not configured")
        if req.password != core.SHIZOAI_ADMIN_PASSWORD:
            raise HTTPException(401, "Invalid credentials")
        user = {"id": 0, "username": req.username, "is_admin": True,
                "email": None, "display_name": req.username}
    else:
        # DB-backed user (P7 bcrypt verify)
        db_user = core.get_user_by_username(req.username)
        if not db_user or not db_user.get("password_hash"):
            raise HTTPException(401, "Invalid credentials")
        if not core.verify_password(req.password, db_user["password_hash"]):
            raise HTTPException(401, "Invalid credentials")
        user = db_user
        core.touch_last_login(user["id"])

    tok = core.mint_token(
        subject=str(user["id"]),
        username=user["username"],
        is_admin=bool(user["is_admin"]),
        ttl_sec=req.ttl_sec,
    )
    _set_session_cookie(response, tok["access_token"], req.ttl_sec)
    return LoginResponse(
        access_token=tok["access_token"],
        expires_in=tok["expires_in"],
        subject=tok["subject"],
        username=tok["username"],
        is_admin=tok["is_admin"],
    )


@router.get("/api/auth/me", response_model=UserResponse)
async def me(
    request: Request,
    authorization: Optional[str] = Header(None),
):
    """Current user (cookie OR bearer)."""
    token = _read_session_token(request, authorization)
    if not token:
        raise HTTPException(401, "Not authenticated")
    claims = core.verify_token(token)
    if not claims:
        raise HTTPException(401, "Invalid or expired token")
    subject = claims["subject"]
    user = None
    try:
        if subject.isdigit() and int(subject) > 0:
            db_user = core.get_user_by_username(claims["username"]) if claims.get("username") else None
            user = db_user
    except Exception:
        pass
    return UserResponse(
        id=int(subject) if subject.isdigit() else 0,
        username=claims["username"],
        email=(user or {}).get("email"),
        display_name=(user or {}).get("display_name"),
        is_admin=bool(claims["is_admin"]),
    )


@router.post("/api/auth/logout")
async def logout(response: Response):
    """Clear session cookie."""
    _clear_session_cookie(response)
    return {"ok": True}


# ── OIDC routes ────────────────────────────────────────────────────────────

@router.get("/api/auth/oidc/discovery")
async def oidc_discovery_diag():
    """P10: diag endpoint — returns enabled flag + resolved endpoints (no secrets)."""
    doc = await core._get_discovery()
    return {
        "enabled": core.oidc_enabled(),
        "issuer": core.OIDC_ISSUER,
        "authorization_endpoint": doc.get("authorization_endpoint") or core._oidc_endpoint_url("authorize"),
        "token_endpoint": doc.get("token_endpoint") or core._oidc_endpoint_url("token"),
        "userinfo_endpoint": doc.get("userinfo_endpoint") or core._oidc_endpoint_url("userinfo"),
        "jwks_uri": core._oidc_endpoint_url("jwks"),
        "discovery_doc_loaded": bool(doc),
        "redirect_uri": core.OIDC_REDIRECT_URI,
        "display_name": core.OIDC_DISPLAY_NAME,
        "scopes": core.OIDC_SCOPES.split(),
        "admin_groups": sorted(core.OIDC_ADMIN_GROUPS),
    }


@router.get("/api/auth/oidc/start")
@rate_limit("auth_oidc")  # Phase 8E: 10/min per-IP OIDC redirect chain
async def oidc_start(request: Request, response: Response):
    """Initiate OIDC flow — 302 redirect to Authentik with state + nonce cookies."""
    if not core.oidc_enabled():
        raise HTTPException(503, "OIDC not enabled (set OIDC_AVAILABLE=true + OIDC_* env vars)")

    state = secrets.token_urlsafe(24)
    nonce = secrets.token_urlsafe(24)

    doc = await core._get_discovery()
    auth_url = doc.get("authorization_endpoint") or core._oidc_endpoint_url("authorize")

    qs = {
        "client_id": core.OIDC_PROVIDER_ID,
        "redirect_uri": core.oidc_redirect_uri(str(request.base_url)),
        "response_type": "code",
        "state": state,
        "nonce": nonce,
        "scope": core.OIDC_SCOPES,
    }
    # Use urlencode for proper escaping. Do NOT use __import__('urllib.parse') here:
    # __import__('urllib.parse') returns the urllib package, not the parse submodule,
    # and caused /api/auth/oidc/start to return 500 "Security check failed".
    from urllib.parse import urlencode
    redirect = RedirectResponse(f"{auth_url}?{urlencode(qs)}", status_code=302)

    # P5: state + nonce stored in httpOnly cookies (no server-side session race)
    redirect.set_cookie(OIDC_STATE_COOKIE, state, max_age=600, httponly=True,
                         samesite="lax", secure=True, path="/")
    redirect.set_cookie(OIDC_NONCE_COOKIE, nonce, max_age=600, httponly=True,
                         samesite="lax", secure=True, path="/")
    return redirect


@router.get("/api/auth/oidc/callback")
@rate_limit("auth_oidc")  # Phase 8E: callback is replay-target, 10/min per-IP
async def oidc_callback(
    request: Request,
    response: Response,
    code: str = Query(...),
    state: str = Query(...),
):
    """OIDC code exchange + JWT verify + 3-path provisioning."""
    if not core.oidc_enabled():
        raise HTTPException(503, "OIDC not enabled")

    # P5: CSRF check via state cookie
    cookie_state = request.cookies.get(OIDC_STATE_COOKIE)
    if not cookie_state or cookie_state != state:
        raise HTTPException(400, "OIDC state mismatch (possible CSRF)")

    # 1. Discovery-doc URLs (P2 — slug-strip applied via _oidc_endpoint_url)
    doc = await core._get_discovery()
    token_url = doc.get("token_endpoint") or core._oidc_endpoint_url("token")
    userinfo_url = doc.get("userinfo_endpoint") or core._oidc_endpoint_url("userinfo")
    redirect_uri = core.oidc_redirect_uri(str(request.base_url))

    # 2. Code → tokens
    async with httpx.AsyncClient(timeout=8.0) as c:
        try:
            tok_resp = await c.post(token_url, data={
                "grant_type": "authorization_code",
                "code": code,
                "client_id": core.OIDC_PROVIDER_ID,
                "client_secret": core.OIDC_PROVIDER_SECRET,
                "redirect_uri": redirect_uri,
            })
            tok_resp.raise_for_status()
        except httpx.HTTPStatusError as e:
            logger.error("OIDC token exchange failed: %s", e.response.text)
            raise HTTPException(400, f"OIDC token exchange failed: {e.response.text}")
        tokens = tok_resp.json()
        access_token = tokens.get("access_token")
        id_token = tokens.get("id_token", "")

    # 3. Verify ID token (P8 — JWKS sig check, P11 — aud check)
    id_claims = await core.verify_id_token(id_token)
    sub = id_claims.get("sub")
    if not sub:
        raise HTTPException(400, "ID token missing 'sub' claim")

    # 4. Fetch userinfo (P4 fallback to id_token payload)
    info = {}
    if access_token and userinfo_url:
        try:
            async with httpx.AsyncClient(timeout=5.0) as c:
                ui_resp = await c.get(userinfo_url, headers={"Authorization": f"Bearer {access_token}"})
                ui_resp.raise_for_status()
                info = ui_resp.json()
        except Exception as e:
            logger.warning("userinfo fetch failed, falling back to id_token: %s", e)
            info = core._decode_jwt_unsafe(id_token)

    # Merge: id_claims (verified) + info (userinfo, unverified but useful)
    email = info.get("email") or id_claims.get("email")
    name = (info.get("name") or info.get("preferred_username")
            or id_claims.get("name") or email or sub)
    # Authentik returns groups in userinfo under "groups" claim IF the scope
    # includes "groups". Some Authentik setups also expose them under
    # "roles" or nested "groups.name". We collect all of them.
    groups = set()
    for key in ("groups", "roles"):
        v = info.get(key) or id_claims.get(key)
        if isinstance(v, list):
            for item in v:
                if isinstance(item, str):
                    groups.add(item)
                elif isinstance(item, dict):
                    # Authentik sometimes: {"name": "shizoai-admins"}
                    if "name" in item:
                        groups.add(str(item["name"]))
                    elif "group" in item:
                        groups.add(str(item["group"]))
    # 3-path admin detection:
    #   1) user is in OIDC_ADMIN_GROUPS (groups set above)
    #   2) user's email is in OIDC_ADMIN_EMAILS (escape hatch for setups
    #      where the OIDC provider can't be configured to expose groups)
    #   3) user is the configured bootstrap admin email (env var
    #      SHIZOAI_ADMIN_EMAIL or hardcoded fallback to OIDC_ADMIN_EMAILS)
    is_admin = bool(core.OIDC_ADMIN_GROUPS & groups)
    if not is_admin and email:
        is_admin = email.lower() in core.OIDC_ADMIN_EMAILS

    if not email:
        raise HTTPException(400, "OIDC userinfo missing 'email' (required for provisioning)")

    # 5. 3-path provisioning (P6) + last-login touch (P9)
    user = await core.oidc_provision(sub, email, name, is_admin)

    # 6. Mint our session token + cookie
    tok = core.mint_token(
        subject=str(user["id"]),
        username=user["username"],
        is_admin=bool(user["is_admin"]),
        ttl_sec=3600,
    )
    # 7. Browser flow: set session cookie on the ACTUAL redirect response.
    # Returning JSON here leaves the user stranded on /api/auth/oidc/callback.
    redirect = RedirectResponse(url="/", status_code=302)
    _set_session_cookie(redirect, tok["access_token"], 3600)

    # 8. Cleanup: clear OIDC flow cookies on the redirect response too.
    redirect.delete_cookie(OIDC_STATE_COOKIE, path="/")
    redirect.delete_cookie(OIDC_NONCE_COOKIE, path="/")
    return redirect


@router.get("/api/auth/status")
async def status():
    """Public — no auth required."""
    return {
        "native_enabled": bool(core.SHIZOAI_ADMIN_PASSWORD),
        "oidc_enabled": core.oidc_enabled(),
        "dev_mode": core.SHIZOAI_AUTH_DEV_MODE,
    }
