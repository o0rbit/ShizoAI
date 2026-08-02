"""
Scheduler REST Router (Phase 10, 2026-07-06)
=============================================
Scheduled crew runs (cron-like).

Backed by `app.scheduler.scheduler` (APScheduler wrapper).
"""
from __future__ import annotations

import logging
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text

from app.api.deps import get_current_user, ensure_owner, user_filter
from app.api.rate_limit_dep import rate_limit_write, rate_limit_expensive
from app.api.schemas import (
    Schedule, ScheduleCreate, ScheduleUpdate,
    CountResponse, MessageResponse,
)
from app.db.database import get_db_connection

logger = logging.getLogger("shizoai.api.scheduler")
router = APIRouter(prefix="/schedules", tags=["schedules"])


def _row_to_schedule(row) -> dict:
    import json
    d = dict(row)
    v = d.get("inputs")
    if isinstance(v, str):
        try:
            d["inputs"] = json.loads(v)
        except Exception:
            d["inputs"] = {}
    for tf in ("last_run_at", "next_run_at", "created_at"):
        v = d.get(tf)
        if v is not None and not isinstance(v, str):
            d[tf] = str(v)
    d["id"] = str(d["id"])
    d["crew_id"] = int(d.get("crew_id", 0))
    d["is_enabled"] = bool(d.get("is_enabled", True))
    d["run_count"] = int(d.get("run_count", 0))
    # Bug #56: DB column is `cron`, schema field is `cron_expression`. Map.
    if "cron" in d and "cron_expression" not in d:
        d["cron_expression"] = d.pop("cron")
    return d


@router.get("", response_model=list[Schedule], summary="List schedules")
async def list_schedules(
    user: dict = Depends(get_current_user),
):
    sql = "SELECT * FROM schedules"
    params = {}
    if user_filter(user) is not None:
        sql += " WHERE user_id = :uid"
        params["uid"] = user["id"]
    sql += " ORDER BY created_at DESC"
    with get_db_connection() as conn:
        rows = conn.execute(text(sql), params).mappings().all()
    return [_row_to_schedule(r) for r in rows]


@router.post("", response_model=Schedule, status_code=status.HTTP_201_CREATED, summary="Create schedule",
             dependencies=[Depends(rate_limit_write)])
async def create_schedule(
    payload: ScheduleCreate,
    user: dict = Depends(get_current_user),
):
    """Create a scheduled crew run. Cron expression in standard format.

    The schedule is added to the APScheduler at creation time."""
    import json
    sql = text("""
        INSERT INTO schedules
            (name, crew_id, cron, inputs, enabled, user_id)
        VALUES
            (:name, :crew_id, :cron, :inputs, :enabled, :uid)
        RETURNING *
    """)
    params = {
        "name": payload.name,
        "crew_id": payload.crew_id,
        "cron": payload.cron_expression,
        "inputs": json.dumps(payload.inputs),
        "enabled": payload.is_enabled,
        "uid": user["id"],
    }
    with get_db_connection() as conn:
        row = conn.execute(sql, params).mappings().first()
        conn.commit()
    sched = _row_to_schedule(row)
    # Register with APScheduler
    try:
        from app.scheduler import scheduler as sched_mod
        sched_mod.add_job(sched["id"], sched["cron"], sched["crew_id"], sched["inputs"])
    except Exception as e:
        logger.warning(f"APScheduler registration failed for {sched['id']}: {e}")
    return sched


@router.get("/{schedule_id}", response_model=Schedule, summary="Get schedule")
async def get_schedule(
    schedule_id: str,
    user: dict = Depends(get_current_user),
):
    # Bug #22 workaround: validate int to avoid FastAPI route-order crash when
    # the literal string "schedule_id" or another non-int segment is supplied.
    try:
        sid_int = int(schedule_id)
    except (ValueError, TypeError):
        raise HTTPException(status_code=404, detail="Schedule not found")
    with get_db_connection() as conn:
        row = conn.execute(text("SELECT * FROM schedules WHERE id = :id"),
                           {"id": sid_int}).mappings().first()
    if not row:
        raise HTTPException(status_code=404, detail="Schedule not found")
    ensure_owner(user, row.get("user_id"))
    return _row_to_schedule(row)


