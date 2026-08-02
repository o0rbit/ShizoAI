"""LLM usage metrics for ShizoAI crew/task runs.

Source of truth:
- crew_runs: one row per kickoff
- task_runs: one row per task inside a kickoff
- llm_usage_events: usage deltas captured after each task callback

CrewAI exposes cumulative token usage on Crew.token_usage. We record per-task
usage by taking a delta at each task_callback. If a provider does not report
usage, counters stay at zero; later tokenizer-based estimates can set
usage_is_estimated=True.
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime
from typing import Any, Dict, Iterable, Optional

from sqlalchemy import text

from app.db import operations as db_utils


def _id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:16]}"


def _now_iso() -> str:
    return datetime.utcnow().isoformat()


def _usage_dict(usage: Any) -> Dict[str, int]:
    if usage is None:
        return {
            "successful_requests": 0,
            "prompt_tokens": 0,
            "cached_prompt_tokens": 0,
            "completion_tokens": 0,
            "total_tokens": 0,
        }
    if hasattr(usage, "model_dump"):
        raw = usage.model_dump()
    elif hasattr(usage, "dict"):
        raw = usage.dict()
    elif isinstance(usage, dict):
        raw = usage
    else:
        raw = {k: getattr(usage, k, 0) for k in ("successful_requests", "prompt_tokens", "cached_prompt_tokens", "completion_tokens", "total_tokens")}
    return {
        "successful_requests": int(raw.get("successful_requests") or raw.get("request_count") or 0),
        "prompt_tokens": int(raw.get("prompt_tokens") or 0),
        "cached_prompt_tokens": int(raw.get("cached_prompt_tokens") or 0),
        "completion_tokens": int(raw.get("completion_tokens") or 0),
        "total_tokens": int(raw.get("total_tokens") or 0),
    }


def usage_delta(before: Any, after: Any) -> Dict[str, int]:
    b = _usage_dict(before)
    a = _usage_dict(after)
    return {k: max(0, a.get(k, 0) - b.get(k, 0)) for k in a}


def _count_tokens(text_value: Any) -> int:
    text_value = str(text_value or "")
    if not text_value:
        return 0
    try:
        import tiktoken  # type: ignore
        enc = tiktoken.get_encoding("cl100k_base")
        return len(enc.encode(text_value))
    except Exception:
        # Portable fallback: rough English/German token approximation.
        return max(1, len(text_value) // 4)


def _estimate_task_usage(task_output: Any = None, fallback_task: Any = None) -> Dict[str, int]:
    agent = getattr(fallback_task, "agent", None)
    prompt_parts = [
        getattr(fallback_task, "description", ""),
        getattr(fallback_task, "expected_output", ""),
        getattr(agent, "role", ""),
        getattr(agent, "goal", ""),
        getattr(agent, "backstory", ""),
    ]
    completion_text = getattr(task_output, "raw", None)
    if completion_text is None:
        completion_text = str(task_output or "")
    prompt_tokens = _count_tokens("\n".join(str(p or "") for p in prompt_parts))
    completion_tokens = _count_tokens(completion_text)
    total_tokens = prompt_tokens + completion_tokens
    return {
        "successful_requests": 1 if total_tokens else 0,
        "prompt_tokens": prompt_tokens,
        "cached_prompt_tokens": 0,
        "completion_tokens": completion_tokens,
        "total_tokens": total_tokens,
    }


def ensure_tables() -> None:
    statements = [
        """
        CREATE TABLE IF NOT EXISTS crew_runs (
            id TEXT PRIMARY KEY,
            crew_id TEXT,
            crew_name TEXT,
            status TEXT DEFAULT 'running',
            started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            finished_at TIMESTAMP NULL,
            inputs_json TEXT,
            output_summary TEXT,
            error TEXT,
            llm_request_count INTEGER DEFAULT 0,
            prompt_tokens INTEGER DEFAULT 0,
            cached_prompt_tokens INTEGER DEFAULT 0,
            completion_tokens INTEGER DEFAULT 0,
            total_tokens INTEGER DEFAULT 0,
            estimated_cost DOUBLE PRECISION DEFAULT 0,
            usage_is_estimated BOOLEAN DEFAULT FALSE
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS task_runs (
            id TEXT PRIMARY KEY,
            crew_run_id TEXT,
            crew_id TEXT,
            crew_name TEXT,
            task_id TEXT,
            task_name TEXT,
            agent_id TEXT,
            agent_role TEXT,
            provider TEXT,
            model TEXT,
            status TEXT DEFAULT 'pending',
            started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            finished_at TIMESTAMP NULL,
            llm_request_count INTEGER DEFAULT 0,
            prompt_tokens INTEGER DEFAULT 0,
            cached_prompt_tokens INTEGER DEFAULT 0,
            completion_tokens INTEGER DEFAULT 0,
            total_tokens INTEGER DEFAULT 0,
            estimated_cost DOUBLE PRECISION DEFAULT 0,
            usage_is_estimated BOOLEAN DEFAULT FALSE
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS llm_usage_events (
            id TEXT PRIMARY KEY,
            crew_run_id TEXT,
            task_run_id TEXT,
            crew_id TEXT,
            task_id TEXT,
            agent_id TEXT,
            provider TEXT,
            model TEXT,
            request_type TEXT DEFAULT 'task',
            llm_request_count INTEGER DEFAULT 0,
            prompt_tokens INTEGER DEFAULT 0,
            cached_prompt_tokens INTEGER DEFAULT 0,
            completion_tokens INTEGER DEFAULT 0,
            total_tokens INTEGER DEFAULT 0,
            estimated_cost DOUBLE PRECISION DEFAULT 0,
            usage_is_estimated BOOLEAN DEFAULT FALSE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            raw_json TEXT
        )
        """,
    ]
    with db_utils.get_db_connection() as conn:
        for stmt in statements:
            conn.execute(text(stmt))
        conn.commit()


def split_provider_model(value: Optional[str]) -> tuple[str, str]:
    raw = (value or "").strip()
    if ":" in raw:
        provider, model = raw.split(":", 1)
        return provider.strip(), model.strip()
    if "/" in raw:
        provider, model = raw.split("/", 1)
        return provider.strip(), model.strip()
    return raw or "Unknown", ""


def _task_meta(task: Any) -> Dict[str, Any]:
    agent = getattr(task, "agent", None)
    provider, model = split_provider_model(getattr(agent, "llm_provider_model", None))
    return {
        "task_id": str(getattr(task, "id", "") or ""),
        "task_name": (getattr(task, "description", "") or "Task")[:220],
        "agent_id": str(getattr(agent, "id", "") or ""),
        "agent_role": (getattr(agent, "role", "") or "")[:220],
        "provider": provider,
        "model": model,
    }


def begin_crew_run(crew: Any, inputs: Optional[dict] = None) -> str:
    ensure_tables()
    run_id = _id("CR")
    with db_utils.get_db_connection() as conn:
        conn.execute(
            text(
                """
                INSERT INTO crew_runs (id, crew_id, crew_name, status, started_at, inputs_json)
                VALUES (:id, :crew_id, :crew_name, 'running', CURRENT_TIMESTAMP, :inputs_json)
                """
            ),
            {
                "id": run_id,
                "crew_id": str(getattr(crew, "id", "") or ""),
                "crew_name": getattr(crew, "name", "") or "",
                "inputs_json": json.dumps(inputs or {}, ensure_ascii=False),
            },
        )
        for task in getattr(crew, "tasks", []) or []:
            meta = _task_meta(task)
            conn.execute(
                text(
                    """
                    INSERT INTO task_runs (
                        id, crew_run_id, crew_id, crew_name, task_id, task_name,
                        agent_id, agent_role, provider, model, status, started_at
                    ) VALUES (
                        :id, :crew_run_id, :crew_id, :crew_name, :task_id, :task_name,
                        :agent_id, :agent_role, :provider, :model, 'pending', CURRENT_TIMESTAMP
                    )
                    """
                ),
                {
                    "id": _id("TR"),
                    "crew_run_id": run_id,
                    "crew_id": str(getattr(crew, "id", "") or ""),
                    "crew_name": getattr(crew, "name", "") or "",
                    **meta,
                },
            )
        conn.commit()
    return run_id


def _find_next_task_run(conn, crew_run_id: str, fallback_task_id: str = "") -> Optional[Dict[str, Any]]:
    row = None
    if fallback_task_id:
        row = conn.execute(
            text(
                """
                SELECT * FROM task_runs
                WHERE crew_run_id = :run_id AND task_id = :task_id AND status != 'completed'
                ORDER BY started_at, id LIMIT 1
                """
            ),
            {"run_id": crew_run_id, "task_id": str(fallback_task_id)},
        ).mappings().first()
    if row is None:
        row = conn.execute(
            text(
                """
                SELECT * FROM task_runs
                WHERE crew_run_id = :run_id AND status != 'completed'
                ORDER BY started_at, id LIMIT 1
                """
            ),
            {"run_id": crew_run_id},
        ).mappings().first()
    return dict(row) if row else None


def record_task_usage_delta(
    crew_run_id: str,
    delta: Dict[str, int],
    task_output: Any = None,
    fallback_task: Any = None,
    status: str = "completed",
    usage_is_estimated: bool = False,
) -> Optional[str]:
    ensure_tables()
    fallback_task_id = str(getattr(fallback_task, "id", "") or "")
    if not delta or int(delta.get("total_tokens") or 0) == 0:
        estimated = _estimate_task_usage(task_output=task_output, fallback_task=fallback_task)
        if estimated.get("total_tokens"):
            delta = estimated
            usage_is_estimated = True
    with db_utils.get_db_connection() as conn:
        task_run = _find_next_task_run(conn, crew_run_id, fallback_task_id)
        if not task_run:
            return None
        event_id = _id("LU")
        params = {
            "event_id": event_id,
            "crew_run_id": crew_run_id,
            "task_run_id": task_run["id"],
            "crew_id": task_run.get("crew_id") or "",
            "task_id": task_run.get("task_id") or "",
            "agent_id": task_run.get("agent_id") or "",
            "provider": task_run.get("provider") or "Unknown",
            "model": task_run.get("model") or "",
            "llm_request_count": int(delta.get("successful_requests") or delta.get("llm_request_count") or 0),
            "prompt_tokens": int(delta.get("prompt_tokens") or 0),
            "cached_prompt_tokens": int(delta.get("cached_prompt_tokens") or 0),
            "completion_tokens": int(delta.get("completion_tokens") or 0),
            "total_tokens": int(delta.get("total_tokens") or 0),
            "usage_is_estimated": bool(usage_is_estimated),
            "raw_json": json.dumps({"task_output_type": type(task_output).__name__ if task_output is not None else None}, ensure_ascii=False),
            "status": status,
        }
        # Bug fix (2026-07-30): the schema was migrated to use INTEGER
        # kickoff_id (not the TEXT crew_run_id), and to use aggregate columns
        # kickoff_count / cached_prompt_tokens / estimated_cost / metadata.
        # The old column names were rejected by the DB on every call.
        # We coerce kickoff_id from the crew_run_id string when it parses
        # (e.g. "CR-12" → 12) so historical call sites still work.
        kid_int: Optional[int] = None
        try:
            cr = str(params.get("crew_run_id") or "")
            if cr.isdigit():
                kid_int = int(cr)
            elif cr.startswith("CR-") and cr[3:].isdigit():
                kid_int = int(cr[3:])
        except Exception:
            kid_int = None
        task_run_id_int: Optional[int] = None
        try:
            tr = str(params.get("task_run_id") or "")
            if tr.isdigit():
                task_run_id_int = int(tr)
            elif tr.startswith("TR-") and tr[3:].isdigit():
                task_run_id_int = int(tr[3:])
        except Exception:
            task_run_id_int = None
        insert_params = {
            "crew_id": params.get("crew_id") or None,
            "kickoff_id": kid_int,
            "task_id": params.get("task_id") or None,
            "agent_id": params.get("agent_id") or None,
            "provider": params.get("provider") or "Unknown",
            "model": params.get("model") or "",
            "kickoff_count": int(params.get("llm_request_count") or 0),
            "prompt_tokens": int(params.get("prompt_tokens") or 0),
            "cached_prompt_tokens": int(params.get("cached_prompt_tokens") or 0),
            "completion_tokens": int(params.get("completion_tokens") or 0),
            "total_tokens": int(params.get("total_tokens") or 0),
            "estimated_cost": 0.0,
            "metadata": json.dumps({"usage_is_estimated": bool(params.get("usage_is_estimated", False))}),
        }
        conn.execute(
            text(
                """
                INSERT INTO llm_usage_events (
                    crew_id, kickoff_id, task_id, agent_id,
                    provider, model, kickoff_count, prompt_tokens,
                    cached_prompt_tokens, completion_tokens, total_tokens,
                    estimated_cost, metadata
                ) VALUES (
                    :crew_id, :kickoff_id, :task_id, :agent_id,
                    :provider, :model, :kickoff_count, :prompt_tokens,
                    :cached_prompt_tokens, :completion_tokens, :total_tokens,
                    :estimated_cost, :metadata::jsonb
                )
                """
            ),
            insert_params,
        )
        # Bug fix (2026-07-30): the task_runs table does NOT have
        # llm_request_count / cached_prompt_tokens / usage_is_estimated columns.
        # We store usage data only in llm_usage_events (the canonical table).
        # We still update status + finished_at on the affected task_run.
        if task_run_id_int is not None:
            conn.execute(
                text(
                    """
                    UPDATE task_runs SET
                        status = :status,
                        finished_at = CURRENT_TIMESTAMP
                    WHERE id = :task_run_id
                    """
                ),
                {"status": params.get("status") or "completed",
                 "task_run_id": task_run_id_int},
            )
        conn.commit()
    return event_id


def end_crew_run(crew_run_id: str, status: str, final_usage: Any = None, output_summary: str = "", error: str = "") -> None:
    ensure_tables()
    usage = _usage_dict(final_usage)
    with db_utils.get_db_connection() as conn:
        # Prefer summed per-task usage; if task callbacks did not fire, use final crew usage.
        summed = conn.execute(
            text(
                """
                SELECT
                    COALESCE(SUM(llm_request_count), 0) AS llm_request_count,
                    COALESCE(SUM(prompt_tokens), 0) AS prompt_tokens,
                    COALESCE(SUM(cached_prompt_tokens), 0) AS cached_prompt_tokens,
                    COALESCE(SUM(completion_tokens), 0) AS completion_tokens,
                    COALESCE(SUM(total_tokens), 0) AS total_tokens
                FROM task_runs WHERE crew_run_id = :run_id
                """
            ),
            {"run_id": crew_run_id},
        ).mappings().first()
        totals = dict(summed or {})
        if not totals.get("total_tokens") and usage.get("total_tokens"):
            totals = {
                "llm_request_count": usage["successful_requests"],
                "prompt_tokens": usage["prompt_tokens"],
                "cached_prompt_tokens": usage["cached_prompt_tokens"],
                "completion_tokens": usage["completion_tokens"],
                "total_tokens": usage["total_tokens"],
            }
        conn.execute(
            text(
                """
                UPDATE crew_runs SET
                    status = :status,
                    finished_at = CURRENT_TIMESTAMP,
                    output_summary = :output_summary,
                    error = :error,
                    llm_request_count = :llm_request_count,
                    prompt_tokens = :prompt_tokens,
                    cached_prompt_tokens = :cached_prompt_tokens,
                    completion_tokens = :completion_tokens,
                    total_tokens = :total_tokens
                WHERE id = :run_id
                """
            ),
            {
                "run_id": crew_run_id,
                "status": status,
                "output_summary": (output_summary or "")[:2000],
                "error": (error or "")[:4000],
                **{k: int(totals.get(k) or 0) for k in ("llm_request_count", "prompt_tokens", "cached_prompt_tokens", "completion_tokens", "total_tokens")},
            },
        )
        if status != "completed":
            conn.execute(text("UPDATE task_runs SET status = :status, finished_at = CURRENT_TIMESTAMP WHERE crew_run_id = :run_id AND status != 'completed'"), {"status": status, "run_id": crew_run_id})
        conn.commit()


def get_usage_totals(where_sql: str = "", params: Optional[dict] = None) -> Dict[str, int]:
    ensure_tables()
    sql = """
        SELECT
            COALESCE(SUM(llm_request_count), 0) AS llm_request_count,
            COALESCE(SUM(prompt_tokens), 0) AS prompt_tokens,
            COALESCE(SUM(cached_prompt_tokens), 0) AS cached_prompt_tokens,
            COALESCE(SUM(completion_tokens), 0) AS completion_tokens,
            COALESCE(SUM(total_tokens), 0) AS total_tokens,
            COUNT(*) AS rows
        FROM llm_usage_events
    """
    if where_sql:
        sql += f" WHERE {where_sql}"
    with db_utils.get_db_connection() as conn:
        row = conn.execute(text(sql), params or {}).mappings().first() or {}
    return {k: int(row.get(k) or 0) for k in ("llm_request_count", "prompt_tokens", "cached_prompt_tokens", "completion_tokens", "total_tokens", "rows")}


def usage_by_provider(limit: int = 50) -> list[Dict[str, Any]]:
    ensure_tables()
    with db_utils.get_db_connection() as conn:
        rows = conn.execute(
            text(
                """
                SELECT provider, model,
                       COALESCE(SUM(llm_request_count), 0) AS requests,
                       COALESCE(SUM(prompt_tokens), 0) AS prompt_tokens,
                       COALESCE(SUM(completion_tokens), 0) AS completion_tokens,
                       COALESCE(SUM(total_tokens), 0) AS total_tokens,
                       COUNT(*) AS events
                FROM llm_usage_events
                GROUP BY provider, model
                ORDER BY total_tokens DESC, requests DESC
                LIMIT :limit
                """
            ),
            {"limit": limit},
        ).mappings().all()
    return [dict(r) for r in rows]


def usage_by_task(task_ids: Iterable[str]) -> Dict[str, Dict[str, int]]:
    ids = [str(x) for x in task_ids if str(x)]
    if not ids:
        return {}
    ensure_tables()
    placeholders = {f"id{i}": val for i, val in enumerate(ids)}
    in_clause = ", ".join(f":id{i}" for i in range(len(ids)))
    with db_utils.get_db_connection() as conn:
        rows = conn.execute(
            text(
                f"""
                SELECT task_id,
                       COALESCE(SUM(llm_request_count), 0) AS requests,
                       COALESCE(SUM(prompt_tokens), 0) AS prompt_tokens,
                       COALESCE(SUM(completion_tokens), 0) AS completion_tokens,
                       COALESCE(SUM(total_tokens), 0) AS total_tokens
                FROM llm_usage_events
                WHERE task_id IN ({in_clause})
                GROUP BY task_id
                """
            ),
            placeholders,
        ).mappings().all()
    return {str(r["task_id"]): {k: int(r.get(k) or 0) for k in ("requests", "prompt_tokens", "completion_tokens", "total_tokens")} for r in rows}


def recent_crew_runs(limit: int = 8) -> list[Dict[str, Any]]:
    ensure_tables()
    with db_utils.get_db_connection() as conn:
        rows = conn.execute(
            text(
                """
                SELECT id, crew_name, status, started_at, finished_at,
                       llm_request_count, prompt_tokens, completion_tokens, total_tokens
                FROM crew_runs
                ORDER BY started_at DESC
                LIMIT :limit
                """
            ),
            {"limit": limit},
        ).mappings().all()
    return [dict(r) for r in rows]
