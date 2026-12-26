"""Question business logic."""

from __future__ import annotations

from uuid import UUID

from app.repositories.contents import ContentRepository
from app.repositories.questions import QuestionRepository
from app.schemas import Question, QuestionCreate, QuestionUpdate
from app.services._utils import clean_update
from app.services.errors import NotFoundError

_NULLABLE_FIELDS = frozenset({"explanation"})


class QuestionService:
    def __init__(
        self, repository: QuestionRepository, contents: ContentRepository
    ) -> None:
        self._repository = repository
        self._contents = contents

    async def list(
        self,
        *,
        content_id: UUID | None,
        is_active: bool | None,
        limit: int,
        offset: int,
    ) -> list[Question]:
        return await self._repository.list(
            content_id=content_id,
            is_active=is_active,
            limit=limit,
            offset=offset,
        )

    async def get(self, question_id: UUID) -> Question:
        question = await self._repository.get(question_id)
        if question is None:
            raise NotFoundError("question not found")
        return question

    async def create(self, payload: QuestionCreate) -> Question:
        if not await self._contents.exists(payload.content_id):
            raise NotFoundError("content not found")
        return await self._repository.create(
            content_id=payload.content_id,
            statement=payload.statement,
            explanation=payload.explanation,
            is_active=payload.is_active,
        )

    async def update(
        self, question_id: UUID, payload: QuestionUpdate
    ) -> Question:
        data = clean_update(
            payload.model_dump(exclude_unset=True), nullable=_NULLABLE_FIELDS
        )
        if not data:
            return await self.get(question_id)
        question = await self._repository.update(question_id, data)
        if question is None:
            raise NotFoundError("question not found")
        return question

    async def delete(self, question_id: UUID) -> None:
        if not await self._repository.delete(question_id):
            raise NotFoundError("question not found")
