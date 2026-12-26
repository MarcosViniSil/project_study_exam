"""HTTP endpoints for users."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from app.db.query import Database
from app.deps import get_db
from app.repositories.users import UserRepository
from app.schemas import User, UserCreate, UserUpdate
from app.services.users import UserService

router = APIRouter(prefix="/users", tags=["users"])


def get_service(db: Database = Depends(get_db)) -> UserService:
    return UserService(UserRepository(db))


@router.get("", response_model=list[User])
async def list_users(
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    service: UserService = Depends(get_service),
) -> list[User]:
    return await service.list(limit=limit, offset=offset)


@router.get("/{user_id}", response_model=User)
async def get_user(
    user_id: UUID, service: UserService = Depends(get_service)
) -> User:
    return await service.get(user_id)


@router.post("", response_model=User, status_code=status.HTTP_201_CREATED)
async def create_user(
    payload: UserCreate, service: UserService = Depends(get_service)
) -> User:
    return await service.create(payload)


@router.patch("/{user_id}", response_model=User)
async def update_user(
    user_id: UUID,
    payload: UserUpdate,
    service: UserService = Depends(get_service),
) -> User:
    return await service.update(user_id, payload)


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: UUID, service: UserService = Depends(get_service)
) -> None:
    await service.delete(user_id)