@router.patch("/{schedule_id}", response_model=Schedule, summary="Update schedule")
async def update_schedule(
    schedule_id: str,
    payload: ScheduleUpdate,
    user: dict = Depends(get_current_user),
):
    # Bug #27 workaround: validate int to avoid FastAPI route-order crash.
    try:
        sid_int = int(schedule_id)
    except (ValueError, TypeError):
        raise HTTPException(status_code=404, detail="Schedule not found")
    with get_db_connection() as conn:
        row = conn.execute(text("SELECT * FROM schedules WHERE id = :id"),
                           {"id": sid_int}).mappings().first()
    if not row:
        raise HTTPException(status_code=404, detail="Schedule not found")
    ensure_owner(user, row.get("user_id"))
    updates = payload.model_dump(exclude_unset=True)
    import json
    if "inputs" in updates:
        updates["inputs"] = json.dumps(updates["inputs"])
    if not updates:
        return _row_to_schedule(row)
    sets = []
    params = {"id": schedule_id}
    # Bug #91: DB column is `enabled` (not `is_enabled`). Schema uses
    # `is_enabled` for client API consistency, but the SQL column name
    # must match the DB.
    for k, v in updates.items():
        col = "enabled" if k == "is_enabled" else (
            "cron" if k == "cron_expression" else k  # Bug #56: schema field maps to cron column
        )
        sets.append(f"{col} = :{col}")
        params[col] = v
    with get_db_connection() as conn:
        result = conn.execute(
            text(f"UPDATE schedules SET {', '.join(sets)} WHERE id = :id RETURNING *"),
            params,
        )
        conn.commit()
        new_row = result.mappings().first()
    sched = _row_to_schedule(new_row)
    # Re-register with APScheduler
    try:
        from app.scheduler import scheduler as sched_mod
        sched_mod.update_job(sched["id"], sched["cron"], sched["crew_id"], sched["inputs"])
    except Exception as e:
        logger.warning(f"APScheduler update failed: {e}")
    return sched


@router.delete("/{schedule_id}", response_model=CountResponse, summary="Delete schedule")
async def delete_schedule(
    schedule_id: str,
    user: dict = Depends(get_current_user),
):
    # Bug #28 workaround: validate int.
    try:
        sid_int = int(schedule_id)
    except (ValueError, TypeError):
        raise HTTPException(status_code=404, detail="Schedule not found")
    with get_db_connection() as conn:
        row = conn.execute(text("SELECT * FROM schedules WHERE id = :id"),
                           {"id": sid_int}).mappings().first()
    if not row:
        raise HTTPException(status_code=404, detail="Schedule not found")
    ensure_owner(user, row.get("user_id"))
    with get_db_connection() as conn:
        conn.execute(text("DELETE FROM schedules WHERE id = :id"), {"id": sid_int})
        conn.commit()
    # Unregister from APScheduler
    try:
        from app.scheduler import scheduler as sched_mod
        sched_mod.remove_job(schedule_id)
    except Exception as e:
        logger.warning(f"APScheduler removal failed: {e}")
    return CountResponse(count=1)


@router.post("/{schedule_id}/run-now", response_model=MessageResponse, summary="Trigger immediate run",
                     dependencies=[Depends(rate_limit_expensive)])
async def run_schedule_now(
    schedule_id: str,
    user: dict = Depends(get_current_user),
):
    """Trigger the schedule to run immediately (does not affect cron schedule)."""
    # Bug #29 workaround: validate int.
    try:
        sid_int = int(schedule_id)
    except (ValueError, TypeError):
        raise HTTPException(status_code=404, detail="Schedule not found")
    with get_db_connection() as conn:
        row = conn.execute(text("SELECT * FROM schedules WHERE id = :id"),
                           {"id": sid_int}).mappings().first()
    if not row:
        raise HTTPException(status_code=404, detail="Schedule not found")
    ensure_owner(user, row.get("user_id"))
    try:
        from app.scheduler import scheduler as sched_mod
        # BUG FIX (Monk pass 2026-07-26): scheduler module exposes `trigger_now`,
        # not `run_now`. The wrong name caused `/api/schedules/{id}/run-now` to
        # crash with `AttributeError: module 'app.scheduler.scheduler' has no
        # attribute 'run_now'`. Call the actual exported function.
        sched_mod.trigger_now(schedule_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Run-now failed: {e}")
    return MessageResponse(message="triggered")