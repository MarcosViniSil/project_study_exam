"""SQL access for the ``subjects`` table."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from app.db.query import Database
from app.repositories._sql import build_update, build_where
from app.schemas import Subject

_COLUMNS = "id, week_id, title, description, position, created_at"


class SubjectRepository:
    def __init__(self, db: Database) -> None:
        self._db = db

    async def list(
        self, *, week_id: UUID | None, limit: int, offset: int
    ) -> list[Subject]:
        clause, params = build_where({"week_id": week_id})
        params += [limit, offset]
        rows = await self._db.fetch(
            f"SELECT {_COLUMNS} FROM subjects{clause} "
            "ORDER BY week_id, position, id "
            f"LIMIT ${len(params) - 1} OFFSET ${len(params)}",
            *params,
        )
        return [Subject(**dict(row)) for row in rows]

    async def get(self, subject_id: UUID) -> Subject | None:
        row = await self._db.fetchrow(
            f"SELECT {_COLUMNS} FROM subjects WHERE id = $1", subject_id
        )
        return Subject(**dict(row)) if row else None

    async def exists(self, subject_id: UUID) -> bool:
        return bool(
            await self._db.fetchval(
                "SELECT EXISTS(SELECT 1 FROM subjects WHERE id = $1)", subject_id
            )
        )

    async def create(
        self,
        *,
        week_id: UUID,
        title: str,
        description: str | None,
        position: int,
    ) -> Subject:
        row = await self._db.fetchrow(
            f"INSERT INTO subjects (week_id, title, description, position) "
            f"VALUES ($1, $2, $3, $4) RETURNING {_COLUMNS}",
            week_id,
            title,
            description,
            position,
        )
        return Subject(**dict(row))

    async def update(
        self, subject_id: UUID, data: dict[str, Any]
    ) -> Subject | None:
        statement, params = build_update("subjects", data)
        row = await self._db.fetchrow(
            f"{statement} WHERE id = ${len(params) + 1} RETURNING {_COLUMNS}",
            *params,
            subject_id,
        )
        return Subject(**dict(row)) if row else None

    async def delete(self, subject_id: UUID) -> bool:
        status = await self._db.execute(
            "DELETE FROM subjects WHERE id = $1", subject_id
        )
        return status.endswith(" 1")
