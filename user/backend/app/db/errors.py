"""Domain errors raised by the database layer.

Each error carries an HTTP status code so the API layer can map it to a
response without knowing about asyncpg's exception hierarchy.
"""

from __future__ import annotations


class DatabaseError(Exception):
    """Base class for every database error."""

    status_code: int = 500
    code: str = "database_error"

    def __init__(
        self,
        message: str = "database error",
        *,
        query: str | None = None,
        pgcode: str | None = None,
        detail: str | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.query = query
        self.pgcode = pgcode
        self.detail = detail

    def __str__(self) -> str:
        return self.message


class DatabaseConnectionError(DatabaseError):
    """The pool could not hand out a connection (database unreachable)."""

    status_code = 503
    code = "database_unavailable"


class QueryExecutionError(DatabaseError):
    """A query was rejected or failed while executing."""

    status_code = 500
    code = "query_execution_error"


class UniqueViolationError(QueryExecutionError):
    """A unique constraint was violated."""

    status_code = 409
    code = "unique_violation"


class ForeignKeyViolationError(QueryExecutionError):
    """A foreign key constraint was violated."""

    status_code = 409
    code = "foreign_key_violation"


class NotNullViolationError(QueryExecutionError):
    """A NOT NULL constraint was violated."""

    status_code = 422
    code = "not_null_violation"


class CheckViolationError(QueryExecutionError):
    """A CHECK constraint was violated."""

    status_code = 422
    code = "check_violation"
