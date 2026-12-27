"""Enrollment and progress schemas."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from uuid import UUID

from pydantic import BaseModel


class EnrollmentStatus(str, Enum):
    ACTIVE = "ACTIVE"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


class EnrollmentCreate(BaseModel):
    user_id: UUID
    course_id: UUID
    status: EnrollmentStatus = EnrollmentStatus.ACTIVE


class EnrollmentUpdate(BaseModel):
    status: EnrollmentStatus


class Enrollment(BaseModel):
    id: UUID
    user_id: UUID
    course_id: UUID
    enrolled_at: datetime
    status: EnrollmentStatus


class ProgressUpsert(BaseModel):
    user_id: UUID
    content_id: UUID
    is_completed: bool = False


class ProgressUpdate(BaseModel):
    is_completed: bool


class Progress(BaseModel):
    id: UUID
    user_id: UUID
    content_id: UUID
    is_completed: bool
    completed_at: datetime | None
    updated_at: datetime


class CompleteWeekRequest(BaseModel):
    user_id: UUID
    week_id: UUID
