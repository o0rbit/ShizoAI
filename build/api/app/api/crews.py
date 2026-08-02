"""
Crew REST Router (Phase 10, 2026-07-06)
=========================================
Standard CRUD operations for crews.

Endpoints:
- GET    /crews              list crews (paginated, optional filters)
- POST   /crews              create a new crew
- GET    /crews/{id}         get a single crew
- PATCH  /crews/{id}         update a crew (partial)
- DELETE /crews/{id}         delete a crew (cascade agents+tasks)

All endpoints require auth via `get_current_user`. Admins see all crews;
regular users see only their own.
"""
from __future__ import annotations

import logging
from typing import Optional, Dict, Any

from sqlalchemy.exc import IntegrityError
from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import PaginationDep, get_current_user, ensure_owner, user_filter
from app.api.rate_limit_dep import rate_limit_write, rate_limit_expensive
from app.api.schemas import Crew, CrewCreate, CrewUpdate, CountResponse
from app.crud.entities import (
    create_crew, get_crew, list_crews, update_crew, delete_crew,
)
from app.observability.metrics import crud_timer

logger = logging.getLogger("shizoai.api.crews")
router = APIRouter(prefix="/crews", tags=["crews"])


@router.get("", response_model=list[Crew], summary="List crews")
async def list_crews_endpoint(
    pagination: PaginationDep,
    user: dict = Depends(get_current_user),
    crew_id: Optional[int] = None,  # legacy alias
):
    """List crews visible to current user. Admins see all."""
    return list_crews(
        user_id=user_filter(user),
        limit=pagination.limit,
        offset=pagination.offset,
    )


@router.post("", response_model=Crew, status_code=status.HTTP_201_CREATED, summary="Create crew", dependencies=[Depends(rate_limit_write)])
async def create_crew_endpoint(
    payload: CrewCreate,
    user: dict = Depends(get_current_user),
):
    """Create a new crew owned by current user."""
    with crud_timer(entity="crew", operation="create") as t:
        try:
            return create_crew(user_id=user["id"], **payload.model_dump())
        except Exception:
            t.set_status("error")
            raise


@router.get("/{crew_id}", response_model=Crew, summary="Get crew")
async def get_crew_endpoint(
    crew_id: int,
    user: dict = Depends(get_current_user),
):
    """Fetch a single crew by ID. 404 if not found, 403 if not owner."""
    crew = get_crew(crew_id)
    if not crew:
        raise HTTPException(status_code=404, detail="Crew not found")
    ensure_owner(user, crew.get("user_id"))
    return crew


@router.patch("/{crew_id}", response_model=Crew, dependencies=[Depends(rate_limit_write)])
async def update_crew_endpoint(
    crew_id: int,
    payload: CrewUpdate,
    user: dict = Depends(get_current_user),
):
    """Partially update a crew. Only provided fields are changed."""
    crew = get_crew(crew_id)
    if not crew:
        raise HTTPException(status_code=404, detail="Crew not found")
    ensure_owner(user, crew.get("user_id"))
    updated = update_crew(crew_id, **payload.model_dump(exclude_unset=True))
    if not updated:
        raise HTTPException(status_code=404, detail="Crew not found after update")
    return updated


@router.delete("/{crew_id}", response_model=CountResponse, dependencies=[Depends(rate_limit_write)])
async def delete_crew_endpoint(
    crew_id: int,
    user: dict = Depends(get_current_user),
):
    """Delete a crew (cascades to its agents and tasks via FK)."""
    crew = get_crew(crew_id)
    if not crew:
        raise HTTPException(status_code=404, detail="Crew not found")
    ensure_owner(user, crew.get("user_id"))
    ok = delete_crew(crew_id)
    return CountResponse(count=1 if ok else 0)


# ── Import / Export (Phase 11) ──

@router.get("/{crew_id}/export", summary="Export crew as JSON")
async def export_crew(
    crew_id: int,
    user: dict = Depends(get_current_user),
):
    """Export a crew definition (incl. agents, tasks) as portable JSON."""
    import json
    crew = get_crew(crew_id)
    if not crew:
        raise HTTPException(status_code=404, detail="Crew not found")
    ensure_owner(user, crew.get("user_id"))
    # Hydrate agents + tasks
    from app.crud.entities import get_agent, get_task
    agents = [get_agent(aid) for aid in (crew.get("agent_ids") or [])]
    tasks = [get_task(tid) for tid in (crew.get("task_ids") or [])]
    export = {
        "version": "1.0",
        "crew": crew,
        "agents": [a for a in agents if a],
        "tasks": [t for t in tasks if t],
    }
    return {"json": json.dumps(export, indent=2, default=str)}


