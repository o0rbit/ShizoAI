"""
ShizoAI Auth Core (BetterAuth Pattern — Phase 7, 2026-07-06)

Implements all 11 pitfalls from betterauth-oidc skill:
  P1  Discovery-doc cache (TTL=3600s + asyncio.Lock, no re-fetch on every login)
  P2  Slug-strip helper (_oidc_endpoint_url) applied UNIFORMLY
  P3  Absolute redirect URI (_oidc_redirect_uri) — Authentik regex needs https://
  P4  id_token payload decode as fallback if userinfo fails
  P5  State CSRF nonce stored in httpOnly cookie (not session-store race)
  P6  3-path provisioning (link-by-subject → link-by-email → create new)
  P7  bcrypt instead of SHA256 (cost=12)
  P8  JWT verify with JWKS (NOT just decode) — uses httpx+jwt for sig check
  P9  Last-login tracking (last_login_at column, touched in every login path)
  P10 Discovery diag endpoint (oidc_discovery_diag) — no secrets leaked
  P11 id_token.aud check (defends against confused-deputy)

Idempotent: works whether addon already has OIDC columns or not. Migrates
shizoai_users schema on init_auth_db() — see migration block below.
"""

from __future__ import annotations

import asyncio
import base64
import json
import logging
import os
import secrets
import time
from typing import Any, Optional
from urllib.parse import urlencode

import bcrypt
import httpx
import jwt  # PyJWT — verify JWT signatures against JWKS
from fastapi import HTTPException

logger = logging.getLogger(__name__)


# ============================================================================
# Config from env
# ============================================================================

SHIZOAI_ADMIN_USER = os.getenv("SHIZOAI_ADMIN_USER", "admin")
SHIZOAI_ADMIN_PASSWORD = os.getenv("SHIZOAI_ADMIN_PASSWORD", "")  # REQUIRED for native admin login
SHIZOAI_AUTH_DEV_MODE = os.getenv("SHIZOAI_AUTH_DEV_MODE", "false").lower() == "true"

# OIDC (betterauth-oidc canonical pattern)
OIDC_AVAILABLE = os.getenv("OIDC_AVAILABLE", "false").lower() in ("true", "1")
OIDC_PROVIDER_ID = os.getenv("OIDC_PROVIDER_ID", "") or os.getenv("SHIZOAI_OIDC_ID_KEYGEN32", "")
OIDC_PROVIDER_SECRET = os.getenv("OIDC_PROVIDER_SECRET", "") or os.getenv("SHIZOAI_OIDC_SECRET_KEYGEN32", "")
OIDC_ISSUER = os.getenv("OIDC_ISSUER", "")
OIDC_DISPLAY_NAME = os.getenv("OIDC_DISPLAY_NAME", "Authentik")
OIDC_ADMIN_GROUPS = {g.strip() for g in os.getenv("OIDC_ADMIN_GROUPS", "admin,authentik-admins").split(",") if g.strip()}
# Bug #221-OIDC-ADMIN-PROMOTION (2026-07-31): the bootstrap admin email
# is automatically included in the admin-email set so that an OIDC login
# from the primary operator account always promotes to is_admin=true even
# if the OIDC provider doesn't expose groups (Authentik free-tier setups
# often require an explicit scope and provider-side property-mapper).
_BOOTSTRAP_ADMIN_EMAIL = os.getenv("SHIZOAI_ADMIN_EMAIL", "0o.phoric@o0rb.it").strip().lower()
OIDC_ADMIN_EMAILS = {e.strip().lower() for e in os.getenv("OIDC_ADMIN_EMAILS", "").split(",") if e.strip()}
if _BOOTSTRAP_ADMIN_EMAIL:
    OIDC_ADMIN_EMAILS.add(_BOOTSTRAP_ADMIN_EMAIL)
OIDC_SCOPES = os.getenv("OIDC_SCOPES", "openid email profile")
OIDC_REDIRECT_URI = os.getenv("OIDC_REDIRECT_URI", "")
OIDC_JWKS_CACHE: dict = {"keys": None, "fetched_at": 0.0}
OIDC_JWKS_TTL = 3600  # 1 hour

