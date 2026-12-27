"""User schemas."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

_EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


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
