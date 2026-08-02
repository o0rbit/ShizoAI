-- Migration 003: Create crew_templates table for export/import functionality
-- Templates store serialized crew configurations (crew + agents + tasks + tools + knowledge)

CREATE TABLE IF NOT EXISTS schema_migrations (
    version INTEGER PRIMARY KEY,
    applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS crew_templates (
    id              SERIAL PRIMARY KEY,
    name            TEXT NOT NULL,
    description     TEXT,
    crew_data       JSONB NOT NULL,          -- full serialized crew + agents + tasks + tool_ids + knowledge_ids
    source_crew_id  INTEGER,                 -- original crew id if exported from live crew
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_used_at    TIMESTAMP,               -- when imported / last used
    is_builtin      BOOLEAN DEFAULT FALSE,  -- pre-loaded docker templates
    is_active       BOOLEAN DEFAULT TRUE,
    UNIQUE(name)
);

-- Index for fast listing
CREATE INDEX IF NOT EXISTS idx_templates_active ON crew_templates(is_active);
CREATE INDEX IF NOT EXISTS idx_templates_builtin ON crew_templates(is_builtin);

INSERT INTO schema_migrations (version) VALUES (3)
ON CONFLICT (version) DO NOTHING;
