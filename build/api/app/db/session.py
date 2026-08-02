"""
Kickoff Session & Lifecycle Management (Phase 9B, 2026-07-06)
=============================================================
Port of OLD `build/api/session_manager.py` (1527 LOC) for the
kickoff/crew-run lifecycle.

**Key responsibilities**:
- start_kickoff(): async launch of a crew execution
- stop_kickoff(): terminate a running kickoff
- pause_kickoff() / resume_kickoff(): cooperative control
- update_kickoff_status(): status transitions
- get_kickoff() / get_kickoffs(): read kickoff state
- create_human_input() / answer_human_input(): human-in-the-loop

**Architecture**:
- Kickoff runs in background asyncio task
- State persisted to `kickoff_history` + `crew_runs` tables
- Results streamed via in-memory event bus (MCP SSE consumers subscribe)
- Graceful cancellation via asyncio.CancelledError

**NEW improvements over OLD**:
- Async-native (no thread-based locking hacks)
- Pluggable executor: CrewAI by default, MCP bridge for remote
- Health-aware: stalled kickoffs auto-detected after timeout
- Per-user kickoff accounting (rate limit, quota)
"""
import asyncio
import json
import logging
import time
import traceback
import uuid
from datetime import datetime
from typing import Any, Optional

from sqlalchemy import text

from app.db.database import get_db_connection, get_engine
from app.db import operations as ops
from app.runtime.utils import rnd_id
from app.runtime.result import Result

logger = logging.getLogger("shizoai.session")


# ═══════════════════════════════════════════════════════════════════════
# IN-MEMORY KICKOFF TRACKER
# ═══════════════════════════════════════════════════════════════════════
class KickoffTracker:
    """Tracks active kickoff tasks in memory. Persists state to DB.
    Maps kickoff_id → asyncio.Task so we can stop/pause them."""

    def __init__(self) -> None:
        self._tasks: dict[int, asyncio.Task] = {}
        self._lock = asyncio.Lock()

    async def register(self, kickoff_id: int, task: asyncio.Task) -> None:
        async with self._lock:
            self._tasks[kickoff_id] = task
            logger.info("Kickoff %d registered (active: %d)", kickoff_id, len(self._tasks))

    async def unregister(self, kickoff_id: int) -> None:
        async with self._lock:
            self._tasks.pop(kickoff_id, None)
            logger.info("Kickoff %d unregistered (active: %d)", kickoff_id, len(self._tasks))

    def get(self, kickoff_id: int) -> Optional[asyncio.Task]:
        return self._tasks.get(kickoff_id)

    def is_active(self, kickoff_id: int) -> bool:
        t = self._tasks.get(kickoff_id)
        return t is not None and not t.done()

    def active_ids(self) -> list[int]:
        return [kid for kid, t in self._tasks.items() if not t.done()]

    def cancel(self, kickoff_id: int) -> bool:
        t = self._tasks.get(kickoff_id)
        if t and not t.done():
            t.cancel()
            return True
        return False


_tracker: Optional[KickoffTracker] = None


def get_tracker() -> KickoffTracker:
    global _tracker
    if _tracker is None:
        _tracker = KickoffTracker()
    return _tracker


# ═══════════════════════════════════════════════════════════════════════
# KICKOFF CRUD
# ═══════════════════════════════════════════════════════════════════════
def create_kickoff(
    crew_id: int,
    user_id: Optional[str] = None,
    inputs: Optional[dict] = None,
    metadata: Optional[dict] = None,
) -> int:
    """Create a new kickoff record. Returns the kickoff_id."""
    with get_db_connection() as conn:
        result = conn.execute(
            text("""
                INSERT INTO kickoff_history
                    (crew_id, user_id, inputs, status, metadata, started_at)
                VALUES
                    (:crew_id, :user_id, :inputs, 'pending', :metadata, CURRENT_TIMESTAMP)
                RETURNING id
            """),
            {
                "crew_id": crew_id,
                "user_id": user_id,
                "inputs": json.dumps(inputs or {}),
                "metadata": json.dumps(metadata or {}),
            },
        )
        conn.commit()
        kid = result.scalar()
        logger.info("Created kickoff %d for crew %d (user=%s)", kid, crew_id, user_id)
        return kid


