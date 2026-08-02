"""
Kanban REST Router (Phase 28, 2026-07-20)
=========================================
Full CRUD over boards/columns/cards + atomic move endpoint.

Schema:    app/db/migrations/011_kanban_boards.sql
CRUD:      app/crud/entities.py  (create_board, get_board, list_boards,
          update_board, delete_board, get_board_full, create_column,
          update_column, delete_column, create_card, get_card,
          update_card, move_card, delete_card, get_card_column)

Mirrors agents.py: list (get), create (post), get one, update (patch),
delete (del), plus an extra /cards/{id}/move endpoint that handles
column reorders transactionally inside the CRUD layer.
"""
from __future__ import annotations

import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import PaginationDep, get_current_user, ensure_owner, user_filter
from app.api.rate_limit_dep import rate_limit_write
from app.api.schemas import (
    CountResponse,
    KanbanBoard,
    KanbanBoardCreate,
    KanbanBoardFull,
    KanbanBoardUpdate,
    KanbanCard,
    KanbanCardCreate,
    KanbanCardMove,
    KanbanCardUpdate,
    KanbanColumn,
    KanbanColumnCreate,
    KanbanColumnUpdate,
)
from app.crud.entities import (
    create_board,
    create_card,
    create_column,
    delete_board,
    delete_card,
    delete_column,
    get_board,
    get_board_full,
    get_card,
    get_card_column,
    list_boards,
    list_cards,
    list_columns,
    move_card,
    update_board,
    update_card,
    update_column,
)

logger = logging.getLogger("shizoai.api.kanban")
router = APIRouter(tags=["kanban"])


# ────────────────────────────  Boards  ────────────────────────────

@router.get(
    "/boards",
    response_model=list[KanbanBoard],
    summary="List kanban boards (owned by caller, admin sees all)",
)
async def list_boards_endpoint(
    pagination: PaginationDep,
    user: dict = Depends(get_current_user),
):
    return list_boards(user_id=user_filter(user), limit=pagination.limit, offset=pagination.offset)


@router.post(
    "/boards",
    response_model=KanbanBoardFull,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new kanban board (auto-seeds 5 default columns)",
    dependencies=[Depends(rate_limit_write)],
)
async def create_board_endpoint(
    payload: KanbanBoardCreate,
    user: dict = Depends(get_current_user),
):
    board = create_board(
        title=payload.title,
        user_id=user.get("id"),
        description=payload.description,
        color=payload.color,
        is_default=payload.is_default,
    )
    if not board:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create kanban board",
        )
    # Return full nested view so the UI can immediately render columns.
    full = get_board_full(board["id"])
    return full or board


@router.get(
    "/boards/{board_id}",
    response_model=KanbanBoardFull,
    summary="Get a kanban board with all columns and cards nested",
)
async def get_board_endpoint(
    board_id: int,
    user: dict = Depends(get_current_user),
):
    board = get_board_full(board_id)
    if not board:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Kanban board {board_id} not found",
        )
    ensure_owner(user, board.get("user_id"))
    return board


@router.patch(
    "/boards/{board_id}",
    response_model=KanbanBoard,
    summary="Update a kanban board (title/description/color/is_default)",
    dependencies=[Depends(rate_limit_write)],
)
async def update_board_endpoint(
    board_id: int,
    payload: KanbanBoardUpdate,
    user: dict = Depends(get_current_user),
):
    board = get_board(board_id)
    if not board:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Kanban board {board_id} not found",
        )
    ensure_owner(user, board.get("user_id"))
    fields = payload.model_dump(exclude_unset=True)
    if not fields:
        return board
    updated = update_board(board_id, **fields)
    return updated or board


@router.delete(
    "/boards/{board_id}",
    response_model=CountResponse,
    summary="Delete a kanban board (cascades to columns and cards)",
    dependencies=[Depends(rate_limit_write)],
)
async def delete_board_endpoint(
    board_id: int,
    user: dict = Depends(get_current_user),
):
    board = get_board(board_id)
    if not board:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Kanban board {board_id} not found",
        )
    ensure_owner(user, board.get("user_id"))
    ok = delete_board(board_id)
    return CountResponse(count=1 if ok else 0)


# ────────────────────────────  Columns  ───────────────────────────

def _column_board_id(column_id: int) -> Optional[int]:
    """Return the board_id that owns this column, or None."""
    col = get_card_column(column_id)
    if not col:
        return None
    return col.get("board_id")


def _card_board_id(card_id: int) -> Optional[int]:
    """Return the board_id that owns this card, or None."""
    card = get_card(card_id)
    if not card:
        return None
    col = get_card_column(card.get("column_id"))
    if not col:
        return None
    return col.get("board_id")


@router.post(
    "/columns",
    response_model=KanbanColumn,
    status_code=status.HTTP_201_CREATED,
    summary="Create a column on a board",
    dependencies=[Depends(rate_limit_write)],
)
async def create_column_endpoint(
    payload: KanbanColumnCreate,
    user: dict = Depends(get_current_user),
):
    board = get_board(payload.board_id)
    if not board:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Kanban board {payload.board_id} not found",
        )
    ensure_owner(user, board.get("user_id"))
    column = create_column(
        board_id=payload.board_id,
        title=payload.title,
        color=payload.color,
        position=payload.position,
        wip_limit=payload.wip_limit,
    )
    if not column:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create kanban column",
        )
    return column


