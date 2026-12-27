"""HTTP endpoints for users."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from app.core.db import Database, build_update, clean_update, get_db
from app.core.errors import NotFoundError
from app.modules.users.schemas import User, UserCreate, UserUpdate
from app.modules.users.security import hash_password

router = APIRouter(prefix="/users", tags=["users"])

_COLUMNS = "id, name, email, created_at, updated_at"


@router.get("", response_model=list[User])
async def list_users(
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Database = Depends(get_db),
) -> list[User]:
    rows = await db.fetch(
        f"SELECT {_COLUMNS} FROM users ORDER BY created_at DESC, id LIMIT $1 OFFSET $2",
        limit,
        offset,
    )
    return [User(**dict(row)) for row in rows]


@router.get("/{user_id}", response_model=User)
async def get_user(user_id: UUID, db: Database = Depends(get_db)) -> User:
    row = await db.fetchrow(f"SELECT {_COLUMNS} FROM users WHERE id = $1", user_id)
    if row is None:
        raise NotFoundError("user not found")
    return User(**dict(row))


@router.post("", response_model=User, status_code=status.HTTP_201_CREATED)
async def create_user(
    payload: UserCreate, db: Database = Depends(get_db)
) -> User:
    row = await db.fetchrow(
        f"INSERT INTO users (name, email, password) VALUES ($1, $2, $3) RETURNING {_COLUMNS}",
        payload.name,
        payload.email,
        hash_password(payload.password),
    )
    return User(**dict(row))


@router.patch("/{user_id}", response_model=User)
async def update_user(
    user_id: UUID,
    payload: UserUpdate,
    db: Database = Depends(get_db),
) -> User:
    data = clean_update(payload.model_dump(exclude_unset=True))
    if "password" in data:
        data["password"] = hash_password(data["password"])
    if not data:
        return await get_user(user_id, db)

    statement, params = build_update("users", data, touch_updated_at=True)
    row = await db.fetchrow(
        f"{statement} WHERE id = ${len(params) + 1} RETURNING {_COLUMNS}",
        *params,
        user_id,
    )
    if row is None:
        raise NotFoundError("user not found")
    return User(**dict(row))


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(user_id: UUID, db: Database = Depends(get_db)) -> None:
    result = await db.execute("DELETE FROM users WHERE id = $1", user_id)
    if not result.endswith(" 1"):
        raise NotFoundError("user not found")
