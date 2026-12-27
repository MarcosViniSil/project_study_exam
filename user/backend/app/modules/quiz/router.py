"""HTTP endpoints for questions, alternatives, answers and lesson quiz."""

from __future__ import annotations

from collections import defaultdict
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from app.core.db import Database, build_update, build_where, clean_update, get_db
from app.core.errors import NotFoundError, ValidationError
from app.modules.quiz.schemas import (
    Alternative,
    AlternativeCreate,
    AlternativeUpdate,
    Answer,
    AnswerCreate,
    Question,
    QuestionCreate,
    QuestionUpdate,
    QuizQuestion,
)

questions_router = APIRouter(prefix="/questions", tags=["questions"])
alternatives_router = APIRouter(prefix="/alternatives", tags=["alternatives"])
answers_router = APIRouter(prefix="/answers", tags=["answers"])
lesson_quiz_router = APIRouter(tags=["quiz"])

_QUESTION_COLS = "id, content_id, statement, explanation, is_active, created_at, updated_at"
_ALTERNATIVE_COLS = "id, question_id, description, is_correct, created_at"
_ANSWER_COLS = "id, user_id, question_id, alternative_id, is_correct, answered_at"


# ------------------------------------------------------------
# Aggregated lesson quiz
# ------------------------------------------------------------


@lesson_quiz_router.get(
    "/contents/{content_id}/quiz", response_model=list[QuizQuestion]
)
async def get_lesson_quiz(
    content_id: UUID, db: Database = Depends(get_db)
) -> list[QuizQuestion]:
    """Return active questions for a lesson together with their alternatives."""
    question_rows = await db.fetch(
        f"SELECT {_QUESTION_COLS} FROM questions "
        "WHERE content_id = $1 AND is_active = TRUE "
        "ORDER BY created_at ASC, id ASC",
        content_id,
    )
    if not question_rows:
        return []

    questions = [Question(**dict(row)) for row in question_rows]
    alt_rows = await db.fetch(
        f"SELECT {_ALTERNATIVE_COLS} FROM alternatives "
        "WHERE question_id = ANY($1::uuid[]) "
        "ORDER BY created_at ASC, id ASC",
        [q.id for q in questions],
    )
    alts_by_question: dict[UUID, list[Alternative]] = defaultdict(list)
    for row in alt_rows:
        alt = Alternative(**dict(row))
        alts_by_question[alt.question_id].append(alt)

    return [
        QuizQuestion(question=q, alternatives=alts_by_question[q.id])
        for q in questions
    ]


# ------------------------------------------------------------
# Questions
# ------------------------------------------------------------


@questions_router.get("", response_model=list[Question])
async def list_questions(
    content_id: UUID | None = None,
    is_active: bool | None = None,
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Database = Depends(get_db),
) -> list[Question]:
    clause, params = build_where(
        {"content_id": content_id, "is_active": is_active}
    )
    params += [limit, offset]
    rows = await db.fetch(
        f"SELECT {_QUESTION_COLS} FROM questions{clause} "
        f"ORDER BY created_at ASC, id LIMIT ${len(params) - 1} OFFSET ${len(params)}",
        *params,
    )
    return [Question(**dict(row)) for row in rows]


@questions_router.get("/{question_id}", response_model=Question)
async def get_question(
    question_id: UUID, db: Database = Depends(get_db)
) -> Question:
    row = await db.fetchrow(
        f"SELECT {_QUESTION_COLS} FROM questions WHERE id = $1", question_id
    )
    if row is None:
        raise NotFoundError("question not found")
    return Question(**dict(row))


@questions_router.post(
    "", response_model=Question, status_code=status.HTTP_201_CREATED
)
async def create_question(
    payload: QuestionCreate, db: Database = Depends(get_db)
) -> Question:
    row = await db.fetchrow(
        f"INSERT INTO questions (content_id, statement, explanation, is_active) "
        f"VALUES ($1, $2, $3, $4) RETURNING {_QUESTION_COLS}",
        payload.content_id,
        payload.statement,
        payload.explanation,
        payload.is_active,
    )
    return Question(**dict(row))


@questions_router.patch("/{question_id}", response_model=Question)
async def update_question(
    question_id: UUID, payload: QuestionUpdate, db: Database = Depends(get_db)
) -> Question:
    data = clean_update(
        payload.model_dump(exclude_unset=True),
        nullable=frozenset({"explanation"}),
    )
    if not data:
        return await get_question(question_id, db)

    statement, params = build_update("questions", data, touch_updated_at=True)
    row = await db.fetchrow(
        f"{statement} WHERE id = ${len(params) + 1} RETURNING {_QUESTION_COLS}",
        *params,
        question_id,
    )
    if row is None:
        raise NotFoundError("question not found")
    return Question(**dict(row))


@questions_router.delete(
    "/{question_id}", status_code=status.HTTP_204_NO_CONTENT
)
async def delete_question(
    question_id: UUID, db: Database = Depends(get_db)
) -> None:
    result = await db.execute(
        "DELETE FROM questions WHERE id = $1", question_id
    )
    if not result.endswith(" 1"):
        raise NotFoundError("question not found")