@router.get(
    "/columns",
    response_model=list[KanbanColumn],
    summary="List columns of a board (query: board_id)",
)
async def list_columns_endpoint(
    board_id: int,
    user: dict = Depends(get_current_user),
):
    board = get_board(board_id)
    if not board:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Kanban board {board_id} not found",
        )
    ensure_owner(user, board.get("user_id"))
    return list_columns(board_id=board_id)


@router.get(
    "/cards",
    response_model=list[KanbanCard],
    summary="List cards of a column (query: column_id)",
)
async def list_cards_endpoint(
    column_id: int,
    user: dict = Depends(get_current_user),
):
    col = get_card_column(column_id)
    if not col:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Kanban column {column_id} not found",
        )
    board_id = col.get("board_id")
    if board_id is not None:
        board = get_board(board_id)
        if board:
            ensure_owner(user, board.get("user_id"))
    return list_cards(column_id=column_id)


@router.patch(
    "/columns/{column_id}",
    response_model=KanbanColumn,
    summary="Update a kanban column (title/color/position/wip_limit)",
    dependencies=[Depends(rate_limit_write)],
)
async def update_column_endpoint(
    column_id: int,
    payload: KanbanColumnUpdate,
    user: dict = Depends(get_current_user),
):
    board_id = _column_board_id(column_id)
    if board_id is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Kanban column {column_id} not found",
        )
    board = get_board(board_id)
    if board:
        ensure_owner(user, board.get("user_id"))
    fields = payload.model_dump(exclude_unset=True)
    if not fields:
        return get_card_column(column_id)
    updated = update_column(column_id, **fields)
    if not updated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Kanban column {column_id} not found",
        )
    return updated


@router.delete(
    "/columns/{column_id}",
    response_model=CountResponse,
    summary="Delete a kanban column (cascades to its cards)",
    dependencies=[Depends(rate_limit_write)],
)
async def delete_column_endpoint(
    column_id: int,
    user: dict = Depends(get_current_user),
):
    board_id = _column_board_id(column_id)
    if board_id is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Kanban column {column_id} not found",
        )
    board = get_board(board_id)
    if board:
        ensure_owner(user, board.get("user_id"))
    ok = delete_column(column_id)
    return CountResponse(count=1 if ok else 0)


# ────────────────────────────  Cards  ─────────────────────────────

@router.post(
    "/cards",
    response_model=KanbanCard,
    status_code=status.HTTP_201_CREATED,
    summary="Create a card on a column",
    dependencies=[Depends(rate_limit_write)],
)
async def create_card_endpoint(
    payload: KanbanCardCreate,
    user: dict = Depends(get_current_user),
):
    board = get_board(payload.board_id)
    if not board:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Kanban board {payload.board_id} not found",
        )
    ensure_owner(user, board.get("user_id"))
    card = create_card(
        board_id=payload.board_id,
        column_id=payload.column_id,
        title=payload.title,
        description=payload.description,
        assignee=payload.assignee,
        assignee_id=payload.assignee_id,
        due_date=payload.due_date,
        priority=payload.priority,
        color=payload.color,
        position=payload.position,
        tags=payload.tags,
        metadata=payload.metadata,
    )
    if not card:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create kanban card",
        )
    return card


@router.get(
    "/cards/{card_id}",
    response_model=KanbanCard,
    summary="Get a single kanban card",
)
async def get_card_endpoint(
    card_id: int,
    user: dict = Depends(get_current_user),
):
    card = get_card(card_id)
    if not card:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Kanban card {card_id} not found",
        )
    board_id = _card_board_id(card_id)
    if board_id is not None:
        board = get_board(board_id)
        if board:
            ensure_owner(user, board.get("user_id"))
    return card


@router.patch(
    "/cards/{card_id}",
    response_model=KanbanCard,
    summary="Update a kanban card (any field; partial update allowed)",
    dependencies=[Depends(rate_limit_write)],
)
async def update_card_endpoint(
    card_id: int,
    payload: KanbanCardUpdate,
    user: dict = Depends(get_current_user),
):
    board_id = _card_board_id(card_id)
    if board_id is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Kanban card {card_id} not found",
        )
    board = get_board(board_id)
    if board:
        ensure_owner(user, board.get("user_id"))
    fields = payload.model_dump(exclude_unset=True)
    if not fields:
        return get_card(card_id)
    updated = update_card(card_id, **fields)
    if not updated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Kanban card {card_id} not found",
        )
    return updated


@router.delete(
    "/cards/{card_id}",
    response_model=CountResponse,
    summary="Delete a kanban card",
    dependencies=[Depends(rate_limit_write)],
)
async def delete_card_endpoint(
    card_id: int,
    user: dict = Depends(get_current_user),
):
    board_id = _card_board_id(card_id)
    if board_id is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Kanban card {card_id} not found",
        )
    board = get_board(board_id)
    if board:
        ensure_owner(user, board.get("user_id"))
    ok = delete_card(card_id)
    return CountResponse(count=1 if ok else 0)


@router.post(
    "/cards/{card_id}/move",
    response_model=KanbanCard,
    summary="Move a card to a new column and/or position (transactional reorder)",
    dependencies=[Depends(rate_limit_write)],
)
async def move_card_endpoint(
    card_id: int,
    payload: KanbanCardMove,
    user: dict = Depends(get_current_user),
):
    board_id = _card_board_id(card_id)
    if board_id is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Kanban card {card_id} not found",
        )
    board = get_board(board_id)
    if board:
        ensure_owner(user, board.get("user_id"))
    moved = move_card(
        card_id=card_id,
        target_column_id=payload.target_column_id,
        target_position=payload.target_position,
    )
    if not moved:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to move kanban card (column may not exist)",
        )
    return moved
