"""HTTP endpoints for user answers.

Answers are immutable attempts: they can be listed, created and deleted,
but never updated.
"""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from app.db.query import Database
from app.deps import get_db
from app.repositories.alternatives import AlternativeRepository
from app.repositories.answers import AnswerRepository
from app.repositories.questions import QuestionRepository
from app.repositories.users import UserRepository
from app.schemas import Answer, AnswerCreate
from app.services.answers import AnswerService

router = APIRouter(prefix="/answers", tags=["answers"])


def get_service(db: Database = Depends(get_db)) -> AnswerService:
    return AnswerService(
        AnswerRepository(db),
        UserRepository(db),
        QuestionRepository(db),
        AlternativeRepository(db),
    )


@router.get("", response_model=list[Answer])
async def list_answers(
    user_id: UUID | None = None,
    question_id: UUID | None = None,
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    service: AnswerService = Depends(get_service),
) -> list[Answer]:
    return await service.list(
        user_id=user_id,
        question_id=question_id,
        limit=limit,
        offset=offset,
    )


@router.get("/{answer_id}", response_model=Answer)
async def get_answer(
    answer_id: UUID, service: AnswerService = Depends(get_service)
) -> Answer:
    return await service.get(answer_id)


@router.post("", response_model=Answer, status_code=status.HTTP_201_CREATED)
async def create_answer(
    payload: AnswerCreate, service: AnswerService = Depends(get_service)
) -> Answer:
    return await service.create(payload)


@router.delete("/{answer_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_answer(
    answer_id: UUID, service: AnswerService = Depends(get_service)
) -> None:
    await service.delete(answer_id)
