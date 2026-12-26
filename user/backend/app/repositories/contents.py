"""SQL access for the ``contents`` table."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from app.db.query import Database
from app.repositories._sql import build_update, build_where
from app.schemas import Content, ContentType

_COLUMNS = (
    "id, subject_id, title, description, content_type, video_url, "
    "position, is_active, created_at, updated_at"
)


class ContentRepository:
    def __init__(self, db: Database) -> None:
        self._db = db

    async def list(
        self,
        *,
        subject_id: UUID | None,
        is_active: bool | None,
        limit: int,
        offset: int,
    ) -> list[Content]:
        clause, params = build_where(
            {"subject_id": subject_id, "is_active": is_active}
        )
        params += [limit, offset]
        rows = await self._db.fetch(
            f"SELECT {_COLUMNS} FROM contents{clause} "
            "ORDER BY subject_id, position, id "
            f"LIMIT ${len(params) - 1} OFFSET ${len(params)}",
            *params,
        )
        return [Content(**dict(row)) for row in rows]

    async def get(self, content_id: UUID) -> Content | None:
        row = await self._db.fetchrow(
            f"SELECT {_COLUMNS} FROM contents WHERE id = $1", content_id
        )
        return Content(**dict(row)) if row else None

    async def exists(self, content_id: UUID) -> bool:
        return bool(
            await self._db.fetchval(
                "SELECT EXISTS(SELECT 1 FROM contents WHERE id = $1)", content_id
            )
        )

    async def create(
        self,
        *,
        subject_id: UUID,
        title: str,
        description: str | None,
        content_type: ContentType,
        video_url: str | None,
        position: int,
        is_active: bool,
    ) -> Content:
        row = await self._db.fetchrow(
            f"INSERT INTO contents "
            f"(subject_id, title, description, content_type, video_url, position, is_active) "
            f"VALUES ($1, $2, $3, $4, $5, $6, $7) RETURNING {_COLUMNS}",
            subject_id,
            title,
            description,
            content_type,
            video_url,
            position,
            is_active,
        )
        return Content(**dict(row))

    async def update(
        self, content_id: UUID, data: dict[str, Any]
    ) -> Content | None:
        statement, params = build_update("contents", data, touch_updated_at=True)
        row = await self._db.fetchrow(
            f"{statement} WHERE id = ${len(params) + 1} RETURNING {_COLUMNS}",
            *params,
            content_id,
        )
        return Content(**dict(row)) if row else None

    async def delete(self, content_id: UUID) -> bool:
        status = await self._db.execute(
            "DELETE FROM contents WHERE id = $1", content_id
        )
        return status.endswith(" 1")
