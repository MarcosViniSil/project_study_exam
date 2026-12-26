"""HTTP endpoints for question alternatives."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from app.db.query import Database
from app.deps import get_db
from app.repositories.alternatives import AlternativeRepository
from app.repositories.questions import QuestionRepository
from app.schemas import Alternative, AlternativeCreate, AlternativeUpdate
from app.services.alternatives import AlternativeService

router = APIRouter(prefix="/alternatives", tags=["alternatives"])


def get_service(db: Database = Depends(get_db)) -> AlternativeService:
    return AlternativeService(
        AlternativeRepository(db), QuestionRepository(db)
    )


@router.get("", response_model=list[Alternative])
async def list_alternatives(
    question_id: UUID | None = None,
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    service: AlternativeService = Depends(get_service),
) -> list[Alternative]:
    return await service.list(
        question_id=question_id, limit=limit, offset=offset
    )


@router.get("/{alternative_id}", response_model=Alternative)
async def get_alternative(
    alternative_id: UUID, service: AlternativeService = Depends(get_service)
) -> Alternative:
    return await service.get(alternative_id)


@router.post(
    "", response_model=Alternative, status_code=status.HTTP_201_CREATED
)
async def create_alternative(
    payload: AlternativeCreate,
    service: AlternativeService = Depends(get_service),
) -> Alternative:
    return await service.create(payload)


@router.patch("/{alternative_id}", response_model=Alternative)
async def update_alternative(
    alternative_id: UUID,
    payload: AlternativeUpdate,
    service: AlternativeService = Depends(get_service),
) -> Alternative:
    return await service.update(alternative_id, payload)


@router.delete(
    "/{alternative_id}", status_code=status.HTTP_204_NO_CONTENT
)
async def delete_alternative(
    alternative_id: UUID, service: AlternativeService = Depends(get_service)
) -> None:
    await service.delete(alternative_id)
