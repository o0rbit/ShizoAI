"""
Task REST Router (Phase 10, 2026-07-06)
=========================================
Standard CRUD for tasks.
"""
from __future__ import annotations

import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import PaginationDep, get_current_user, ensure_owner, user_filter
from app.api.rate_limit_dep import rate_limit_write
from app.api.schemas import Task, TaskCreate, TaskUpdate, CountResponse
from app.crud.entities import (
    create_task, get_task, list_tasks, update_task, delete_task,
)

logger = logging.getLogger("shizoai.api.tasks")
router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.get("", response_model=list[Task], summary="List tasks")
async def list_tasks_endpoint(
    pagination: PaginationDep,
    user: dict = Depends(get_current_user),
    crew_id: Optional[int] = None,
):
    """List tasks. Optional `crew_id` filter."""
    return list_tasks(
        user_id=user_filter(user),
        crew_id=crew_id,
        limit=pagination.limit,
        offset=pagination.offset,
    )


@router.post("", response_model=Task, status_code=status.HTTP_201_CREATED, summary="Create task", dependencies=[Depends(rate_limit_write)])
async def create_task_endpoint(
    payload: TaskCreate,
    user: dict = Depends(get_current_user),
):
    return create_task(user_id=user["id"], **payload.model_dump())


@router.get("/{task_id}", response_model=Task, summary="Get task")
async def get_task_endpoint(
    task_id: int,
    user: dict = Depends(get_current_user),
):
    task = get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    ensure_owner(user, task.get("user_id"))
    return task


@router.patch("/{task_id}", response_model=Task, dependencies=[Depends(rate_limit_write)])
async def update_task_endpoint(
    task_id: int,
    payload: TaskUpdate,
    user: dict = Depends(get_current_user),
):
    task = get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    ensure_owner(user, task.get("user_id"))
    updated = update_task(task_id, **payload.model_dump(exclude_unset=True))
    if not updated:
        raise HTTPException(status_code=404, detail="Task not found after update")
    return updated


@router.delete("/{task_id}", response_model=CountResponse, dependencies=[Depends(rate_limit_write)])
async def delete_task_endpoint(
    task_id: int,
    user: dict = Depends(get_current_user),
):
    task = get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    ensure_owner(user, task.get("user_id"))
    ok = delete_task(task_id)
    return CountResponse(count=1 if ok else 0)