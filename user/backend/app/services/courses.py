"""Course business logic."""

from __future__ import annotations

from uuid import UUID

from app.repositories.courses import CourseRepository
from app.schemas import Course, CourseCreate, CourseUpdate
from app.services._utils import clean_update
from app.services.errors import NotFoundError

_NULLABLE_FIELDS = frozenset({"description", "thumbnail_url"})


class CourseService:
    def __init__(self, repository: CourseRepository) -> None:
        self._repository = repository

    async def list(
        self, *, is_active: bool | None, limit: int, offset: int
    ) -> list[Course]:
        return await self._repository.list(
            is_active=is_active, limit=limit, offset=offset
        )

    async def get(self, course_id: UUID) -> Course:
        course = await self._repository.get(course_id)
        if course is None:
            raise NotFoundError("course not found")
        return course

    async def create(self, payload: CourseCreate) -> Course:
        return await self._repository.create(
            title=payload.title,
            description=payload.description,
            thumbnail_url=payload.thumbnail_url,
            is_active=payload.is_active,
        )

    async def update(self, course_id: UUID, payload: CourseUpdate) -> Course:
        data = clean_update(
            payload.model_dump(exclude_unset=True), nullable=_NULLABLE_FIELDS
        )
        if not data:
            return await self.get(course_id)
        course = await self._repository.update(course_id, data)
        if course is None:
            raise NotFoundError("course not found")
        return course

    async def delete(self, course_id: UUID) -> None:
        if not await self._repository.delete(course_id):
            raise NotFoundError("course not found")
