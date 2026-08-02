-- Migration 011: Kanban boards (Phase 28, 2026-07-20)
-- Real kanban with persisted boards, columns and cards.
-- Pattern: user-owned resources, JSONB for flexible fields, integer
-- position for drag-drop ordering, FK cascade for clean deletes.

CREATE TABLE IF NOT EXISTS kanban_boards (
    id            SERIAL PRIMARY KEY,
    title         TEXT NOT NULL,
    description   TEXT,
    user_id       TEXT,
    is_default    BOOLEAN DEFAULT FALSE,
    color         TEXT DEFAULT '#3b82f6',
    created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_kanban_boards_user ON kanban_boards(user_id);
CREATE INDEX IF NOT EXISTS idx_kanban_boards_default ON kanban_boards(user_id, is_default);

CREATE TABLE IF NOT EXISTS kanban_columns (
    id            SERIAL PRIMARY KEY,
    board_id      INTEGER NOT NULL REFERENCES kanban_boards(id) ON DELETE CASCADE,
    title         TEXT NOT NULL,
    color         TEXT DEFAULT '#6b7280',
    position      INTEGER NOT NULL DEFAULT 0,
    wip_limit     INTEGER,
    created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_kanban_columns_board ON kanban_columns(board_id, position);

CREATE TABLE IF NOT EXISTS kanban_cards (
    id            SERIAL PRIMARY KEY,
    column_id     INTEGER NOT NULL REFERENCES kanban_columns(id) ON DELETE CASCADE,
    board_id      INTEGER NOT NULL REFERENCES kanban_boards(id) ON DELETE CASCADE,
    title         TEXT NOT NULL,
    description   TEXT,
    assignee      TEXT,
    assignee_id   TEXT,
    due_date      TIMESTAMP,
    priority      TEXT DEFAULT 'medium',
    color         TEXT,
    position      INTEGER NOT NULL DEFAULT 0,
    tags          JSONB DEFAULT '[]'::jsonb,
    metadata      JSONB DEFAULT '{}'::jsonb,
    created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_kanban_cards_column ON kanban_cards(column_id, position);
CREATE INDEX IF NOT EXISTS idx_kanban_cards_board ON kanban_cards(board_id);
CREATE INDEX IF NOT EXISTS idx_kanban_cards_due ON kanban_cards(due_date) WHERE due_date IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_kanban_cards_assignee ON kanban_cards(assignee_id) WHERE assignee_id IS NOT NULL;

-- Seed: one default board per existing user.
DO $$
DECLARE
    u_id TEXT;
    b_id INTEGER;
BEGIN
    FOR u_id IN SELECT id::text FROM users LOOP
        IF EXISTS (SELECT 1 FROM kanban_boards WHERE user_id = u_id AND is_default = TRUE) THEN
            CONTINUE;
        END IF;
        INSERT INTO kanban_boards (title, description, user_id, is_default, color)
        VALUES ('My Kanban', 'Default board', u_id, TRUE, '#3b82f6')
        RETURNING id INTO b_id;
        INSERT INTO kanban_columns (board_id, title, color, position) VALUES
            (b_id, 'Backlog',     '#6b7280', 0),
            (b_id, 'To Do',       '#3b82f6', 1),
            (b_id, 'In Progress', '#f59e0b', 2),
            (b_id, 'Review',      '#8b5cf6', 3),
            (b_id, 'Done',        '#10b981', 4);
    END LOOP;
END $$;
