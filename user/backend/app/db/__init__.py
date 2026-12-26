"""Database access layer."""

from app.db.errors import (
    CheckViolationError,
    DatabaseConnectionError,
    DatabaseError,
    ForeignKeyViolationError,
    NotNullViolationError,
    QueryExecutionError,
    UniqueViolationError,
)
from app.db.pool import create_database
from app.db.query import Database

__all__ = [
    "CheckViolationError",
    "Database",
    "DatabaseConnectionError",
    "DatabaseError",
    "ForeignKeyViolationError",
    "NotNullViolationError",
    "QueryExecutionError",
    "UniqueViolationError",
    "create_database",
]
