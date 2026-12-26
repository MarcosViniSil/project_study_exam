"""SQL access for the ``weeks`` table."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from app.db.query import Database
from app.repositories._sql import build_update, build_where
from app.schemas import Week

_COLUMNS = "id, course_id, title, description, week_number, created_at"


class WeekRepository:
    def __init__(self, db: Database) -> None:
        self._db = db

    async def list(
        self, *, course_id: UUID | None, limit: int, offset: int
    ) -> list[Week]:
        clause, params = build_where({"course_id": course_id})
        params += [limit, offset]
        rows = await self._db.fetch(
            f"SELECT {_COLUMNS} FROM weeks{clause} "
            "ORDER BY course_id, week_number, id "
            f"LIMIT ${len(params) - 1} OFFSET ${len(params)}",
            *params,
        )
        return [Week(**dict(row)) for row in rows]

    async def get(self, week_id: UUID) -> Week | None:
        row = await self._db.fetchrow(
            f"SELECT {_COLUMNS} FROM weeks WHERE id = $1", week_id
        )
        return Week(**dict(row)) if row else None

    async def exists(self, week_id: UUID) -> bool:
        return bool(
            await self._db.fetchval(
                "SELECT EXISTS(SELECT 1 FROM weeks WHERE id = $1)", week_id
            )
        )

    async def create(
        self,
        *,
        course_id: UUID,
        title: str,
        description: str | None,
        week_number: int,
    ) -> Week:
        row = await self._db.fetchrow(
            f"INSERT INTO weeks (course_id, title, description, week_number) "
            f"VALUES ($1, $2, $3, $4) RETURNING {_COLUMNS}",
            course_id,
            title,
            description,
            week_number,
        )
        return Week(**dict(row))

    async def update(self, week_id: UUID, data: dict[str, Any]) -> Week | None:
        statement, params = build_update("weeks", data)
        row = await self._db.fetchrow(
            f"{statement} WHERE id = ${len(params) + 1} RETURNING {_COLUMNS}",
            *params,
            week_id,
        )
        return Week(**dict(row)) if row else None

    async def delete(self, week_id: UUID) -> bool:
        status = await self._db.execute("DELETE FROM weeks WHERE id = $1", week_id)
        return status.endswith(" 1")
