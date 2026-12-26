"""User business logic, including password hashing."""

from __future__ import annotations

import base64
import hashlib
import os
from uuid import UUID

from app.repositories.users import UserRepository
from app.schemas import User, UserCreate, UserUpdate
from app.services._utils import clean_update
from app.services.errors import NotFoundError

_SCRYPT_N = 2**14
_SCRYPT_R = 8
_SCRYPT_P = 1
_SALT_BYTES = 16
_KEY_BYTES = 32


def _hash_password(password: str) -> str:
    """Hash a password with scrypt and return a self-describing string."""
    salt = os.urandom(_SALT_BYTES)
    digest = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=_SCRYPT_N,
        r=_SCRYPT_R,
        p=_SCRYPT_P,
        dklen=_KEY_BYTES,
    )
    return (
        f"scrypt${_SCRYPT_N}${_SCRYPT_R}${_SCRYPT_P}"
        f"${base64.b64encode(salt).decode()}"
        f"${base64.b64encode(digest).decode()}"
    )


class UserService:
    def __init__(self, repository: UserRepository) -> None:
        self._repository = repository

    async def list(self, *, limit: int, offset: int) -> list[User]:
        return await self._repository.list(limit=limit, offset=offset)

    async def get(self, user_id: UUID) -> User:
        user = await self._repository.get(user_id)
        if user is None:
            raise NotFoundError("user not found")
        return user

    async def create(self, payload: UserCreate) -> User:
        return await self._repository.create(
            name=payload.name,
            email=payload.email,
            password=_hash_password(payload.password),
        )

    async def update(self, user_id: UUID, payload: UserUpdate) -> User:
        data = clean_update(payload.model_dump(exclude_unset=True))
        if "password" in data:
            data["password"] = _hash_password(data["password"])
        if not data:
            return await self.get(user_id)
        user = await self._repository.update(user_id, data)
        if user is None:
            raise NotFoundError("user not found")
        return user

    async def delete(self, user_id: UUID) -> None:
        if not await self._repository.delete(user_id):
            raise NotFoundError("user not found")