@router.post("/import", dependencies=[Depends(rate_limit_write)])
async def import_crew(
    payload: dict,
    user: dict = Depends(get_current_user),
):
    """Create a crew (and its agents/tasks) from exported JSON."""
    import json
    raw = payload.get("json", "{}")
    if isinstance(raw, str):
        try:
            data = json.loads(raw)
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Invalid JSON: {e}")
    else:
        data = raw
    crew_def = data.get("crew") or {}
    # Bug #103: crews.name has UNIQUE constraint. Empty/duplicate imports
    # crash with UniqueViolation. Catch IntegrityError → 409 Conflict.
    try:
        new_crew = create_crew(
            name=crew_def.get("name", "Imported Crew"),
            goal=crew_def.get("goal"),
            process=crew_def.get("process", "sequential"),
            max_rpm=crew_def.get("max_rpm", 1000),
            planning=crew_def.get("planning", False),
            manager_llm=crew_def.get("manager_llm"),
            knowledge_source_ids=crew_def.get("knowledge_source_ids"),
        )
    except IntegrityError:
        crew_name = crew_def.get("name", "Imported Crew")
        raise HTTPException(
            status_code=409,
            detail=f"Crew with name '{crew_name}' already exists.",
        )
    return {"ok": True, "crew": new_crew}

# ── Kickoff-by-crew shortcut (missing-route bug 2026-07-30) ────────────
#
# The frontend's runKickoff() helper posts to /api/crews/{id}/kickoff
# (see webui/src/lib/api.ts:185) but the canonical kickoff endpoint
# lives at POST /api/kickoffs (see app/api/kickoffs.py:create_kickoff_endpoint).
# Without this shortcut every kickoff button on the UI returned
# `405: Method Not Allowed`.
#
# We forward {crew_id, inputs, metadata} to the canonical handler while
# preserving owner checks and the 5s-duplicate / 10-concurrent guards
# that kickoffs.create_kickoff_endpoint enforces.
@router.post(
    "/{crew_id}/kickoff",
    summary="Start a kickoff for this crew (frontend shortcut)",
    dependencies=[Depends(rate_limit_expensive)],
)
async def start_kickoff_for_crew(
    crew_id: int,
    payload: dict,
    user: dict = Depends(get_current_user),
):
    """Proxy to POST /api/kickoffs so the UI button works.

    Body: ``{"inputs": {...}, "metadata": {...}}`` (matches runKickoff).
    Returns the Kickoff record (same shape as kickoffs.create_kickoff_endpoint).
    """
    crew = get_crew(crew_id)
    if not crew:
        raise HTTPException(status_code=404, detail="Crew not found")
    ensure_owner(user, crew.get("user_id"))

    from app.api.kickoffs import create_kickoff_endpoint  # local import to avoid cycle
    from app.api.schemas import KickoffCreate

    # Bug fix (2026-07-30): the runKickoff frontend payload only sends
    # `{crew_id, inputs}` and never `metadata`. We must NOT pass
    # `metadata=None` to KickoffCreate — Pydantic v2 rejects `None`
    # for a `dict` field (dict_type). Only set metadata when we have one.
    inputs_raw = (payload or {}).get("inputs") if isinstance(payload, dict) else None
    metadata_raw = (payload or {}).get("metadata") if isinstance(payload, dict) else None
    inputs = inputs_raw if isinstance(inputs_raw, dict) else {}
    metadata = metadata_raw if isinstance(metadata_raw, dict) else None
    create_payload: Dict[str, Any] = {"crew_id": crew_id, "inputs": inputs}
    if metadata is not None:
        create_payload["metadata"] = metadata
    try:
        return await create_kickoff_endpoint(
            payload=KickoffCreate(**create_payload),
            user=user,
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("start_kickoff_for_crew failed")
        raise HTTPException(status_code=500, detail=f"Kickoff failed: {e}")
