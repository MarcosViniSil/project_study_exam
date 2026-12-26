"""SQL access for the ``users`` table."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from app.db.query import Database
from app.repositories._sql import build_update
from app.schemas import User

_COLUMNS = "id, name, email, created_at, updated_at"


class UserRepository:
    def __init__(self, db: Database) -> None:
        self._db = db

    async def list(self, *, limit: int, offset: int) -> list[User]:
        rows = await self._db.fetch(
            f"SELECT {_COLUMNS} FROM users "
            "ORDER BY created_at DESC, id LIMIT $1 OFFSET $2",
            limit,
            offset,
        )
        return [User(**dict(row)) for row in rows]

    async def get(self, user_id: UUID) -> User | None:
        row = await self._db.fetchrow(
            f"SELECT {_COLUMNS} FROM users WHERE id = $1", user_id
        )
        return User(**dict(row)) if row else None

    async def exists(self, user_id: UUID) -> bool:
        return bool(
            await self._db.fetchval(
                "SELECT EXISTS(SELECT 1 FROM users WHERE id = $1)", user_id
            )
        )

    async def create(self, *, name: str, email: str, password: str) -> User:
        row = await self._db.fetchrow(
            f"INSERT INTO users (name, email, password) "
            f"VALUES ($1, $2, $3) RETURNING {_COLUMNS}",
            name,
            email,
            password,
        )
        return User(**dict(row))

    async def update(self, user_id: UUID, data: dict[str, Any]) -> User | None:
        statement, params = build_update("users", data, touch_updated_at=True)
        row = await self._db.fetchrow(
            f"{statement} WHERE id = ${len(params) + 1} RETURNING {_COLUMNS}",
            *params,
            user_id,
        )
        return User(**dict(row)) if row else None

    async def delete(self, user_id: UUID) -> bool:
        status = await self._db.execute("DELETE FROM users WHERE id = $1", user_id)
        return status.endswith(" 1")
