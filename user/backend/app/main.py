"""FastAPI application entrypoint."""

from contextlib import asynccontextmanager
import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api import (
    alternatives,
    answers,
    contents,
    courses,
    enrollments,
    health,
    progress,
    questions,
    subjects,
    users,
    weeks,
)
from app.config import get_settings
from app.db.errors import DatabaseError
from app.db.pool import create_database
from app.services.errors import ServiceError


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    app.state.db = await create_database(settings)
    try:
        yield
    finally:
        await app.state.db.close()


app = FastAPI(title=get_settings().app_name, lifespan=lifespan)

app.include_router(health.router)
app.include_router(users.router)
app.include_router(courses.router)
app.include_router(enrollments.router)
app.include_router(weeks.router)
app.include_router(subjects.router)
app.include_router(contents.router)
app.include_router(questions.router)
app.include_router(alternatives.router)
app.include_router(answers.router)
app.include_router(progress.router)


@app.exception_handler(DatabaseError)
async def database_error_handler(
    request: Request, exc: DatabaseError
) -> JSONResponse:
    """Translate domain database errors into HTTP responses."""
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.code, "message": str(exc)},
    )


@app.exception_handler(ServiceError)
async def service_error_handler(
    request: Request, exc: ServiceError
) -> JSONResponse:
    """Translate service-layer errors into HTTP responses."""
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.code, "message": str(exc)},
    )


if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)