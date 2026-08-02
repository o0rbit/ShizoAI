-- Migration 001: Add missing columns referenced by mcp_sse.py tools
-- Fixes: kickoff_list requires 'created_at' on kickoff_history
-- Fixes: knowledge_list requires 'description' on knowledge
-- Date: 2026-06-04

ALTER TABLE kickoff_history
    ADD COLUMN IF NOT EXISTS created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP;

ALTER TABLE knowledge
    ADD COLUMN IF NOT EXISTS description TEXT DEFAULT '';
