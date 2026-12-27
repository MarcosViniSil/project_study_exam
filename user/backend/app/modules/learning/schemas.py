"""Enrollment, progress and spaced-repetition review schemas."""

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
    review_stage: int = 0
    next_review_at: datetime | None = None
    last_reviewed_at: datetime | None = None
    updated_at: datetime


class CompleteWeekRequest(BaseModel):
    user_id: UUID
    week_id: UUID


class DueReview(BaseModel):
    progress_id: UUID
    user_id: UUID
    course_id: UUID
    course_title: str
    week_id: UUID
    week_number: int
    week_title: str
    subject_id: UUID
    subject_title: str
    content_id: UUID
    content_title: str
    content_type: str
    completed_at: datetime
    review_stage: int
    review_step: int
    total_steps: int = 3
    interval_label: str
    next_review_at: datetime


class ReviewCompleteRequest(BaseModel):
    user_id: UUID
    content_id: UUID


class ReviewCompleteResponse(BaseModel):
    progress_id: UUID
    content_id: UUID
    review_stage: int
    next_review_at: datetime | None
    last_reviewed_at: datetime
    next_interval_label: str | None
