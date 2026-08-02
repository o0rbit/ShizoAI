"""
ShizoAI Environment Crypto — Fernet key handling.

The Fernet key encrypts env_var values at rest. It is generated once
on first use and persisted in a file inside the studio volume.

- Key file: $SHIZOAI_DATA_DIR/env_fernet_key  (default: /ShizoAI-Studio/.env_fernet_key)
- 32-byte URL-safe-base64 key
- Per-container: same key needed for decrypt across UI/API containers
  -> we mount the key file in BOTH containers via the same shared volume.

Ported from OLD shizoai (build/shared/env_crypto.py) — Phase 9 rebuild.
Streamlit-free; no DB; no UI dependencies.
"""
from __future__ import annotations

import base64
import os
from pathlib import Path
from threading import Lock

from cryptography.fernet import Fernet, InvalidToken

# Default location in the container; override with env var.
# Bug #85: default key path must be writable by the non-root `shizoai` user.
# /ShizoAI-Studio is root-owned in the container so falls back to $HOME/.env_fernet_key.
_DEFAULT_KEY_PATH = os.environ.get("SHIZOAI_FERNET_KEY_PATH") or os.path.join(
    os.environ.get("HOME", "/tmp"), ".env_fernet_key"
)
_KEY_PATH = Path(_DEFAULT_KEY_PATH)

_lock = Lock()
_fernet: Fernet | None = None


def _generate_key() -> bytes:
    """Generate a fresh Fernet key (32-byte url-safe-base64)."""
    return Fernet.generate_key()


def _persist_key(key_bytes: bytes) -> None:
    """Write key to disk with restrictive permissions (0600)."""
    _KEY_PATH.parent.mkdir(parents=True, exist_ok=True)
    _KEY_PATH.write_bytes(key_bytes)
    try:
        os.chmod(_KEY_PATH, 0o600)
    except Exception:
        # Non-POSIX filesystem (some volumes) — best effort
        pass


def _load_key() -> bytes | None:
    if _KEY_PATH.exists():
        try:
            return _KEY_PATH.read_bytes().strip()
        except Exception:
            return None
    return None


def get_fernet() -> Fernet:
    """Return a singleton Fernet instance, generating+persisting a key on first use."""
    global _fernet
    with _lock:
        if _fernet is not None:
            return _fernet
        key = _load_key()
        if key is None:
            key = _generate_key()
            _persist_key(key)
        try:
            _fernet = Fernet(key)
        except Exception:
            # Corrupted key file — regenerate.
            key = _generate_key()
            _persist_key(key)
            _fernet = Fernet(key)
        return _fernet


def encrypt_value(plaintext: str) -> bytes:
    """Encrypt a string and return ciphertext bytes (Fernet token)."""
    if plaintext is None:
        raise ValueError("plaintext is None")
    return get_fernet().encrypt(plaintext.encode("utf-8"))


def decrypt_value(ciphertext) -> str:
    """Decrypt Fernet ciphertext back to string. Raises on bad token.

    Accepts bytes or str (str is common when ciphertext was read from a
    text-typed DB column — SQLAlchemy gives us `str` even when the column
    was originally bytes). We coerce to bytes here so Fernet gets what it
    expects.
    """
    if ciphertext is None or ciphertext == "":
        raise ValueError("ciphertext is empty")
    # Coerce str / memoryview / bytearray -> bytes so Fernet gets what it
    # expects. SQLAlchemy + psycopg2 returns `memoryview` for BYTEA columns,
    # which Fernet rejects with "token must be bytes or str".
    if isinstance(ciphertext, str):
        ciphertext = ciphertext.encode("utf-8")
    elif isinstance(ciphertext, (memoryview, bytearray)):
        ciphertext = bytes(ciphertext)
    return get_fernet().decrypt(ciphertext).decode("utf-8")


def key_path() -> str:
    """For diagnostics / UI display."""
    return str(_KEY_PATH)


def key_exists() -> bool:
    return _KEY_PATH.exists()
