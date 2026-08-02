-- Migration 008: Backfill env_vars.created_by = 'system' (2026-07-17)
--
-- Required by Bug-D fix: env.py delete_override checks
--   if user.role != 'admin' AND target.created_by NOT IN (None, user.id)
-- Legacy env_vars rows have NULL created_by → admin override would
-- 403 on every existing var. Backfill to 'system' (the same synthetic
-- id used by session_manager for system-originated tools).
--
-- Idempotent: UPDATE … WHERE created_by IS NULL is safe to re-run.
--
-- Date: 2026-07-17

UPDATE env_vars
SET created_by = 'system'
WHERE created_by IS NULL;

-- Also backfill env_var_usage rows with user_id='system' so the new
-- /api/env/usage/log endpoint returns data for legacy audits.
UPDATE env_var_usage
SET user_id = 'system'
WHERE user_id IS NULL;
