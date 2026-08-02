"""
REST API Integration Tests (Phase 13, 2026-07-06)
===================================================
Test the Phase 10-11 REST routers end-to-end.

Covers:
- /api/auth/login
- /api/crews, /api/agents, /api/tasks, /api/tools, /api/knowledge
- /api/kickoffs (start/stop)
- /api/monitoring/health
- /api/env, /api/llm_providers

These tests use httpx + the ASGI app (no live server needed).
"""
from __future__ import annotations

import pytest
import pytest_asyncio


pytestmark = pytest.mark.asyncio


# ──────────────────────────────────────────────────────────
# Auth
# ──────────────────────────────────────────────────────────

class TestAuth:
    async def test_login_success(self, client):
        r = await client.post("/api/auth/login", json={
            "username": "admin",
            "password": "test-pass-12345",
        })
        assert r.status_code == 200
        body = r.json()
        assert "token" in body

    async def test_login_wrong_password(self, client):
        r = await client.post("/api/auth/login", json={
            "username": "admin",
            "password": "wrong",
        })
        assert r.status_code == 401

    async def test_login_rate_limited(self, client):
        # 5 wrong attempts, 6th should be rate-limited
        for i in range(6):
            r = await client.post("/api/auth/login", json={
                "username": "admin", "password": "x",
            })
        # Last call should be 429 (rate limit)
        assert r.status_code == 429

    async def test_me_without_auth(self, client):
        r = await client.get("/api/auth/me")
        assert r.status_code == 401

    async def test_me_with_auth(self, client, admin_headers):
        r = await client.get("/api/auth/me", headers=admin_headers)
        assert r.status_code == 200
        body = r.json()
        assert body["username"] == "admin"
        assert body["is_admin"] is True


# ──────────────────────────────────────────────────────────
# Crews
# ──────────────────────────────────────────────────────────

class TestCrews:
    async def test_list_crews_empty(self, client, admin_headers):
        r = await client.get("/api/crews", headers=admin_headers)
        assert r.status_code == 200
        assert isinstance(r.json(), list)

    async def test_create_and_get_crew(self, client, admin_headers, cleanup_crews):
        # Create
        r = await client.post(
            "/api/crews",
            headers=admin_headers,
            json={"name": "Test Crew API", "goal": "Test it", "process": "sequential"},
        )
        assert r.status_code == 201, r.text
        crew = r.json()
        cleanup_crews.append(crew["id"])
        assert crew["name"] == "Test Crew API"

        # Get
        r = await client.get(f"/api/crews/{crew['id']}", headers=admin_headers)
        assert r.status_code == 200
        assert r.json()["name"] == "Test Crew API"

    async def test_update_crew(self, client, admin_headers, cleanup_crews):
        r = await client.post(
            "/api/crews", headers=admin_headers,
            json={"name": "Update Test", "process": "sequential"},
        )
        crew = r.json()
        cleanup_crews.append(crew["id"])

        r = await client.patch(
            f"/api/crews/{crew['id']}", headers=admin_headers,
            json={"name": "Updated Name", "process": "hierarchical"},
        )
        assert r.status_code == 200
        assert r.json()["name"] == "Updated Name"

    async def test_delete_crew(self, client, admin_headers, cleanup_crews):
        r = await client.post(
            "/api/crews", headers=admin_headers,
            json={"name": "Delete Test", "process": "sequential"},
        )
        crew = r.json()
        cid = crew["id"]

        r = await client.delete(f"/api/crews/{cid}", headers=admin_headers)
        assert r.status_code == 200

        r = await client.get(f"/api/crews/{cid}", headers=admin_headers)
        assert r.status_code == 404

    async def test_list_unauth(self, client):
        r = await client.get("/api/crews")
        assert r.status_code == 401


# ──────────────────────────────────────────────────────────
# Agents
# ──────────────────────────────────────────────────────────

