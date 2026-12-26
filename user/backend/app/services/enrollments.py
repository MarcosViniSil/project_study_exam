"""Enrollment business logic."""

from __future__ import annotations

from uuid import UUID

from app.repositories.courses import CourseRepository
from app.repositories.enrollments import EnrollmentRepository
from app.repositories.users import UserRepository
from app.schemas import (
    Enrollment,
    EnrollmentCreate,
    EnrollmentStatus,
    EnrollmentUpdate,
)
from app.services.errors import NotFoundError


class EnrollmentService:
    def __init__(
        self,
        repository: EnrollmentRepository,
        users: UserRepository,
        courses: CourseRepository,
    ) -> None:
        self._repository = repository
        self._users = users
        self._courses = courses

    async def list(
        self,
        *,
        user_id: UUID | None,
        course_id: UUID | None,
        status: EnrollmentStatus | None,
        limit: int,
        offset: int,
    ) -> list[Enrollment]:
        return await self._repository.list(
            user_id=user_id,
            course_id=course_id,
            status=status,
            limit=limit,
            offset=offset,
        )

    async def get(self, enrollment_id: UUID) -> Enrollment:
        enrollment = await self._repository.get(enrollment_id)
        if enrollment is None:
            raise NotFoundError("enrollment not found")
        return enrollment

    async def create(self, payload: EnrollmentCreate) -> Enrollment:
        if not await self._users.exists(payload.user_id):
            raise NotFoundError("user not found")
        if not await self._courses.exists(payload.course_id):
            raise NotFoundError("course not found")
        return await self._repository.create(
            user_id=payload.user_id,
            course_id=payload.course_id,
            status=payload.status,
        )

    async def update(
        self, enrollment_id: UUID, payload: EnrollmentUpdate
    ) -> Enrollment:
        enrollment = await self._repository.update(
            enrollment_id, {"status": payload.status}
        )
        if enrollment is None:
            raise NotFoundError("enrollment not found")
        return enrollment

    async def delete(self, enrollment_id: UUID) -> None:
        if not await self._repository.delete(enrollment_id):
            raise NotFoundError("enrollment not found")
