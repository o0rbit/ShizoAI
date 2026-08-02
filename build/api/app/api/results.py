"""
Result REST Router (Phase 10 + Phase 15 Hardening)
===================================================
Read views of completed kickoff results + filtering.

Phase 15 parity: POST /results/filter, POST /results/list-by-date,
GET /results/kickoff/{kickoff_id}.
"""
from __future__ import annotations

import json
import logging
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import text

from app.api.deps import PaginationDep, get_current_user, ensure_owner, user_filter
from app.api.schemas import Result
from app.db.database import get_db_connection
from session_manager import get_results

logger = logging.getLogger("shizoai.api.results")
router = APIRouter(prefix="/results", tags=["results"])


class ResultsFilter(BaseModel):
    """Filter criteria for results queries."""
    crew_id: Optional[int] = None
    kickoff_id: Optional[int] = None
    user_id: Optional[str] = None
    status: Optional[str] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    limit: int = Field(100, ge=1, le=500)
    offset: int = Field(0, ge=0)


class ListByDate(BaseModel):
    """Date range filter."""
    start_date: datetime
    end_date: datetime
    limit: int = Field(100, ge=1, le=500)


@router.get("", response_model=list[Result], summary="List results")
async def list_results_endpoint(
    pagination: PaginationDep,
    user: dict = Depends(get_current_user),
    crew_id: Optional[int] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
):
    """List results with optional filter. Bug fix (2026-07-30):
    Added date_from / date_to query parameters so the webui FilterBar
    can filter results by execution date range.
    """
    results = get_results(
        crew_id=crew_id,
        user_id=user_filter(user),
        limit=pagination.limit,
        date_from=date_from,
        date_to=date_to,
    )
    # Bug #49: sanitize datetime fields for Pydantic 2 strict ISO-mode.
    from app.api.deps import _stringify_datetimes as _sd
    return [_sd(r) for r in results]


@router.get("/kickoff/{kickoff_id}", response_model=list[Result], summary="Results for a specific kickoff")
async def results_for_kickoff(
    kickoff_id: int,
    user: dict = Depends(get_current_user),
):
    """All results produced by a single kickoff (Phase 15 parity)."""
    with get_db_connection() as conn:
        rows = conn.execute(
            text("""
                SELECT r.* FROM results r
                WHERE r.kickoff_id = :kid
                ORDER BY r.created_at DESC
            """),
            {"kid": kickoff_id},
        ).mappings().all()
    results = [dict(r) for r in rows]
    for result in results:
        for jf in ("inputs", "metadata"):
            v = result.get(jf)
            if isinstance(v, str):
                try:
                    result[jf] = json.loads(v)
                except Exception:
                    pass
    # Bug #49: sanitize datetime fields.
    from app.api.deps import _stringify_datetimes as _sd
    return [_sd(r) for r in results]


@router.post("/filter", response_model=list[Result], summary="Filtered results")
async def filter_results_endpoint(
    payload: ResultsFilter,
    user: dict = Depends(get_current_user),
):
    """
    POST /results/filter (Phase 15 parity with OLD).

    Supports crew_id, kickoff_id, status, date range, etc.

    Security: WHERE-clauses are built from a fixed whitelist of static
    strings, not from user input. All user-controlled values go through
    SQLAlchemy bound parameters (`:name`). This defends against any
    accidental string interpolation in the future.
    """

    # Whitelist of (column, operator, parameter-name, value-or-None).
    # Each entry maps to a static, hard-coded SQL fragment.
    conditions = []
    params: dict = {}
    if payload.crew_id is not None:
        conditions.append(("results.crew_id = :cid", {"cid": payload.crew_id}))
    if payload.kickoff_id is not None:
        conditions.append(("results.kickoff_id = :kid", {"kid": payload.kickoff_id}))
    if payload.user_id:
        conditions.append(("results.user_id = :uid", {"uid": payload.user_id}))
    elif not user.get("is_admin"):
        # Non-admin: always filter to themselves
        conditions.append(("results.user_id = :uid", {"uid": user["id"]}))
    if payload.status:
        # Bug #80: results table has no `status` column. Filter via the
        # connected kickoff_history.status using a subselect.
        conditions.append(
            ("results.kickoff_id IN (SELECT id FROM kickoff_history WHERE status = :status)",
             {"status": payload.status})
        )
    if payload.start_date:
        conditions.append(("results.created_at >= :start", {"start": payload.start_date}))
    if payload.end_date:
        conditions.append(("results.created_at <= :end", {"end": payload.end_date}))

    # Build WHERE from whitelisted static strings only
    where_sql = ""
    if conditions:
        where_sql = "WHERE " + " AND ".join(c[0] for c in conditions)
        for _, p in conditions:
            params.update(p)

    params["limit"] = payload.limit
    params["offset"] = payload.offset
    sql = (
        f"SELECT * FROM results {where_sql} "
        "ORDER BY results.created_at DESC LIMIT :limit OFFSET :offset"
    )
    with get_db_connection() as conn:
        rows = conn.execute(text(sql), params).mappings().all()
    out = [dict(r) for r in rows]
    for r in out:
        for jf in ("inputs", "metadata"):
            v = r.get(jf)
            if isinstance(v, str):
                try:
                    r[jf] = json.loads(v)
                except Exception:
                    pass
    # Bug #49: sanitize datetime fields.
    from app.api.deps import _stringify_datetimes as _sd
    return [_sd(r) for r in out]


