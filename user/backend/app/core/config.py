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
    database_url: str = "postgresql://postgres:postgres@localhost:5432/study_sister"
    db_pool_min_size: int = 1
    db_pool_max_size: int = 10
    db_pool_command_timeout: float = 30.0
    summary_bucket_host: str = "localhost"
    summary_bucket_port: int = 4566
    summary_bucket_name: str = "summaries"
    summary_fetch_timeout: float = 10.0

    def build_summary_url(self, summary_path: str) -> str:
        clean_path = summary_path.strip().lstrip("/")
        host = self.summary_bucket_host.strip().rstrip("/")
        bucket = self.summary_bucket_name.strip().strip("/")
        if host.startswith(("http://", "https://")):
            base = f"{host}:{self.summary_bucket_port}"
        else:
            base = f"http://{host}:{self.summary_bucket_port}"
        return f"{base}/{bucket}/{clean_path}"


@lru_cache
def get_settings() -> Settings:
    return Settings()
