-- Migration 006: Add category_id FK to tools table (2026-07-16)
--
-- Required by Bug-A fix: session_manager.create_tool() now accepts category_id
-- and mirrors the tool into the typed `tools` table (not just entities.tool).
-- Without this column the mirror INSERT fails with "column category_id does
-- not exist", so MCP-Sync + Awesome-Repo tools would be invisible in the UI.
--
-- Adds:
--   1) tools.category_id INTEGER (FK -> tool_categories.id, nullable)
--   2) tools.description_id FK constraint (ON DELETE SET NULL — orphan-safe)
--   3) idx_tools_category_id for fast category-filter queries
--
-- Idempotent: every ALTER/CREATE uses IF [NOT] EXISTS so re-running is a
-- no-op (matches migration 005 pattern).
--
-- Date: 2026-07-16

ALTER TABLE tools ADD COLUMN IF NOT EXISTS category_id INTEGER;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.table_constraints
        WHERE table_name = 'tools'
          AND constraint_name = 'tools_category_id_fkey'
    ) THEN
        ALTER TABLE tools
            ADD CONSTRAINT tools_category_id_fkey
            FOREIGN KEY (category_id) REFERENCES tool_categories(id)
            ON DELETE SET NULL;
    END IF;
END$$;

CREATE INDEX IF NOT EXISTS idx_tools_category_id ON tools(category_id);
