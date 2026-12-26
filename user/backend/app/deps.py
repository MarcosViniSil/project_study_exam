"""Shared dependencies."""

from fastapi import Request

from app.db.query import Database


def get_db(request: Request) -> Database:
    """Return the Database instance stored on the app during lifespan startup."""
    return request.app.state.db
