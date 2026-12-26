"""SQL helpers shared by the repositories."""

from __future__ import annotations

from typing import Any


def build_where(filters: dict[str, Any]) -> tuple[str, list[Any]]:
    """Build an equality ``WHERE`` clause, skipping ``None`` values.

    Only column names defined by the repository are passed in, so the
    resulting SQL is not user-controlled.
    """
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
    """Build the ``UPDATE ... SET`` part of a statement and its parameters.

    The caller appends ``WHERE ... RETURNING ...``. Column names come from
    Pydantic field names, never from request input.
    """
    if not data:
        raise ValueError("an update requires at least one field")
    params = list(data.values())
    assignments = [
        f"{column} = ${index}" for index, column in enumerate(data, start=1)
    ]
    if touch_updated_at:
        assignments.append("updated_at = NOW()")
    return f"UPDATE {table} SET {', '.join(assignments)}", params
