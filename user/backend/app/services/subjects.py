"""Subject business logic."""

from __future__ import annotations

from uuid import UUID

from app.repositories.subjects import SubjectRepository
from app.repositories.weeks import WeekRepository
from app.schemas import Subject, SubjectCreate, SubjectUpdate
from app.services._utils import clean_update
from app.services.errors import NotFoundError

_NULLABLE_FIELDS = frozenset({"description"})


class SubjectService:
    def __init__(
        self, repository: SubjectRepository, weeks: WeekRepository
    ) -> None:
        self._repository = repository
        self._weeks = weeks

    async def list(
        self, *, week_id: UUID | None, limit: int, offset: int
    ) -> list[Subject]:
        return await self._repository.list(
            week_id=week_id, limit=limit, offset=offset
        )

    async def get(self, subject_id: UUID) -> Subject:
        subject = await self._repository.get(subject_id)
        if subject is None:
            raise NotFoundError("subject not found")
        return subject

    async def create(self, payload: SubjectCreate) -> Subject:
        if not await self._weeks.exists(payload.week_id):
            raise NotFoundError("week not found")
        return await self._repository.create(
            week_id=payload.week_id,
            title=payload.title,
            description=payload.description,
            position=payload.position,
        )

    async def update(self, subject_id: UUID, payload: SubjectUpdate) -> Subject:
        data = clean_update(
            payload.model_dump(exclude_unset=True), nullable=_NULLABLE_FIELDS
        )
        if not data:
            return await self.get(subject_id)
        subject = await self._repository.update(subject_id, data)
        if subject is None:
            raise NotFoundError("subject not found")
        return subject

    async def delete(self, subject_id: UUID) -> None:
        if not await self._repository.delete(subject_id):
            raise NotFoundError("subject not found")
