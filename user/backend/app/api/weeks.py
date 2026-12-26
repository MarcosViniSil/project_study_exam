"""HTTP endpoints for course weeks."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from app.db.query import Database
from app.deps import get_db
from app.repositories.courses import CourseRepository
from app.repositories.weeks import WeekRepository
from app.schemas import Week, WeekCreate, WeekUpdate
from app.services.weeks import WeekService

router = APIRouter(prefix="/weeks", tags=["weeks"])


def get_service(db: Database = Depends(get_db)) -> WeekService:
    return WeekService(WeekRepository(db), CourseRepository(db))


@router.get("", response_model=list[Week])
async def list_weeks(
    course_id: UUID | None = None,
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    service: WeekService = Depends(get_service),
) -> list[Week]:
    return await service.list(
        course_id=course_id, limit=limit, offset=offset
    )


@router.get("/{week_id}", response_model=Week)
async def get_week(
    week_id: UUID, service: WeekService = Depends(get_service)
) -> Week:
    return await service.get(week_id)


@router.post("", response_model=Week, status_code=status.HTTP_201_CREATED)
async def create_week(
    payload: WeekCreate, service: WeekService = Depends(get_service)
) -> Week:
    return await service.create(payload)


@router.patch("/{week_id}", response_model=Week)
async def update_week(
    week_id: UUID,
    payload: WeekUpdate,
    service: WeekService = Depends(get_service),
) -> Week:
    return await service.update(week_id, payload)


@router.delete("/{week_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_week(
    week_id: UUID, service: WeekService = Depends(get_service)
) -> None:
    await service.delete(week_id)
