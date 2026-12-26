"""SQL access for the ``alternatives`` table."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from app.db.query import Database
from app.repositories._sql import build_update, build_where
from app.schemas import Alternative

_COLUMNS = "id, question_id, description, is_correct, created_at"


class AlternativeRepository:
    def __init__(self, db: Database) -> None:
        self._db = db

    async def list(
        self, *, question_id: UUID | None, limit: int, offset: int
    ) -> list[Alternative]:
        clause, params = build_where({"question_id": question_id})
        params += [limit, offset]
        rows = await self._db.fetch(
            f"SELECT {_COLUMNS} FROM alternatives{clause} "
            "ORDER BY created_at, id "
            f"LIMIT ${len(params) - 1} OFFSET ${len(params)}",
            *params,
        )
        return [Alternative(**dict(row)) for row in rows]

    async def get(self, alternative_id: UUID) -> Alternative | None:
        row = await self._db.fetchrow(
            f"SELECT {_COLUMNS} FROM alternatives WHERE id = $1", alternative_id
        )
        return Alternative(**dict(row)) if row else None

    async def create(
        self,
        *,
        question_id: UUID,
        description: str,
        is_correct: bool,
    ) -> Alternative:
        row = await self._db.fetchrow(
            f"INSERT INTO alternatives (question_id, description, is_correct) "
            f"VALUES ($1, $2, $3) RETURNING {_COLUMNS}",
            question_id,
            description,
            is_correct,
        )
        return Alternative(**dict(row))

    async def update(
        self, alternative_id: UUID, data: dict[str, Any]
    ) -> Alternative | None:
        statement, params = build_update("alternatives", data)
        row = await self._db.fetchrow(
            f"{statement} WHERE id = ${len(params) + 1} RETURNING {_COLUMNS}",
            *params,
            alternative_id,
        )
        return Alternative(**dict(row)) if row else None

    async def delete(self, alternative_id: UUID) -> bool:
        status = await self._db.execute(
            "DELETE FROM alternatives WHERE id = $1", alternative_id
        )
        return status.endswith(" 1")
