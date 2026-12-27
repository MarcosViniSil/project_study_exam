"""HTTP endpoints for enrollments, learning progress and spaced reviews."""

from __future__ import annotations

from uuid import UUID

import asyncpg
from fastapi import APIRouter, Depends, Query, status

from app.core.db import Database, build_where, get_db
from app.core.errors import NotFoundError
from app.modules.learning.schemas import (
    CompleteWeekRequest,
    DueReview,
    Enrollment,
    EnrollmentCreate,
    EnrollmentStatus,
    EnrollmentUpdate,
    Progress,
    ProgressUpdate,
    ProgressUpsert,
    ReviewCompleteRequest,
    ReviewCompleteResponse,
)

enrollments_router = APIRouter(prefix="/enrollments", tags=["enrollments"])
progress_router = APIRouter(prefix="/progress", tags=["progress"])
reviews_router = APIRouter(prefix="/reviews", tags=["reviews"])

_ENROLLMENT_COLS = "id, user_id, course_id, enrolled_at, status"
_PROGRESS_COLS = (
    "id, user_id, content_id, is_completed, completed_at, "
    "review_stage, next_review_at, last_reviewed_at, updated_at"
)
_REVIEW_INTERVAL_LABELS: dict[int, str] = {
    0: "1 dia",
    1: "7 dias",
    2: "1 mês",
}


async def _sync_course_completion(
    db: Database,
    user_id: UUID,
    course_id: UUID,
    *,
    conn: asyncpg.Connection,
) -> None:
    """Mark an active enrollment COMPLETED once every active lesson is done."""
    await db.execute(
        """
        UPDATE user_courses uc
        SET status = 'COMPLETED'
        WHERE uc.user_id = $1
          AND uc.course_id = $2
          AND uc.status = 'ACTIVE'
          AND EXISTS (
              SELECT 1
              FROM weeks w
              JOIN subjects s ON s.week_id = w.id
              JOIN contents c ON c.subject_id = s.id
              WHERE w.course_id = $2 AND c.is_active = TRUE
          )
          AND NOT EXISTS (
              SELECT 1
              FROM weeks w
              JOIN subjects s ON s.week_id = w.id
              JOIN contents c ON c.subject_id = s.id
              LEFT JOIN content_progress cp
                ON cp.content_id = c.id
               AND cp.user_id = $1
               AND cp.is_completed = TRUE
              WHERE w.course_id = $2
                AND c.is_active = TRUE
                AND cp.id IS NULL
          )
        """,
        user_id,
        course_id,
        conn=conn,
    )


# ------------------------------------------------------------
# Enrollments
# ------------------------------------------------------------


@enrollments_router.get("", response_model=list[Enrollment])
async def list_enrollments(
    user_id: UUID | None = None,
    course_id: UUID | None = None,
    status_filter: EnrollmentStatus | None = Query(default=None, alias="status"),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Database = Depends(get_db),
) -> list[Enrollment]:
    clause, params = build_where(
        {
            "user_id": user_id,
            "course_id": course_id,
            "status": status_filter.value if status_filter else None,
        }
    )
    params += [limit, offset]
    rows = await db.fetch(
        f"SELECT {_ENROLLMENT_COLS} FROM user_courses{clause} "
        f"ORDER BY enrolled_at DESC, id LIMIT ${len(params) - 1} OFFSET ${len(params)}",
        *params,
    )
    return [Enrollment(**dict(row)) for row in rows]


@enrollments_router.get("/{enrollment_id}", response_model=Enrollment)
async def get_enrollment(
    enrollment_id: UUID, db: Database = Depends(get_db)
) -> Enrollment:
    row = await db.fetchrow(
        f"SELECT {_ENROLLMENT_COLS} FROM user_courses WHERE id = $1",
        enrollment_id,
    )
    if row is None:
        raise NotFoundError("enrollment not found")
    return Enrollment(**dict(row))


