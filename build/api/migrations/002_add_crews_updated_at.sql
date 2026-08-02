-- Migration 002: Add updated_at to crews table (required by crew_update tool)
-- Date: 2026-06-04
ALTER TABLE crews ADD COLUMN IF NOT EXISTS updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP;
