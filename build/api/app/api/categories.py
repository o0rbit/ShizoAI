"""
Categories REST Router (Phase 15 Hardening, 2026-07-06)
=======================================================
CRUD for template_categories + tool_categories.

Phase 15 goal: parity with OLD Streamlit CategoryManager.
"""
from __future__ import annotations

import logging
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import text

from app.api.deps import get_current_user
from app.api.rate_limit_dep import rate_limit_write
from app.api.schemas import CountResponse
from app.db.database import get_db_connection
def _stringify_datetimes(d: dict) -> dict:
    """Convert datetime fields in a row-dict to ISO strings (Pydantic JSON compat)."""
    for _k in ("created_at", "updated_at"):
        if _k in d and hasattr(d[_k], "isoformat"):
            d[_k] = d[_k].isoformat()
    return d




logger = logging.getLogger("shizoai.api.categories")
router = APIRouter(prefix="/categories", tags=["categories"])


# ── Schemas ──
class CategoryCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: str = ""
    category_type: str = Field("template", pattern="^(template|tool)$")


class CategoryUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = None


class Category(BaseModel):
    id: int
    name: str
    description: Optional[str] = ""
    category_type: str
    created_at: str
    updated_at: Optional[str] = None


@router.get("", response_model=List[Category], summary="List categories")
async def list_categories_endpoint(
    category_type: Optional[str] = None,
    user: dict = Depends(get_current_user),
):
    sql = "SELECT id, name, description, category_type, created_at, updated_at FROM template_categories"
    if category_type:
        sql += " WHERE category_type = :category_type"
    sql += " ORDER BY name"
    with get_db_connection() as conn:
        rows = conn.execute(text(sql), {"category_type": category_type}).mappings().all()
    out = []
    for r in rows:
        d = dict(r)
        for k in ("created_at", "updated_at"):
            if d.get(k) is not None and not isinstance(d[k], str):
                d[k] = str(d[k])
        out.append(d)
    return out


@router.get("/{cat_id}", response_model=Category, summary="Get category")
async def get_category_endpoint(
    cat_id: int,
    user: dict = Depends(get_current_user),
):
    with get_db_connection() as conn:
        row = conn.execute(
            text("SELECT id, name, description, category_type, created_at, updated_at FROM template_categories WHERE id = :id"),
            {"id": cat_id},
        ).mappings().first()
    if not row:
        raise HTTPException(status_code=404, detail="Category not found")
    d = dict(row)
    for k in ("created_at", "updated_at"):
        if d.get(k) is not None and not isinstance(d[k], str):
            d[k] = str(d[k])
    return d


@router.post("", response_model=Category, status_code=201, summary="Create category",
             dependencies=[Depends(rate_limit_write)])
async def create_category_endpoint(
    payload: CategoryCreate,
    user: dict = Depends(get_current_user),
):
    try:
        with get_db_connection() as conn:
            row = conn.execute(
                text("""
                    INSERT INTO template_categories (name, description, category_type, created_at, updated_at)
                    VALUES (:name, :description, :category_type, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                    ON CONFLICT (name) DO UPDATE
                    SET description = EXCLUDED.description,
                        updated_at = CURRENT_TIMESTAMP
                    RETURNING id, name, description, category_type, created_at, updated_at
                """),
                payload.model_dump(),
            ).mappings().first()
            conn.commit()
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    return _stringify_datetimes(dict(row))


@router.patch("/{cat_id}", response_model=Category, summary="Update category")
async def update_category_endpoint(
    cat_id: int,
    payload: CategoryUpdate,
    user: dict = Depends(get_current_user),
):
    # Bug #46: require admin to update categories.
    if not user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Admin only")
    sets, params = [], {"id": cat_id}
    for k, v in payload.model_dump(exclude_unset=True).items():
        sets.append(f"{k} = :{k}")
        params[k] = v
    if not sets:
        raise HTTPException(status_code=400, detail="No fields to update")
    sets.append("updated_at = CURRENT_TIMESTAMP")
    with get_db_connection() as conn:
        row = conn.execute(
            text(f"""
                UPDATE template_categories SET {', '.join(sets)}
                WHERE id = :id
                RETURNING id, name, description, category_type, created_at, updated_at
            """),
            params,
        ).mappings().first()
        conn.commit()
    if not row:
        raise HTTPException(status_code=404, detail="Category not found")
    d = dict(row)
    for k in ("created_at", "updated_at"):
        if d.get(k) is not None and not isinstance(d[k], str):
            d[k] = str(d[k])
    return d


@router.delete("/{cat_id}", summary="Delete category", response_model=Dict[str, int],
               dependencies=[Depends(rate_limit_write)])
async def delete_category_endpoint(
    cat_id: int,
    user: dict = Depends(get_current_user),
):
    # Bug #38: ensure admin ownership before delete (was missing entirely).
    if not user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Admin only")
    with get_db_connection() as conn:
        # Bug #86: crew_templates.category_id FK points at template_categories.id
        # with no ON DELETE clause. Deleting a category that has templates
        # referencing it crashes with ForeignKeyViolation. Return 409 instead.
        ref_count = conn.execute(
            text("SELECT COUNT(*) AS n FROM crew_templates WHERE category_id = :id"),
            {"id": cat_id},
        ).scalar() or 0
        if ref_count > 0:
            raise HTTPException(
                status_code=409,
                detail=(f"Cannot delete category {cat_id}: "
                        f"{ref_count} crew_templates still reference it. "
                        f"Reassign or delete those first."),
            )
        result = conn.execute(
            text("DELETE FROM template_categories WHERE id = :id"),
            {"id": cat_id},
        )
        conn.commit()
        if result.rowcount == 0:
            raise HTTPException(status_code=404, detail="Category not found")
    return {"deleted": 1}