@enrollments_router.post(
    "", response_model=Enrollment, status_code=status.HTTP_201_CREATED
)
async def create_enrollment(
    payload: EnrollmentCreate, db: Database = Depends(get_db)
) -> Enrollment:
    row = await db.fetchrow(
        f"INSERT INTO user_courses (user_id, course_id, status) "
        f"VALUES ($1, $2, $3) RETURNING {_ENROLLMENT_COLS}",
        payload.user_id,
        payload.course_id,
        payload.status.value,
    )
    return Enrollment(**dict(row))


@enrollments_router.patch("/{enrollment_id}", response_model=Enrollment)
async def update_enrollment(
    enrollment_id: UUID,
    payload: EnrollmentUpdate,
    db: Database = Depends(get_db),
) -> Enrollment:
    row = await db.fetchrow(
        f"UPDATE user_courses SET status = $1 WHERE id = $2 RETURNING {_ENROLLMENT_COLS}",
        payload.status.value,
        enrollment_id,
    )
    if row is None:
        raise NotFoundError("enrollment not found")
    return Enrollment(**dict(row))


@enrollments_router.delete(
    "/{enrollment_id}", status_code=status.HTTP_204_NO_CONTENT
)
async def delete_enrollment(
    enrollment_id: UUID, db: Database = Depends(get_db)
) -> None:
    result = await db.execute(
        "DELETE FROM user_courses WHERE id = $1", enrollment_id
    )
    if not result.endswith(" 1"):
        raise NotFoundError("enrollment not found")


# ------------------------------------------------------------
# Content progress
# ------------------------------------------------------------


@progress_router.get("", response_model=list[Progress])
async def list_progress(
    user_id: UUID | None = None,
    content_id: UUID | None = None,
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Database = Depends(get_db),
) -> list[Progress]:
    clause, params = build_where(
        {"user_id": user_id, "content_id": content_id}
    )
    params += [limit, offset]
    rows = await db.fetch(
        f"SELECT {_PROGRESS_COLS} FROM content_progress{clause} "
        f"ORDER BY updated_at DESC, id LIMIT ${len(params) - 1} OFFSET ${len(params)}",
        *params,
    )
    return [Progress(**dict(row)) for row in rows]


@progress_router.get("/{progress_id}", response_model=Progress)
async def get_progress(
    progress_id: UUID, db: Database = Depends(get_db)
) -> Progress:
    row = await db.fetchrow(
        f"SELECT {_PROGRESS_COLS} FROM content_progress WHERE id = $1",
        progress_id,
    )
    if row is None:
        raise NotFoundError("progress not found")
    return Progress(**dict(row))


@progress_router.put("", response_model=Progress)
async def upsert_progress(
    payload: ProgressUpsert, db: Database = Depends(get_db)
) -> Progress:
    async with db.transaction() as conn:
        row = await db.fetchrow(
            f"""
            INSERT INTO content_progress
                (user_id, content_id, is_completed, completed_at, review_stage, next_review_at)
            VALUES (
                $1,
                $2,
                $3,
                CASE WHEN $3 THEN NOW() ELSE NULL END,
                0,
                CASE WHEN $3 THEN NOW() + INTERVAL '1 day' ELSE NULL END
            )
            ON CONFLICT (user_id, content_id) DO UPDATE
            SET is_completed = EXCLUDED.is_completed,
                completed_at = CASE
                    WHEN EXCLUDED.is_completed
                        THEN COALESCE(content_progress.completed_at, NOW())
                    ELSE NULL
                END,
                review_stage = CASE
                    WHEN EXCLUDED.is_completed AND content_progress.is_completed
                        THEN content_progress.review_stage
                    ELSE 0
                END,
                next_review_at = CASE
                    WHEN EXCLUDED.is_completed AND content_progress.is_completed
                        THEN content_progress.next_review_at
                    WHEN EXCLUDED.is_completed
                        THEN NOW() + INTERVAL '1 day'
                    ELSE NULL
                END,
                last_reviewed_at = CASE
                    WHEN EXCLUDED.is_completed AND content_progress.is_completed
                        THEN content_progress.last_reviewed_at
                    ELSE NULL
                END,
                updated_at = NOW()
            RETURNING {_PROGRESS_COLS}
            """,
            payload.user_id,
            payload.content_id,
            payload.is_completed,
            conn=conn,
        )
        if payload.is_completed:
            course_id = await db.fetchval(
                """
                SELECT w.course_id
                FROM contents c
                JOIN subjects s ON s.id = c.subject_id
                JOIN weeks w ON w.id = s.week_id
                WHERE c.id = $1
                """,
                payload.content_id,
                conn=conn,
            )
            if course_id is not None:
                await _sync_course_completion(
                    db, payload.user_id, course_id, conn=conn
                )
    return Progress(**dict(row))


