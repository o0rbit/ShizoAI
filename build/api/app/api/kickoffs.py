"""
Kickoff REST Router (Phase 10, 2026-07-06)
===========================================
Crew execution lifecycle:
- POST   /kickoffs              start a new kickoff
- GET    /kickoffs              list kickoffs (with filters)
- GET    /kickoffs/{id}         get a single kickoff
- POST   /kickoffs/{id}/stop    stop a running kickoff
- POST   /kickoffs/{id}/pause   pause a running kickoff
- POST   /kickoffs/{id}/resume  resume a paused kickoff
- GET    /kickoffs/{id}/events  get kickoff events (NEW in Phase 10)

Phase 10 improvements:
- Async kickoff via asyncio.create_task (vs OLD thread+lock)
- Cooperative cancellation via CancelledError
- Status transitions persisted to DB with auto-duration
"""
from __future__ import annotations

import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import text

from app.api.deps import PaginationDep, get_current_user, ensure_owner, user_filter
from app.api.rate_limit_dep import rate_limit_expensive, rate_limit_write
from app.api.schemas import Kickoff, KickoffCreate, MessageResponse
from app.db.session import (
    create_kickoff, get_kickoff, get_kickoffs,
    start_kickoff as start_kickoff_async,
    stop_kickoff, pause_kickoff, resume_kickoff,
    update_kickoff_status,
)
from app.db.database import get_db_connection
from app.crud.entities import get_crew, get_agent, get_task

logger = logging.getLogger("shizoai.api.kickoffs")
router = APIRouter(prefix="/kickoffs", tags=["kickoffs"])


# ═══════════════════════════════════════════════════════════════════════
# CREW → RUNTIME RESOLUTION
# ═══════════════════════════════════════════════════════════════════════
def _resolve_crew_runtime(crew_id: int):
    """Load crew runtime from DB → return MyCrew instance for shizoai_bridge.

    Performance: 1 SELECT for crew, 1 SELECT for all agents (IN-list),
    1 SELECT for all tasks (IN-list), 1 SELECT for all task→agent joins.
    Was 1+2N+M queries per kickoff start (N agents, M tasks).
    """
    from app.runtime.my_crew import MyCrew
    from app.runtime.my_agent import MyAgent
    from app.runtime.my_task import MyTask
    from app.runtime.my_knowledge_source import MyKnowledgeSource
    from app.db.database import get_db_connection

    crew_data = get_crew(crew_id)
    if not crew_data:
        raise HTTPException(status_code=404, detail="Crew not found")

    agent_ids = list(crew_data.get("agent_ids") or [])
    task_ids = list(crew_data.get("task_ids") or [])

    # Batched: agents in single query
    agents_by_id: dict = {}
    if agent_ids:
        with get_db_connection() as conn:
            rows = conn.execute(
                text("SELECT * FROM agents WHERE id = ANY(:ids)"),
                {"ids": agent_ids},
            ).mappings().all()
        for r in rows:
            agents_by_id[str(r["id"])] = _agent_from_dict(dict(r))

    # Batched: tasks in single query
    tasks_by_id: dict = {}
    raw_tasks_by_id: dict = {}  # Bug #221-KICKOFF-TASK-AGENT: keep raw dicts for agent_id lookup
    if task_ids:
        with get_db_connection() as conn:
            rows = conn.execute(
                text("SELECT * FROM tasks WHERE id = ANY(:ids)"),
                {"ids": task_ids},
            ).mappings().all()
        for r in rows:
            tid = str(r["id"])
            raw_tasks_by_id[tid] = dict(r)
            t = _task_from_dict(dict(r))
            tasks_by_id[tid] = t

    # Wire task.agent references using raw task dict (MyTask has no agent_id attribute)
    for tid, t in tasks_by_id.items():
        raw = raw_tasks_by_id.get(tid, {})
        agent_id = raw.get("agent_id")
        if agent_id and str(agent_id) in agents_by_id:
            t.agent = agents_by_id[str(agent_id)]

    # Knowledge sources: just hold the IDs (knowledge_sources loaded lazily in shizoai_bridge)
    return MyCrew(
        id=str(crew_data["id"]),
        name=crew_data["name"],
        agents=list(agents_by_id.values()),
        tasks=list(tasks_by_id.values()),
        process=crew_data.get("process", "sequential"),
        max_rpm=crew_data.get("max_rpm", 1000),
        planning=crew_data.get("planning", False),
        manager_llm=crew_data.get("manager_llm"),
        knowledge_source_ids=crew_data.get("knowledge_source_ids", []) or [],
        category_id=crew_data.get("category_id"),
    )