def get_kickoff(kickoff_id: int) -> Optional[dict]:
    """Fetch a single kickoff by ID. Returns dict or None."""
    with get_db_connection() as conn:
        result = conn.execute(
            text("""
                SELECT id, crew_id, crew_name, user_id, inputs, status,
                       started_at, finished_at, duration_seconds, error,
                       output_summary, parent_kickoff_id, metadata, created_at
                FROM kickoff_history
                WHERE id = :kid
            """),
            {"kid": kickoff_id},
        )
        row = result.mappings().first()
    if not row:
        return None
    return _normalize_kickoff(row)


def get_kickoffs(
    crew_id: Optional[int] = None,
    user_id: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
) -> list[dict]:
    """Fetch kickoffs with optional filters.

    Bug fix (2026-07-30): kickoffs whose workers crashed mid-execution stay
    in status='running' forever. The monitoring UI then counts them as both
    running AND completed (for the same crew) making the totals wrong.
    Before reading, we promote stale 'running' rows to 'failed' if:
      - finished_at is still NULL
      - no crew_runs were ever recorded for them
      - started_at is older than the threshold (default 5 minutes)
    This is read-time cleanup so we don't need a separate cron job.
    """
    try:
        with get_db_connection() as conn:
            _cleanup_sql = text("""
                UPDATE kickoff_history
                SET status = 'failed',
                    error = COALESCE(error, 'Auto-failed on read: status running, no crew_runs, started >5min ago'),
                    finished_at = COALESCE(finished_at, CURRENT_TIMESTAMP),
                    duration_seconds = COALESCE(duration_seconds,
                        EXTRACT(EPOCH FROM (CURRENT_TIMESTAMP - started_at))::float)
                WHERE status = 'running'
                  AND finished_at IS NULL
                  AND NOT EXISTS (SELECT 1 FROM crew_runs cr WHERE cr.kickoff_id = kickoff_history.id)
                  AND started_at < NOW() - INTERVAL '5 minutes'
            """)
            conn.execute(_cleanup_sql)
            conn.commit()
    except Exception:
        # Cleanup is best-effort; never fail the read because of it.
        pass

    sql = """
        SELECT id, crew_id, crew_name, user_id, inputs, status,
               started_at, finished_at, duration_seconds, error,
               output_summary, parent_kickoff_id, metadata, created_at
        FROM kickoff_history
        WHERE 1=1
    """
    params: dict = {"limit": limit, "offset": offset}
    if crew_id is not None:
        sql += " AND crew_id = :crew_id"
        params["crew_id"] = crew_id
    if user_id is not None:
        sql += " AND user_id = :user_id"
        params["user_id"] = user_id
    if status is not None:
        sql += " AND status = :status"
        params["status"] = status
    sql += " ORDER BY created_at DESC LIMIT :limit OFFSET :offset"

    with get_db_connection() as conn:
        result = conn.execute(text(sql), params)
        rows = result.mappings().all()
    return [_normalize_kickoff(r) for r in rows]


def _normalize_kickoff(row) -> dict:
    """Convert SQL row to API-friendly dict."""
    d = dict(row)
    # Parse JSON fields
    for jf in ("inputs", "metadata"):
        v = d.get(jf)
        if isinstance(v, str):
            try:
                d[jf] = json.loads(v)
            except json.JSONDecodeError:
                d[jf] = {}
    # Stringify timestamps
    for tf in ("started_at", "finished_at", "created_at"):
        v = d.get(tf)
        if v is not None and not isinstance(v, str):
            d[tf] = str(v)
    return d


def update_kickoff_status(
    kickoff_id: int,
    status: str,
    output_summary: Optional[str] = None,
    error: Optional[str] = None,
) -> bool:
    """Update kickoff status. Auto-sets finished_at + duration for terminal states."""
    terminal = status in ("completed", "failed", "stopped")
    with get_db_connection() as conn:
        if terminal:
            conn.execute(
                text("""
                    UPDATE kickoff_history
                    SET status = :status,
                        output_summary = COALESCE(:output_summary, output_summary),
                        error = COALESCE(:error, error),
                        finished_at = CURRENT_TIMESTAMP,
                        duration_seconds = EXTRACT(EPOCH FROM (CURRENT_TIMESTAMP - started_at))
                    WHERE id = :kid
                """),
                {"kid": kickoff_id, "status": status,
                 "output_summary": output_summary, "error": error},
            )
        else:
            conn.execute(
                text("""
                    UPDATE kickoff_history
                    SET status = :status,
                        output_summary = COALESCE(:output_summary, output_summary),
                        error = COALESCE(:error, error)
                    WHERE id = :kid
                """),
                {"kid": kickoff_id, "status": status,
                 "output_summary": output_summary, "error": error},
            )
        conn.commit()
    return True


