"""FastAPI application entrypoint."""

from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.db import Database
from app.core.errors import AppError
from app.modules import health
from app.modules.courses import router as courses_module
from app.modules.learning import router as learning_module
from app.modules.quiz import router as quiz_module
from app.modules.users import router as users_module


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    app.state.db = await Database.connect(settings)
    await app.state.db.ensure_review_schema()
    await app.state.db.ensure_summary_schema()
    try:
        yield
    finally:
        await app.state.db.close()


app = FastAPI(title=get_settings().app_name, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(users_module.router)
app.include_router(courses_module.router)
app.include_router(quiz_module.router)
app.include_router(learning_module.router)


@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.code, "message": str(exc)},
    )


if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
