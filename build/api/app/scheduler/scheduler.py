"""
ShizoAI Scheduler — APScheduler wrapper for crew kickoff scheduling.

Architecture:
- One APScheduler BackgroundScheduler singleton
- Each DB row in `schedules` table becomes an APScheduler job (id=schedule_id_<id>)
- Job trigger: DateTrigger for one-shot, IntervalTrigger for recurring
- Job function: _run_schedule(schedule_id) → calls mcp_sse.kickoff_run for each crew
- Restart-safe: init_from_db() reloads all enabled schedules
- Status updates: last_run_at, next_run_at, last_status, run_count written back to DB
"""
from __future__ import annotations

import json
import logging
import threading
from datetime import datetime, timezone
from typing import Any, Optional

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.date import DateTrigger
from apscheduler.triggers.interval import IntervalTrigger
from sqlalchemy import text

logger = logging.getLogger("shizoai.scheduler")

# Valid interval units mapping to APScheduler kwargs
_INTERVAL_KWARGS = {
    "minutes": "minutes",
    "hours": "hours",
    "days": "days",
    "weeks": "weeks",
}

VALID_UNITS = list(_INTERVAL_KWARGS.keys())

_scheduler: Optional[BackgroundScheduler] = None
_lock = threading.Lock()


def _engine():
    """Lazy import to avoid circular dep at module load."""
    import session_manager
    return session_manager.engine


def _job_id(schedule_id: int) -> str:
    return f"schedule_{schedule_id}"


def get_scheduler() -> Optional[BackgroundScheduler]:
    """Return the singleton scheduler (None if not initialized)."""
    return _scheduler


def init_from_db() -> int:
    """
    Load all enabled schedules from DB and register them with APScheduler.
    Idempotent — removes existing jobs first, then re-adds.

    Thread-safety: holds _lock for the entire read+register cycle, so
    create_schedule/update_schedule/delete_schedule cannot run while
    we're reading the schedule list (which would cause missing or
    double-registered jobs).
    """
    global _scheduler
    with _lock:
        if _scheduler is None:
            _scheduler = BackgroundScheduler(daemon=True, timezone="UTC")
            _scheduler.start()
            logger.info("[scheduler] BackgroundScheduler started")

        # Remove all existing schedule jobs (idempotent restart)
        for job in list(_scheduler.get_jobs()):
            if job.id.startswith("schedule_"):
                job.remove()

        engine = _engine()
        registered = 0
        with engine.connect() as conn:
            rows = conn.execute(text("""
                SELECT id, name, crew_id, cron, inputs, enabled
                FROM schedules
                WHERE enabled = true
                ORDER BY id
                FOR UPDATE SKIP LOCKED
            """)).fetchall()
            # Hold the row-level locks until commit (autoclose releases them),
            # which guarantees no concurrent schedule INSERT/UPDATE/DELETE
            # commits while we're registering jobs.

        for row in rows:
            schedule_id = row[0]
            try:
                if _register_job(row):
                    registered += 1
            except Exception as e:
                logger.error(f"[scheduler] Failed to register schedule {schedule_id}: {e}")

        logger.info(f"[scheduler] init_from_db → {registered} schedules registered")
        return registered


def _parse_dt(value) -> datetime:
    """Parse a datetime from various DB / Python inputs into a tz-aware datetime."""
    if value is None:
        return datetime.now(timezone.utc)
    if isinstance(value, datetime):
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value
    if isinstance(value, str):
        v = value.replace("Z", "+00:00")
        dt = datetime.fromisoformat(v)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    return datetime.now(timezone.utc)


def _register_job(row) -> bool:
    """
    Register a single schedule row as an APScheduler job.
    Returns True on success, False if disabled or cron is invalid.
    Schema v2: row = (id, name, crew_id, cron, inputs, enabled)
    """
    (schedule_id, name, crew_id, cron, inputs, enabled) = row

    if not enabled:
        return False

    if not cron or not crew_id:
        logger.warning(f"[scheduler] Schedule {schedule_id} missing cron or crew_id")
        return False

    try:
        # Parse standard 5-field cron expression
        parts = cron.split()
        if len(parts) == 5:
            trigger = CronTrigger(
                minute=parts[0], hour=parts[1], day=parts[2],
                month=parts[3], day_of_week=parts[4], timezone="UTC"
            )
        else:
            logger.warning(f"[scheduler] Schedule {schedule_id} has invalid cron: {cron!r}")
            return False
    except Exception as e:
        logger.error(f"[scheduler] Schedule {schedule_id} cron parse failed: {e}")
        return False

    _scheduler.add_job(
        _run_schedule,
        trigger=trigger,
        id=_job_id(schedule_id),
        args=[schedule_id],
        replace_existing=True,
        misfire_grace_time=300,
        coalesce=True,
    )

    # Compute and persist next_run_at
    now = datetime.now(timezone.utc)
    try:
        next_run = trigger.get_next_fire_time(None, now)
    except Exception:
        next_run = None
    _update_next_run(schedule_id, next_run)

    return True