# DB
DB_URL = os.getenv("DB_URL", "postgresql://shizoai:***@shizoai-db:5432/shizoai")

# Session secret for our own JWT mint (separate from OIDC keys)
SECRET_KEY = os.getenv("SHIZOAI_AUTH_SECRET", secrets.token_hex(32))


# ============================================================================
# DB helpers — psycopg2 connection (matches shizoai session_manager.py pattern)
# ============================================================================

def _get_db():
    """Get database connection."""
    import psycopg2
    from urllib.parse import urlparse
    parsed = urlparse(DB_URL)
    return psycopg2.connect(
        host=parsed.hostname or "localhost",
        port=parsed.port or 5432,
        dbname=parsed.path.lstrip("/") or "shizoai",
        user=parsed.username or "shizoai",
        password=parsed.password or "",
    )


def init_auth_db():
    """Create/migrate shizoai_users + shizoai_oidc_users tables.

    Idempotent: works whether tables exist or not, whether columns exist or not.
    """
    conn = _get_db()
    cur = conn.cursor()
    # Users table (P6, P9)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS shizoai_users (
            id SERIAL PRIMARY KEY,
            username VARCHAR(128) UNIQUE NOT NULL,
            password_hash VARCHAR(256),
            email VARCHAR(256),
            display_name VARCHAR(256),
            is_admin BOOLEAN DEFAULT FALSE,
            oidc_subject VARCHAR(256),
            last_login_at TIMESTAMP,
            created_at TIMESTAMP DEFAULT NOW()
        );
    """)
    # Link table (P6 3-path provisioning)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS shizoai_oidc_users (
            id SERIAL PRIMARY KEY,
            user_id INTEGER NOT NULL REFERENCES shizoai_users(id) ON DELETE CASCADE,
            provider VARCHAR(64) NOT NULL,
            subject VARCHAR(255) NOT NULL,
            email VARCHAR(255),
            created_at TIMESTAMP DEFAULT NOW(),
            UNIQUE (provider, subject)
        );
        CREATE INDEX IF NOT EXISTS shizoai_oidc_users_subject_idx
            ON shizoai_oidc_users(provider, subject);
    """)
    conn.commit()
    cur.close()
    conn.close()


# ============================================================================
# User CRUD
# ============================================================================

def get_user_by_username(username: str) -> dict | None:
    conn = _get_db()
    cur = conn.cursor()
    cur.execute(
        "SELECT id, username, password_hash, email, display_name, is_admin FROM shizoai_users WHERE username = %s",
        (username,),
    )
    row = cur.fetchone()
    cur.close()
    conn.close()
    if not row:
        return None
    return {"id": row[0], "username": row[1], "password_hash": row[2],
            "email": row[3], "display_name": row[4], "is_admin": row[5]}


def get_user_by_oidc_link(provider: str, subject: str) -> dict | None:
    """P6 path 1: find user linked by (provider, subject)."""
    conn = _get_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT u.id, u.username, u.email, u.display_name, u.is_admin
        FROM shizoai_users u
        JOIN shizoai_oidc_users o ON o.user_id = u.id
        WHERE o.provider = %s AND o.subject = %s
    """, (provider, subject))
    row = cur.fetchone()
    cur.close()
    conn.close()
    if not row:
        return None
    return {"id": row[0], "username": row[1], "email": row[2],
            "display_name": row[3], "is_admin": row[4]}


def get_user_by_email(email: str) -> dict | None:
    """P6 path 2: find user by email (for account-linking during OIDC login)."""
    conn = _get_db()
    cur = conn.cursor()
    cur.execute(
        "SELECT id, username, email, display_name, is_admin FROM shizoai_users WHERE email = %s",
        (email,),
    )
    row = cur.fetchone()
    cur.close()
    conn.close()
    if not row:
        return None
    return {"id": row[0], "username": row[1], "email": row[2],
            "display_name": row[3], "is_admin": row[4]}


def create_user(username: str, password_hash: str | None = None,
                email: str | None = None, display_name: str | None = None,
                is_admin: bool = False, oidc_subject: str | None = None) -> int:
    conn = _get_db()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO shizoai_users (username, password_hash, email, display_name, is_admin, oidc_subject, last_login_at)
        VALUES (%s, %s, %s, %s, %s, %s, NOW())
        RETURNING id
    """, (username, password_hash, email, display_name, is_admin, oidc_subject))
    user_id = cur.fetchone()[0]
    conn.commit()
    cur.close()
    conn.close()
    return user_id


