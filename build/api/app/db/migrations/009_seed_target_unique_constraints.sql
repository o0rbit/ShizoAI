-- Migration 009: Add unique constraints + fix boolean columns for seed (2026-07-17)
--
-- Background: auto_seed.py uses INSERT ... ON CONFLICT (name) DO UPDATE
-- on crews/agents/knowledge. The original 001_initial_schema.sql omitted
-- UNIQUE constraints on these tables. After fresh-DB provisioning, every
-- seed run failed with:
--   "there is no unique or exclusion constraint matching the ON CONFLICT
--    specification"
--
-- Additionally, agents.verbose / allow_delegation / cache were declared
-- BOOLEAN but auto_seed.py inserts integer 2 (likely from JSON-config
-- mapping). Cast columns to boolean to accept both forms.
--
-- Date: 2026-07-17

ALTER TABLE crews ADD CONSTRAINT crews_name_unique UNIQUE (name);
ALTER TABLE knowledge ADD CONSTRAINT knowledge_name_unique UNIQUE (name);
ALTER TABLE agents ADD CONSTRAINT agents_crew_name_unique UNIQUE (crew_id, name);

ALTER TABLE agents ALTER COLUMN "verbose" TYPE boolean USING "verbose"::boolean;
ALTER TABLE agents ALTER COLUMN "allow_delegation" TYPE boolean USING "allow_delegation"::boolean;
ALTER TABLE agents ALTER COLUMN "cache" TYPE boolean USING "cache"::boolean;
