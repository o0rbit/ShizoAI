"""
Agent REST Router (Phase 10, 2026-07-06)
=========================================
Standard CRUD for agents.

Same pattern as crews — see crews.py for detailed comments.
"""
from __future__ import annotations

import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import PaginationDep, get_current_user, ensure_owner, user_filter
from app.api.rate_limit_dep import rate_limit_write
from app.api.schemas import Agent, AgentCreate, AgentUpdate, CountResponse
from app.crud.entities import (
    create_agent, get_agent, list_agents, update_agent, delete_agent,
)

logger = logging.getLogger("shizoai.api.agents")
router = APIRouter(prefix="/agents", tags=["agents"])


@router.get("", response_model=list[Agent], summary="List agents")
async def list_agents_endpoint(
    pagination: PaginationDep,
    user: dict = Depends(get_current_user),
    crew_id: Optional[int] = None,
):
    """List agents. Optional `crew_id` filter."""
    return list_agents(
        user_id=user_filter(user),
        crew_id=crew_id,
        limit=pagination.limit,
        offset=pagination.offset,
    )


@router.post("", response_model=Agent, status_code=status.HTTP_201_CREATED, summary="Create agent", dependencies=[Depends(rate_limit_write)])
async def create_agent_endpoint(
    payload: AgentCreate,
    user: dict = Depends(get_current_user),
):
    """Create a new agent. Optional `crew_id` links it to a crew."""
    return create_agent(user_id=user["id"], **payload.model_dump(exclude={"crew_id"}) | {"crew_id": payload.crew_id})


@router.get("/{agent_id}", response_model=Agent, summary="Get agent")
async def get_agent_endpoint(
    agent_id: int,
    user: dict = Depends(get_current_user),
):
    agent = get_agent(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    ensure_owner(user, agent.get("user_id"))
    return agent


@router.patch("/{agent_id}", response_model=Agent, dependencies=[Depends(rate_limit_write)])
async def update_agent_endpoint(
    agent_id: int,
    payload: AgentUpdate,
    user: dict = Depends(get_current_user),
):
    agent = get_agent(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    ensure_owner(user, agent.get("user_id"))
    updated = update_agent(agent_id, **payload.model_dump(exclude_unset=True))
    if not updated:
        raise HTTPException(status_code=404, detail="Agent not found after update")
    return updated


@router.delete("/{agent_id}", response_model=CountResponse, dependencies=[Depends(rate_limit_write)])
async def delete_agent_endpoint(
    agent_id: int,
    user: dict = Depends(get_current_user),
):
    agent = get_agent(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    ensure_owner(user, agent.get("user_id"))
    ok = delete_agent(agent_id)
    return CountResponse(count=1 if ok else 0)