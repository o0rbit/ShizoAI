"""
User Management REST Router (Phase 11, 2026-07-06)
==================================================
Admin-only user CRUD.

Phase 11: Replaces scattered user-mgmt endpoints in mcp_routes.py
and the OLD pg_users.py.

Note: The Phase 7 BetterAuth already exposes /api/auth/login,
/me, /logout, /oidc/* — this router is the admin CRUD for users.
"""
from __future__ import annotations

import logging
import secrets
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text

from app.api.deps import get_current_user
from app.api.schemas import User, UserCreate, UserUpdate, CountResponse
from app.db.database import get_db_connection
from app.core import auth as core_auth

logger = logging.getLogger("shizoai.api.users")
router = APIRouter(prefix="/users", tags=["users"])


def _require_admin(user: dict) -> None:
    if not user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Admin only")


def _row_to_user(row) -> dict:
    d = dict(row)
    for tf in ("created_at", "updated_at", "last_login_at"):
        v = d.get(tf)
        if v is not None and not isinstance(v, str):
            d[tf] = str(v)
    d["is_admin"] = bool(d.get("is_admin", False))
    d["is_active"] = bool(d.get("is_active", True))
    d["id"] = str(d["id"])
    return d


@router.get("", response_model=list[User], summary="List users (admin) — native + OIDC")
async def list_users(
    user: dict = Depends(get_current_user),
):
    """Show ALL users from BOTH tables:
    - `users` for native login users (admin)
    - `shizoai_users` for OIDC-provisioned users (BetterAuth)
    """
    _require_admin(user)
    with get_db_connection() as conn:
        # COALESCE(is_active, true) because shizoai_users lacks the column;
        # Postgres refuses UNION ALL on mismatched column lists without it.
        rows = conn.execute(text(
            "SELECT id::text AS id, username, email, is_admin, "
            "is_active AS is_active, "
            "created_at, last_login_at, 'native' AS source FROM users "
            "UNION ALL "
            "SELECT id::text AS id, username, email, is_admin, "
            "true AS is_active, "
            "created_at, last_login_at, 'oidc' AS source FROM shizoai_users "
            "ORDER BY created_at DESC"
        )).mappings().all()
    return [_row_to_user(r) for r in rows]


@router.post("", response_model=User, status_code=status.HTTP_201_CREATED, summary="Create user (admin)")
async def create_user(
    payload: UserCreate,
    user: dict = Depends(get_current_user),
):
    _require_admin(user)
    # Hash password using BetterAuth's hasher
    password_hash = core_auth.hash_password(payload.password)
    try:
        with get_db_connection() as conn:
            row = conn.execute(
                text("""
                    INSERT INTO users (username, email, password_hash, is_admin, is_active)
                    VALUES (:uname, :email, :ph, :admin, true)
                    RETURNING id, username, email, is_admin, is_active, created_at
                """),
                {
                    "uname": payload.username,
                    "email": payload.email,
                    "ph": password_hash,
                    "admin": payload.is_admin or False,
                },
            ).mappings().first()
            conn.commit()
    except Exception as e:
        # Most likely unique constraint violation
        logger.warning(f"Create user failed: {e}")
        raise HTTPException(status_code=409, detail=f"User creation failed: {e}")
    return _row_to_user(row)


@router.get("/{user_id}", response_model=User, summary="Get user (admin)")
async def get_user(
    user_id: str,
    user: dict = Depends(get_current_user),
):
    _require_admin(user)
    # Note: users.id is TEXT (not integer). SQL uses string directly.
    with get_db_connection() as conn:
        row = conn.execute(
            text("SELECT id, username, email, is_admin, is_active, created_at, last_login_at FROM users WHERE id = :id"),
            {"id": user_id},
        ).mappings().first()
    if not row:
        raise HTTPException(status_code=404, detail="User not found")
    return _row_to_user(row)


@router.patch("/{user_id}", response_model=CountResponse, summary="Update user (admin)")
async def update_user(
    user_id: str,
    payload: UserUpdate,
    user: dict = Depends(get_current_user),
):
    _require_admin(user)
    # Note: users.id is TEXT (not integer). SQL uses string directly.
    updates = payload.model_dump(exclude_unset=True)
    if "password" in updates:
        updates["password_hash"] = core_auth.hash_password(updates.pop("password"))
    if not updates:
        return CountResponse(count=0)
    sets = []
    params: dict = {"id": user_id}
    for k, v in updates.items():
        sets.append(f"{k} = :{k}")
        params[k] = v
    sets.append("updated_at = CURRENT_TIMESTAMP")
    with get_db_connection() as conn:
        result = conn.execute(
            text(f"UPDATE users SET {', '.join(sets)} WHERE id = :id"),
            params,
        )
        conn.commit()
    return CountResponse(count=result.rowcount)


@router.delete("/{user_id}", response_model=CountResponse, summary="Delete user (admin)")
async def delete_user(
    user_id: str,
    user: dict = Depends(get_current_user),
):
    _require_admin(user)
    # Note: users.id is TEXT. SQL uses string directly.
    # Don't allow admin to delete themselves
    if str(user["id"]) == str(user_id):
        raise HTTPException(status_code=400, detail="Cannot delete yourself")
    with get_db_connection() as conn:
        result = conn.execute(text("DELETE FROM users WHERE id = :id"), {"id": user_id})
        conn.commit()
    if result.rowcount == 0:
        raise HTTPException(status_code=404, detail="User not found")
    return CountResponse(count=result.rowcount)