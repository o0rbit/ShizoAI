"""
Monitoring REST Router (Phase 10, 2026-07-06)
==============================================
Usage stats + LLM cost tracking.

Backed by `app.monitoring.llm_metrics`.
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import text

from app.api.deps import get_current_user
from app.api.rate_limit_dep import rate_limit_read
from app.api.schemas import LLMUsageEvent, UsageSummary
from app.db.database import get_db_connection

logger = logging.getLogger("shizoai.api.monitoring")
router = APIRouter(prefix="/monitoring", tags=["monitoring"])


@router.get("/usage", response_model=list[LLMUsageEvent], summary="List LLM usage events",
            dependencies=[Depends(rate_limit_read)])
async def list_usage_events(
    user: dict = Depends(get_current_user),
    kickoff_id: Optional[int] = None,
    limit: int = Query(default=100, ge=1, le=1000),
):
    """List recent LLM usage events. Admins see all; users see their own."""
    sql = "SELECT * FROM llm_usage_events WHERE 1=1"
    params = {"limit": limit}
    if kickoff_id is not None:
        sql += " AND kickoff_id = :kid"
        params["kid"] = kickoff_id
    if not user.get("is_admin"):
        sql += " AND user_id = :uid"
        params["uid"] = user["id"]
    sql += " ORDER BY created_at DESC LIMIT :limit"
    with get_db_connection() as conn:
        rows = conn.execute(text(sql), params).mappings().all()
    events = []
    for r in rows:
        d = dict(r)
        for tf in ("created_at",):
            if d.get(tf) and not isinstance(d[tf], str):
                d[tf] = str(d[tf])
        events.append(d)
    return events


@router.get("/usage/summary", response_model=UsageSummary, summary="Get usage summary",
            dependencies=[Depends(rate_limit_read)])
async def usage_summary(
    user: dict = Depends(get_current_user),
    days: int = Query(default=7, ge=1, le=90, description="Days to aggregate"),
):
    """Aggregate token usage + cost over the last N days."""
    sql = """
        SELECT provider, model,
               SUM(prompt_tokens)::int AS prompt_tokens,
               SUM(completion_tokens)::int AS completion_tokens,
               SUM(total_tokens)::int AS total_tokens,
               SUM(COALESCE(cost_usd, 0))::float AS cost_usd,
               COUNT(*) AS kickoff_count
        FROM llm_usage_events
        WHERE created_at >= :since
          {user_clause}
        GROUP BY provider, model
        ORDER BY total_tokens DESC
    """
    user_clause = "" if user.get("is_admin") else "AND user_id = :uid"
    params = {"since": datetime.utcnow() - timedelta(days=days)}
    if not user.get("is_admin"):
        params["uid"] = user["id"]
    with get_db_connection() as conn:
        rows = conn.execute(text(sql.format(user_clause=user_clause)), params).mappings().all()
    total_prompt = sum(r["prompt_tokens"] or 0 for r in rows)
    total_completion = sum(r["completion_tokens"] or 0 for r in rows)
    total_tokens = sum(r["total_tokens"] or 0 for r in rows)
    total_cost = sum(r["cost_usd"] or 0.0 for r in rows)
    by_provider = {}
    by_model = {}
    for r in rows:
        prov = r["provider"]
        mod = r["model"]
        by_provider.setdefault(prov, {"prompt_tokens": 0, "completion_tokens": 0,
                                      "total_tokens": 0, "cost_usd": 0.0, "kickoff_count": 0})
        by_provider[prov]["prompt_tokens"] += r["prompt_tokens"] or 0
        by_provider[prov]["completion_tokens"] += r["completion_tokens"] or 0
        by_provider[prov]["total_tokens"] += r["total_tokens"] or 0
        by_provider[prov]["cost_usd"] += r["cost_usd"] or 0.0
        by_provider[prov]["kickoff_count"] += r["kickoff_count"] or 0
        by_model.setdefault(mod, {"prompt_tokens": 0, "completion_tokens": 0,
                                  "total_tokens": 0, "cost_usd": 0.0, "kickoff_count": 0,
                                  "provider": prov})
        by_model[mod]["prompt_tokens"] += r["prompt_tokens"] or 0
        by_model[mod]["completion_tokens"] += r["completion_tokens"] or 0
        by_model[mod]["total_tokens"] += r["total_tokens"] or 0
        by_model[mod]["cost_usd"] += r["cost_usd"] or 0.0
        by_model[mod]["kickoff_count"] += r["kickoff_count"] or 0
    return UsageSummary(
        period_start=str(params["since"]),
        period_end=str(datetime.utcnow()),
        total_prompt_tokens=total_prompt,
        total_completion_tokens=total_completion,
        total_tokens=total_tokens,
        total_cost_usd=total_cost,
        by_provider=by_provider,
        by_model=by_model,
        kickoff_count=sum(by_provider[p]["kickoff_count"] for p in by_provider),
    )


@router.get("/health/detailed", summary="Detailed health check",
            dependencies=[Depends(rate_limit_read)])
async def detailed_health(
    user: dict = Depends(get_current_user),
):
    """Component-by-component health (DB, Redis, scheduler, OAuth)."""
    from app.monitoring.health import get_detailed_health
    return get_detailed_health(user_id=user["id"])