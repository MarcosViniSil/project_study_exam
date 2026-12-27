"""Schemas for courses, weeks, subjects, contents and aggregated course trail."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, Field

from app.modules.learning.schemas import Enrollment


class ContentType(str, Enum):
    VIDEO = "VIDEO"
    TEXT = "TEXT"
    PDF = "PDF"
    EXTERNAL_LINK = "EXTERNAL_LINK"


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


class ContentCreate(BaseModel):
    subject_id: UUID
    title: str = Field(min_length=1, max_length=150)
    description: str | None = None
    content_type: ContentType = ContentType.VIDEO
    video_url: str | None = None
    summary_path: str | None = None
    position: int = Field(default=0, ge=0)
    is_active: bool = True


class ContentUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=150)
    description: str | None = None
    content_type: ContentType | None = None
    video_url: str | None = None
    summary_path: str | None = None
    position: int | None = Field(default=None, ge=0)
    is_active: bool | None = None


class Content(BaseModel):
    id: UUID
    subject_id: UUID
    title: str
    description: str | None
    content_type: ContentType
    video_url: str | None
    summary_path: str | None = None
    position: int
    is_active: bool
    created_at: datetime
    updated_at: datetime


class ContentSummary(BaseModel):
    content_id: UUID
    content_title: str
    content_type: ContentType
    subject_id: UUID
    subject_title: str
    week_id: UUID
    week_number: int
    week_title: str
    course_id: UUID
    course_title: str
    summary_path: str
    summary_url: str
    markdown: str


class TrailLesson(BaseModel):
    content: Content
    week: Week
    subject: Subject


class CourseTrail(BaseModel):
    course: Course
    enrollment: Enrollment | None
    items: list[TrailLesson]
    completed_content_ids: list[UUID]
