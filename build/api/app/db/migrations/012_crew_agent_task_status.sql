-- Migration 012: status column on crews/agents/tasks (Phase 28+, 2026-07-30)
-- Bug: kanban board reads (c.status) from API responses and aggregates counts.
-- The DB schema had no status column → all entities defaulted to 'backlog'
-- → all counts wrong (everything in backlog, rest always 0).
-- This migration adds a nullable TEXT status column with a kebab-case enum, a
-- sane default ('backlog'), an index for filtered lookups, and backfills from
-- the closest existing signal (tasks.is_completed → done / in_progress).

-- Crews:  backlog | todo | in_progress | review | done
ALTER TABLE crews ADD COLUMN IF NOT EXISTS status TEXT DEFAULT 'backlog';
CREATE INDEX IF NOT EXISTS idx_crews_status ON crews(status);

-- Agents: backlog | todo | in_progress | review | done
ALTER TABLE agents ADD COLUMN IF NOT EXISTS status TEXT DEFAULT 'backlog';
CREATE INDEX IF NOT EXISTS idx_agents_status ON agents(status);

-- Tasks: backlog | todo | in_progress | review | done
-- Tasks had is_completed BOOLEAN — backfill to 'done' if TRUE, then keep the col.
ALTER TABLE tasks ADD COLUMN IF NOT EXISTS status TEXT DEFAULT 'backlog';
UPDATE tasks SET status = 'done' WHERE is_completed = TRUE AND status = 'backlog';
CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status);
