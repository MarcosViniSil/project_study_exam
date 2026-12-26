"""Health check that pings the database through the wrapper."""

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse

from app.db.errors import DatabaseError
from app.db.query import Database
from app.deps import get_db

router = APIRouter(tags=["health"])

@router.get("/health")
async def health(db: Database = Depends(get_db)):
    try:
        await db.fetchval("SELECT 1")
    except DatabaseError:
        return JSONResponse(
            status_code=503,
            content={"status": "unavailable", "database": "down"},
        )
    return {"status": "ok", "database": "up"}
