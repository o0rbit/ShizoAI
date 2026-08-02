-- Migration 001: Initial Schema (Phase 9, 2026-07-06)
-- Consolidates all tables from OLD shizoai (Streamlit) into a single
-- initial schema. Replaces the 3 migration files that were too scattered.

-- ════════════════════════════════════════════════════════════════════════
-- TRACKING
-- ════════════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS schema_migrations (
    version INTEGER PRIMARY KEY,
    applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ════════════════════════════════════════════════════════════════════════
-- GENERIC JSON ENTITY STORE
-- Single table that holds all entity types (crews, agents, tasks, tools,
-- knowledge, results, etc.) as JSON documents. Used for fast prototyping.
-- ════════════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS entities (
    id TEXT PRIMARY KEY,
    entity_type TEXT NOT NULL,
    data TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_entities_type ON entities(entity_type);

-- ════════════════════════════════════════════════════════════════════════
-- USERS (BetterAuth — already in NEW but consolidated here)
-- ════════════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    username TEXT UNIQUE NOT NULL,
    email TEXT UNIQUE,
    password_hash TEXT,
    display_name TEXT,
    role TEXT DEFAULT 'user',
    "is_active" BOOLEAN DEFAULT TRUE,
    last_login_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_users_username ON users(username);

-- ════════════════════════════════════════════════════════════════════════
-- AUTH PROVIDER LINKS (per-user OIDC identity links)
-- ════════════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS user_identities (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    provider TEXT NOT NULL,                -- "oidc", "native", "anthropic", "openai"
    provider_user_id TEXT NOT NULL,        -- "sub" claim from OIDC, etc.
    metadata JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (provider, provider_user_id)
);
CREATE INDEX IF NOT EXISTS idx_user_identities_user ON user_identities(user_id);

-- ════════════════════════════════════════════════════════════════════════
-- CREWS — top-level entity, owns agents + tasks
-- ════════════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS crews (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    goal TEXT,
    process TEXT DEFAULT 'sequential',    -- sequential | hierarchical
    max_rpm INTEGER DEFAULT 1000,
    "planning" BOOLEAN DEFAULT FALSE,
    manager_llm TEXT,
    agent_ids JSONB DEFAULT '[]',          -- [1, 2, 3]
    task_ids JSONB DEFAULT '[]',           -- [10, 11, 12]
    knowledge_source_ids JSONB DEFAULT '[]',
    category_id INTEGER,
    user_id TEXT REFERENCES users(id),
    "is_active" BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_crews_user ON crews(user_id);
CREATE INDEX IF NOT EXISTS idx_crews_active ON crews(is_active);

-- ════════════════════════════════════════════════════════════════════════
-- AGENTS — owned by crews (or standalone for templates)
-- ════════════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS agents (
    id SERIAL PRIMARY KEY,
    crew_id INTEGER REFERENCES crews(id) ON DELETE CASCADE,
    name TEXT,
    role TEXT,
    goal TEXT,
    backstory TEXT,
    tool_ids JSONB DEFAULT '[]',
    knowledge_source_ids JSONB DEFAULT '[]',
    llm_model TEXT,
    temperature REAL DEFAULT 0.7,
    max_iter INTEGER DEFAULT 25,
    "allow_delegation" BOOLEAN DEFAULT TRUE,
    "verbose" BOOLEAN DEFAULT FALSE,
    "cache" BOOLEAN DEFAULT TRUE,
    category_id INTEGER,
    user_id TEXT REFERENCES users(id),
    "is_active" BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_agents_crew ON agents(crew_id);
CREATE INDEX IF NOT EXISTS idx_agents_user ON agents(user_id);

-- ════════════════════════════════════════════════════════════════════════
-- TASKS — owned by crews
-- ════════════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS tasks (
    id SERIAL PRIMARY KEY,
    crew_id INTEGER REFERENCES crews(id) ON DELETE CASCADE,
    name TEXT,
    description TEXT,
    expected_output TEXT,
    agent_id INTEGER REFERENCES agents(id) ON DELETE SET NULL,
    context_from_async_tasks_ids JSONB DEFAULT '[]',
    context_from_sync_tasks_ids JSONB DEFAULT '[]',
    "async_execution" BOOLEAN DEFAULT FALSE,
    category_id INTEGER,
    user_id TEXT REFERENCES users(id),
    "is_completed" BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_tasks_crew ON tasks(crew_id);
CREATE INDEX IF NOT EXISTS idx_tasks_agent ON tasks(agent_id);

-- ════════════════════════════════════════════════════════════════════════
-- TOOLS — registered tool definitions (CrewAI BaseTool subclasses)
-- ════════════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS tools (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT,
    code TEXT,                             -- Python source for custom tools
    parameters JSONB DEFAULT '{}',
    category TEXT,
    user_id TEXT REFERENCES users(id),
    "is_active" BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(name, user_id)
);
CREATE INDEX IF NOT EXISTS idx_tools_user ON tools(user_id);
CREATE INDEX IF NOT EXISTS idx_tools_category ON tools(category);

-- ════════════════════════════════════════════════════════════════════════
-- TOOL CATEGORIES — UI organization (optional)
-- ════════════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS tool_categories (
    id SERIAL PRIMARY KEY,
    name TEXT UNIQUE NOT NULL,
    description TEXT,
    icon TEXT,
    sort_order INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ════════════════════════════════════════════════════════════════════════
-- KNOWLEDGE SOURCES — text/file corpora for RAG
-- ════════════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS knowledge (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT DEFAULT '',
    content TEXT,                          -- inline content
    source_type TEXT,                      -- text | file | url | directory
    source_path TEXT,
    metadata JSONB DEFAULT '{}',
    chunk_size INTEGER DEFAULT 1000,
    chunk_overlap INTEGER DEFAULT 200,
    user_id TEXT REFERENCES users(id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_knowledge_user ON knowledge(user_id);

-- ════════════════════════════════════════════════════════════════════════
-- KICKOFF HISTORY — one row per crew execution
-- ════════════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS kickoff_history (
    id SERIAL PRIMARY KEY,
    crew_id INTEGER REFERENCES crews(id) ON DELETE SET NULL,
    crew_name TEXT,
    user_id TEXT REFERENCES users(id),
    inputs JSONB DEFAULT '{}',
    status TEXT DEFAULT 'pending',         -- pending | running | completed | failed | stopped | paused
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    finished_at TIMESTAMP,
    duration_seconds REAL,
    error TEXT,
    output_summary TEXT,
    parent_kickoff_id INTEGER REFERENCES kickoff_history(id),
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_kickoff_crew ON kickoff_history(crew_id);
CREATE INDEX IF NOT EXISTS idx_kickoff_user ON kickoff_history(user_id);
CREATE INDEX IF NOT EXISTS idx_kickoff_status ON kickoff_history(status);

-- ════════════════════════════════════════════════════════════════════════
-- CREW RUNS — sub-execution context (one kickoff may have multiple)
-- ════════════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS crew_runs (
    id SERIAL PRIMARY KEY,
    kickoff_id INTEGER NOT NULL REFERENCES kickoff_history(id) ON DELETE CASCADE,
    agent_id INTEGER REFERENCES agents(id),
    task_id INTEGER REFERENCES tasks(id),
    status TEXT DEFAULT 'pending',
    started_at TIMESTAMP,
    finished_at TIMESTAMP,
    output TEXT,
    error TEXT,
    tokens_in INTEGER DEFAULT 0,
    tokens_out INTEGER DEFAULT 0,
    cost_usd REAL DEFAULT 0,
    metadata JSONB DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS idx_crew_runs_kickoff ON crew_runs(kickoff_id);

-- ════════════════════════════════════════════════════════════════════════
-- TASK RUNS — per-task execution log
-- ════════════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS task_runs (
    id SERIAL PRIMARY KEY,
    kickoff_id INTEGER NOT NULL REFERENCES kickoff_history(id) ON DELETE CASCADE,
    task_id INTEGER REFERENCES tasks(id),
    agent_id INTEGER REFERENCES agents(id),
    status TEXT DEFAULT 'pending',
    started_at TIMESTAMP,
    finished_at TIMESTAMP,
    output TEXT,
    error TEXT,
    tokens_in INTEGER DEFAULT 0,
    tokens_out INTEGER DEFAULT 0,
    cost_usd REAL DEFAULT 0,
    metadata JSONB DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS idx_task_runs_kickoff ON task_runs(kickoff_id);

-- ════════════════════════════════════════════════════════════════════════
-- KICKOFF FEEDBACK — human-in-the-loop for crew execution
-- ════════════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS kickoff_feedback (
    id SERIAL PRIMARY KEY,
    kickoff_id INTEGER NOT NULL REFERENCES kickoff_history(id) ON DELETE CASCADE,
    task_id INTEGER REFERENCES tasks(id),
    feedback TEXT NOT NULL,
    rating INTEGER,                         -- 1..5
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_kickoff_feedback_kickoff ON kickoff_feedback(kickoff_id);

-- ════════════════════════════════════════════════════════════════════════
-- RESULTS — completed crew outputs (UI display + history)
-- ════════════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS results (
    id SERIAL PRIMARY KEY,
    crew_id INTEGER REFERENCES crews(id) ON DELETE SET NULL,
    kickoff_id INTEGER REFERENCES kickoff_history(id) ON DELETE SET NULL,
    crew_name TEXT,
    user_id TEXT REFERENCES users(id),
    inputs JSONB DEFAULT '{}',
    result TEXT,
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_results_crew ON results(crew_id);
CREATE INDEX IF NOT EXISTS idx_results_kickoff ON results(kickoff_id);
CREATE INDEX IF NOT EXISTS idx_results_user ON results(user_id);

-- ════════════════════════════════════════════════════════════════════════
-- HUMAN INPUT — questions asked during execution
-- ════════════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS human_input (
    id SERIAL PRIMARY KEY,
    kickoff_id INTEGER NOT NULL REFERENCES kickoff_history(id) ON DELETE CASCADE,
    task_id INTEGER REFERENCES tasks(id),
    question TEXT NOT NULL,
    answer TEXT,
    status TEXT DEFAULT 'pending',         -- pending | answered | processed
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    answered_at TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_human_input_kickoff ON human_input(kickoff_id);
CREATE INDEX IF NOT EXISTS idx_human_input_status ON human_input(status);

-- ════════════════════════════════════════════════════════════════════════
-- TEMPLATE CATEGORIES + CREW TEMPLATES — for crew import/export
-- ════════════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS template_categories (
    id SERIAL PRIMARY KEY,
    name TEXT UNIQUE NOT NULL,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS crew_templates (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT,
    crew_data JSONB NOT NULL,              -- full serialized crew + agents + tasks + tool_ids + knowledge_ids
    source_crew_id INTEGER,
    category_id INTEGER REFERENCES template_categories(id),
    user_id TEXT REFERENCES users(id),
    "is_builtin" BOOLEAN DEFAULT FALSE,
    "is_active" BOOLEAN DEFAULT TRUE,
    last_used_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(name, user_id)
);
CREATE INDEX IF NOT EXISTS idx_crew_templates_active ON crew_templates(is_active);
CREATE INDEX IF NOT EXISTS idx_crew_templates_builtin ON crew_templates(is_builtin);

-- ════════════════════════════════════════════════════════════════════════
-- LLM PROVIDERS — registered LLM provider configurations
-- ════════════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS llm_providers (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,                     -- "openai", "anthropic", "ollama", "groq", "azure"
    display_name TEXT,
    api_base TEXT,                          -- "https://api.openai.com/v1"
    api_key_encrypted TEXT,                 -- AES-encrypted API key
    default_model TEXT,
    available_models JSONB DEFAULT '[]',
    metadata JSONB DEFAULT '{}',
    user_id TEXT REFERENCES users(id),
    "is_active" BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(name, user_id)
);
CREATE INDEX IF NOT EXISTS idx_llm_providers_user ON llm_providers(user_id);

-- ════════════════════════════════════════════════════════════════════════
-- LLM USAGE EVENTS — token + cost tracking per call
-- ════════════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS llm_usage_events (
    id SERIAL PRIMARY KEY,
    user_id TEXT REFERENCES users(id),
    kickoff_id INTEGER REFERENCES kickoff_history(id) ON DELETE SET NULL,
    crew_id INTEGER REFERENCES crews(id) ON DELETE SET NULL,
    agent_id INTEGER REFERENCES agents(id) ON DELETE SET NULL,
    task_id INTEGER REFERENCES tasks(id) ON DELETE SET NULL,
    provider TEXT NOT NULL,
    model TEXT NOT NULL,
    prompt_tokens INTEGER DEFAULT 0,
    completion_tokens INTEGER DEFAULT 0,
    total_tokens INTEGER DEFAULT 0,
    cost_usd REAL DEFAULT 0,
    latency_ms REAL,
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_llm_usage_user ON llm_usage_events(user_id);
CREATE INDEX IF NOT EXISTS idx_llm_usage_created ON llm_usage_events(created_at);

-- ════════════════════════════════════════════════════════════════════════
-- ENV VARS — encrypted environment variables per user
-- ════════════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS env_vars (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    value_encrypted TEXT NOT NULL,
    description TEXT,
    user_id TEXT REFERENCES users(id),
    is_secret BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(name, user_id)
);
CREATE INDEX IF NOT EXISTS idx_env_vars_user ON env_vars(user_id);

CREATE TABLE IF NOT EXISTS env_var_usage (
    id SERIAL PRIMARY KEY,
    env_var_id INTEGER NOT NULL REFERENCES env_vars(id) ON DELETE CASCADE,
    used_by_kind TEXT NOT NULL,             -- 'crew' | 'agent' | 'task' | 'tool'
    used_by_id INTEGER NOT NULL,
    used_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_env_var_usage_var ON env_var_usage(env_var_id);

-- ════════════════════════════════════════════════════════════════════════
-- SCHEDULES — cron-like recurring crew runs
-- ════════════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS schedules (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    crew_id INTEGER NOT NULL REFERENCES crews(id) ON DELETE CASCADE,
    cron TEXT NOT NULL,                    -- "0 9 * * *"
    inputs JSONB DEFAULT '{}',
    enabled BOOLEAN DEFAULT TRUE,
    user_id TEXT REFERENCES users(id),
    last_run_at TIMESTAMP,
    next_run_at TIMESTAMP,
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_schedules_crew ON schedules(crew_id);
CREATE INDEX IF NOT EXISTS idx_schedules_enabled ON schedules(enabled);

-- ════════════════════════════════════════════════════════════════════════
-- OAUTH TOKENS — OAuth flows for LLM providers
-- ════════════════════════════════════════════════════════════════════════
CREATE TABLE IF NOT EXISTS oauth_tokens (
    id SERIAL PRIMARY KEY,
    provider TEXT NOT NULL,                 -- "anthropic", "openai", "codex"
    user_id TEXT REFERENCES users(id),
    access_token_encrypted TEXT,
    refresh_token_encrypted TEXT,
    token_type TEXT,
    scope TEXT,
    expires_at TIMESTAMP,
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(provider, user_id)
);
CREATE INDEX IF NOT EXISTS idx_oauth_tokens_user ON oauth_tokens(user_id);

-- Record this migration
INSERT INTO schema_migrations (version) VALUES (1)
ON CONFLICT (version) DO NOTHING;