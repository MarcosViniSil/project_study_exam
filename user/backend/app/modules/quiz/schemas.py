"""Schemas for questions, alternatives, answers and aggregated lesson quiz."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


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


class QuizQuestion(BaseModel):
    question: Question
    alternatives: list[Alternative]