# ------------------------------------------------------------
# Alternatives
# ------------------------------------------------------------


@alternatives_router.get("", response_model=list[Alternative])
async def list_alternatives(
    question_id: UUID | None = None,
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Database = Depends(get_db),
) -> list[Alternative]:
    clause, params = build_where({"question_id": question_id})
    params += [limit, offset]
    rows = await db.fetch(
        f"SELECT {_ALTERNATIVE_COLS} FROM alternatives{clause} "
        f"ORDER BY created_at ASC, id LIMIT ${len(params) - 1} OFFSET ${len(params)}",
        *params,
    )
    return [Alternative(**dict(row)) for row in rows]


@alternatives_router.get("/{alternative_id}", response_model=Alternative)
async def get_alternative(
    alternative_id: UUID, db: Database = Depends(get_db)
) -> Alternative:
    row = await db.fetchrow(
        f"SELECT {_ALTERNATIVE_COLS} FROM alternatives WHERE id = $1",
        alternative_id,
    )
    if row is None:
        raise NotFoundError("alternative not found")
    return Alternative(**dict(row))


@alternatives_router.post(
    "", response_model=Alternative, status_code=status.HTTP_201_CREATED
)
async def create_alternative(
    payload: AlternativeCreate, db: Database = Depends(get_db)
) -> Alternative:
    row = await db.fetchrow(
        f"INSERT INTO alternatives (question_id, description, is_correct) "
        f"VALUES ($1, $2, $3) RETURNING {_ALTERNATIVE_COLS}",
        payload.question_id,
        payload.description,
        payload.is_correct,
    )
    return Alternative(**dict(row))


@alternatives_router.patch("/{alternative_id}", response_model=Alternative)
async def update_alternative(
    alternative_id: UUID,
    payload: AlternativeUpdate,
    db: Database = Depends(get_db),
) -> Alternative:
    data = clean_update(payload.model_dump(exclude_unset=True))
    if not data:
        return await get_alternative(alternative_id, db)

    statement, params = build_update("alternatives", data)
    row = await db.fetchrow(
        f"{statement} WHERE id = ${len(params) + 1} RETURNING {_ALTERNATIVE_COLS}",
        *params,
        alternative_id,
    )
    if row is None:
        raise NotFoundError("alternative not found")
    return Alternative(**dict(row))


@alternatives_router.delete(
    "/{alternative_id}", status_code=status.HTTP_204_NO_CONTENT
)
async def delete_alternative(
    alternative_id: UUID, db: Database = Depends(get_db)
) -> None:
    result = await db.execute(
        "DELETE FROM alternatives WHERE id = $1", alternative_id
    )
    if not result.endswith(" 1"):
        raise NotFoundError("alternative not found")


# ------------------------------------------------------------
# Answers
# ------------------------------------------------------------


@answers_router.get("", response_model=list[Answer])
async def list_answers(
    user_id: UUID | None = None,
    question_id: UUID | None = None,
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Database = Depends(get_db),
) -> list[Answer]:
    clause, params = build_where(
        {"user_id": user_id, "question_id": question_id}
    )
    params += [limit, offset]
    rows = await db.fetch(
        f"SELECT {_ANSWER_COLS} FROM user_answers{clause} "
        f"ORDER BY answered_at DESC, id LIMIT ${len(params) - 1} OFFSET ${len(params)}",
        *params,
    )
    return [Answer(**dict(row)) for row in rows]


@answers_router.get("/{answer_id}", response_model=Answer)
async def get_answer(
    answer_id: UUID, db: Database = Depends(get_db)
) -> Answer:
    row = await db.fetchrow(
        f"SELECT {_ANSWER_COLS} FROM user_answers WHERE id = $1", answer_id
    )
    if row is None:
        raise NotFoundError("answer not found")
    return Answer(**dict(row))


@answers_router.post(
    "", response_model=Answer, status_code=status.HTTP_201_CREATED
)
async def create_answer(
    payload: AnswerCreate, db: Database = Depends(get_db)
) -> Answer:
    alt = await db.fetchrow(
        "SELECT question_id, is_correct FROM alternatives WHERE id = $1",
        payload.alternative_id,
    )
    if alt is None:
        raise NotFoundError("alternative not found")
    if alt["question_id"] != payload.question_id:
        raise ValidationError(
            "alternative does not belong to the given question"
        )

    row = await db.fetchrow(
        f"INSERT INTO user_answers (user_id, question_id, alternative_id, is_correct) "
        f"VALUES ($1, $2, $3, $4) RETURNING {_ANSWER_COLS}",
        payload.user_id,
        payload.question_id,
        payload.alternative_id,
        alt["is_correct"],
    )
    return Answer(**dict(row))


@answers_router.delete("/{answer_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_answer(
    answer_id: UUID, db: Database = Depends(get_db)
) -> None:
    result = await db.execute(
        "DELETE FROM user_answers WHERE id = $1", answer_id
    )
    if not result.endswith(" 1"):
        raise NotFoundError("answer not found")


router = APIRouter()
router.include_router(lesson_quiz_router)
router.include_router(questions_router)
router.include_router(alternatives_router)
router.include_router(answers_router)