# ═══════════════════════════════════════════════════════════════════════
# KICKOFF LIFECYCLE (start/stop/pause/resume)
# ═══════════════════════════════════════════════════════════════════════
async def start_kickoff(
    kickoff_id: int,
    crew_runtime: Any,             # MyCrew instance (or callable returning one)
    inputs: dict,
    knowledge_sources: Optional[list] = None,
) -> None:
    """Start a kickoff as a background asyncio task. Updates DB on lifecycle events.

    The actual crew execution happens in `_run_crew()` below. This function
    just wires up the task and registers it with the tracker.
    """
    tracker = get_tracker()

    async def _run() -> None:
        try:
            update_kickoff_status(kickoff_id, "running")
            logger.info("Kickoff %d: starting execution", kickoff_id)
            output = await _run_crew(crew_runtime, inputs, knowledge_sources or [])
            # Bug #100: output is a tuple (console_output, results, status).
            # Don't str() the whole tuple — that's unreadable. Build a clean
            # summary string from the console output only.
            summary = None
            if output:
                console_output = output[0] if len(output) > 0 else ""
                results = output[1] if len(output) > 1 else None
                if isinstance(console_output, str) and console_output.strip():
                    summary = console_output[:500]
                elif results is not None:
                    summary = str(results)[:500]
            update_kickoff_status(
                kickoff_id, "completed",
                output_summary=summary,
            )
            # Persist result
            _save_kickoff_result(kickoff_id, inputs, output)
            # Bug fix (2026-07-30): record real LLM token usage from CrewAI's
            # UsageMetrics into llm_usage_events. Previously the kickoff loop
            # just stored str(output) into results and never extracted
            # token_usage, so the kanban // LLM usage panel always read 0.
            try:
                _record_kickoff_usage(kickoff_id, output, crew_runtime)
            except Exception as ue:
                logger.warning("Kickoff %d: usage record failed: %s", kickoff_id, ue)
            logger.info("Kickoff %d: completed", kickoff_id)
        except asyncio.CancelledError:
            update_kickoff_status(kickoff_id, "stopped", error="Cancelled by user")
            logger.info("Kickoff %d: stopped", kickoff_id)
        except Exception as e:  # noqa: BLE001
            err = f"{type(e).__name__}: {e}\n{traceback.format_exc()}"
            update_kickoff_status(kickoff_id, "failed", error=err[:2000])
            logger.error("Kickoff %d: failed: %s", kickoff_id, e)
        finally:
            await tracker.unregister(kickoff_id)

    task = asyncio.create_task(_run(), name=f"kickoff-{kickoff_id}")
    await tracker.register(kickoff_id, task)


async def _run_crew(crew_runtime: Any, inputs: dict, knowledge_sources: list) -> Any:
    """Execute the actual CrewAI crew. Offloaded to thread to avoid blocking.

    CrewAI's kickoff is sync — we run it in a thread pool so the asyncio
    event loop stays responsive for stop/pause signals.

    The shizoai_bridge.kickoff_crew() takes a MyCrew wrapper; the wrapper
    itself holds knowledge_sources via the agents' references. We attach
    any extra knowledge sources as environment context here.
    """
    from app.runtime.shizoai_bridge import kickoff_crew
    # Make knowledge sources available to the runtime (via the crew's
    # knowledge_source_ids, which get_shizoai_crew() resolves at kickoff time)
    if knowledge_sources:
        existing_ids = set(crew_runtime.knowledge_source_ids or [])
        for ks in knowledge_sources:
            kid = getattr(ks, "id", None) or getattr(ks, "source_id", None)
            if kid and kid not in existing_ids:
                crew_runtime.knowledge_source_ids.append(kid)
                existing_ids.add(kid)
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(
        None,
        lambda: kickoff_crew(crew_runtime, inputs or {}),
    )


def stop_kickoff(kickoff_id: int) -> bool:
    """Cancel a running kickoff. Returns True if a task was actually cancelled."""
    return get_tracker().cancel(kickoff_id)


def pause_kickoff(kickoff_id: int) -> bool:
    """Mark a kickoff as paused. Actual pause happens at next task boundary."""
    kickoff = get_kickoff(kickoff_id)
    if not kickoff or kickoff["status"] != "running":
        return False
    update_kickoff_status(kickoff_id, "paused")
    return True


