"""Week business logic."""

from __future__ import annotations

from uuid import UUID

from app.repositories.courses import CourseRepository
from app.repositories.weeks import WeekRepository
from app.schemas import Week, WeekCreate, WeekUpdate
from app.services._utils import clean_update
from app.services.errors import NotFoundError

_NULLABLE_FIELDS = frozenset({"description"})


class WeekService:
    def __init__(
        self, repository: WeekRepository, courses: CourseRepository
    ) -> None:
        self._repository = repository
        self._courses = courses

    async def list(
        self, *, course_id: UUID | None, limit: int, offset: int
    ) -> list[Week]:
        return await self._repository.list(
            course_id=course_id, limit=limit, offset=offset
        )

    async def get(self, week_id: UUID) -> Week:
        week = await self._repository.get(week_id)
        if week is None:
            raise NotFoundError("week not found")
        return week

    async def create(self, payload: WeekCreate) -> Week:
        if not await self._courses.exists(payload.course_id):
            raise NotFoundError("course not found")
        return await self._repository.create(
            course_id=payload.course_id,
            title=payload.title,
            description=payload.description,
            week_number=payload.week_number,
        )

    async def update(self, week_id: UUID, payload: WeekUpdate) -> Week:
        data = clean_update(
            payload.model_dump(exclude_unset=True), nullable=_NULLABLE_FIELDS
        )
        if not data:
            return await self.get(week_id)
        week = await self._repository.update(week_id, data)
        if week is None:
            raise NotFoundError("week not found")
        return week

    async def delete(self, week_id: UUID) -> None:
        if not await self._repository.delete(week_id):
            raise NotFoundError("week not found")
