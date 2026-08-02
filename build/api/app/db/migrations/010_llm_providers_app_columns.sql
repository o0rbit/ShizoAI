-- Migration 010: extend llm_providers with app-required columns
-- (2026-07-17 Bug J: llm_providers.py expects provider_type/api_key_ref/
-- model/parameters/is_default but schema had display_name/api_key_encrypted/
-- default_model.)
--
-- Keep display_name/api_key_encrypted for backwards compat; add the columns
-- the app code actually uses.

ALTER TABLE llm_providers ADD COLUMN IF NOT EXISTS provider_type TEXT;
ALTER TABLE llm_providers ADD COLUMN IF NOT EXISTS api_key_ref TEXT;
ALTER TABLE llm_providers ADD COLUMN IF NOT EXISTS model TEXT;
ALTER TABLE llm_providers ADD COLUMN IF NOT EXISTS parameters JSONB DEFAULT '{}'::jsonb;
ALTER TABLE llm_providers ADD COLUMN IF NOT EXISTS is_default BOOLEAN DEFAULT FALSE;

-- Backfill model from default_model for legacy rows
UPDATE llm_providers SET model = default_model WHERE model IS NULL AND default_model IS NOT NULL;

-- Backfill provider_type from name if missing
UPDATE llm_providers SET provider_type = name WHERE provider_type IS NULL;
