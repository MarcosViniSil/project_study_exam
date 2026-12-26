"""HTTP endpoints for courses."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from app.db.query import Database
from app.deps import get_db
from app.repositories.courses import CourseRepository
from app.schemas import Course, CourseCreate, CourseUpdate
from app.services.courses import CourseService

router = APIRouter(prefix="/courses", tags=["courses"])


def get_service(db: Database = Depends(get_db)) -> CourseService:
    return CourseService(CourseRepository(db))


@router.get("", response_model=list[Course])
async def list_courses(
    is_active: bool | None = None,
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    service: CourseService = Depends(get_service),
) -> list[Course]:
    return await service.list(
        is_active=is_active, limit=limit, offset=offset
    )


@router.get("/{course_id}", response_model=Course)
async def get_course(
    course_id: UUID, service: CourseService = Depends(get_service)
) -> Course:
    return await service.get(course_id)


@router.post("", response_model=Course, status_code=status.HTTP_201_CREATED)
async def create_course(
    payload: CourseCreate, service: CourseService = Depends(get_service)
) -> Course:
    return await service.create(payload)


@router.patch("/{course_id}", response_model=Course)
async def update_course(
    course_id: UUID,
    payload: CourseUpdate,
    service: CourseService = Depends(get_service),
) -> Course:
    return await service.update(course_id, payload)


@router.delete("/{course_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_course(
    course_id: UUID, service: CourseService = Depends(get_service)
) -> None:
    await service.delete(course_id)
