"""Thin asyncpg pool wrapper, FastAPI dependency and SQL helpers."""

from __future__ import annotations

from collections.abc import AsyncIterator, Sequence
from contextlib import asynccontextmanager
from typing import Any

import asyncpg
from fastapi import Request

from app.core.config import Settings
from app.core.errors import (
    AppError,
    ConflictError,
    DatabaseUnavailableError,
    ValidationError,
)


def _translate_pg_error(exc: asyncpg.PostgresError) -> AppError:
    message = exc.args[0] if exc.args else exc.__class__.__name__
    if isinstance(exc, asyncpg.UniqueViolationError):
        return ConflictError(message, code="unique_violation")
    if isinstance(exc, asyncpg.ForeignKeyViolationError):
        return ConflictError(message, code="foreign_key_violation")
    if isinstance(exc, asyncpg.NotNullViolationError):
        return ValidationError(message, code="not_null_violation")
    if isinstance(exc, asyncpg.CheckViolationError):
        return ValidationError(message, code="check_violation")
    return AppError(message, status_code=500, code="query_execution_error")


class Database:
    """Pool wrapper that borrows/releases connections and normalizes PG errors."""

    def __init__(self, pool: asyncpg.Pool) -> None:
        self._pool = pool

    @classmethod
    async def connect(cls, settings: Settings) -> "Database":
        pool = await asyncpg.create_pool(
            dsn=settings.database_url,
            min_size=settings.db_pool_min_size,
            max_size=settings.db_pool_max_size,
            command_timeout=settings.db_pool_command_timeout,
        )
        return cls(pool)

    async def close(self) -> None:
        await self._pool.close()

    async def ensure_review_schema(self) -> None:
        """Idempotently add forgetting-curve columns to existing databases."""
        async with self.transaction() as conn:
            await self.execute(
                """
                ALTER TABLE content_progress
                    ADD COLUMN IF NOT EXISTS review_stage SMALLINT NOT NULL DEFAULT 0,
                    ADD COLUMN IF NOT EXISTS next_review_at TIMESTAMPTZ,
                    ADD COLUMN IF NOT EXISTS last_reviewed_at TIMESTAMPTZ
                """,
                conn=conn,
            )
            await self.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_content_progress_due_reviews
                    ON content_progress(user_id, next_review_at)
                    WHERE is_completed = TRUE
                      AND review_stage < 3
                      AND next_review_at IS NOT NULL
                """,
                conn=conn,
            )
            await self.execute(
                """
                UPDATE content_progress
                SET next_review_at = completed_at + INTERVAL '1 day'
                WHERE is_completed = TRUE
                  AND completed_at IS NOT NULL
                  AND review_stage = 0
                  AND next_review_at IS NULL
                """,
                conn=conn,
            )

    async def ensure_summary_schema(self) -> None:
        """Idempotently add summary_path column to contents on existing databases."""
        await self.execute(
            """
            ALTER TABLE contents
                ADD COLUMN IF NOT EXISTS summary_path TEXT
            """
        )

    @asynccontextmanager
    async def connection(self) -> AsyncIterator[asyncpg.Connection]:
        try:
            conn = await self._pool.acquire()
        except (asyncpg.PostgresError, OSError) as exc:
            raise DatabaseUnavailableError(
                "could not acquire a connection from the pool"
            ) from exc
        try:
            yield conn
        finally:
            await self._pool.release(conn)

    @asynccontextmanager
    async def transaction(self) -> AsyncIterator[asyncpg.Connection]:
        async with self.connection() as conn:
            async with conn.transaction():
                yield conn

    async def fetch(
        self, query: str, *args: Any, conn: asyncpg.Connection | None = None
    ) -> list[asyncpg.Record]:
        return await self._call("fetch", query, args, conn)

    async def fetchrow(
        self, query: str, *args: Any, conn: asyncpg.Connection | None = None
    ) -> asyncpg.Record | None:
        return await self._call("fetchrow", query, args, conn)

    async def fetchval(
        self, query: str, *args: Any, conn: asyncpg.Connection | None = None
    ) -> Any:
        return await self._call("fetchval", query, args, conn)

    async def execute(
        self, query: str, *args: Any, conn: asyncpg.Connection | None = None
    ) -> str:
        return await self._call("execute", query, args, conn)

    async def _call(
        self,
        method: str,
        query: str,
        args: Sequence[Any],
        conn: asyncpg.Connection | None,
    ) -> Any:
        if conn is not None:
            return await self._dispatch(conn, method, query, args)
        async with self.connection() as acquired:
            return await self._dispatch(acquired, method, query, args)

    @staticmethod
    async def _dispatch(
        conn: asyncpg.Connection,
        method: str,
        query: str,
        args: Sequence[Any],
    ) -> Any:
        try:
            return await getattr(conn, method)(query, *args)
        except asyncpg.PostgresError as exc:
            raise _translate_pg_error(exc) from exc


def get_db(request: Request) -> Database:
    return request.app.state.db


def build_where(filters: dict[str, Any]) -> tuple[str, list[Any]]:
    clauses: list[str] = []
    params: list[Any] = []
    for column, value in filters.items():
        if value is None:
            continue
        params.append(value)
        clauses.append(f"{column} = ${len(params)}")
    clause = f" WHERE {' AND '.join(clauses)}" if clauses else ""
    return clause, params


def build_update(
    table: str, data: dict[str, Any], *, touch_updated_at: bool = False
) -> tuple[str, list[Any]]:
    if not data:
        raise ValueError("an update requires at least one field")
    params = list(data.values())
    assignments = [f"{col} = ${i}" for i, col in enumerate(data, start=1)]
    if touch_updated_at:
        assignments.append("updated_at = NOW()")
    return f"UPDATE {table} SET {', '.join(assignments)}", params


def clean_update(
    data: dict[str, Any], *, nullable: frozenset[str] = frozenset()
) -> dict[str, Any]:
    """Drop explicit None values for non-nullable columns."""
    return {
        key: value
        for key, value in data.items()
        if value is not None or key in nullable
    }
