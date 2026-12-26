"""Alternative business logic."""

from __future__ import annotations

from uuid import UUID

from app.repositories.alternatives import AlternativeRepository
from app.repositories.questions import QuestionRepository
from app.schemas import Alternative, AlternativeCreate, AlternativeUpdate
from app.services._utils import clean_update
from app.services.errors import NotFoundError


class AlternativeService:
    def __init__(
        self,
        repository: AlternativeRepository,
        questions: QuestionRepository,
    ) -> None:
        self._repository = repository
        self._questions = questions

    async def list(
        self, *, question_id: UUID | None, limit: int, offset: int
    ) -> list[Alternative]:
        return await self._repository.list(
            question_id=question_id, limit=limit, offset=offset
        )

    async def get(self, alternative_id: UUID) -> Alternative:
        alternative = await self._repository.get(alternative_id)
        if alternative is None:
            raise NotFoundError("alternative not found")
        return alternative

    async def create(self, payload: AlternativeCreate) -> Alternative:
        if not await self._questions.exists(payload.question_id):
            raise NotFoundError("question not found")
        return await self._repository.create(
            question_id=payload.question_id,
            description=payload.description,
            is_correct=payload.is_correct,
        )

    async def update(
        self, alternative_id: UUID, payload: AlternativeUpdate
    ) -> Alternative:
        data = clean_update(payload.model_dump(exclude_unset=True))
        if not data:
            return await self.get(alternative_id)
        alternative = await self._repository.update(alternative_id, data)
        if alternative is None:
            raise NotFoundError("alternative not found")
        return alternative

    async def delete(self, alternative_id: UUID) -> None:
        if not await self._repository.delete(alternative_id):
            raise NotFoundError("alternative not found")
