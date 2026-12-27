"""HTTP endpoints for courses, weeks, subjects, contents and course trail."""

from __future__ import annotations

import asyncio
import urllib.error
import urllib.request
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from app.core.config import get_settings
from app.core.db import Database, build_update, build_where, clean_update, get_db
from app.core.errors import AppError, NotFoundError, ValidationError
from app.modules.courses.schemas import (
    Content,
    ContentCreate,
    ContentSummary,
    ContentType,
    ContentUpdate,
    Course,
    CourseCreate,
    CourseTrail,
    CourseUpdate,
    Subject,
    SubjectCreate,
    SubjectUpdate,
    TrailLesson,
    Week,
    WeekCreate,
    WeekUpdate,
)
from app.modules.learning.schemas import Enrollment

courses_router = APIRouter(prefix="/courses", tags=["courses"])
weeks_router = APIRouter(prefix="/weeks", tags=["weeks"])
subjects_router = APIRouter(prefix="/subjects", tags=["subjects"])
contents_router = APIRouter(prefix="/contents", tags=["contents"])

_COURSE_COLS = "id, title, description, thumbnail_url, is_active, created_at, updated_at"
_WEEK_COLS = "id, course_id, title, description, week_number, created_at"
_SUBJECT_COLS = "id, week_id, title, description, position, created_at"
_CONTENT_COLS = (
    "id, subject_id, title, description, content_type, video_url, "
    "summary_path, position, is_active, created_at, updated_at"
)
_URL_REQUIRED_TYPES = (ContentType.VIDEO, ContentType.EXTERNAL_LINK)


def _validate_content_url(content_type: ContentType, video_url: str | None) -> None:
    if content_type in _URL_REQUIRED_TYPES and not video_url:
        raise ValidationError(
            "video_url is required for VIDEO and EXTERNAL_LINK contents"
        )


def _normalize_summary_path(summary_path: str | None) -> str | None:
    if summary_path is None:
        return None
    cleaned = summary_path.strip()
    return cleaned or None