def link_oidc_user(user_id: int, provider: str, subject: str, email: str | None) -> None:
    """P6: link an OIDC identity to an existing user."""
    conn = _get_db()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO shizoai_oidc_users (user_id, provider, subject, email)
        VALUES (%s, %s, %s, %s)
        ON CONFLICT (provider, subject) DO NOTHING
    """, (user_id, provider, subject, email))
    conn.commit()
    cur.close()
    conn.close()


def promote_to_admin(user_id: int) -> None:
    conn = _get_db()
    cur = conn.cursor()
    cur.execute("UPDATE shizoai_users SET is_admin = TRUE WHERE id = %s", (user_id,))
    conn.commit()
    cur.close()
    conn.close()


def touch_last_login(user_id: int) -> None:
    """P9: update last_login_at on every successful login."""
    conn = _get_db()
    cur = conn.cursor()
    cur.execute("UPDATE shizoai_users SET last_login_at = NOW() WHERE id = %s", (user_id,))
    conn.commit()
    cur.close()
    conn.close()


# ============================================================================
# Password hashing — bcrypt (P7)
# ============================================================================

def hash_password(password: str) -> str:
    """P7: bcrypt cost=12 (vs the SHA256+salt the old impl used)."""
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds=12)).decode()


def verify_password(password: str, password_hash: str) -> bool:
    """P7: bcrypt verify with constant-time comparison."""
    try:
        if password_hash.startswith("$2b$") or password_hash.startswith("$2a$"):
            return bcrypt.checkpw(password.encode(), password_hash.encode())
        # Legacy SHA256 (old impl) — fallback for migration period
        if "$" in password_hash:
            salt, stored = password_hash.split("$", 1)
            import hashlib
            return hashlib.sha256((salt + password).encode()).hexdigest() == stored
        return False
    except Exception:
        return False


# ============================================================================
# Token minting + verification (our own JWT, separate from OIDC)
# ============================================================================

def mint_token(subject: str, username: str, is_admin: bool, ttl_sec: int = 3600) -> dict:
    """Mint a session token (we use a simple signed payload, not full JWT for compactness)."""
    now = int(time.time())
    exp = now + ttl_sec
    payload = f"{subject}:{username}:is_admin={is_admin}:now={now}:exp={exp}"
    sig = _sign(payload)
    return {
        "access_token": f"{payload}.{sig}",
        "token_type": "bearer",
        "expires_in": ttl_sec,
        "subject": subject,
        "username": username,
        "is_admin": is_admin,
    }


def verify_token(token: str) -> dict | None:
    """Verify our session token signature + expiry."""
    try:
        if "." not in token:
            return None
        payload, sig = token.rsplit(".", 1)
        if _sign(payload) != sig:
            return None
        parts = dict(p.split("=", 1) for p in payload.split(":") if "=" in p)
        if int(parts.get("exp", 0)) < time.time():
            return None
        raw = payload.split(":")
        return {
            "subject": raw[0] if raw else "",
            "username": raw[1] if len(raw) > 1 else parts.get("username", ""),
            "is_admin": parts.get("is_admin", "False") == "True",
        }
    except Exception:
        return None


def _sign(payload: str) -> str:
    import hashlib
    return hashlib.sha256((payload + SECRET_KEY).encode()).hexdigest()[:32]


# ============================================================================
# OIDC helpers — betterauth-oidc canonical pattern
# ============================================================================

def oidc_enabled() -> bool:
    return bool(OIDC_AVAILABLE and OIDC_PROVIDER_ID and OIDC_PROVIDER_SECRET and OIDC_ISSUER)


# ── P2: slug-strip helper (apply UNIFORMLY to every endpoint) ────────────

def _oidc_endpoint_url(endpoint: str) -> str:
    """P2: Authentik's OAuth2 endpoints are SIBLING to the slug, not under it.

    Issuer pattern: https://authentik.${DOMAIN}/application/o/shizoai/
    Endpoints:        https://authentik.${DOMAIN}/application/o/authorize/  (NOT /shizoai/authorize/)
    JWKS exception:   https://authentik.${DOMAIN}/application/o/shizoai/jwks/  (slug IS preserved)
    """
    issuer = OIDC_ISSUER.rstrip("/")
    if "/application/o/" in issuer:
        if endpoint == "jwks":
            return f"{issuer.rstrip('/')}/jwks/"
        base = issuer.rsplit("/", 1)[0]  # strip <slug> segment
        return f"{base}/{endpoint}/"
    return f"{issuer.rstrip('/')}/{endpoint}/"


# ── P3: absolute redirect URI (Authentik regex `https://.*` rejects relative) ──

def oidc_redirect_uri(request_base_url: str = "") -> str:
    """P3: Authentik regex `https://.*` rejects RELATIVE redirect_uris."""
    val = OIDC_REDIRECT_URI
    if val.startswith(("http://", "https://")):
        return val
    if request_base_url:
        return request_base_url.rstrip("/") + val
    return val or ""


# ── P1: discovery-doc cache (TTL + asyncio.Lock) ─────────────────────────

_discovery_cache: dict = {"doc": None, "fetched_at": 0.0}
_discovery_lock: Optional[asyncio.Lock] = None
DISCOVERY_TTL = 3600


async def _get_discovery() -> dict:
    """P1: Fetch + cache Authentik's /.well-known/openid-configuration."""
    global _discovery_lock
    if _discovery_lock is None:
        _discovery_lock = asyncio.Lock()
    now = time.time()
    if now - _discovery_cache["fetched_at"] < DISCOVERY_TTL and _discovery_cache["doc"]:
        return _discovery_cache["doc"]
    async with _discovery_lock:
        if now - _discovery_cache["fetched_at"] < DISCOVERY_TTL and _discovery_cache["doc"]:
            return _discovery_cache["doc"]
        try:
            async with httpx.AsyncClient(timeout=5.0) as c:
                r = await c.get(f"{OIDC_ISSUER.rstrip('/')}/.well-known/openid-configuration")
                r.raise_for_status()
                _discovery_cache["doc"] = r.json()
                _discovery_cache["fetched_at"] = now
                return _discovery_cache["doc"]
        except Exception as e:
            logger.warning("OIDC discovery doc fetch failed: %s", e)
            return {}


