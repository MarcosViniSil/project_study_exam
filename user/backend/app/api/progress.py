"""HTTP endpoints for content progress."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from app.db.query import Database
from app.deps import get_db
from app.repositories.contents import ContentRepository
from app.repositories.progress import ProgressRepository
from app.repositories.users import UserRepository
from app.schemas import Progress, ProgressUpdate, ProgressUpsert
from app.services.progress import ProgressService

router = APIRouter(prefix="/progress", tags=["progress"])


def get_service(db: Database = Depends(get_db)) -> ProgressService:
    return ProgressService(
        ProgressRepository(db), UserRepository(db), ContentRepository(db)
    )


@router.get("", response_model=list[Progress])
async def list_progress(
    user_id: UUID | None = None,
    content_id: UUID | None = None,
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    service: ProgressService = Depends(get_service),
) -> list[Progress]:
    return await service.list(
        user_id=user_id,
        content_id=content_id,
        limit=limit,
        offset=offset,
    )


@router.get("/{progress_id}", response_model=Progress)
async def get_progress(
    progress_id: UUID, service: ProgressService = Depends(get_service)
) -> Progress:
    return await service.get(progress_id)


@router.put("", response_model=Progress)
async def upsert_progress(
    payload: ProgressUpsert, service: ProgressService = Depends(get_service)
) -> Progress:
    return await service.upsert(payload)


@router.patch("/{progress_id}", response_model=Progress)
async def update_progress(
    progress_id: UUID,
    payload: ProgressUpdate,
    service: ProgressService = Depends(get_service),
) -> Progress:
    return await service.update(progress_id, payload)


@router.delete("/{progress_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_progress(
    progress_id: UUID, service: ProgressService = Depends(get_service)
) -> None:
    await service.delete(progress_id)
