"""HTTP endpoints for subjects."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from app.db.query import Database
from app.deps import get_db
from app.repositories.subjects import SubjectRepository
from app.repositories.weeks import WeekRepository
from app.schemas import Subject, SubjectCreate, SubjectUpdate
from app.services.subjects import SubjectService

router = APIRouter(prefix="/subjects", tags=["subjects"])


def get_service(db: Database = Depends(get_db)) -> SubjectService:
    return SubjectService(SubjectRepository(db), WeekRepository(db))


@router.get("", response_model=list[Subject])
async def list_subjects(
    week_id: UUID | None = None,
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    service: SubjectService = Depends(get_service),
) -> list[Subject]:
    return await service.list(week_id=week_id, limit=limit, offset=offset)


@router.get("/{subject_id}", response_model=Subject)
async def get_subject(
    subject_id: UUID, service: SubjectService = Depends(get_service)
) -> Subject:
    return await service.get(subject_id)


@router.post("", response_model=Subject, status_code=status.HTTP_201_CREATED)
async def create_subject(
    payload: SubjectCreate, service: SubjectService = Depends(get_service)
) -> Subject:
    return await service.create(payload)


@router.patch("/{subject_id}", response_model=Subject)
async def update_subject(
    subject_id: UUID,
    payload: SubjectUpdate,
    service: SubjectService = Depends(get_service),
) -> Subject:
    return await service.update(subject_id, payload)


@router.delete("/{subject_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_subject(
    subject_id: UUID, service: SubjectService = Depends(get_service)
) -> None:
    await service.delete(subject_id)
