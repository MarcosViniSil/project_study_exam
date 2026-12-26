"""HTTP endpoints for questions."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from app.db.query import Database
from app.deps import get_db
from app.repositories.contents import ContentRepository
from app.repositories.questions import QuestionRepository
from app.schemas import Question, QuestionCreate, QuestionUpdate
from app.services.questions import QuestionService

router = APIRouter(prefix="/questions", tags=["questions"])


def get_service(db: Database = Depends(get_db)) -> QuestionService:
    return QuestionService(QuestionRepository(db), ContentRepository(db))


@router.get("", response_model=list[Question])
async def list_questions(
    content_id: UUID | None = None,
    is_active: bool | None = None,
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    service: QuestionService = Depends(get_service),
) -> list[Question]:
    return await service.list(
        content_id=content_id,
        is_active=is_active,
        limit=limit,
        offset=offset,
    )


@router.get("/{question_id}", response_model=Question)
async def get_question(
    question_id: UUID, service: QuestionService = Depends(get_service)
) -> Question:
    return await service.get(question_id)


@router.post(
    "", response_model=Question, status_code=status.HTTP_201_CREATED
)
async def create_question(
    payload: QuestionCreate, service: QuestionService = Depends(get_service)
) -> Question:
    return await service.create(payload)


@router.patch("/{question_id}", response_model=Question)
async def update_question(
    question_id: UUID,
    payload: QuestionUpdate,
    service: QuestionService = Depends(get_service),
) -> Question:
    return await service.update(question_id, payload)


@router.delete("/{question_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_question(
    question_id: UUID, service: QuestionService = Depends(get_service)
) -> None:
    await service.delete(question_id)