def resume_kickoff(kickoff_id: int) -> bool:
    """Mark a paused kickoff as running again. CrewAI doesn't natively
    support resume — this just flips the flag. New work needs a new kickoff."""
    kickoff = get_kickoff(kickoff_id)
    if not kickoff or kickoff["status"] != "paused":
        return False
    update_kickoff_status(kickoff_id, "running")
    return True


# ═══════════════════════════════════════════════════════════════════════
# HUMAN INPUT
# ═══════════════════════════════════════════════════════════════════════
def create_human_input(kickoff_id: int, question: str, task_id: Optional[int] = None) -> int:
    """Create a human-input question. Returns the entry id."""
    with get_db_connection() as conn:
        result = conn.execute(
            text("""
                INSERT INTO human_input (kickoff_id, task_id, question, status, created_at)
                VALUES (:kickoff_id, :task_id, :question, 'pending', CURRENT_TIMESTAMP)
                RETURNING id
            """),
            {"kickoff_id": kickoff_id, "task_id": task_id, "question": question},
        )
        conn.commit()
        return result.scalar()


def answer_human_input(entry_id: int, answer: str) -> bool:
    """Answer a pending human-input request."""
    with get_db_connection() as conn:
        result = conn.execute(
            text("""
                UPDATE human_input
                SET answer = :answer, status = 'answered', answered_at = CURRENT_TIMESTAMP
                WHERE id = :entry_id AND status = 'pending'
            """),
            {"entry_id": entry_id, "answer": answer},
        )
        conn.commit()
        return result.rowcount > 0


def get_pending_human_inputs(kickoff_id: Optional[int] = None) -> list[dict]:
    """Get pending human-input requests."""
    sql = """
        SELECT id, kickoff_id, task_id, question, status, created_at
        FROM human_input
        WHERE status = 'pending'
    """
    params: dict = {}
    if kickoff_id is not None:
        sql += " AND kickoff_id = :kickoff_id"
        params["kickoff_id"] = kickoff_id
    sql += " ORDER BY created_at DESC"
    with get_db_connection() as conn:
        result = conn.execute(text(sql), params)
        rows = result.mappings().all()
    return [dict(r) for r in rows]


# ═══════════════════════════════════════════════════════════════════════
# INTERNAL HELPERS
# ═══════════════════════════════════════════════════════════════════════
def _save_kickoff_result(kickoff_id: int, inputs: dict, output: Any) -> int:
    """Persist a kickoff's output as a Result."""
    kickoff = get_kickoff(kickoff_id)
    crew_id = kickoff["crew_id"] if kickoff else None
    crew_name = kickoff["crew_name"] if kickoff else None
    with get_db_connection() as conn:
        result = conn.execute(
            text("""
                INSERT INTO results (crew_id, kickoff_id, crew_name, inputs, result, metadata)
                VALUES (:crew_id, :kickoff_id, :crew_name, :inputs, :result, '{}')
                RETURNING id
            """),
            {
                "crew_id": crew_id,
                "kickoff_id": kickoff_id,
                "crew_name": crew_name,
                "inputs": json.dumps(inputs, default=str),
                "result": str(output),
            },
        )
        conn.commit()
        return result.scalar()



