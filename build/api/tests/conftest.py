"""
Pytest Configuration & Shared Fixtures (Phase 13, 2026-07-06)
==============================================================
Phase 13: Integration tests for the shizoai API.

Strategy:
- `app` is loaded once per test session
- DB is a separate test DB (shizoai_test) — auto-migrated on first use
- `client` is an httpx.AsyncClient bound to the ASGI app
- `auth_headers` provides a Bearer token for a test admin user

Reference: Phase 10-12 routers in app/api/.
"""
from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

# Add build/api to path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

# Use a separate test database
os.environ.setdefault("DATABASE_URL", "postgresql://shizoai:***@shizoai-db:5432/shizoai_test")
os.environ.setdefault("SHIZOAI_TEST_MODE", "1")

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy import text as _sa_text

# Import the FastAPI app lazily so we can override the DB URL
# before sqlalchemy creates the engine
from main import app as _app
from app.core import auth as core_auth
from app.db.database import get_db_connection, run_migrations


@pytest_asyncio.fixture(scope="session")
def event_loop():
    """Single event loop for the whole test session."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="session", autouse=True)
async def _setup_test_db():
    """Run migrations + seed test user once per session."""
    run_migrations()
    # Create test admin user
    with get_db_connection() as conn:
        conn.execute(_sa_text("""
            INSERT INTO users (id, username, password_hash, is_admin, is_active, created_at)
            VALUES ('test-admin-001', 'admin', :ph, true, true, CURRENT_TIMESTAMP)
            ON CONFLICT (username) DO UPDATE SET password_hash = EXCLUDED.password_hash
        """), {"ph": core_auth.hash_password("test-pass-12345")})
        # Create a non-admin test user
        conn.execute(_sa_text("""
            INSERT INTO users (id, username, password_hash, is_admin, is_active, created_at)
            VALUES ('test-user-001', 'alice', :ph, false, true, CURRENT_TIMESTAMP)
            ON CONFLICT (username) DO UPDATE SET password_hash = EXCLUDED.password_hash
        """), {"ph": core_auth.hash_password("test-pass-12345")})
        conn.commit()
    yield


@pytest_asyncio.fixture
async def client():
    """Async HTTPX client bound to the FastAPI ASGI app."""
    transport = ASGITransport(app=_app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


@pytest_asyncio.fixture
async def admin_token():
    """JWT for the test admin user (created by _setup_test_db)."""
    return core_auth.mint_token("test-admin-001", username="admin", is_admin=True)


@pytest_asyncio.fixture
async def user_token():
    """JWT for the test non-admin user."""
    return core_auth.mint_token("test-user-001", username="alice", is_admin=False)


@pytest.fixture
def admin_headers(admin_token):
    return {"Authorization": f"Bearer {admin_token}"}


@pytest.fixture
def user_headers(user_token):
    return {"Authorization": f"Bearer {user_token}"}


@pytest.fixture
def cleanup_crews():
    """Track crew IDs created during a test, delete them after."""
    ids = []
    yield ids
    from app.crud.entities import delete_crew
    for cid in ids:
        try:
            delete_crew(cid)
        except Exception:
            pass


@pytest.fixture
def cleanup_agents():
    """Track agent IDs created during a test, delete them after."""
    ids = []
    yield ids
    from app.crud.entities import delete_agent
    for aid in ids:
        try:
            delete_agent(aid)
        except Exception:
            pass