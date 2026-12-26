"""Application settings loaded from environment variables / .env."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Study Sister API"

    # asyncpg accepts both postgresql:// and postgres:// DSNs.
    database_url: str = "postgresql://postgres:postgres@localhost:5432/study_sister"

    db_pool_min_size: int = 1
    db_pool_max_size: int = 10
    db_pool_command_timeout: float = 30.0


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
