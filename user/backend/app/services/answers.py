"""User answer business logic."""

from __future__ import annotations

from uuid import UUID

from app.repositories.alternatives import AlternativeRepository
from app.repositories.answers import AnswerRepository
from app.repositories.questions import QuestionRepository
from app.repositories.users import UserRepository
from app.schemas import Answer, AnswerCreate
from app.services.errors import NotFoundError, ValidationError


class AnswerService:
    def __init__(
        self,
        repository: AnswerRepository,
        users: UserRepository,
        questions: QuestionRepository,
        alternatives: AlternativeRepository,
    ) -> None:
        self._repository = repository
        self._users = users
        self._questions = questions
        self._alternatives = alternatives

    async def list(
        self,
        *,
        user_id: UUID | None,
        question_id: UUID | None,
        limit: int,
        offset: int,
    ) -> list[Answer]:
        return await self._repository.list(
            user_id=user_id,
            question_id=question_id,
            limit=limit,
            offset=offset,
        )

    async def get(self, answer_id: UUID) -> Answer:
        answer = await self._repository.get(answer_id)
        if answer is None:
            raise NotFoundError("answer not found")
        return answer

    async def create(self, payload: AnswerCreate) -> Answer:
        if not await self._users.exists(payload.user_id):
            raise NotFoundError("user not found")
        if not await self._questions.exists(payload.question_id):
            raise NotFoundError("question not found")

        alternative = await self._alternatives.get(payload.alternative_id)
        if alternative is None:
            raise NotFoundError("alternative not found")
        if alternative.question_id != payload.question_id:
            raise ValidationError(
                "alternative does not belong to the given question"
            )

        return await self._repository.create(
            user_id=payload.user_id,
            question_id=payload.question_id,
            alternative_id=payload.alternative_id,
            is_correct=alternative.is_correct,
        )

    async def delete(self, answer_id: UUID) -> None:
        if not await self._repository.delete(answer_id):
            raise NotFoundError("answer not found")
