"""SQL access for the ``courses`` table."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from app.db.query import Database
from app.repositories._sql import build_update, build_where
from app.schemas import Course

_COLUMNS = "id, title, description, thumbnail_url, is_active, created_at, updated_at"


class CourseRepository:
    def __init__(self, db: Database) -> None:
        self._db = db

    async def list(
        self, *, is_active: bool | None, limit: int, offset: int
    ) -> list[Course]:
        clause, params = build_where({"is_active": is_active})
        params += [limit, offset]
        rows = await self._db.fetch(
            f"SELECT {_COLUMNS} FROM courses{clause} "
            "ORDER BY created_at DESC, id "
            f"LIMIT ${len(params) - 1} OFFSET ${len(params)}",
            *params,
        )
        return [Course(**dict(row)) for row in rows]

    async def get(self, course_id: UUID) -> Course | None:
        row = await self._db.fetchrow(
            f"SELECT {_COLUMNS} FROM courses WHERE id = $1", course_id
        )
        return Course(**dict(row)) if row else None

    async def exists(self, course_id: UUID) -> bool:
        return bool(
            await self._db.fetchval(
                "SELECT EXISTS(SELECT 1 FROM courses WHERE id = $1)", course_id
            )
        )

    async def create(
        self,
        *,
        title: str,
        description: str | None,
        thumbnail_url: str | None,
        is_active: bool,
    ) -> Course:
        row = await self._db.fetchrow(
            f"INSERT INTO courses (title, description, thumbnail_url, is_active) "
            f"VALUES ($1, $2, $3, $4) RETURNING {_COLUMNS}",
            title,
            description,
            thumbnail_url,
            is_active,
        )
        return Course(**dict(row))

    async def update(self, course_id: UUID, data: dict[str, Any]) -> Course | None:
        statement, params = build_update("courses", data, touch_updated_at=True)
        row = await self._db.fetchrow(
            f"{statement} WHERE id = ${len(params) + 1} RETURNING {_COLUMNS}",
            *params,
            course_id,
        )
        return Course(**dict(row)) if row else None

    async def delete(self, course_id: UUID) -> bool:
        status = await self._db.execute(
            "DELETE FROM courses WHERE id = $1", course_id
        )
        return status.endswith(" 1")
