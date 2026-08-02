-- Migration 007: Add user_id + env_var_name to env_var_usage (2026-07-17)
--
-- Required by Bug-D fix: env_store.execute_action() and env_store._audit()
-- now accept a `user_id` (TEXT — users.id is TEXT per Migration 001) and
-- `env_var_name` parameter so the /api/env REST router can audit WHO triggered
-- each read/write and WHICH env var (by name) was touched, not just by id.
--
-- Without these columns, every audit-log write fails with
-- "column user_id of relation env_var_usage does not exist", so /api/env/{name}
-- silently drops audit events (env_store._audit already swallows the exception
-- in its fallback path, which masked the original bug).
--
-- Adds:
--   1) env_var_usage.user_id TEXT (FK -> users.id, nullable)
--      Nullable because system/seed scripts may not have a user_id.
--   2) env_var_usage.env_var_name TEXT (denormalised name for fast query)
--   3) env_vars.created_by TEXT (FK -> users.id, nullable)
--      Needed by env.py delete_override (admin check) — was a phantom column
--      referenced by the Bug-D auth-fix but never actually created.
--   4) idx_env_var_usage_user_id for fast per-user audit queries
--   5) idx_env_var_usage_env_var_name for env-var-name lookups
--
-- Idempotent: every ALTER/CREATE uses IF [NOT] EXISTS so re-running is a
-- no-op (matches migration 005/006 pattern).
--
-- Date: 2026-07-17

-- ───────────────────────────────────────────────────────────────────────
-- 1) env_var_usage.user_id (Bug-D auth-fix)
-- ───────────────────────────────────────────────────────────────────────
ALTER TABLE env_var_usage ADD COLUMN IF NOT EXISTS user_id TEXT;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.table_constraints
        WHERE table_name = 'env_var_usage'
          AND constraint_name = 'env_var_usage_user_id_fkey'
    ) THEN
        ALTER TABLE env_var_usage
            ADD CONSTRAINT env_var_usage_user_id_fkey
            FOREIGN KEY (user_id) REFERENCES users(id)
            ON DELETE SET NULL;
    END IF;
END$$;

CREATE INDEX IF NOT EXISTS idx_env_var_usage_user_id
    ON env_var_usage(user_id)
    WHERE user_id IS NOT NULL;

-- ───────────────────────────────────────────────────────────────────────
-- 2) env_var_usage.env_var_name (denormalised name for fast lookup)
-- ───────────────────────────────────────────────────────────────────────
ALTER TABLE env_var_usage ADD COLUMN IF NOT EXISTS env_var_name TEXT;

CREATE INDEX IF NOT EXISTS idx_env_var_usage_env_var_name
    ON env_var_usage(env_var_name)
    WHERE env_var_name IS NOT NULL;

-- ───────────────────────────────────────────────────────────────────────
-- 3) env_vars.created_by (Bug-D admin-override check in env.py)
-- ───────────────────────────────────────────────────────────────────────
ALTER TABLE env_vars ADD COLUMN IF NOT EXISTS created_by TEXT;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.table_constraints
        WHERE table_name = 'env_vars'
          AND constraint_name = 'env_vars_created_by_fkey'
    ) THEN
        ALTER TABLE env_vars
            ADD CONSTRAINT env_vars_created_by_fkey
            FOREIGN KEY (created_by) REFERENCES users(id)
            ON DELETE SET NULL;
    END IF;
END$$;

CREATE INDEX IF NOT EXISTS idx_env_vars_created_by
    ON env_vars(created_by)
    WHERE created_by IS NOT NULL;
