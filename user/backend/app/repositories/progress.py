"""SQL access for the ``content_progress`` table."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from app.db.query import Database
from app.repositories._sql import build_update, build_where
from app.schemas import Progress

_COLUMNS = (
    "id, user_id, content_id, is_completed, completed_at, updated_at"
)


class ProgressRepository:
    def __init__(self, db: Database) -> None:
        self._db = db

    async def list(
        self,
        *,
        user_id: UUID | None,
        content_id: UUID | None,
        limit: int,
        offset: int,
    ) -> list[Progress]:
        clause, params = build_where(
            {"user_id": user_id, "content_id": content_id}
        )
        params += [limit, offset]
        rows = await self._db.fetch(
            f"SELECT {_COLUMNS} FROM content_progress{clause} "
            "ORDER BY updated_at DESC, id "
            f"LIMIT ${len(params) - 1} OFFSET ${len(params)}",
            *params,
        )
        return [Progress(**dict(row)) for row in rows]

    async def get(self, progress_id: UUID) -> Progress | None:
        row = await self._db.fetchrow(
            f"SELECT {_COLUMNS} FROM content_progress WHERE id = $1", progress_id
        )
        return Progress(**dict(row)) if row else None

    async def get_by_user_content(
        self, user_id: UUID, content_id: UUID
    ) -> Progress | None:
        row = await self._db.fetchrow(
            f"SELECT {_COLUMNS} FROM content_progress "
            "WHERE user_id = $1 AND content_id = $2",
            user_id,
            content_id,
        )
        return Progress(**dict(row)) if row else None

    async def upsert(
        self,
        *,
        user_id: UUID,
        content_id: UUID,
        is_completed: bool,
        completed_at: datetime | None,
    ) -> Progress:
        row = await self._db.fetchrow(
            f"INSERT INTO content_progress "
            f"(user_id, content_id, is_completed, completed_at) "
            f"VALUES ($1, $2, $3, $4) "
            "ON CONFLICT (user_id, content_id) DO UPDATE "
            "SET is_completed = EXCLUDED.is_completed, "
            "completed_at = EXCLUDED.completed_at, "
            "updated_at = NOW() "
            f"RETURNING {_COLUMNS}",
            user_id,
            content_id,
            is_completed,
            completed_at,
        )
        return Progress(**dict(row))

    async def update(
        self, progress_id: UUID, data: dict[str, Any]
    ) -> Progress | None:
        statement, params = build_update(
            "content_progress", data, touch_updated_at=True
        )
        row = await self._db.fetchrow(
            f"{statement} WHERE id = ${len(params) + 1} RETURNING {_COLUMNS}",
            *params,
            progress_id,
        )
        return Progress(**dict(row)) if row else None

    async def delete(self, progress_id: UUID) -> bool:
        status = await self._db.execute(
            "DELETE FROM content_progress WHERE id = $1", progress_id
        )
        return status.endswith(" 1")
