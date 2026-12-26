"""HTTP endpoints for contents."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from app.db.query import Database
from app.deps import get_db
from app.repositories.contents import ContentRepository
from app.repositories.subjects import SubjectRepository
from app.schemas import Content, ContentCreate, ContentUpdate
from app.services.contents import ContentService

router = APIRouter(prefix="/contents", tags=["contents"])


def get_service(db: Database = Depends(get_db)) -> ContentService:
    return ContentService(ContentRepository(db), SubjectRepository(db))


@router.get("", response_model=list[Content])
async def list_contents(
    subject_id: UUID | None = None,
    is_active: bool | None = None,
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    service: ContentService = Depends(get_service),
) -> list[Content]:
    return await service.list(
        subject_id=subject_id,
        is_active=is_active,
        limit=limit,
        offset=offset,
    )


@router.get("/{content_id}", response_model=Content)
async def get_content(
    content_id: UUID, service: ContentService = Depends(get_service)
) -> Content:
    return await service.get(content_id)


@router.post(
    "", response_model=Content, status_code=status.HTTP_201_CREATED
)
async def create_content(
    payload: ContentCreate, service: ContentService = Depends(get_service)
) -> Content:
    return await service.create(payload)


@router.patch("/{content_id}", response_model=Content)
async def update_content(
    content_id: UUID,
    payload: ContentUpdate,
    service: ContentService = Depends(get_service),
) -> Content:
    return await service.update(content_id, payload)


@router.delete("/{content_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_content(
    content_id: UUID, service: ContentService = Depends(get_service)
) -> None:
    await service.delete(content_id)
