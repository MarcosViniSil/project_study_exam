"""Shared helpers for the service layer."""

from __future__ import annotations

from typing import Any


def clean_update(
    data: dict[str, Any], *, nullable: frozenset[str] = frozenset()
) -> dict[str, Any]:
    """Drop explicit ``None`` values for columns that cannot be null.

    ``nullable`` lists the columns where ``None`` means "clear the value".
    """
    return {
        key: value
        for key, value in data.items()
        if value is not None or key in nullable
    }