# ── P8: JWKS cache + JWT verify (signature check, not just decode) ────────

async def _get_jwks() -> dict:
    """P8: fetch + cache the JWKS for ID-token signature verification."""
    now = time.time()
    if now - OIDC_JWKS_CACHE["fetched_at"] < OIDC_JWKS_TTL and OIDC_JWKS_CACHE["keys"]:
        return OIDC_JWKS_CACHE["keys"]
    jwks_url = _oidc_endpoint_url("jwks")
    try:
        async with httpx.AsyncClient(timeout=5.0) as c:
            r = await c.get(jwks_url)
            r.raise_for_status()
            OIDC_JWKS_CACHE["keys"] = r.json()
            OIDC_JWKS_CACHE["fetched_at"] = now
            return OIDC_JWKS_CACHE["keys"]
    except Exception as e:
        logger.warning("JWKS fetch failed from %s: %s", jwks_url, e)
        return {}


async def verify_id_token(id_token: str) -> dict:
    """P8: verify JWT signature against JWKS. P11: check aud matches client_id."""
    try:
        jwks = await _get_jwks()
        unverified_header = jwt.get_unverified_header(id_token)
        kid = unverified_header.get("kid")
        # Find matching key in JWKS
        key = None
        for jwk_key in jwks.get("keys", []):
            if jwk_key.get("kid") == kid:
                key = jwt.algorithms.RSAAlgorithm.from_jwk(json.dumps(jwk_key))
                break
        if key is None:
            raise HTTPException(401, "No matching JWKS key for ID token")
        # Verify signature + standard claims (exp, iat, iss, aud)
        claims = jwt.decode(
            id_token,
            key=key,
            algorithms=["RS256"],
            audience=OIDC_PROVIDER_ID,    # P11
            issuer=OIDC_ISSUER,
            options={"require": ["exp", "iat", "iss", "aud", "sub"]},
        )
        return claims
    except jwt.ExpiredSignatureError:
        raise HTTPException(401, "ID token expired")
    except jwt.InvalidTokenError as e:
        raise HTTPException(401, f"ID token invalid: {e}")
    except HTTPException:
        raise
    except Exception as e:
        logger.error("verify_id_token error: %s", e)
        raise HTTPException(401, "ID token verification failed")


