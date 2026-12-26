"""Pydantic schemas for the Study Sister API.

One pair of create/update models plus a read model per table in
``sql/schema.sql``. Read models mirror the columns the API exposes.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, Field

_EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


class EnrollmentStatus(str, Enum):
    ACTIVE = "ACTIVE"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


class ContentType(str, Enum):
    VIDEO = "VIDEO"
    TEXT = "TEXT"
    PDF = "PDF"
    EXTERNAL_LINK = "EXTERNAL_LINK"


# ------------------------------------------------------------
# Users
# ------------------------------------------------------------


class UserCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    email: str = Field(min_length=3, max_length=255, pattern=_EMAIL_PATTERN)
    password: str = Field(min_length=8, max_length=128)


class UserUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=150)
    email: str | None = Field(
        default=None, min_length=3, max_length=255, pattern=_EMAIL_PATTERN
    )
    password: str | None = Field(default=None, min_length=8, max_length=128)


class User(BaseModel):
    id: UUID
    name: str
    email: str
    created_at: datetime
    updated_at: datetime


# ------------------------------------------------------------
# Courses
# ------------------------------------------------------------


class CourseCreate(BaseModel):
    title: str = Field(min_length=1, max_length=150)
    description: str | None = None
    thumbnail_url: str | None = None
    is_active: bool = True


class CourseUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=150)
    description: str | None = None
    thumbnail_url: str | None = None
    is_active: bool | None = None


class Course(BaseModel):
    id: UUID
    title: str
    description: str | None
    thumbnail_url: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime


# ------------------------------------------------------------
# Enrollments (user_courses)
# ------------------------------------------------------------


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


# ------------------------------------------------------------
# Weeks
# ------------------------------------------------------------


class WeekCreate(BaseModel):
    course_id: UUID
    title: str = Field(min_length=1, max_length=150)
    description: str | None = None
    week_number: int = Field(gt=0)


class WeekUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=150)
    description: str | None = None
    week_number: int | None = Field(default=None, gt=0)


class Week(BaseModel):
    id: UUID
    course_id: UUID
    title: str
    description: str | None
    week_number: int
    created_at: datetime


# ------------------------------------------------------------
# Subjects
# ------------------------------------------------------------


class SubjectCreate(BaseModel):
    week_id: UUID
    title: str = Field(min_length=1, max_length=150)
    description: str | None = None
    position: int = Field(default=0, ge=0)


class SubjectUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=150)
    description: str | None = None
    position: int | None = Field(default=None, ge=0)


class Subject(BaseModel):
    id: UUID
    week_id: UUID
    title: str
    description: str | None
    position: int
    created_at: datetime


# ------------------------------------------------------------
# Contents
# ------------------------------------------------------------


class ContentCreate(BaseModel):
    subject_id: UUID
    title: str = Field(min_length=1, max_length=150)
    description: str | None = None
    content_type: ContentType = ContentType.VIDEO
    video_url: str | None = None
    position: int = Field(default=0, ge=0)
    is_active: bool = True


class ContentUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=150)
    description: str | None = None
    content_type: ContentType | None = None
    video_url: str | None = None
    position: int | None = Field(default=None, ge=0)
    is_active: bool | None = None


class Content(BaseModel):
    id: UUID
    subject_id: UUID
    title: str
    description: str | None
    content_type: ContentType
    video_url: str | None
    position: int
    is_active: bool
    created_at: datetime
    updated_at: datetime


# ------------------------------------------------------------
# Questions
# ------------------------------------------------------------


class QuestionCreate(BaseModel):
    content_id: UUID
    statement: str = Field(min_length=1)
    explanation: str | None = None
    is_active: bool = True


class QuestionUpdate(BaseModel):
    statement: str | None = Field(default=None, min_length=1)
    explanation: str | None = None
    is_active: bool | None = None


class Question(BaseModel):
    id: UUID
    content_id: UUID
    statement: str
    explanation: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime


# ------------------------------------------------------------
# Alternatives
# ------------------------------------------------------------


class AlternativeCreate(BaseModel):
    question_id: UUID
    description: str = Field(min_length=1)
    is_correct: bool = False


class AlternativeUpdate(BaseModel):
    description: str | None = Field(default=None, min_length=1)
    is_correct: bool | None = None


class Alternative(BaseModel):
    id: UUID
    question_id: UUID
    description: str
    is_correct: bool
    created_at: datetime


# ------------------------------------------------------------
# User answers
# ------------------------------------------------------------


class AnswerCreate(BaseModel):
    user_id: UUID
    question_id: UUID
    alternative_id: UUID


class Answer(BaseModel):
    id: UUID
    user_id: UUID
    question_id: UUID
    alternative_id: UUID
    is_correct: bool
    answered_at: datetime


# ------------------------------------------------------------
# Content progress
# ------------------------------------------------------------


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