@router.post("/list-by-date", response_model=list[Result], summary="Results in date range")
async def list_results_by_date_endpoint(
    payload: ListByDate,
    user: dict = Depends(get_current_user),
):
    """POST /results/list-by-date (Phase 15 parity)."""
    with get_db_connection() as conn:
        rows = conn.execute(
            text("""
                SELECT * FROM results
                WHERE created_at BETWEEN :start AND :end
                ORDER BY created_at DESC
                LIMIT :limit
            """),
            {"start": payload.start_date, "end": payload.end_date, "limit": payload.limit},
        ).mappings().all()
    out = [dict(r) for r in rows]
    for r in out:
        for jf in ("inputs", "metadata"):
            v = r.get(jf)
            if isinstance(v, str):
                try:
                    r[jf] = json.loads(v)
                except Exception:
                    pass
    # Bug #49: sanitize datetime fields.
    from app.api.deps import _stringify_datetimes as _sd
    return [_sd(r) for r in out]
    return out


@router.get("/{result_id}", response_model=Result, summary="Get result")
async def get_result_endpoint(
    result_id: int,
    user: dict = Depends(get_current_user),
):
    """Return a single result row.
    Bug fix (2026-07-30): the frontend tries to render tasks_output and
    logs but the results table has neither column. We now LEFT JOIN
    kickoff_history for status / started_at / finished_at / duration and
    aggregate per-task output from crew_runs (which is the table that
    actually stores the per-task execution records).
    """
    with get_db_connection() as conn:
        row = conn.execute(
            text("""
                SELECT r.*, kh.status AS kickoff_status, kh.started_at,
                       kh.finished_at, kh.duration_seconds,
                       kh.error AS kickoff_error, kh.output_summary
                FROM results r
                LEFT JOIN kickoff_history kh ON kh.id = r.kickoff_id
                WHERE r.id = :id
            """),
            {"id": result_id},
        ).mappings().first()
    if not row:
        raise HTTPException(status_code=404, detail="Result not found")
    result = dict(row)
    ensure_owner(user, result.get("user_id"))
    # Normalize status/started_at/finished_at so the frontend gets real values
    if not result.get("status") and result.get("kickoff_status"):
        result["status"] = result["kickoff_status"]
    if not result.get("started_at") and result.get("kickoff_started_at"):
        result["started_at"] = result["kickoff_started_at"]
    for jf in ("inputs", "metadata"):
        v = result.get(jf)
        if isinstance(v, str):
            try:
                result[jf] = json.loads(v)
            except Exception:
                pass
    # Aggregate per-task output (crew_runs table) so the tasks tab renders
    if result.get("kickoff_id") is not None:
        try:
            import session_manager
            result["tasks_output"] = session_manager.get_tasks_output_for_kickoff(
                result["kickoff_id"]
            )
        except Exception as exc:
            result["tasks_output"] = []
            result["tasks_output_error"] = str(exc)
    else:
        result["tasks_output"] = []
    # Bug #50: sanitize datetime fields for Pydantic 2 strict ISO-mode.
    from app.api.deps import _stringify_datetimes as _sd
    return _sd(result)