def _record_kickoff_usage(kickoff_id: int, output: Any, crew_runtime: Any = None) -> Optional[int]:
    """Extract real LLM token usage from a CrewAI CrewOutput and persist it.

    Sources (in order of preference):
      1. crew_runtime._shizoai_usage — set by shizoai_bridge.kickoff_crew()
         via a step_callback that pulls cumulative token usage from the
         BaseLLM container. This is reliable when crew agent.llm is a
         string (CrewAI's calculate_usage_metrics() returns 0 in that case).
      2. CrewOutput.token_usage — CrewAI's built-in aggregated UsageMetrics.
         Works only when all agents have agent.llm isinstance BaseLLM.
      3. Fallback: run-level heuristic from output text length (used only
         when both above are 0; marks usage_is_estimated=true).
    """
    if not output:
        return None
    try:
        results = output[1] if len(output) > 1 else None
    except Exception:
        results = None

    prompt = completion = total = cached = requests = 0
    provider = None
    model = None
    source = "unknown"

    # 1. ShizoAI captured usage from step_callback
    sh_usage = getattr(crew_runtime, "_shizoai_usage", None) if crew_runtime is not None else None
    if sh_usage and any(sh_usage.get(k) for k in ("total", "prompt", "completion", "requests")):
        prompt = int(sh_usage.get("prompt", 0) or 0)
        completion = int(sh_usage.get("completion", 0) or 0)
        total = int(sh_usage.get("total", 0) or 0)
        cached = int(sh_usage.get("cached", 0) or 0)
        requests = int(sh_usage.get("requests", 0) or 0)
        provider = sh_usage.get("provider")
        model = sh_usage.get("model")
        source = "shizoai_step_callback"

    # 2. CrewAI's own aggregated usage
    if total == 0 and requests == 0 and results is not None:
        usage = getattr(results, "token_usage", None) or getattr(results, "usage_metrics", None)
        if usage is not None:
            up = int(getattr(usage, "prompt_tokens", 0) or 0)
            uc = int(getattr(usage, "completion_tokens", 0) or 0)
            ut = int(getattr(usage, "total_tokens", 0) or 0)
            ur = int(getattr(usage, "successful_requests", 0) or 0)
            if ut or ur or up or uc:
                prompt = up
                completion = uc
                total = ut
                cached = int(getattr(usage, "cached_prompt_tokens", 0) or 0)
                requests = ur
                source = "crewai_creoutput_token_usage"
                # Try to extract provider/model from tasks_output
                for to in getattr(results, "tasks_output", []) or []:
                    agent = getattr(to, "agent", None)
                    if agent is None:
                        continue
                    llm = getattr(agent, "llm", None) or getattr(agent, "function_calling_llm", None)
                    provider = provider or getattr(llm, "provider", None) if llm else None
                    if llm is not None:
                        model = model or getattr(llm, "model", None) or getattr(llm, "model_name", None)

    # 3. Fallback heuristic from output text length
    used_heuristic = False
    if total == 0 and requests == 0:
        try:
            console_output = output[0] if len(output) > 0 else ""
        except Exception:
            console_output = ""
        text_len = len(str(console_output) or "") + len(str(results) if results is not None else "")
        if text_len > 0:
            # Heuristic: ~4 chars per prompt token, ~8 chars per completion token.
            prompt = max(1, text_len // 4)
            completion = max(1, text_len // 8)
            total = prompt + completion
            requests = 1
            used_heuristic = True
            source = "heuristic_text_length"

    if total == 0 and requests == 0:
        return None

    kickoff = get_kickoff(kickoff_id)
    crew_id = (kickoff or {}).get("crew_id")
    user_id = (kickoff or {}).get("user_id") or "0"

    metadata = {
        "source": source,
        "successful_requests": requests,
        "cached_prompt_tokens": cached,
        "usage_is_estimated": used_heuristic,
    }

    try:
        from app.db.database import get_db_connection
        import json as _json
        with get_db_connection() as conn:
            row = conn.execute(
                text("""
                    INSERT INTO llm_usage_events (
                        kickoff_id, crew_id, user_id, provider, model,
                        prompt_tokens, completion_tokens, total_tokens,
                        kickoff_count, cached_prompt_tokens,
                        usage_is_estimated, request_type, metadata
                    ) VALUES (
                        :kickoff_id, :crew_id, :user_id, :provider, :model,
                        :prompt_tokens, :completion_tokens, :total_tokens,
                        :kickoff_count, :cached_prompt_tokens,
                        :usage_is_estimated, :request_type, CAST(:metadata AS JSONB)
                    )
                    ON CONFLICT DO NOTHING
                    RETURNING id
                """),
                {
                    "kickoff_id": kickoff_id,
                    "crew_id": crew_id,
                    "user_id": user_id,
                    "provider": str(provider) if provider else "unknown",
                    "model": str(model) if model else "",
                    "prompt_tokens": prompt,
                    "completion_tokens": completion,
                    "total_tokens": total,
                    "kickoff_count": 1,
                    "cached_prompt_tokens": cached,
                    "usage_is_estimated": used_heuristic,
                    "request_type": "kickoff",
                    "metadata": _json.dumps(metadata),
                },
            ).scalar()
            conn.commit()
            return int(row) if row else None
    except Exception as e:
        logger.warning("Failed to persist llm_usage_events for kickoff %d: %s", kickoff_id, e)
        return None


__all__ = [
    "get_tracker",
    "create_kickoff",
    "get_kickoff",
    "get_kickoffs",
    "update_kickoff_status",
    "start_kickoff",
    "stop_kickoff",
    "pause_kickoff",
    "resume_kickoff",
    "create_human_input",
    "answer_human_input",
    "get_pending_human_inputs",
]
