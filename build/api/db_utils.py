"""
db_utils.py — Backward-compat shim for mcp_routes.py
=====================================================
PHASE_9_FULL_RUNTIME_REBUILD (2026-07-06):

mcp_routes.py does:
  from db_utils import delete_crew
  from db_utils import answer_human_input
  from db_utils import get_pending_human_inputs

These used to live in OLD `build/shared/db_utils.py` and
`build/app/db_utils.py`. In Phase 9, the real homes are:
  - delete_crew           → app.crud.entities.delete_crew
  - answer_human_input    → app.db.session.answer_human_input
  - get_pending_human_inputs → app.db.session.get_pending_human_inputs

This file re-exports them so mcp_routes.py works without edits.
"""
from app.crud.entities import delete_crew
from app.db.session import (
    answer_human_input,
    get_pending_human_inputs,
)

__all__ = [
    "delete_crew",
    "answer_human_input",
    "get_pending_human_inputs",
]
