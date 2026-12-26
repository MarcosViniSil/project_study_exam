"""HTTP endpoints for enrollments (``user_courses``)."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query, status as http_status

from app.db.query import Database
from app.deps import get_db
from app.repositories.courses import CourseRepository
from app.repositories.enrollments import EnrollmentRepository
from app.repositories.users import UserRepository
from app.schemas import (
    Enrollment,
    EnrollmentCreate,
    EnrollmentStatus,
    EnrollmentUpdate,
)
from app.services.enrollments import EnrollmentService

router = APIRouter(prefix="/enrollments", tags=["enrollments"])


def get_service(db: Database = Depends(get_db)) -> EnrollmentService:
    return EnrollmentService(
        EnrollmentRepository(db), UserRepository(db), CourseRepository(db)
    )


@router.get("", response_model=list[Enrollment])
async def list_enrollments(
    user_id: UUID | None = None,
    course_id: UUID | None = None,
    status: EnrollmentStatus | None = None,
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    service: EnrollmentService = Depends(get_service),
) -> list[Enrollment]:
    return await service.list(
        user_id=user_id,
        course_id=course_id,
        status=status,
        limit=limit,
        offset=offset,
    )


@router.get("/{enrollment_id}", response_model=Enrollment)
async def get_enrollment(
    enrollment_id: UUID, service: EnrollmentService = Depends(get_service)
) -> Enrollment:
    return await service.get(enrollment_id)


@router.post(
    "", response_model=Enrollment, status_code=http_status.HTTP_201_CREATED
)
async def create_enrollment(
    payload: EnrollmentCreate, service: EnrollmentService = Depends(get_service)
) -> Enrollment:
    return await service.create(payload)


@router.patch("/{enrollment_id}", response_model=Enrollment)
async def update_enrollment(
    enrollment_id: UUID,
    payload: EnrollmentUpdate,
    service: EnrollmentService = Depends(get_service),
) -> Enrollment:
    return await service.update(enrollment_id, payload)


@router.delete(
    "/{enrollment_id}", status_code=http_status.HTTP_204_NO_CONTENT
)
async def delete_enrollment(
    enrollment_id: UUID, service: EnrollmentService = Depends(get_service)
) -> None:
    await service.delete(enrollment_id)
