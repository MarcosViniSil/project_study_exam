"""Query wrapper that abstracts connection handling and error translation.

Usage:

    db = await create_database(settings)

    # Each call borrows a connection from the pool and releases it back,
    # even when the query fails.
    rows = await db.fetch("SELECT id, name FROM users")

    # Group several statements atomically.
    async with db.transaction() as conn:
        await db.execute("INSERT INTO ...", arg, conn=conn)
        await db.execute("UPDATE ...", arg, conn=conn)

Any asyncpg error is translated into a domain error from ``app.db.errors``
so callers never have to import / catch asyncpg exceptions directly.
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Sequence
from contextlib import asynccontextmanager
from typing import Any

import asyncpg

from app.db.errors import (
    CheckViolationError,
    DatabaseConnectionError,
    ForeignKeyViolationError,
    NotNullViolationError,
    QueryExecutionError,
    UniqueViolationError,
)

Record = asyncpg.Record


def _translate_error(exc: asyncpg.PostgresError, query: str) -> QueryExecutionError:
    """Map an asyncpg exception to the matching domain error."""
    message = exc.args[0] if exc.args else exc.__class__.__name__
    kwargs: dict[str, Any] = {
        "message": message,
        "query": query,
        "pgcode": getattr(exc, "sqlstate", None),
        "detail": getattr(exc, "detail", None),
    }

    if isinstance(exc, asyncpg.UniqueViolationError):
        return UniqueViolationError(**kwargs)
    if isinstance(exc, asyncpg.ForeignKeyViolationError):
        return ForeignKeyViolationError(**kwargs)
    if isinstance(exc, asyncpg.NotNullViolationError):
        return NotNullViolationError(**kwargs)
    if isinstance(exc, asyncpg.CheckViolationError):
        return CheckViolationError(**kwargs)
    return QueryExecutionError(**kwargs)


class Database:
    """Thin wrapper around an ``asyncpg`` pool.

    The pool itself is created once at application startup. Every query
    method acquires a connection, runs the statement, releases the
    connection and normalizes errors.
    """

    def __init__(self, pool: asyncpg.Pool) -> None:
        self._pool = pool

    @classmethod
    async def connect(
        cls,
        dsn: str,
        *,
        min_size: int = 1,
        max_size: int = 10,
        command_timeout: float | None = None,
        **pool_kwargs: Any,
    ) -> "Database":
        """Create the connection pool and wrap it."""
        pool = await asyncpg.create_pool(
            dsn=dsn,
            min_size=min_size,
            max_size=max_size,
            command_timeout=command_timeout,
            **pool_kwargs,
        )
        return cls(pool)

    async def close(self) -> None:
        """Close the pool and all its connections."""
        await self._pool.close()

    @asynccontextmanager
    async def connection(self) -> AsyncIterator[asyncpg.Connection]:
        """Borrow a connection from the pool and always give it back."""
        try:
            conn = await self._pool.acquire()
        except (asyncpg.PostgresError, OSError) as exc:
            raise DatabaseConnectionError(
                "could not acquire a connection from the pool"
            ) from exc
        try:
            yield conn
        finally:
            await self._pool.release(conn)

    @asynccontextmanager
    async def transaction(self) -> AsyncIterator[asyncpg.Connection]:
        """Open a transaction, committing on success and rolling back on error.

        Pass the yielded connection to the query methods via ``conn=``.
        """
        async with self.connection() as conn:
            async with conn.transaction():
                yield conn

    async def fetch(
        self, query: str, *args: Any, conn: asyncpg.Connection | None = None
    ) -> list[Record]:
        """Run a query and return all rows."""
        return await self._call("fetch", query, args, conn)

    async def fetchrow(
        self, query: str, *args: Any, conn: asyncpg.Connection | None = None
    ) -> Record | None:
        """Run a query and return the first row (or ``None``)."""
        return await self._call("fetchrow", query, args, conn)

    async def fetchval(
        self, query: str, *args: Any, conn: asyncpg.Connection | None = None
    ) -> Any:
        """Run a query and return the first column of the first row."""
        return await self._call("fetchval", query, args, conn)

    async def execute(
        self, query: str, *args: Any, conn: asyncpg.Connection | None = None
    ) -> str:
        """Run a statement and return its status (e.g. ``INSERT 0 1``)."""
        return await self._call("execute", query, args, conn)

    async def executemany(
        self,
        query: str,
        args: Sequence[Sequence[Any]],
        *,
        conn: asyncpg.Connection | None = None,
    ) -> None:
        """Run the same statement once per parameter set."""
        await self._call("executemany", query, args, conn)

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
            raise _translate_error(exc, query) from exc
