-- Migration 013: Add usage_is_estimated + request_type + raw_json columns
-- Bug fix (2026-07-30): the shizoai crew kickoff flow now extracts token
-- usage from CrewAI's CrewOutput.token_usage (UsageMetrics). The
-- `_record_kickoff_usage()` helper writes a row to llm_usage_events
-- including usage_is_estimated and request_type columns. These were
-- declared in the original schema in earlier sessions but somehow got
-- lost on a DB reset / reinit; this migration makes the columns
-- permanent.

ALTER TABLE llm_usage_events
    ADD COLUMN IF NOT EXISTS usage_is_estimated boolean DEFAULT FALSE;

ALTER TABLE llm_usage_events
    ADD COLUMN IF NOT EXISTS request_type text DEFAULT 'kickoff';

ALTER TABLE llm_usage_events
    ADD COLUMN IF NOT EXISTS raw_json text;
