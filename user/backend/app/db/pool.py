"""Build the shared Database instance from settings."""

from app.config import Settings
from app.db.query import Database


async def create_database(settings: Settings) -> Database:
    return await Database.connect(
        settings.database_url,
        min_size=settings.db_pool_min_size,
        max_size=settings.db_pool_max_size,
        command_timeout=settings.db_pool_command_timeout,
    )
