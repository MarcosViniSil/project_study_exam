"""Content progress business logic.

The ``completed_at`` column is derived from ``is_completed`` so the CHECK
constraint in the database is always satisfied.
"""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from app.repositories.contents import ContentRepository
from app.repositories.progress import ProgressRepository
from app.repositories.users import UserRepository
from app.schemas import Progress, ProgressUpdate, ProgressUpsert
from app.services.errors import NotFoundError


def _completed_at(is_completed: bool) -> datetime | None:
    return datetime.now(timezone.utc) if is_completed else None


class ProgressService:
    def __init__(
        self,
        repository: ProgressRepository,
        users: UserRepository,
        contents: ContentRepository,
    ) -> None:
        self._repository = repository
        self._users = users
        self._contents = contents

    async def list(
        self,
        *,
        user_id: UUID | None,
        content_id: UUID | None,
        limit: int,
        offset: int,
    ) -> list[Progress]:
        return await self._repository.list(
            user_id=user_id,
            content_id=content_id,
            limit=limit,
            offset=offset,
        )

    async def get(self, progress_id: UUID) -> Progress:
        progress = await self._repository.get(progress_id)
        if progress is None:
            raise NotFoundError("progress not found")
        return progress

    async def upsert(self, payload: ProgressUpsert) -> Progress:
        if not await self._users.exists(payload.user_id):
            raise NotFoundError("user not found")
        if not await self._contents.exists(payload.content_id):
            raise NotFoundError("content not found")

        existing = await self._repository.get_by_user_content(
            payload.user_id, payload.content_id
        )
        if (
            existing is not None
            and existing.is_completed
            and payload.is_completed
        ):
            completed_at = existing.completed_at
        else:
            completed_at = _completed_at(payload.is_completed)

        return await self._repository.upsert(
            user_id=payload.user_id,
            content_id=payload.content_id,
            is_completed=payload.is_completed,
            completed_at=completed_at,
        )

    async def update(
        self, progress_id: UUID, payload: ProgressUpdate
    ) -> Progress:
        current = await self.get(progress_id)
        if payload.is_completed:
            completed_at = (
                current.completed_at
                if current.is_completed
                else _completed_at(True)
            )
        else:
            completed_at = None

        progress = await self._repository.update(
            progress_id,
            {
                "is_completed": payload.is_completed,
                "completed_at": completed_at,
            },
        )
        if progress is None:
            raise NotFoundError("progress not found")
        return progress

    async def delete(self, progress_id: UUID) -> None:
        if not await self._repository.delete(progress_id):
            raise NotFoundError("progress not found")
