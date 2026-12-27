"""Lightweight unit and ASGI tests for the Study Sister backend.

Uses only the Python standard library so tests run without extra packages:
    PYTHONPATH=backend python -m unittest discover -s backend/tests
"""

from __future__ import annotations

import asyncio
import json
import unittest
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Any
from unittest.mock import AsyncMock, patch
from uuid import UUID, uuid4

from app.core.config import Settings
from app.core.db import build_update, build_where, clean_update, get_db
from app.core.errors import DatabaseUnavailableError
from app.main import app
from app.modules.users.security import hash_password

NOW = datetime(2026, 1, 1, tzinfo=timezone.utc)


class FakeDB:
    """In-memory stub matching the Database interface for ASGI route tests."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, str, tuple[Any, ...]]] = []
        self.responses: list[Any] = []

    def queue(self, *values: Any) -> None:
        self.responses.extend(values)

    def _next(self, method: str, query: str, args: tuple[Any, ...]) -> Any:
        self.calls.append((method, query, args))
        if not self.responses:
            raise AssertionError(f"Unexpected DB call: {method} {query!r}")
        value = self.responses.pop(0)
        if isinstance(value, Exception):
            raise value
        return value

    @asynccontextmanager
    async def transaction(self):
        yield object()

    async def fetch(self, query: str, *args: Any, conn: Any = None) -> list[dict[str, Any]]:
        return self._next("fetch", query, args)

    async def fetchrow(self, query: str, *args: Any, conn: Any = None) -> dict[str, Any] | None:
        return self._next("fetchrow", query, args)

    async def fetchval(self, query: str, *args: Any, conn: Any = None) -> Any:
        return self._next("fetchval", query, args)

    async def execute(self, query: str, *args: Any, conn: Any = None) -> str:
        return self._next("execute", query, args)


async def asgi_request(
    method: str, path: str, *, query: str = "", body: dict[str, Any] | None = None
) -> tuple[int, Any]:
    raw_body = json.dumps(body).encode() if body is not None else b""
    headers = [(b"host", b"testserver")]
    if body is not None:
        headers.append((b"content-type", b"application/json"))

    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": method.upper(),
        "scheme": "http",
        "path": path,
        "raw_path": path.encode(),
        "query_string": query.encode(),
        "headers": headers,
        "client": ("127.0.0.1", 12345),
        "server": ("testserver", 80),
    }

    sent = False

    async def receive():
        nonlocal sent
        if sent:
            return {"type": "http.disconnect"}
        sent = True
        return {"type": "http.request", "body": raw_body, "more_body": False}

    status_code = 0
    chunks: list[bytes] = []

    async def send(message: dict[str, Any]):
        nonlocal status_code
        if message["type"] == "http.response.start":
            status_code = message["status"]
        elif message["type"] == "http.response.body":
            chunks.append(message.get("body", b""))

    await app(scope, receive, send)
    payload = b"".join(chunks).decode()
    return status_code, json.loads(payload) if payload else None


class CoreHelpersTest(unittest.TestCase):
    def test_build_where_skips_none(self) -> None:
        clause, params = build_where({"user_id": "u1", "status": None, "is_active": True})
        self.assertEqual(clause, " WHERE user_id = $1 AND is_active = $2")
        self.assertEqual(params, ["u1", True])

    def test_build_update_with_updated_at(self) -> None:
        stmt, params = build_update("courses", {"title": "Math", "is_active": False}, touch_updated_at=True)
        self.assertEqual(stmt, "UPDATE courses SET title = $1, is_active = $2, updated_at = NOW()")
        self.assertEqual(params, ["Math", False])

    def test_clean_update_respects_nullable(self) -> None:
        cleaned = clean_update(
            {"title": None, "description": None, "is_active": True},
            nullable=frozenset({"description"}),
        )
        self.assertEqual(cleaned, {"description": None, "is_active": True})

    def test_hash_password_format(self) -> None:
        hashed = hash_password("secret123")
        parts = hashed.split("$")
        self.assertEqual(parts[0], "scrypt")
        self.assertEqual(len(parts), 6)

    def test_build_summary_url_uses_env_settings(self) -> None:
        settings = Settings(
            summary_bucket_host="192.168.0.10",
            summary_bucket_port=4566,
            summary_bucket_name="my-bucket",
        )
        url = settings.build_summary_url("abc123/summary/abc123.md")
        self.assertEqual(
            url,
            "http://192.168.0.10:4566/my-bucket/abc123/summary/abc123.md",
        )
        self.assertEqual(
            settings.build_summary_url("/abc123/summary/abc123.md"),
            "http://192.168.0.10:4566/my-bucket/abc123/summary/abc123.md",
        )


class ApiRoutesTest(unittest.TestCase):
    def setUp(self) -> None:
        self.db = FakeDB()
        app.dependency_overrides[get_db] = lambda: self.db

    def tearDown(self) -> None:
        app.dependency_overrides.clear()

    def test_health_ok_and_unavailable(self) -> None:
        self.db.queue(1)
        status, data = asyncio.run(asgi_request("GET", "/health"))
        self.assertEqual(status, 200)
        self.assertEqual(data, {"status": "ok", "database": "up"})

        self.db.queue(DatabaseUnavailableError("db down"))
        status, data = asyncio.run(asgi_request("GET", "/health"))
        self.assertEqual(status, 503)
        self.assertEqual(data["status"], "unavailable")

    def test_course_trail_aggregates_lessons_and_progress(self) -> None:
        user_id, course_id, enroll_id = uuid4(), uuid4(), uuid4()
        week_id, subject_id, content_id = uuid4(), uuid4(), uuid4()

        self.db.queue(
            {
                "id": course_id,
                "title": "Python",
                "description": None,
                "thumbnail_url": None,
                "is_active": True,
                "created_at": NOW,
                "updated_at": NOW,
            },
            {
                "id": enroll_id,
                "user_id": user_id,
                "course_id": course_id,
                "enrolled_at": NOW,
                "status": "ACTIVE",
            },
            [
                {
                    "w_id": week_id,
                    "w_course_id": course_id,
                    "w_title": "Intro",
                    "w_description": None,
                    "w_week_number": 1,
                    "w_created_at": NOW,
                    "s_id": subject_id,
                    "s_week_id": week_id,
                    "s_title": "Fundamentos",
                    "s_description": None,
                    "s_position": 0,
                    "s_created_at": NOW,
                    "c_id": content_id,
                    "c_subject_id": subject_id,
                    "c_title": "Aula 1",
                    "c_description": None,
                    "c_content_type": "VIDEO",
                    "c_video_url": "https://youtu.be/abc",
                    "c_summary_path": "abc/summary/abc.md",
                    "c_position": 0,
                    "c_is_active": True,
                    "c_created_at": NOW,
                    "c_updated_at": NOW,
                }
            ],
            [{"content_id": content_id}],
        )

        status, data = asyncio.run(
            asgi_request("GET", f"/courses/{course_id}/trail", query=f"user_id={user_id}")
        )
        self.assertEqual(status, 200)
        self.assertEqual(data["course"]["title"], "Python")
        self.assertEqual(len(data["items"]), 1)
        self.assertEqual(
            data["items"][0]["content"]["summary_path"],
            "abc/summary/abc.md",
        )
        self.assertEqual(data["completed_content_ids"], [str(content_id)])

    def test_lesson_quiz_groups_alternatives(self) -> None:
        content_id, q_id, a1, a2 = uuid4(), uuid4(), uuid4(), uuid4()
        self.db.queue(
            [
                {
                    "id": q_id,
                    "content_id": content_id,
                    "statement": "2+2?",
                    "explanation": None,
                    "is_active": True,
                    "created_at": NOW,
                    "updated_at": NOW,
                }
            ],
            [
                {"id": a1, "question_id": q_id, "description": "3", "is_correct": False, "created_at": NOW},
                {"id": a2, "question_id": q_id, "description": "4", "is_correct": True, "created_at": NOW},
            ],
        )

        status, data = asyncio.run(asgi_request("GET", f"/contents/{content_id}/quiz"))
        self.assertEqual(status, 200)
        self.assertEqual(len(data), 1)
        self.assertEqual(len(data[0]["alternatives"]), 2)

    def test_content_create_requires_url_for_video(self) -> None:
        status, data = asyncio.run(
            asgi_request(
                "POST",
                "/contents",
                body={
                    "subject_id": str(uuid4()),
                    "title": "Aula sem vídeo",
                    "content_type": "VIDEO",
                },
            )
        )
        self.assertEqual(status, 422)
        self.assertEqual(data["error"], "validation_error")

    def test_answer_rejects_mismatched_question(self) -> None:
        self.db.queue({"question_id": uuid4(), "is_correct": True})
        status, data = asyncio.run(
            asgi_request(
                "POST",
                "/answers",
                body={
                    "user_id": str(uuid4()),
                    "question_id": str(uuid4()),
                    "alternative_id": str(uuid4()),
                },
            )
        )
        self.assertEqual(status, 422)
        self.assertEqual(data["error"], "validation_error")

    def test_progress_upsert_syncs_course_completion(self) -> None:
        user_id, content_id, course_id, progress_id = uuid4(), uuid4(), uuid4(), uuid4()
        self.db.queue(
            {
                "id": progress_id,
                "user_id": user_id,
                "content_id": content_id,
                "is_completed": True,
                "completed_at": NOW,
                "updated_at": NOW,
            },
            course_id,
            "UPDATE 1",
        )

        status, data = asyncio.run(
            asgi_request(
                "PUT",
                "/progress",
                body={
                    "user_id": str(user_id),
                    "content_id": str(content_id),
                    "is_completed": True,
                },
            )
        )
        self.assertEqual(status, 200)
        self.assertTrue(data["is_completed"])
        self.assertEqual(len(self.db.calls), 3)
        self.assertIn("INTERVAL '1 day'", self.db.calls[0][1])
        self.assertIn("UPDATE user_courses", self.db.calls[2][1])

    def test_due_reviews_returns_subject_content_and_stage(self) -> None:
        user_id, course_id, week_id = uuid4(), uuid4(), uuid4()
        subject_id, content_id, progress_id = uuid4(), uuid4(), uuid4()

        self.db.queue(
            [
                {
                    "progress_id": progress_id,
                    "user_id": user_id,
                    "course_id": course_id,
                    "course_title": "Biologia",
                    "week_id": week_id,
                    "week_number": 1,
                    "week_title": "Células",
                    "subject_id": subject_id,
                    "subject_title": "Citologia",
                    "content_id": content_id,
                    "content_title": "Membrana Plasmática",
                    "content_type": "VIDEO",
                    "completed_at": NOW,
                    "review_stage": 0,
                    "next_review_at": NOW,
                },
                {
                    "progress_id": uuid4(),
                    "user_id": user_id,
                    "course_id": course_id,
                    "course_title": "Biologia",
                    "week_id": week_id,
                    "week_number": 1,
                    "week_title": "Células",
                    "subject_id": subject_id,
                    "subject_title": "Genética",
                    "content_id": uuid4(),
                    "content_title": "Leis de Mendel",
                    "content_type": "TEXT",
                    "completed_at": NOW,
                    "review_stage": 1,
                    "next_review_at": NOW,
                },
            ]
        )

        status, data = asyncio.run(
            asgi_request("GET", "/reviews/due", query=f"user_id={user_id}")
        )
        self.assertEqual(status, 200)
        self.assertEqual(len(data), 2)
        self.assertEqual(data[0]["subject_title"], "Citologia")
        self.assertEqual(data[0]["content_title"], "Membrana Plasmática")
        self.assertEqual(data[0]["review_step"], 1)
        self.assertEqual(data[0]["interval_label"], "1 dia")
        self.assertEqual(data[1]["review_step"], 2)
        self.assertEqual(data[1]["interval_label"], "7 dias")

    def test_complete_review_advances_curve_and_handles_missing(self) -> None:
        user_id, content_id, progress_id = uuid4(), uuid4(), uuid4()

        # Stage 0 -> 1 (next: 7 dias)
        self.db.queue(
            {
                "id": progress_id,
                "content_id": content_id,
                "review_stage": 1,
                "next_review_at": NOW,
                "last_reviewed_at": NOW,
            }
        )
        status, data = asyncio.run(
            asgi_request(
                "POST",
                "/reviews/complete",
                body={"user_id": str(user_id), "content_id": str(content_id)},
            )
        )
        self.assertEqual(status, 200)
        self.assertEqual(data["review_stage"], 1)
        self.assertEqual(data["next_interval_label"], "7 dias")

        # Stage 2 -> 3 (finished)
        self.db.queue(
            {
                "id": progress_id,
                "content_id": content_id,
                "review_stage": 3,
                "next_review_at": None,
                "last_reviewed_at": NOW,
            }
        )
        status, data = asyncio.run(
            asgi_request(
                "POST",
                "/reviews/complete",
                body={"user_id": str(user_id), "content_id": str(content_id)},
            )
        )
        self.assertEqual(status, 200)
        self.assertEqual(data["review_stage"], 3)
        self.assertIsNone(data["next_interval_label"])
        self.assertIsNone(data["next_review_at"])

        # Missing completed progress -> 404
        self.db.queue(None)
        status, data = asyncio.run(
            asgi_request(
                "POST",
                "/reviews/complete",
                body={"user_id": str(user_id), "content_id": str(content_id)},
            )
        )
        self.assertEqual(status, 404)
        self.assertEqual(data["error"], "not_found")

    def test_content_summary_serves_markdown_with_context(self) -> None:
        course_id, week_id, subject_id, content_id = (
            uuid4(),
            uuid4(),
            uuid4(),
            uuid4(),
        )
        self.db.queue(
            {
                "content_id": content_id,
                "content_title": "Membrana Plasmática",
                "content_type": "VIDEO",
                "summary_path": "vid123/summary/vid123.md",
                "subject_id": subject_id,
                "subject_title": "Citologia",
                "week_id": week_id,
                "week_number": 2,
                "week_title": "Biologia Celular",
                "course_id": course_id,
                "course_title": "Biologia",
            }
        )

        custom_settings = Settings(
            summary_bucket_host="10.0.0.5",
            summary_bucket_port=4566,
            summary_bucket_name="study-bucket",
        )
        with (
            patch(
                "app.modules.courses.router.get_settings",
                return_value=custom_settings,
            ),
            patch(
                "app.modules.courses.router._fetch_summary_markdown",
                new=AsyncMock(return_value="# Resumo\n\nConteúdo em **markdown**."),
            ) as mock_fetch,
        ):
            status, data = asyncio.run(
                asgi_request("GET", f"/contents/{content_id}/summary")
            )

        self.assertEqual(status, 200)
        self.assertEqual(data["subject_title"], "Citologia")
        self.assertEqual(data["content_title"], "Membrana Plasmática")
        self.assertEqual(
            data["summary_url"],
            "http://10.0.0.5:4566/study-bucket/vid123/summary/vid123.md",
        )
        self.assertEqual(data["markdown"], "# Resumo\n\nConteúdo em **markdown**.")
        mock_fetch.assert_awaited_once_with(
            "http://10.0.0.5:4566/study-bucket/vid123/summary/vid123.md",
            custom_settings.summary_fetch_timeout,
        )

    def test_content_summary_returns_404_when_missing(self) -> None:
        content_id = uuid4()
        self.db.queue(None)
        status, data = asyncio.run(
            asgi_request("GET", f"/contents/{content_id}/summary")
        )
        self.assertEqual(status, 404)
        self.assertEqual(data["error"], "not_found")

        self.db.queue(
            {
                "content_id": content_id,
                "content_title": "Sem resumo",
                "content_type": "VIDEO",
                "summary_path": None,
                "subject_id": uuid4(),
                "subject_title": "Física",
                "week_id": uuid4(),
                "week_number": 1,
                "week_title": "Cinemática",
                "course_id": uuid4(),
                "course_title": "Física",
            }
        )
        status, data = asyncio.run(
            asgi_request("GET", f"/contents/{content_id}/summary")
        )
        self.assertEqual(status, 404)
        self.assertEqual(data["error"], "not_found")


if __name__ == "__main__":
    unittest.main()
