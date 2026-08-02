-- Migration 005: Fix missing columns/tables referenced by API code
-- Fixes (2026-07-16):
--   * tool_categories.updated_at — required by mcphub_client.py:193 and
--     app/runtime/tool_categories.py:57 INSERT statements. Without this column,
--     the auto-seed fails for all 45 MCPHub categories with
--     "column \"updated_at\" of relation \"tool_categories\" does not exist",
--     blocking Default-CrewAI-Tools and MCP-Tool imports entirely.
--   * knowledge_categories table — referenced by knowledge.py:178 and
--     session_manager.py:141 via LEFT JOIN. Without it, /api/knowledge returns
--     500 ("relation \"knowledge_categories\" does not exist"). Mirrors
--     template_categories structure for consistency.
--   * knowledge.category_id FK — referenced by /api/knowledge upload/import
--     but missing from 001_initial_schema.sql's `knowledge` table definition.
--
-- Idempotent: every ALTER/CREATE uses IF [NOT] EXISTS so re-running on an
-- already-migrated DB is a no-op.
--
-- Date: 2026-07-16

-- ───────────────────────────────────────────────────────────────────────
-- 1) tool_categories: add updated_at column expected by mcphub_client.py
--    and app/runtime/tool_categories.py INSERT statements.
-- ───────────────────────────────────────────────────────────────────────
ALTER TABLE tool_categories ADD COLUMN IF NOT EXISTS updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP;

-- Backfill any existing NULLs (rows that pre-date this migration)
UPDATE tool_categories SET updated_at = created_at WHERE updated_at IS NULL;

-- ───────────────────────────────────────────────────────────────────────
-- 2) knowledge_categories: mirror template_categories structure so the
--    /api/knowledge list endpoint's LEFT JOIN works.
-- ───────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS knowledge_categories (
    id SERIAL PRIMARY KEY,
    name TEXT UNIQUE NOT NULL,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ───────────────────────────────────────────────────────────────────────
-- 3) knowledge.category_id: FK column referenced by import_knowledge.py
--    upload paths but missing from the original CREATE TABLE.
-- ───────────────────────────────────────────────────────────────────────
ALTER TABLE knowledge ADD COLUMN IF NOT EXISTS category_id INTEGER;

-- FK can only be added when knowledge_categories actually exists (it now does
-- from step 2 above). Wrap in DO block to be safe on re-runs.
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.table_constraints
        WHERE table_name = 'knowledge'
          AND constraint_name = 'knowledge_category_id_fkey'
    ) THEN
        ALTER TABLE knowledge
            ADD CONSTRAINT knowledge_category_id_fkey
            FOREIGN KEY (category_id) REFERENCES knowledge_categories(id)
            ON DELETE SET NULL;
    END IF;
END$$;

-- Index for the category filter queries
CREATE INDEX IF NOT EXISTS idx_knowledge_category ON knowledge(category_id);
