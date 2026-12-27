"""Health check endpoint."""

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse

from app.core.db import Database, get_db
from app.core.errors import AppError

router = APIRouter(tags=["health"])


@router.get("/health")
async def health(db: Database = Depends(get_db)):
    try:
        await db.fetchval("SELECT 1")
    except AppError:
        return JSONResponse(
            status_code=503,
            content={"status": "unavailable", "database": "down"},
        )
    return {"status": "ok", "database": "up"}