@progress_router.post("/complete-week", response_model=list[Progress])
async def complete_week(
    payload: CompleteWeekRequest, db: Database = Depends(get_db)
) -> list[Progress]:
    """Mark every active lesson in a week as completed in a single transaction."""
    async with db.transaction() as conn:
        course_id = await db.fetchval(
            "SELECT course_id FROM weeks WHERE id = $1",
            payload.week_id,
            conn=conn,
        )
        if course_id is None:
            raise NotFoundError("week not found")

        rows = await db.fetch(
            f"""
            INSERT INTO content_progress
                (user_id, content_id, is_completed, completed_at, review_stage, next_review_at)
            SELECT $1, c.id, TRUE, NOW(), 0, NOW() + INTERVAL '1 day'
            FROM contents c
            JOIN subjects s ON s.id = c.subject_id
            WHERE s.week_id = $2 AND c.is_active = TRUE
            ON CONFLICT (user_id, content_id) DO UPDATE
            SET is_completed = TRUE,
                completed_at = COALESCE(content_progress.completed_at, NOW()),
                review_stage = CASE
                    WHEN content_progress.is_completed THEN content_progress.review_stage
                    ELSE 0
                END,
                next_review_at = CASE
                    WHEN content_progress.is_completed THEN content_progress.next_review_at
                    ELSE NOW() + INTERVAL '1 day'
                END,
                last_reviewed_at = CASE
                    WHEN content_progress.is_completed THEN content_progress.last_reviewed_at
                    ELSE NULL
                END,
                updated_at = NOW()
            RETURNING {_PROGRESS_COLS}
            """,
            payload.user_id,
            payload.week_id,
            conn=conn,
        )
        await _sync_course_completion(db, payload.user_id, course_id, conn=conn)
    return [Progress(**dict(row)) for row in rows]


@progress_router.patch("/{progress_id}", response_model=Progress)
async def update_progress(
    progress_id: UUID,
    payload: ProgressUpdate,
    db: Database = Depends(get_db),
) -> Progress:
    row = await db.fetchrow(
        f"""
        UPDATE content_progress
        SET is_completed = $1,
            completed_at = CASE
                WHEN $1 THEN COALESCE(completed_at, NOW())
                ELSE NULL
            END,
            review_stage = CASE
                WHEN $1 AND is_completed THEN review_stage
                ELSE 0
            END,
            next_review_at = CASE
                WHEN $1 AND is_completed THEN next_review_at
                WHEN $1 THEN NOW() + INTERVAL '1 day'
                ELSE NULL
            END,
            last_reviewed_at = CASE
                WHEN $1 AND is_completed THEN last_reviewed_at
                ELSE NULL
            END,
            updated_at = NOW()
        WHERE id = $2
        RETURNING {_PROGRESS_COLS}
        """,
        payload.is_completed,
        progress_id,
    )
    if row is None:
        raise NotFoundError("progress not found")
    return Progress(**dict(row))


@progress_router.delete(
    "/{progress_id}", status_code=status.HTTP_204_NO_CONTENT
)
async def delete_progress(
    progress_id: UUID, db: Database = Depends(get_db)
) -> None:
    result = await db.execute(
        "DELETE FROM content_progress WHERE id = $1", progress_id
    )
    if not result.endswith(" 1"):
        raise NotFoundError("progress not found")


