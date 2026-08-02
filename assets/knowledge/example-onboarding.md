# ShizoAI — Example Onboarding Knowledge

This is an **example** knowledge file managed by the `assets/knowledge/` importer.

## Purpose
- Demonstrates the `markdown` source type
- Gets auto-imported into the `knowledge_source` entities table on container start
- Tracked via `metadata.managed_by = "assets_knowledge_importer"`

## Operations
- **Create** — drop a new `.md` here, restart container → new entry appears in Studio
- **Update** — edit this file, restart container → content refreshed in DB
- **Delete** — remove this file, restart container → entry removed from DB

> Path: `assets/knowledge/example-onboarding.md`
