"""
Human Input REST Router (Phase 10, 2026-07-06)
===============================================
Human-in-the-loop requests. A kickoff can pause and ask the user a question;
this router lets the user list, fetch, and answer those questions.
"""
from __future__ import annotations

import logging
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text

from app.api.deps import get_current_user, ensure_owner
from app.api.schemas import HumanInput, HumanInputAnswer, CountResponse
from app.db.database import get_db_connection
from app.db.session import answer_human_input, get_pending_human_inputs, resume_kickoff

logger = logging.getLogger("shizoai.api.human_input")
router = APIRouter(prefix="/human-input", tags=["human-input"])


@router.get("", response_model=list[HumanInput], summary="List pending human-input requests")
async def list_pending_inputs(
    user: dict = Depends(get_current_user),
    kickoff_id: int = None,
):
    """List pending (un-answered) human-input requests for current user."""
    return get_pending_human_inputs(kickoff_id=kickoff_id)


@router.post("/{input_id}/answer", response_model=CountResponse, summary="Answer a human-input request")
async def answer_input(
    input_id: int,
    payload: HumanInputAnswer,
    user: dict = Depends(get_current_user),
):
    """Submit an answer to a human-input question. Resumes the kickoff if it was paused."""
    ok = answer_human_input(
        entry_id=input_id,
        answer=payload.answer,
    )
    # Resume the kickoff that was waiting on this human input.
    # Best-effort: ignore errors if the kickoff was already running or removed.
    try:
        from app.db.session import get_db_connection
        with get_db_connection() as _conn:
            _row = _conn.execute(
                text("SELECT kickoff_id FROM human_input WHERE id = :id"),
                {"id": input_id},
            ).mappings().first()
        if _row and _row.get("kickoff_id") is not None:
            resume_kickoff(_row["kickoff_id"])
    except Exception as _e:
        logger.warning(f"[human-input] resume_kickoff failed for input_id={input_id}: {_e}")
    return CountResponse(count=1 if ok else 0)


@router.get("/{input_id}", response_model=HumanInput, summary="Get a specific human-input request")
async def get_input(
    input_id: int,
    user: dict = Depends(get_current_user),
):
    with get_db_connection() as conn:
        row = conn.execute(
            text("""
                SELECT h.*, c.user_id AS crew_user_id
                FROM human_input h
                JOIN kickoff_history k ON h.kickoff_id = k.id
                JOIN crews c ON k.crew_id = c.id
                WHERE h.id = :id
            """),
            {"id": input_id},
        ).mappings().first()
    if not row:
        raise HTTPException(status_code=404, detail="Human input not found")
    ensure_owner(user, row.get("crew_user_id"))
    d = dict(row)
    d.pop("crew_user_id", None)
    for tf in ("created_at", "answered_at"):
        if d.get(tf) and not isinstance(d[tf], str):
            d[tf] = str(d[tf])
    return d