def _update_next_run(schedule_id: int, next_run_at: Optional[datetime]) -> None:
    engine = _engine()
    with engine.connect() as conn:
        if next_run_at is None:
            conn.execute(text("""
                UPDATE schedules SET next_run_at = NULL, updated_at = NOW()
                WHERE id = :id
            """), {"id": schedule_id})
        else:
            conn.execute(text("""
                UPDATE schedules SET next_run_at = :nrt, updated_at = NOW()
                WHERE id = :id
            """), {"id": schedule_id, "nrt": next_run_at})
        conn.commit()


def _set_last_run(schedule_id: int, status: str, kickoff_id: Optional[int],
                  next_run_at: Optional[datetime]) -> None:
    engine = _engine()
    with engine.connect() as conn:
        if next_run_at is None:
            conn.execute(text("""
                UPDATE schedules
                SET last_run_at = NOW(),
                    last_status = :status,
                    last_kickoff_id = :kid,
                    next_run_at = NULL,
                    run_count = run_count + 1,
                    updated_at = NOW()
                WHERE id = :id
            """), {"id": schedule_id, "status": status, "kid": kickoff_id})
        else:
            conn.execute(text("""
                UPDATE schedules
                SET last_run_at = NOW(),
                    last_status = :status,
                    last_kickoff_id = :kid,
                    next_run_at = :nrt,
                    run_count = run_count + 1,
                    updated_at = NOW()
                WHERE id = :id
            """), {"id": schedule_id, "status": status, "kid": kickoff_id, "nrt": next_run_at})
        conn.commit()


def _run_schedule(schedule_id: int) -> None:
    """
    APScheduler job function: load schedule, kick off the assigned crew.
    Schema v2: one crew per schedule (crew_id), triggered by cron expression.
    """
    logger.info(f"[scheduler] Running schedule {schedule_id}")
    engine = _engine()
    try:
        with engine.connect() as conn:
            row = conn.execute(text("""
                SELECT id, name, crew_id, cron, inputs, enabled
                FROM schedules WHERE id = :id
            """), {"id": schedule_id}).fetchone()
    except Exception as e:
        logger.error(f"[scheduler] DB error for schedule {schedule_id}: {e}")
        return

    if not row:
        logger.warning(f"[scheduler] Schedule {schedule_id} not found")
        return

    (sid, name, crew_id, cron, inputs, enabled) = row

    if not enabled:
        logger.info(f"[scheduler] Schedule {schedule_id} disabled, skipping")
        return

    # Parse inputs (PostgreSQL JSONB comes back as dict via SQLAlchemy)
    if isinstance(inputs, str):
        try:
            inputs = json.loads(inputs)
        except Exception:
            inputs = {}
    if not inputs:
        inputs = {}

    # Trigger kickoff for the single assigned crew (v2 schema: one crew per schedule)
    last_kid = None
    last_status = "success"
    try:
        from mcp_sse import kickoff_run
    except ImportError:
        kickoff_run = None

    try:
        if kickoff_run is not None:
            result = kickoff_run(crew_id=crew_id, inputs=inputs)
            try:
                parsed = json.loads(result) if isinstance(result, str) else result
                last_kid = parsed.get("kickoff_id") if isinstance(parsed, dict) else None
                if isinstance(parsed, dict) and parsed.get("success") is False:
                    last_status = "failed"
            except Exception:
                pass
        else:
            import session_manager
            last_kid = session_manager.start_kickoff(crew_id=crew_id, inputs=inputs)
    except Exception as e:
        logger.error(f"[scheduler] Kickoff failed for crew {crew_id}: {e}")
        last_status = "failed"

    # Compute next_run_at for next iteration
    next_run_at = None
    if _scheduler:
        job = _scheduler.get_job(_job_id(schedule_id))
        if job and job.next_run_time:
            next_run_at = job.next_run_time

    _set_last_run(schedule_id, last_status, last_kid, next_run_at)
    logger.info(f"[scheduler] Schedule {schedule_id} done (status={last_status}, kid={last_kid})")