class TestAgents:
    async def test_create_agent(self, client, admin_headers, cleanup_agents):
        r = await client.post(
            "/api/agents", headers=admin_headers,
            json={
                "name": "Researcher",
                "role": "Senior Research Analyst",
                "goal": "Find accurate information",
                "backstory": "PhD in research methodology",
            },
        )
        assert r.status_code == 201, r.text
        agent = r.json()
        cleanup_agents.append(agent["id"])
        assert agent["role"] == "Senior Research Analyst"

    async def test_get_nonexistent(self, client, admin_headers):
        r = await client.get("/api/agents/nonexistent-id", headers=admin_headers)
        assert r.status_code == 404


# ──────────────────────────────────────────────────────────
# Monitoring
# ──────────────────────────────────────────────────────────

class TestMonitoring:
    async def test_detailed_health(self, client, admin_headers):
        r = await client.get("/api/monitoring/health/detailed", headers=admin_headers)
        assert r.status_code == 200
        body = r.json()
        assert "status" in body
        assert "components" in body
        assert "database" in body["components"]

    async def test_usage_summary(self, client, admin_headers):
        r = await client.get(
            "/api/monitoring/usage/summary?days=7", headers=admin_headers
        )
        assert r.status_code == 200
        body = r.json()
        assert "total_tokens" in body
        assert "total_cost_usd" in body
        assert "by_provider" in body


# ──────────────────────────────────────────────────────────
# Env
# ──────────────────────────────────────────────────────────

class TestEnv:
    async def test_list_env_vars(self, client, admin_headers):
        r = await client.get("/api/env", headers=admin_headers)
        assert r.status_code == 200
        assert isinstance(r.json(), list)

    async def test_set_and_get_env_var(self, client, admin_headers):
        # Set
        r = await client.post(
            "/api/env", headers=admin_headers,
            json={
                "name": "TEST_VAR_PHASE13",
                "value": "secret-value",
                "is_secret": True,
                "description": "Phase 13 test",
            },
        )
        assert r.status_code == 201, r.text
        env_var = r.json()

        try:
            # Get
            r = await client.get(
                f"/api/env/{env_var['name']}", headers=admin_headers
            )
            assert r.status_code == 200
            assert r.json()["name"] == "TEST_VAR_PHASE13"
        finally:
            # Delete
            r = await client.delete(
                f"/api/env/{env_var['name']}", headers=admin_headers
            )
            assert r.status_code == 200


# ──────────────────────────────────────────────────────────
# LLM Providers
# ──────────────────────────────────────────────────────────

class TestLLMProviders:
    async def test_list_providers(self, client, admin_headers):
        r = await client.get("/api/llm_providers", headers=admin_headers)
        assert r.status_code == 200
        assert isinstance(r.json(), list)

    async def test_create_provider_invalid(self, client, admin_headers):
        # Missing required fields
        r = await client.post(
            "/api/llm_providers", headers=admin_headers,
            json={"name": "Incomplete"},
        )
        # Should fail validation (missing provider_type, model)
        assert r.status_code == 422


# ──────────────────────────────────────────────────────────
# Health (no auth)
# ──────────────────────────────────────────────────────────

class TestPublicHealth:
    async def test_health_live(self, client):
        r = await client.get("/health/live")
        assert r.status_code == 200
        body = r.json()
        assert body["status"] == "alive"

    async def test_health_ready(self, client):
        r = await client.get("/health/ready")
        assert r.status_code in (200, 503)
        body = r.json()
        assert "status" in body

    async def test_openapi_docs(self, client):
        r = await client.get("/openapi.json")
        assert r.status_code == 200
        spec = r.json()
        assert spec["info"]["title"] == "o0rb ShizoAI Gateway"
        # Verify Phase 10-11 tags are present
        tag_names = {t["name"] for t in spec.get("tags", [])}
        for expected in ["crews", "agents", "tasks", "kickoffs", "tools",
                        "knowledge", "llm_providers", "env", "oauth",
                        "schedules", "monitoring", "templates", "users",
                        "human-input", "results"]:
            assert expected in tag_names, f"Missing tag: {expected}"