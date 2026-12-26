"""SQL access for the ``questions`` table."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from app.db.query import Database
from app.repositories._sql import build_update, build_where
from app.schemas import Question

_COLUMNS = "id, content_id, statement, explanation, is_active, created_at, updated_at"


class QuestionRepository:
    def __init__(self, db: Database) -> None:
        self._db = db

    async def list(
        self,
        *,
        content_id: UUID | None,
        is_active: bool | None,
        limit: int,
        offset: int,
    ) -> list[Question]:
        clause, params = build_where(
            {"content_id": content_id, "is_active": is_active}
        )
        params += [limit, offset]
        rows = await self._db.fetch(
            f"SELECT {_COLUMNS} FROM questions{clause} "
            "ORDER BY created_at DESC, id "
            f"LIMIT ${len(params) - 1} OFFSET ${len(params)}",
            *params,
        )
        return [Question(**dict(row)) for row in rows]

    async def get(self, question_id: UUID) -> Question | None:
        row = await self._db.fetchrow(
            f"SELECT {_COLUMNS} FROM questions WHERE id = $1", question_id
        )
        return Question(**dict(row)) if row else None

    async def exists(self, question_id: UUID) -> bool:
        return bool(
            await self._db.fetchval(
                "SELECT EXISTS(SELECT 1 FROM questions WHERE id = $1)", question_id
            )
        )

    async def create(
        self,
        *,
        content_id: UUID,
        statement: str,
        explanation: str | None,
        is_active: bool,
    ) -> Question:
        row = await self._db.fetchrow(
            f"INSERT INTO questions (content_id, statement, explanation, is_active) "
            f"VALUES ($1, $2, $3, $4) RETURNING {_COLUMNS}",
            content_id,
            statement,
            explanation,
            is_active,
        )
        return Question(**dict(row))

    async def update(
        self, question_id: UUID, data: dict[str, Any]
    ) -> Question | None:
        statement, params = build_update("questions", data, touch_updated_at=True)
        row = await self._db.fetchrow(
            f"{statement} WHERE id = ${len(params) + 1} RETURNING {_COLUMNS}",
            *params,
            question_id,
        )
        return Question(**dict(row)) if row else None

    async def delete(self, question_id: UUID) -> bool:
        status = await self._db.execute(
            "DELETE FROM questions WHERE id = $1", question_id
        )
        return status.endswith(" 1")