def list_schedules() -> list[dict[str, Any]]:
    """Return all schedules with full info including computed next_run_at."""
    engine = _engine()
    with engine.connect() as conn:
        rows = conn.execute(text("""
            SELECT id, name, crew_id, cron, inputs, enabled, user_id,
                   last_run_at, next_run_at, created_at, updated_at
            FROM schedules
            ORDER BY id DESC
        """)).fetchall()
    out = []
    for r in rows:
        # r = (id, name, crew_id, cron, inputs, enabled, user_id, last_run_at, next_run_at, created_at, updated_at)
        inputs = r[4]
        if isinstance(inputs, str):
            try:
                inputs = json.loads(inputs)
            except Exception:
                inputs = {}
        out.append({
            "id": r[0],
            "name": r[1],
            "crew_id": r[2],
            "cron": r[3],
            "inputs": inputs,
            "enabled": r[5],
            "user_id": r[6],
            "last_run_at": r[7].isoformat() if r[7] else None,
            "next_run_at": r[8].isoformat() if r[8] else None,
            "created_at": r[9].isoformat() if r[9] else None,
            "updated_at": r[10].isoformat() if r[10] else None,
        })
    return out


def get_schedule(schedule_id: int) -> Optional[dict[str, Any]]:
    for s in list_schedules():
        if s["id"] == schedule_id:
            return s
    return None


def create_schedule(name: str, crew_id: int, cron: str,
                    inputs: dict = None, enabled: bool = True) -> int:
    """Create a new schedule and register it. Returns the new schedule id.

    Schema v2: cron is a 5-field cron expression (minute hour day month dayofweek).
    Thread-safety: holds _lock for the entire insert+register cycle.
    """
    engine = _engine()
    inputs_json = json.dumps(inputs or {})
    with _lock:
        with engine.connect() as conn:
            result = conn.execute(text("""
                INSERT INTO schedules (name, crew_id, cron, inputs, enabled)
                VALUES (:name, :crew_id, :cron, CAST(:inputs AS JSONB), :enabled)
                RETURNING id
            """), {
                "name": name,
                "crew_id": crew_id,
                "cron": cron,
                "inputs": inputs_json,
                "enabled": enabled,
            })
            new_id = result.fetchone()[0]
            conn.commit()

        if enabled and _scheduler is not None:
            # Reload this schedule into the scheduler
            with engine.connect() as conn:
                row = conn.execute(text("""
                    SELECT id, name, crew_id, cron, inputs, enabled
                    FROM schedules WHERE id = :id
                """), {"id": new_id}).fetchone()
            if row:
                try:
                    _register_job(row)
                except Exception as e:
                    logger.error(f"[scheduler] Failed to register new schedule {new_id}: {e}")
    return new_id


def update_schedule(schedule_id: int, **fields) -> bool:
    """Update a schedule. Re-registers it with the scheduler."""
    engine = _engine()
    set_clauses = []
    params: dict[str, Any] = {"id": schedule_id}
    allowed = {"name", "crew_id", "cron", "enabled", "inputs"}
    for k, v in fields.items():
        if k in allowed:
            set_clauses.append(f"{k} = :{k}")
            params[k] = v
    if not set_clauses:
        return False
    set_clauses.append("updated_at = NOW()")

    with _lock:
        with engine.connect() as conn:
            conn.execute(text(f"""
                UPDATE schedules SET {", ".join(set_clauses)}
                WHERE id = :id
            """), params)
            conn.commit()

        # Re-register (or remove if disabled)
        if _scheduler is not None:
            job_id = _job_id(schedule_id)
            job = _scheduler.get_job(job_id)
            if job:
                job.remove()
            if fields.get("enabled", True):
                with engine.connect() as conn:
                    row = conn.execute(text("""
                        SELECT id, name, crew_id, cron, inputs, enabled
                        FROM schedules WHERE id = :id
                    """), {"id": schedule_id}).fetchone()
                if row:
                    try:
                        _register_job(row)
                    except Exception as e:
                        logger.error(f"[scheduler] Failed to re-register schedule {schedule_id}: {e}")
            else:
                _update_next_run(schedule_id, None)
    return True


def remove_schedule(schedule_id: int) -> bool:
    """Delete a schedule. Holds _lock so the DELETE+job.remove are atomic."""
    engine = _engine()
    with _lock:
        with engine.connect() as conn:
            result = conn.execute(text("DELETE FROM schedules WHERE id = :id RETURNING id"),
                                  {"id": schedule_id})
            deleted = result.fetchone() is not None
            conn.commit()
        if deleted and _scheduler is not None:
            job = _scheduler.get_job(_job_id(schedule_id))
            if job:
                job.remove()
    return deleted


def toggle_schedule(schedule_id: int, enabled: bool) -> bool:
    return update_schedule(schedule_id, enabled=enabled)


def trigger_now(schedule_id: int) -> Optional[int]:
    """Manually trigger a schedule. Returns the last kickoff_id or None."""
    _run_schedule(schedule_id)
    s = get_schedule(schedule_id)
    return s["last_kickoff_id"] if s else None


def shutdown() -> None:
    """Stop the scheduler (used at process exit)."""
    global _scheduler
    with _lock:
        if _scheduler is not None:
            _scheduler.shutdown(wait=False)
            _scheduler = None
            logger.info("[scheduler] BackgroundScheduler stopped")
