"""
OAuth Token Store for ShizoAI Studio.

Persists OAuth tokens (access_token, refresh_token, expiry) in a JSON file
inside the ShizoAI config directory. Thread-safe via file-locking.

Storage location:
    /ShizoAI-Studio/workspace/user0/o0rb.code/addons/agent/shizoai-react/assets/oauth_tokens.json

Schema:
{
    "providers": {
        "openai": {
            "access_token": "...",
            "refresh_token": "...",
            "expires_at": "2026-06-08T13:00:00Z",
            "token_type": "Bearer",
            "saved_at": "2026-06-08T12:00:00Z",
            "client_id": "hermes-cli"
        }
    }
}
"""

from __future__ import annotations

import fcntl
import json
import os
import time
from pathlib import Path
from datetime import datetime, timezone
from typing import Any, Dict, Optional


TOKEN_STORE_PATH = Path(
    os.environ.get("SHIZOAI_OAUTH_STORE_PATH", "/tmp/shizoai-oauth/oauth_tokens.json")
)


def _load_store() -> Dict[str, Any]:
    """Load the entire token store from disk."""
    if TOKEN_STORE_PATH.exists():
        try:
            return json.loads(TOKEN_STORE_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"providers": {}}


def _save_store(store: Dict[str, Any]) -> None:
    """Write the token store to disk atomically (write → rename)."""
    TOKEN_STORE_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = TOKEN_STORE_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(store, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(str(tmp), str(TOKEN_STORE_PATH))


def _with_file_lock(write: bool = True):
    """Context manager for an advisory lock on the token store file."""

    class _Lock:
        def __init__(self, write: bool):
            self.write = write
            self.fd = None

        def __enter__(self):
            TOKEN_STORE_PATH.parent.mkdir(parents=True, exist_ok=True)
            # Ensure file exists before locking
            if not TOKEN_STORE_PATH.exists():
                _save_store({"providers": {}})
            self.fd = os.open(str(TOKEN_STORE_PATH), os.O_RDWR | os.O_CREAT)
            if self.write:
                fcntl.flock(self.fd, fcntl.LOCK_EX)
            else:
                fcntl.flock(self.fd, fcntl.LOCK_SH)
            return self

        def __exit__(self, *exc):
            try:
                if self.fd is not None:
                    fcntl.flock(self.fd, fcntl.LOCK_UN)
                    os.close(self.fd)
            except Exception:
                pass

    return _Lock(write)


# ──────────────────────────────────────────────────────────────────────────────
# Public API
# ──────────────────────────────────────────────────────────────────────────────

def save_token(
    provider_id: str,
    access_token: str,
    refresh_token: str = "",
    expires_in: int = 0,
    token_type: str = "Bearer",
    client_id: str = "",
) -> None:
    """Persist an OAuth token for a provider."""
    now = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    expires_at = ""
    if expires_in > 0:
        expires_ts = time.time() + expires_in
        expires_at = datetime.fromtimestamp(expires_ts, tz=timezone.utc).isoformat().replace("+00:00", "Z")

    with _with_file_lock(write=True):
        store = _load_store()
        store.setdefault("providers", {})[provider_id] = {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "expires_in": expires_in,
            "expires_at": expires_at,
            "token_type": token_type,
            "client_id": client_id,
            "saved_at": now,
        }
        _save_store(store)


def get_token(provider_id: str) -> Optional[Dict[str, Any]]:
    """Load a stored token for a provider. Returns None if not found."""
    with _with_file_lock(write=False):
        store = _load_store()
        return (store.get("providers") or {}).get(provider_id)


def clear_token(provider_id: str) -> bool:
    """Remove a stored token. Returns True if one was removed."""
    with _with_file_lock(write=True):
        try:
            store = _load_store()
            if provider_id in (store.get("providers") or {}):
                del store["providers"][provider_id]
                _save_store(store)
                return True
        except Exception:
            pass
    return False


def is_token_valid(provider_id: str, margin_seconds: int = 300) -> bool:
    """Check if a stored token exists and is not expired (with margin)."""
    token = get_token(provider_id)
    if not token or not token.get("access_token"):
        return False
    expires_at = token.get("expires_at", "")
    if not expires_at:
        # No expiry info — assume valid (user can manually disconnect)
        return True
    try:
        from datetime import datetime as _dt
        exp = _dt.fromisoformat(expires_at.replace("Z", "+00:00"))
        return (exp.timestamp() - time.time()) > margin_seconds
    except Exception:
        return True  # Can't parse — assume valid


def get_access_token(provider_id: str) -> str:
    """Return the raw access token string, or empty string if not available."""
    token = get_token(provider_id)
    return (token or {}).get("access_token", "")


def list_stored_providers() -> Dict[str, Dict[str, Any]]:
    """Return all stored provider tokens."""
    with _with_file_lock(write=False):
        return dict(_load_store().get("providers", {}))
