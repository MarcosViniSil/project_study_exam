"""SQL access for the ``user_answers`` table."""

from __future__ import annotations

from uuid import UUID

from app.db.query import Database
from app.repositories._sql import build_where
from app.schemas import Answer

_COLUMNS = "id, user_id, question_id, alternative_id, is_correct, answered_at"


class AnswerRepository:
    def __init__(self, db: Database) -> None:
        self._db = db

    async def list(
        self,
        *,
        user_id: UUID | None,
        question_id: UUID | None,
        limit: int,
        offset: int,
    ) -> list[Answer]:
        clause, params = build_where(
            {"user_id": user_id, "question_id": question_id}
        )
        params += [limit, offset]
        rows = await self._db.fetch(
            f"SELECT {_COLUMNS} FROM user_answers{clause} "
            "ORDER BY answered_at DESC, id "
            f"LIMIT ${len(params) - 1} OFFSET ${len(params)}",
            *params,
        )
        return [Answer(**dict(row)) for row in rows]

    async def get(self, answer_id: UUID) -> Answer | None:
        row = await self._db.fetchrow(
            f"SELECT {_COLUMNS} FROM user_answers WHERE id = $1", answer_id
        )
        return Answer(**dict(row)) if row else None

    async def create(
        self,
        *,
        user_id: UUID,
        question_id: UUID,
        alternative_id: UUID,
        is_correct: bool,
    ) -> Answer:
        row = await self._db.fetchrow(
            f"INSERT INTO user_answers "
            f"(user_id, question_id, alternative_id, is_correct) "
            f"VALUES ($1, $2, $3, $4) RETURNING {_COLUMNS}",
            user_id,
            question_id,
            alternative_id,
            is_correct,
        )
        return Answer(**dict(row))

    async def delete(self, answer_id: UUID) -> bool:
        status = await self._db.execute(
            "DELETE FROM user_answers WHERE id = $1", answer_id
        )
        return status.endswith(" 1")