def _agent_from_dict(d: dict):
    """Build MyAgent from dict (matches MyAgent.__init__ signature)."""
    from app.runtime.my_agent import MyAgent
    return MyAgent(
        id=str(d.get("id", "")),
        role=d.get("role"),
        backstory=d.get("backstory"),
        goal=d.get("goal"),
        temperature=d.get("temperature", 0.1),
        allow_delegation=d.get("allow_delegation", False),
        verbose=d.get("verbose", False),
        cache=d.get("cache", True),
        llm_provider_model=d.get("llm_model"),  # Note: DB col is llm_model, ctor is llm_provider_model
        max_iter=d.get("max_iter", 25),
        tools=[],  # tool_ids resolved at kickoff time by shizoai_bridge
        knowledge_source_ids=d.get("knowledge_source_ids", []) or [],
    )


def _task_from_dict(d: dict):
    """Build MyTask from dict (matches MyTask.__init__ signature)."""
    from app.runtime.my_task import MyTask
    return MyTask(
        id=str(d.get("id", "")),
        description=d.get("description"),
        expected_output=d.get("expected_output"),
        agent=None,  # wired separately in _resolve_crew_runtime
        async_execution=d.get("async_execution", False),
        context_from_async_tasks_ids=d.get("context_from_async_tasks_ids", []) or [],
        context_from_sync_tasks_ids=d.get("context_from_sync_tasks_ids", []) or [],
    )


# ═══════════════════════════════════════════════════════════════════════
# ENDPOINTS
# ═══════════════════════════════════════════════════════════════════════
@router.get("", response_model=list[Kickoff], summary="List kickoffs")
async def list_kickoffs_endpoint(
    pagination: PaginationDep,
    user: dict = Depends(get_current_user),
    crew_id: Optional[int] = None,
    status_filter: Optional[str] = None,
):
    """List kickoffs with optional filters."""
    return get_kickoffs(
        crew_id=crew_id,
        user_id=user_filter(user),
        status=status_filter,
        limit=pagination.limit,
        offset=pagination.offset,
    )


@router.post("", response_model=Kickoff, status_code=status.HTTP_201_CREATED, summary="Start kickoff",
             dependencies=[Depends(rate_limit_expensive)])
async def create_kickoff_endpoint(
    payload: KickoffCreate,
    user: dict = Depends(get_current_user),
):
    """Start a new crew kickoff. Returns the kickoff record immediately;
    the actual execution runs in the background.

    Idempotency / safety guards:
      1. Max 10 concurrent running kickoffs per user (prevents OOM)
      2. No duplicate kickoffs for the same crew within 5 seconds
      3. Inactive crew rejected with 409
    """
    from app.db.database import get_db_connection

    crew = get_crew(payload.crew_id)
    if not crew:
        raise HTTPException(status_code=404, detail="Crew not found")
    ensure_owner(user, crew.get("user_id"))

    if not crew.get("is_active", True):
        raise HTTPException(
            status_code=409,
            detail="Cannot start kickoff: crew is inactive (toggle is_active to enable)",
        )

    # Guard 1: max 10 concurrent per user
    running_for_user = get_kickoffs(
        user_id=user["id"],
        status="running",
        limit=20,
        offset=0,
    )
    if len(running_for_user) >= 10:
        raise HTTPException(
            status_code=429,
            detail=f"Too many concurrent kickoffs (max 10, you have {len(running_for_user)} running). Stop one first.",
        )

    # Guard 2: no duplicate for same crew within 5 seconds
    # Cheap heuristic — checks recent pending/running kickoffs
    recent = get_kickoffs(
        crew_id=payload.crew_id,
        user_id=user["id"],
        limit=5,
        offset=0,
    )
    from datetime import datetime, timezone, timedelta
    cutoff = datetime.now(timezone.utc) - timedelta(seconds=5)
    for k in recent:
        if k.get("status") in ("pending", "running"):
            try:
                created = datetime.fromisoformat(str(k.get("created_at", "")).replace("Z", "+00:00"))
                if created.tzinfo is None:
                    created = created.replace(tzinfo=timezone.utc)
                if created >= cutoff:
                    raise HTTPException(
                        status_code=409,
                        detail=f"Duplicate kickoff blocked — kickoff #{k['id']} for this crew started {(datetime.now(timezone.utc) - created).seconds}s ago",
                    )
            except (ValueError, TypeError):
                pass  # ignore malformed timestamps

    kid = create_kickoff(
        crew_id=payload.crew_id,
        user_id=user["id"],
        inputs=payload.inputs,
        metadata=payload.metadata,
    )

    try:
        crew_runtime = _resolve_crew_runtime(payload.crew_id)
    except HTTPException:
        update_kickoff_status(kid, "failed", error="Crew resolve failed")
        raise
    except Exception as e:
        update_kickoff_status(kid, "failed", error=f"Crew resolve failed: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to resolve crew: {e}")

    await start_kickoff_async(
        kickoff_id=kid,
        crew_runtime=crew_runtime,
        inputs=payload.inputs,
        knowledge_sources=None,  # resolved by shizoai_bridge from knowledge_source_ids
    )

    kickoff = get_kickoff(kid)
    if not kickoff:
        raise HTTPException(status_code=500, detail="Kickoff vanished after creation")
    return kickoff


