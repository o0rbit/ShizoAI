-- 004_create_mums_audit_chain_and_schedule.sql
-- v0.3-megalodon-45-gold (2026-07-26): create the two tables the importer
-- and reporter try to write to. Previously these silently failed; the
-- importer fell back to log.warning and the bootstrap continued without
-- the audit chain or the schedules. This migration makes the writes real.
--
-- These tables are managed by shizoai addon `o0rb-shizoai` and exist
-- alongside entities / crews / crew_templates / agents / knowledge.

-- audit_chain: append-only, signed, immutable
CREATE TABLE IF NOT EXISTS audit_chain (
    chain_position   INTEGER PRIMARY KEY,
    entry_hash       TEXT NOT NULL,
    prev_hash        TEXT,
    action           TEXT NOT NULL,
    actor_id         TEXT NOT NULL,
    tool_name        TEXT NOT NULL,
    args_json        JSONB NOT NULL DEFAULT '{}'::jsonb,
    result           TEXT,
    signed_by        TEXT[] NOT NULL DEFAULT ARRAY[]::TEXT[],
    created_at       TIMESTAMP NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_audit_chain_action ON audit_chain(action);
CREATE INDEX IF NOT EXISTS idx_audit_chain_actor  ON audit_chain(actor_id);
CREATE INDEX IF NOT EXISTS idx_audit_chain_created ON audit_chain(created_at DESC);

-- schedule: cron jobs targeting o0rb-shizoai hermes skills (mums_*).
CREATE TABLE IF NOT EXISTS schedule (
    id               TEXT PRIMARY KEY,
    cron             TEXT NOT NULL,
    tz               TEXT NOT NULL DEFAULT 'Europe/Berlin',
    target_skill     TEXT NOT NULL,
    target_args      JSONB NOT NULL DEFAULT '{}'::jsonb,
    policy           TEXT NOT NULL DEFAULT 'market_hours',
    risk_mode        TEXT NOT NULL DEFAULT 'paper_only',
    enabled          BOOLEAN NOT NULL DEFAULT true,
    owner_crew       TEXT,
    owner_agent      TEXT,
    description      TEXT,
    created_at       TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at       TIMESTAMP NOT NULL DEFAULT NOW(),
    last_fired_at    TIMESTAMP,
    next_fire_at     TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_schedule_enabled  ON schedule(enabled);
CREATE INDEX IF NOT EXISTS idx_schedule_owner    ON schedule(owner_crew, owner_agent);
CREATE INDEX IF NOT EXISTS idx_schedule_nextfire ON schedule(next_fire_at)
    WHERE enabled = true;
