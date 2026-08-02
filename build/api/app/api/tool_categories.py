"""
Tool Categories REST Router (Phase 15 Hardening)
=================================================
Aliases for tool_categories table (Phase 15 parity with OLD).

OLD had both /category/* (templates) and /tool/category/* endpoints.
"""
from __future__ import annotations

import logging
from typing import List
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import text

from app.api.deps import get_current_user
from app.db.database import get_db_connection

logger = logging.getLogger("shizoai.api.tool_categories")
router = APIRouter(prefix="/tool-categories", tags=["tool-categories"])


class ToolCategoryCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: str = ""


class ToolCategory(BaseModel):
    id: int
    name: str
    description: str
    created_at: str


@router.get("", response_model=List[ToolCategory], summary="List tool categories")
async def list_tool_categories_endpoint(
    user: dict = Depends(get_current_user),
):
    with get_db_connection() as conn:
        rows = conn.execute(
            text("SELECT id, name, description, created_at FROM tool_categories ORDER BY name")
        ).mappings().all()
    out = []
    for r in rows:
        d = dict(r)
        # Stringify datetime for Pydantic JSON response_model (Bug #16)
        if hasattr(d.get("created_at"), "isoformat"):
            d["created_at"] = d["created_at"].isoformat()
        out.append(d)
    return out


@router.post("", response_model=ToolCategory, status_code=201, summary="Create tool category")
async def create_tool_category_endpoint(
    payload: ToolCategoryCreate,
    user: dict = Depends(get_current_user),
):
    with get_db_connection() as conn:
        row = conn.execute(
            text("""
                INSERT INTO tool_categories (name, description, created_at)
                VALUES (:name, :description, CURRENT_TIMESTAMP)
                ON CONFLICT (name) DO UPDATE SET description = EXCLUDED.description
                RETURNING id, name, description, created_at
            """),
            payload.model_dump(),
        ).mappings().first()
        conn.commit()
    # Bug #51: sanitize datetime.
    from app.api.deps import _stringify_datetimes as _sd
    return _sd(dict(row))


@router.delete("/{cat_id}", summary="Delete tool category")
async def delete_tool_category_endpoint(
    cat_id: int,
    user: dict = Depends(get_current_user),
):
    # Bug #41: require admin to delete tool categories.
    if not user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Admin only")
    with get_db_connection() as conn:
        result = conn.execute(
            text("DELETE FROM tool_categories WHERE id = :id"),
            {"id": cat_id},
        )
        conn.commit()
    if result.rowcount == 0:
        raise HTTPException(status_code=404, detail="Tool category not found")
    return {"deleted": 1}