@router.get("/{kickoff_id}", response_model=Kickoff, summary="Get kickoff")
async def get_kickoff_endpoint(
    kickoff_id: int,
    user: dict = Depends(get_current_user),
):
    k = get_kickoff(kickoff_id)
    if not k:
        raise HTTPException(status_code=404, detail="Kickoff not found")
    ensure_owner(user, k.get("user_id"))
    return k


@router.post("/{kickoff_id}/stop", response_model=MessageResponse, summary="Stop kickoff")
async def stop_kickoff_endpoint(
    kickoff_id: int,
    user: dict = Depends(get_current_user),
):
    k = get_kickoff(kickoff_id)
    if not k:
        raise HTTPException(status_code=404, detail="Kickoff not found")
    ensure_owner(user, k.get("user_id"))
    ok = stop_kickoff(kickoff_id)
    return MessageResponse(message="stopped" if ok else "not running")


@router.post("/{kickoff_id}/pause", response_model=MessageResponse, summary="Pause kickoff")
async def pause_kickoff_endpoint(
    kickoff_id: int,
    user: dict = Depends(get_current_user),
):
    k = get_kickoff(kickoff_id)
    if not k:
        raise HTTPException(status_code=404, detail="Kickoff not found")
    ensure_owner(user, k.get("user_id"))
    ok = pause_kickoff(kickoff_id)
    return MessageResponse(message="paused" if ok else "not running")


@router.post("/{kickoff_id}/resume", response_model=MessageResponse, summary="Resume kickoff")
async def resume_kickoff_endpoint(
    kickoff_id: int,
    user: dict = Depends(get_current_user),
):
    k = get_kickoff(kickoff_id)
    if not k:
        raise HTTPException(status_code=404, detail="Kickoff not found")
    ensure_owner(user, k.get("user_id"))
    ok = resume_kickoff(kickoff_id)
    return MessageResponse(message="resumed" if ok else "not paused")


@router.get("/{kickoff_id}/events", summary="Get kickoff events")
async def get_kickoff_events_endpoint(
    kickoff_id: int,
    user: dict = Depends(get_current_user),
):
    """Get task-level events for a kickoff. NEW in Phase 10."""
    k = get_kickoff(kickoff_id)
    if not k:
        raise HTTPException(status_code=404, detail="Kickoff not found")
    ensure_owner(user, k.get("user_id"))

    # Bug #61: event_type + payload columns don't exist on crew_runs.
    # Use only columns that actually exist.
    with get_db_connection() as conn:
        rows = conn.execute(
            text("""
                SELECT id, kickoff_id, task_id, agent_id, status, started_at,
                       finished_at, output, error, tokens_in, tokens_out
                FROM crew_runs
                WHERE kickoff_id = :kid
                ORDER BY started_at ASC NULLS LAST, id ASC
            """),
            {"kid": kickoff_id},
        ).mappings().all()
    events = []
    for r in rows:
        d = dict(r)
        # Bug #68: SELECT has no created_at. Use started_at.
        if d.get("started_at") and not isinstance(d["started_at"], str):
            d["started_at"] = d["started_at"].isoformat()
        elif d.get("started_at") is None:
            d["started_at"] = None
        events.append(d)
    return {"kickoff_id": kickoff_id, "events": events, "count": len(events)}


# ── Feedback (Phase 15 parity) ──

class KickoffFeedback(BaseModel):
    feedback: str = Field(..., min_length=1)
    rating: Optional[int] = Field(None, ge=1, le=5)
    task_id: Optional[int] = None


