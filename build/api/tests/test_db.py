"""
Database Layer Tests (Phase 13, 2026-07-06)
============================================
Test the core DB infrastructure: connection, migrations, CRUD ops.

These are the lowest-level tests — they validate the Phase 9B DB layer.
"""
from __future__ import annotations

import pytest
from sqlalchemy import text

from app.db.database import get_db_connection, get_engine, run_migrations
from app.db.operations import save_entity, load_entities, get_entity, delete_entity, rnd_id
from app.crud.entities import create_crew, get_crew, list_crews, delete_crew


class TestDatabaseConnection:
    """Verify the DB connection is healthy."""

    def test_engine_creates(self):
        eng = get_engine()
        assert eng is not None

    def test_select_1(self):
        with get_db_connection() as conn:
            result = conn.execute(text("SELECT 1")).scalar()
        assert result == 1

    def test_all_required_tables_exist(self):
        required = {
            "users", "crews", "agents", "tasks", "tools", "knowledge",
            "kickoff_history", "crew_runs", "task_runs", "kickoff_feedback",
            "results", "human_input", "schedules", "llm_usage_events",
            "env_vars", "env_var_usage", "tool_categories", "crew_templates",
            "template_categories", "llm_providers", "oauth_tokens",
        }
        with get_db_connection() as conn:
            rows = conn.execute(text("""
                SELECT table_name FROM information_schema.tables
                WHERE table_schema = 'public'
            """)).scalars().all()
        existing = set(rows)
        missing = required - existing
        assert not missing, f"Missing tables: {missing}"


class TestEntityStore:
    """Test the generic entities table (Phase 9B operations.py)."""

    def test_save_and_load(self):
        eid = rnd_id()
        save_entity(
            entity_type="test",
            entity_id=eid,
            data={"foo": "bar", "n": 42},
        )
        try:
            ent = get_entity(entity_type="test", entity_id=eid)
            assert ent is not None
            assert ent["type"] == "test"
            assert ent["data"]["foo"] == "bar"
            assert ent["data"]["n"] == 42
        finally:
            delete_entity(entity_type="test", entity_id=eid)

    def test_list_by_type(self):
        ids = []
        try:
            for i in range(3):
                eid = rnd_id()
                save_entity(entity_type="list_test", entity_id=eid, data={"i": i})
                ids.append(eid)
            ents = load_entities(entity_type="list_test")
            assert len(ents) >= 3
        finally:
            for eid in ids:
                delete_entity(entity_type="list_test", entity_id=eid)


class TestCrewCRUD:
    """Test the crew CRUD module."""

    def test_create_and_get_crew(self, cleanup_crews):
        crew = create_crew(
            name="Test Crew",
            goal="Test the system",
            process="sequential",
            user_id="test-admin-001",
        )
        cleanup_crews.append(crew["id"])
        assert crew["name"] == "Test Crew"
        fetched = get_crew(crew_id=crew["id"])
        assert fetched is not None
        assert fetched["name"] == "Test Crew"
        assert fetched["goal"] == "Test the system"

    def test_list_crews(self, cleanup_crews):
        crew = create_crew(name="List Test", user_id="test-admin-001")
        cleanup_crews.append(crew["id"])
        crews = list_crews(user_id="test-admin-001")
        assert any(c["id"] == crew["id"] for c in crews)

    def test_delete_crew(self):
        crew = create_crew(name="To Delete", user_id="test-admin-001")
        cid = crew["id"]
        ok = delete_crew(crew_id=cid)
        assert ok
        assert get_crew(crew_id=cid) is None