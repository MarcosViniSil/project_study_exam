"""SQL access for the ``user_courses`` table (enrollments)."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from app.db.query import Database
from app.repositories._sql import build_update, build_where
from app.schemas import Enrollment, EnrollmentStatus

_COLUMNS = "id, user_id, course_id, enrolled_at, status"


class EnrollmentRepository:
    def __init__(self, db: Database) -> None:
        self._db = db

    async def list(
        self,
        *,
        user_id: UUID | None,
        course_id: UUID | None,
        status: EnrollmentStatus | None,
        limit: int,
        offset: int,
    ) -> list[Enrollment]:
        clause, params = build_where(
            {"user_id": user_id, "course_id": course_id, "status": status}
        )
        params += [limit, offset]
        rows = await self._db.fetch(
            f"SELECT {_COLUMNS} FROM user_courses{clause} "
            "ORDER BY enrolled_at DESC, id "
            f"LIMIT ${len(params) - 1} OFFSET ${len(params)}",
            *params,
        )
        return [Enrollment(**dict(row)) for row in rows]

    async def get(self, enrollment_id: UUID) -> Enrollment | None:
        row = await self._db.fetchrow(
            f"SELECT {_COLUMNS} FROM user_courses WHERE id = $1", enrollment_id
        )
        return Enrollment(**dict(row)) if row else None

    async def create(
        self, *, user_id: UUID, course_id: UUID, status: EnrollmentStatus
    ) -> Enrollment:
        row = await self._db.fetchrow(
            f"INSERT INTO user_courses (user_id, course_id, status) "
            f"VALUES ($1, $2, $3) RETURNING {_COLUMNS}",
            user_id,
            course_id,
            status,
        )
        return Enrollment(**dict(row))

    async def update(
        self, enrollment_id: UUID, data: dict[str, Any]
    ) -> Enrollment | None:
        statement, params = build_update("user_courses", data)
        row = await self._db.fetchrow(
            f"{statement} WHERE id = ${len(params) + 1} RETURNING {_COLUMNS}",
            *params,
            enrollment_id,
        )
        return Enrollment(**dict(row)) if row else None

    async def delete(self, enrollment_id: UUID) -> bool:
        status = await self._db.execute(
            "DELETE FROM user_courses WHERE id = $1", enrollment_id
        )
        return status.endswith(" 1")