def _fetch_summary_markdown_sync(url: str, timeout: float) -> str:
    req = urllib.request.Request(
        url,
        headers={"Accept": "text/markdown, text/plain;q=0.9, */*;q=0.8"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            return response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            raise NotFoundError("summary file not found in bucket") from exc
        raise AppError(
            f"failed to fetch summary file (HTTP {exc.code})",
            status_code=502,
            code="summary_fetch_error",
        ) from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise AppError(
            "could not reach summary storage bucket",
            status_code=502,
            code="summary_fetch_error",
        ) from exc


async def _fetch_summary_markdown(url: str, timeout: float) -> str:
    return await asyncio.to_thread(_fetch_summary_markdown_sync, url, timeout)


# ------------------------------------------------------------
# Courses + aggregated course trail
# ------------------------------------------------------------


@courses_router.get("", response_model=list[Course])
async def list_courses(
    is_active: bool | None = None,
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Database = Depends(get_db),
) -> list[Course]:
    clause, params = build_where({"is_active": is_active})
    params += [limit, offset]
    rows = await db.fetch(
        f"SELECT {_COURSE_COLS} FROM courses{clause} "
        f"ORDER BY created_at DESC, id LIMIT ${len(params) - 1} OFFSET ${len(params)}",
        *params,
    )
    return [Course(**dict(row)) for row in rows]


@courses_router.get("/{course_id}", response_model=Course)
async def get_course(
    course_id: UUID, db: Database = Depends(get_db)
) -> Course:
    row = await db.fetchrow(
        f"SELECT {_COURSE_COLS} FROM courses WHERE id = $1", course_id
    )
    if row is None:
        raise NotFoundError("course not found")
    return Course(**dict(row))


@courses_router.get("/{course_id}/trail", response_model=CourseTrail)
async def get_course_trail(
    course_id: UUID,
    user_id: UUID = Query(...),
    db: Database = Depends(get_db),
) -> CourseTrail:
    """Return a course, the user's enrollment, ordered lessons and completed IDs."""
    course = await get_course(course_id, db)

    enrollment_row = await db.fetchrow(
        """
        SELECT id, user_id, course_id, enrolled_at, status
        FROM user_courses
        WHERE user_id = $1 AND course_id = $2 AND status <> 'CANCELLED'
        ORDER BY enrolled_at DESC
        LIMIT 1
        """,
        user_id,
        course_id,
    )
    if enrollment_row is None:
        return CourseTrail(
            course=course,
            enrollment=None,
            items=[],
            completed_content_ids=[],
        )

    rows = await db.fetch(
        """
        SELECT
            w.id            AS w_id,
            w.course_id     AS w_course_id,
            w.title         AS w_title,
            w.description   AS w_description,
            w.week_number   AS w_week_number,
            w.created_at    AS w_created_at,
            s.id            AS s_id,
            s.week_id       AS s_week_id,
            s.title         AS s_title,
            s.description   AS s_description,
            s.position      AS s_position,
            s.created_at    AS s_created_at,
            c.id            AS c_id,
            c.subject_id    AS c_subject_id,
            c.title         AS c_title,
            c.description   AS c_description,
            c.content_type  AS c_content_type,
            c.video_url     AS c_video_url,
            c.summary_path  AS c_summary_path,
            c.position      AS c_position,
            c.is_active     AS c_is_active,
            c.created_at    AS c_created_at,
            c.updated_at    AS c_updated_at
        FROM weeks w
        JOIN subjects s ON s.week_id = w.id
        JOIN contents c ON c.subject_id = s.id
        WHERE w.course_id = $1 AND c.is_active = TRUE
        ORDER BY w.week_number ASC, w.id ASC,
                 s.position ASC, s.id ASC,
                 c.position ASC, c.id ASC
        """,
        course_id,
    )

    items = [
        TrailLesson(
            week=Week(
                id=row["w_id"],
                course_id=row["w_course_id"],
                title=row["w_title"],
                description=row["w_description"],
                week_number=row["w_week_number"],
                created_at=row["w_created_at"],
            ),
            subject=Subject(
                id=row["s_id"],
                week_id=row["s_week_id"],
                title=row["s_title"],
                description=row["s_description"],
                position=row["s_position"],
                created_at=row["s_created_at"],
            ),
            content=Content(
                id=row["c_id"],
                subject_id=row["c_subject_id"],
                title=row["c_title"],
                description=row["c_description"],
                content_type=row["c_content_type"],
                video_url=row["c_video_url"],
                summary_path=row["c_summary_path"],
                position=row["c_position"],
                is_active=row["c_is_active"],
                created_at=row["c_created_at"],
                updated_at=row["c_updated_at"],
            ),
        )
        for row in rows
    ]

    completed_ids: list[UUID] = []
    if items:
        content_ids = [item.content.id for item in items]
        done_rows = await db.fetch(
            """
            SELECT content_id
            FROM content_progress
            WHERE user_id = $1
              AND is_completed = TRUE
              AND content_id = ANY($2::uuid[])
            """,
            user_id,
            content_ids,
        )
        completed_ids = [row["content_id"] for row in done_rows]

    return CourseTrail(
        course=course,
        enrollment=Enrollment(**dict(enrollment_row)),
        items=items,
        completed_content_ids=completed_ids,
    )


@courses_router.post("", response_model=Course, status_code=status.HTTP_201_CREATED)
async def create_course(
    payload: CourseCreate, db: Database = Depends(get_db)
) -> Course:
    row = await db.fetchrow(
        f"INSERT INTO courses (title, description, thumbnail_url, is_active) "
        f"VALUES ($1, $2, $3, $4) RETURNING {_COURSE_COLS}",
        payload.title,
        payload.description,
        payload.thumbnail_url,
        payload.is_active,
    )
    return Course(**dict(row))


@courses_router.patch("/{course_id}", response_model=Course)
async def update_course(
    course_id: UUID,
    payload: CourseUpdate,
    db: Database = Depends(get_db),
) -> Course:
    data = clean_update(
        payload.model_dump(exclude_unset=True),
        nullable=frozenset({"description", "thumbnail_url"}),
    )
    if not data:
        return await get_course(course_id, db)

    statement, params = build_update("courses", data, touch_updated_at=True)
    row = await db.fetchrow(
        f"{statement} WHERE id = ${len(params) + 1} RETURNING {_COURSE_COLS}",
        *params,
        course_id,
    )
    if row is None:
        raise NotFoundError("course not found")
    return Course(**dict(row))


@courses_router.delete("/{course_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_course(
    course_id: UUID, db: Database = Depends(get_db)
) -> None:
    result = await db.execute("DELETE FROM courses WHERE id = $1", course_id)
    if not result.endswith(" 1"):
        raise NotFoundError("course not found")


# ------------------------------------------------------------
# Weeks
# ------------------------------------------------------------


@weeks_router.get("", response_model=list[Week])
async def list_weeks(
    course_id: UUID | None = None,
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Database = Depends(get_db),
) -> list[Week]:
    clause, params = build_where({"course_id": course_id})
    params += [limit, offset]
    rows = await db.fetch(
        f"SELECT {_WEEK_COLS} FROM weeks{clause} "
        f"ORDER BY week_number ASC, id LIMIT ${len(params) - 1} OFFSET ${len(params)}",
        *params,
    )
    return [Week(**dict(row)) for row in rows]


@weeks_router.get("/{week_id}", response_model=Week)
async def get_week(week_id: UUID, db: Database = Depends(get_db)) -> Week:
    row = await db.fetchrow(
        f"SELECT {_WEEK_COLS} FROM weeks WHERE id = $1", week_id
    )
    if row is None:
        raise NotFoundError("week not found")
    return Week(**dict(row))


@weeks_router.post("", response_model=Week, status_code=status.HTTP_201_CREATED)
async def create_week(
    payload: WeekCreate, db: Database = Depends(get_db)
) -> Week:
    row = await db.fetchrow(
        f"INSERT INTO weeks (course_id, title, description, week_number) "
        f"VALUES ($1, $2, $3, $4) RETURNING {_WEEK_COLS}",
        payload.course_id,
        payload.title,
        payload.description,
        payload.week_number,
    )
    return Week(**dict(row))


@weeks_router.patch("/{week_id}", response_model=Week)
async def update_week(
    week_id: UUID, payload: WeekUpdate, db: Database = Depends(get_db)
) -> Week:
    data = clean_update(
        payload.model_dump(exclude_unset=True),
        nullable=frozenset({"description"}),
    )
    if not data:
        return await get_week(week_id, db)

    statement, params = build_update("weeks", data)
    row = await db.fetchrow(
        f"{statement} WHERE id = ${len(params) + 1} RETURNING {_WEEK_COLS}",
        *params,
        week_id,
    )
    if row is None:
        raise NotFoundError("week not found")
    return Week(**dict(row))


@weeks_router.delete("/{week_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_week(week_id: UUID, db: Database = Depends(get_db)) -> None:
    result = await db.execute("DELETE FROM weeks WHERE id = $1", week_id)
    if not result.endswith(" 1"):
        raise NotFoundError("week not found")


# ------------------------------------------------------------
# Subjects
# ------------------------------------------------------------


@subjects_router.get("", response_model=list[Subject])
async def list_subjects(
    week_id: UUID | None = None,
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Database = Depends(get_db),
) -> list[Subject]:
    clause, params = build_where({"week_id": week_id})
    params += [limit, offset]
    rows = await db.fetch(
        f"SELECT {_SUBJECT_COLS} FROM subjects{clause} "
        f"ORDER BY position ASC, id LIMIT ${len(params) - 1} OFFSET ${len(params)}",
        *params,
    )
    return [Subject(**dict(row)) for row in rows]


@subjects_router.get("/{subject_id}", response_model=Subject)
async def get_subject(
    subject_id: UUID, db: Database = Depends(get_db)
) -> Subject:
    row = await db.fetchrow(
        f"SELECT {_SUBJECT_COLS} FROM subjects WHERE id = $1", subject_id
    )
    if row is None:
        raise NotFoundError("subject not found")
    return Subject(**dict(row))


@subjects_router.post(
    "", response_model=Subject, status_code=status.HTTP_201_CREATED
)
async def create_subject(
    payload: SubjectCreate, db: Database = Depends(get_db)
) -> Subject:
    row = await db.fetchrow(
        f"INSERT INTO subjects (week_id, title, description, position) "
        f"VALUES ($1, $2, $3, $4) RETURNING {_SUBJECT_COLS}",
        payload.week_id,
        payload.title,
        payload.description,
        payload.position,
    )
    return Subject(**dict(row))


@subjects_router.patch("/{subject_id}", response_model=Subject)
async def update_subject(
    subject_id: UUID, payload: SubjectUpdate, db: Database = Depends(get_db)
) -> Subject:
    data = clean_update(
        payload.model_dump(exclude_unset=True),
        nullable=frozenset({"description"}),
    )
    if not data:
        return await get_subject(subject_id, db)

    statement, params = build_update("subjects", data)
    row = await db.fetchrow(
        f"{statement} WHERE id = ${len(params) + 1} RETURNING {_SUBJECT_COLS}",
        *params,
        subject_id,
    )
    if row is None:
        raise NotFoundError("subject not found")
    return Subject(**dict(row))


@subjects_router.delete("/{subject_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_subject(
    subject_id: UUID, db: Database = Depends(get_db)
) -> None:
    result = await db.execute("DELETE FROM subjects WHERE id = $1", subject_id)
    if not result.endswith(" 1"):
        raise NotFoundError("subject not found")


# ------------------------------------------------------------
# Contents
# ------------------------------------------------------------


@contents_router.get("", response_model=list[Content])
async def list_contents(
    subject_id: UUID | None = None,
    is_active: bool | None = None,
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Database = Depends(get_db),
) -> list[Content]:
    clause, params = build_where(
        {"subject_id": subject_id, "is_active": is_active}
    )
    params += [limit, offset]
    rows = await db.fetch(
        f"SELECT {_CONTENT_COLS} FROM contents{clause} "
        f"ORDER BY position ASC, id LIMIT ${len(params) - 1} OFFSET ${len(params)}",
        *params,
    )
    return [Content(**dict(row)) for row in rows]


@contents_router.get("/{content_id}", response_model=Content)
async def get_content(
    content_id: UUID, db: Database = Depends(get_db)
) -> Content:
    row = await db.fetchrow(
        f"SELECT {_CONTENT_COLS} FROM contents WHERE id = $1", content_id
    )
    if row is None:
        raise NotFoundError("content not found")
    return Content(**dict(row))


@contents_router.get("/{content_id}/summary", response_model=ContentSummary)
async def get_content_summary(
    content_id: UUID,
    db: Database = Depends(get_db),
) -> ContentSummary:
    """Fetch a content's markdown summary from the configured bucket with subject and course metadata."""
    row = await db.fetchrow(
        """
        SELECT
            c.id           AS content_id,
            c.title        AS content_title,
            c.content_type AS content_type,
            c.summary_path AS summary_path,
            s.id           AS subject_id,
            s.title        AS subject_title,
            w.id           AS week_id,
            w.week_number  AS week_number,
            w.title        AS week_title,
            co.id          AS course_id,
            co.title       AS course_title
        FROM contents c
        JOIN subjects s ON s.id = c.subject_id
        JOIN weeks w ON w.id = s.week_id
        JOIN courses co ON co.id = w.course_id
        WHERE c.id = $1
        """,
        content_id,
    )
    if row is None:
        raise NotFoundError("content not found")

    summary_path = _normalize_summary_path(row["summary_path"])
    if not summary_path:
        raise NotFoundError("summary not available for this content")

    settings = get_settings()
    summary_url = settings.build_summary_url(summary_path)
    markdown = await _fetch_summary_markdown(
        summary_url, settings.summary_fetch_timeout
    )

    return ContentSummary(
        content_id=row["content_id"],
        content_title=row["content_title"],
        content_type=row["content_type"],
        subject_id=row["subject_id"],
        subject_title=row["subject_title"],
        week_id=row["week_id"],
        week_number=row["week_number"],
        week_title=row["week_title"],
        course_id=row["course_id"],
        course_title=row["course_title"],
        summary_path=summary_path,
        summary_url=summary_url,
        markdown=markdown,
    )


@contents_router.post(
    "", response_model=Content, status_code=status.HTTP_201_CREATED
)
async def create_content(
    payload: ContentCreate, db: Database = Depends(get_db)
) -> Content:
    _validate_content_url(payload.content_type, payload.video_url)
    summary_path = _normalize_summary_path(payload.summary_path)
    row = await db.fetchrow(
        f"INSERT INTO contents "
        f"(subject_id, title, description, content_type, video_url, summary_path, position, is_active) "
        f"VALUES ($1, $2, $3, $4, $5, $6, $7, $8) RETURNING {_CONTENT_COLS}",
        payload.subject_id,
        payload.title,
        payload.description,
        payload.content_type.value,
        payload.video_url,
        summary_path,
        payload.position,
        payload.is_active,
    )
    return Content(**dict(row))


@contents_router.patch("/{content_id}", response_model=Content)
async def update_content(
    content_id: UUID, payload: ContentUpdate, db: Database = Depends(get_db)
) -> Content:
    data = clean_update(
        payload.model_dump(exclude_unset=True),
        nullable=frozenset({"description", "video_url", "summary_path"}),
    )
    if not data:
        return await get_content(content_id, db)

    if "summary_path" in data:
        data["summary_path"] = _normalize_summary_path(data["summary_path"])

    current = await get_content(content_id, db)
    content_type = data.get("content_type", current.content_type)
    video_url = data.get("video_url", current.video_url)
    _validate_content_url(content_type, video_url)

    if isinstance(data.get("content_type"), ContentType):
        data["content_type"] = data["content_type"].value

    statement, params = build_update("contents", data, touch_updated_at=True)
    row = await db.fetchrow(
        f"{statement} WHERE id = ${len(params) + 1} RETURNING {_CONTENT_COLS}",
        *params,
        content_id,
    )
    if row is None:
        raise NotFoundError("content not found")
    return Content(**dict(row))


@contents_router.delete("/{content_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_content(
    content_id: UUID, db: Database = Depends(get_db)
) -> None:
    result = await db.execute("DELETE FROM contents WHERE id = $1", content_id)
    if not result.endswith(" 1"):
        raise NotFoundError("content not found")


router = APIRouter()
router.include_router(courses_router)
router.include_router(weeks_router)
router.include_router(subjects_router)
router.include_router(contents_router)
