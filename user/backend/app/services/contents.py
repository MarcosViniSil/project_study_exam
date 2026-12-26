"""Content business logic."""

from __future__ import annotations

from uuid import UUID

from app.repositories.contents import ContentRepository
from app.repositories.subjects import SubjectRepository
from app.schemas import (
    Content,
    ContentCreate,
    ContentType,
    ContentUpdate,
)
from app.services._utils import clean_update
from app.services.errors import NotFoundError, ValidationError

_NULLABLE_FIELDS = frozenset({"description", "video_url"})
_URL_REQUIRED_TYPES = (ContentType.VIDEO, ContentType.EXTERNAL_LINK)


class ContentService:
    def __init__(
        self, repository: ContentRepository, subjects: SubjectRepository
    ) -> None:
        self._repository = repository
        self._subjects = subjects

    async def list(
        self,
        *,
        subject_id: UUID | None,
        is_active: bool | None,
        limit: int,
        offset: int,
    ) -> list[Content]:
        return await self._repository.list(
            subject_id=subject_id,
            is_active=is_active,
            limit=limit,
            offset=offset,
        )

    async def get(self, content_id: UUID) -> Content:
        content = await self._repository.get(content_id)
        if content is None:
            raise NotFoundError("content not found")
        return content

    async def create(self, payload: ContentCreate) -> Content:
        if not await self._subjects.exists(payload.subject_id):
            raise NotFoundError("subject not found")
        if (
            payload.content_type in _URL_REQUIRED_TYPES
            and not payload.video_url
        ):
            raise ValidationError(
                "video_url is required for VIDEO and EXTERNAL_LINK contents"
            )
        return await self._repository.create(
            subject_id=payload.subject_id,
            title=payload.title,
            description=payload.description,
            content_type=payload.content_type,
            video_url=payload.video_url,
            position=payload.position,
            is_active=payload.is_active,
        )

    async def update(self, content_id: UUID, payload: ContentUpdate) -> Content:
        data = clean_update(
            payload.model_dump(exclude_unset=True), nullable=_NULLABLE_FIELDS
        )
        if not data:
            return await self.get(content_id)

        current = await self.get(content_id)
        content_type = data.get("content_type", current.content_type)
        video_url = data.get("video_url", current.video_url)
        if content_type in _URL_REQUIRED_TYPES and not video_url:
            raise ValidationError(
                "video_url is required for VIDEO and EXTERNAL_LINK contents"
            )

        content = await self._repository.update(content_id, data)
        if content is None:
            raise NotFoundError("content not found")
        return content

    async def delete(self, content_id: UUID) -> None:
        if not await self._repository.delete(content_id):
            raise NotFoundError("content not found")
