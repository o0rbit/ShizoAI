-- Migration 004: Add missing columns referenced by API code
-- Fixes:
--   * env_vars: env_store.list_env_vars() queries category, allowed_actions, enabled, last_used_at
--   * template_categories: categories.py queries category_type
--   * users: users.py queries is_admin (legacy schema check)
-- Date: 2026-07-10

-- env_vars: add metadata columns expected by env_store.list_env_vars
ALTER TABLE env_vars ADD COLUMN IF NOT EXISTS category TEXT;
ALTER TABLE env_vars ADD COLUMN IF NOT EXISTS allowed_actions JSONB DEFAULT '[]'::jsonb;
ALTER TABLE env_vars ADD COLUMN IF NOT EXISTS enabled BOOLEAN DEFAULT TRUE;
ALTER TABLE env_vars ADD COLUMN IF NOT EXISTS last_used_at TIMESTAMP;

-- template_categories: add category_type discriminator (template vs tool)
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_name='template_categories' AND column_name='category_type'
    ) THEN
        ALTER TABLE template_categories ADD COLUMN category_type TEXT DEFAULT 'template';
    END IF;
END$$;

-- users: add is_admin column (deprecated — prefer shizoai_users for auth, but legacy API checks users.is_admin)
ALTER TABLE users ADD COLUMN IF NOT EXISTS is_admin BOOLEAN DEFAULT FALSE;

-- Backfill legacy auth data only when that optional table exists. Fresh
-- BetterAuth installs use `users` directly and never create shizoai_users.
DO $$
BEGIN
    IF to_regclass('public.shizoai_users') IS NOT NULL THEN
        UPDATE users u
        SET is_admin = TRUE
        FROM shizoai_users su
        WHERE u.username = su.username AND su.is_admin = TRUE;
    END IF;
END$$;

-- Index for the new category_type column (improves category queries)
CREATE INDEX IF NOT EXISTS idx_template_categories_type ON template_categories(category_type);