@router.post("/{kickoff_id}/feedback", summary="Submit kickoff feedback (Phase 15)")
async def submit_feedback_endpoint(
    kickoff_id: int,
    payload: KickoffFeedback,
    user: dict = Depends(get_current_user),
):
    """Phase 15 parity: store user feedback on a completed/paused kickoff."""
    import json as _json
    with get_db_connection() as conn:
        row = conn.execute(
            text("""
                INSERT INTO kickoff_feedback (kickoff_id, task_id, feedback, rating, metadata, created_at)
                VALUES (:kid, :tid, :fb, :rating, '{}'::jsonb, CURRENT_TIMESTAMP)
                RETURNING id, kickoff_id, task_id, feedback, rating, metadata, created_at
            """),
            {
                "kid": kickoff_id,
                "tid": payload.task_id,
                "fb": payload.feedback,
                "rating": payload.rating,
            },
        ).mappings().first()
        conn.commit()
    if not row:
        raise HTTPException(status_code=404, detail="Kickoff not found")
    d = dict(row)
    if isinstance(d.get("metadata"), str):
        try:
            d["metadata"] = _json.loads(d["metadata"])
        except Exception:
            pass
    return d


@router.get("/{kickoff_id}/feedback", summary="List kickoff feedback (Phase 15)")
async def list_feedback_endpoint(
    kickoff_id: int,
    user: dict = Depends(get_current_user),
):
    """List all feedback submissions for a kickoff (Phase 15)."""
    with get_db_connection() as conn:
        rows = conn.execute(
            text("""
                SELECT id, kickoff_id, task_id, feedback, rating, metadata, created_at
                FROM kickoff_feedback
                WHERE kickoff_id = :kid
                ORDER BY created_at DESC
            """),
            {"kid": kickoff_id},
        ).mappings().all()
    out = []
    for r in rows:
        d = dict(r)
        if isinstance(d.get("metadata"), str):
            try:
                d["metadata"] = _json.loads(d["metadata"])
            except Exception:
                pass
        out.append(d)
    return out


# ── SSE streaming (Phase 15 parity) ──

@router.get("/{kickoff_id}/stream", summary="Stream kickoff events via SSE")
async def stream_kickoff_events(
    kickoff_id: int,
    user: dict = Depends(get_current_user),
):
    """Server-Sent Events stream of kickoff events.

    Phase 15 parity with OLD /sse endpoint. Emits task_run events as they happen.
    """
    from fastapi.responses import StreamingResponse
    import asyncio
    import json

    async def event_generator():
        last_event_id = 0
        try:
            while True:
                # Bug #64: task_runs table doesn't exist; event_type column not in any
                # task-related table. Use kickoff_history (which exists) and skip
                # event_type entirely.
                with get_db_connection() as conn:
                    rows = conn.execute(
                        text("""
                            SELECT id, kickoff_id, status, output_summary, error,
                                   started_at, finished_at
                            FROM kickoff_history
                            WHERE kickoff_id = :kid
                            ORDER BY id ASC
                            LIMIT 50
                        """),
                        {"kid": kickoff_id},
                    ).mappings().all()
                if rows:
                    for r in rows:
                        eid = r["id"]
                        last_event_id = max(last_event_id, eid)
                        data = {
                            "id": eid,
                            "kickoff_id": r["kickoff_id"],
                            "event_type": r["status"] or "update",
                            "message": r["output_summary"] or r["error"] or "",
                            "payload": {},
                            "created_at": str(r["started_at"]) if r["started_at"] else None,
                        }
                        yield f"event: {data['event_type']}\n"
                        yield f"id: {eid}\n"
                        yield f"data: {json.dumps(data, default=str)}\n\n"
                with get_db_connection() as conn:
                    status_row = conn.execute(
                        text("SELECT status FROM kickoff_history WHERE id = :kid"),
                        {"kid": kickoff_id},
                    ).mappings().first()
                if status_row and status_row["status"] in ("completed", "failed", "stopped"):
                    yield f"event: status\n"
                    yield f"data: {{\"status\": \"{status_row['status']}\"}}\n\n"
                    break
                await asyncio.sleep(1.0)
        except asyncio.CancelledError:
            logger.info(f"SSE client disconnected for kickoff {kickoff_id}")
        except Exception as e:
            logger.error(f"SSE error for kickoff {kickoff_id}: {e}")
            yield f"event: error\ndata: {{\"error\": \"{e}\"}}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
