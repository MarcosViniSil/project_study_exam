"""Errors raised by the service layer.

Like ``app.db.errors``, each error carries an HTTP status code so the API
layer can translate it into a response in one place.
"""

from __future__ import annotations


class ServiceError(Exception):
    status_code: int = 400
    code: str = "service_error"

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message

    def __str__(self) -> str:
        return self.message


class NotFoundError(ServiceError):
    status_code = 404
    code = "not_found"


class ValidationError(ServiceError):
    status_code = 422
    code = "validation_error"