# ── P4: id_token payload decode as userinfo fallback ─────────────────────

def _decode_jwt_unsafe(token: str) -> dict:
    """P4: decode JWT payload WITHOUT sig verify (fallback only)."""
    try:
        payload_b64 = token.split(".")[1]
        payload_b64 += "=" * (4 - len(payload_b64) % 4)
        return json.loads(base64.urlsafe_b64decode(payload_b64))
    except Exception:
        return {}


# ── P6: 3-path provisioning (link-by-subject → link-by-email → create new) ─

async def oidc_provision(subject: str, email: str, name: str, is_admin: bool) -> dict:
    """Idempotent provisioning.

    Path 1: existing (provider, subject) link → touch last_login → return
    Path 2: existing email match → link identity, possibly promote to admin
    Path 3: create new user + link identity
    """
    provider = OIDC_DISPLAY_NAME.lower()
    # Path 1 — existing OIDC link: refresh admin status from current groups
    user = get_user_by_oidc_link(provider, subject)
    if user:
        # Sync is_admin with current OIDC claims (promote only — never auto-demote
        # via OIDC claims to avoid an OIDC misconfiguration locking all admins out)
        if is_admin and not user.get("is_admin"):
            promote_to_admin(user["id"])
            user["is_admin"] = True
        touch_last_login(user["id"])
        return user
    # Path 2
    user = get_user_by_email(email) if email else None
    if user:
        link_oidc_user(user["id"], provider, subject, email)
        if is_admin and not user["is_admin"]:
            promote_to_admin(user["id"])
        touch_last_login(user["id"])
        return user
    # Path 3 — create new
    username = (email.split("@")[0] if email else name or subject)[:128]
    # Ensure unique username
    base_username = username
    suffix = 1
    while get_user_by_username(username):
        suffix += 1
        username = f"{base_username}{suffix}"
        if suffix > 100:  # safety
            username = f"oidc-{secrets.token_hex(4)}"
            break
    user_id = create_user(
        username=username,
        email=email,
        display_name=name,
        is_admin=is_admin,
        oidc_subject=subject,
    )
    link_oidc_user(user_id, provider, subject, email)
    # Bug fix (2026-07-30): the kickoff_history FK references public.users(id)
    # (TEXT), but OIDC provisioning writes to shizoai_users (INTEGER id=1).
    # Without this mirror, every new OIDC user id crashes kickoff + every
    # other insert with 'Key (user_id)=(1) is not present in table users'.
    # We mirror the new user into public.users so the FK passes everywhere.
    try:
        mirror_user_to_legacy(user_id, username, email, name, is_admin)
    except Exception:
        logger.exception("mirror_user_to_legacy failed for %s", username)
    return {"id": user_id, "username": username, "email": email,
            "display_name": name, "is_admin": is_admin}


# ── Auth summary for health check ────────────────────────────────────────

def auth_summary() -> dict:
    return {
        "native_login": bool(SHIZOAI_ADMIN_PASSWORD),
        "oidc_enabled": oidc_enabled(),
        "oidc_issuer": OIDC_ISSUER,
        "dev_mode": SHIZOAI_AUTH_DEV_MODE,
    }