# ------------------------------------------------------------
# Forgetting-curve reviews (1 day -> 7 days -> 1 month)
# ------------------------------------------------------------


@reviews_router.get("/due", response_model=list[DueReview])
async def list_due_reviews(
    user_id: UUID = Query(...),
    db: Database = Depends(get_db),
) -> list[DueReview]:
    """Return completed lessons whose spaced-repetition review is due."""
    rows = await db.fetch(
        """
        SELECT
            cp.id              AS progress_id,
            cp.user_id         AS user_id,
            cp.content_id      AS content_id,
            cp.completed_at    AS completed_at,
            cp.review_stage    AS review_stage,
            cp.next_review_at  AS next_review_at,
            c.title            AS content_title,
            c.content_type     AS content_type,
            s.id               AS subject_id,
            s.title            AS subject_title,
            w.id               AS week_id,
            w.title            AS week_title,
            w.week_number      AS week_number,
            co.id              AS course_id,
            co.title           AS course_title
        FROM content_progress cp
        JOIN contents c  ON c.id = cp.content_id
        JOIN subjects s  ON s.id = c.subject_id
        JOIN weeks w     ON w.id = s.week_id
        JOIN courses co  ON co.id = w.course_id
        JOIN user_courses uc
          ON uc.user_id = cp.user_id
         AND uc.course_id = co.id
         AND uc.status <> 'CANCELLED'
        WHERE cp.user_id = $1
          AND cp.is_completed = TRUE
          AND c.is_active = TRUE
          AND cp.review_stage < 3
          AND cp.next_review_at IS NOT NULL
          AND cp.next_review_at <= NOW()
        ORDER BY cp.next_review_at ASC, cp.id ASC
        """,
        user_id,
    )
    return [
        DueReview(
            progress_id=row["progress_id"],
            user_id=row["user_id"],
            course_id=row["course_id"],
            course_title=row["course_title"],
            week_id=row["week_id"],
            week_number=row["week_number"],
            week_title=row["week_title"],
            subject_id=row["subject_id"],
            subject_title=row["subject_title"],
            content_id=row["content_id"],
            content_title=row["content_title"],
            content_type=row["content_type"],
            completed_at=row["completed_at"],
            review_stage=row["review_stage"],
            review_step=row["review_stage"] + 1,
            interval_label=_REVIEW_INTERVAL_LABELS.get(
                row["review_stage"], "1 mês"
            ),
            next_review_at=row["next_review_at"],
        )
        for row in rows
    ]


@reviews_router.post("/complete", response_model=ReviewCompleteResponse)
async def complete_review(
    payload: ReviewCompleteRequest, db: Database = Depends(get_db)
) -> ReviewCompleteResponse:
    """Advance a lesson along the forgetting curve: 1d -> 7d -> 1m -> done."""
    row = await db.fetchrow(
        """
        UPDATE content_progress
        SET review_stage = LEAST(review_stage + 1, 3),
            next_review_at = CASE review_stage
                WHEN 0 THEN NOW() + INTERVAL '7 days'
                WHEN 1 THEN NOW() + INTERVAL '1 month'
                ELSE NULL
            END,
            last_reviewed_at = NOW(),
            updated_at = NOW()
        WHERE user_id = $1
          AND content_id = $2
          AND is_completed = TRUE
        RETURNING id, content_id, review_stage, next_review_at, last_reviewed_at
        """,
        payload.user_id,
        payload.content_id,
    )
    if row is None:
        raise NotFoundError("completed lesson progress not found")

    new_stage = row["review_stage"]
    return ReviewCompleteResponse(
        progress_id=row["id"],
        content_id=row["content_id"],
        review_stage=new_stage,
        next_review_at=row["next_review_at"],
        last_reviewed_at=row["last_reviewed_at"],
        next_interval_label=_REVIEW_INTERVAL_LABELS.get(new_stage),
    )


router = APIRouter()
router.include_router(enrollments_router)
router.include_router(progress_router)
router.include_router(reviews_router)
