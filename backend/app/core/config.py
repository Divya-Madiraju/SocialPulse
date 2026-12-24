"""Application configuration powered by Pydantic Settings v2."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings loaded from environment variables or `.env`."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "SocialPulse"
    app_env: str = "development"
    app_version: str = "0.1.0"
    api_v1_prefix: str = "/api/v1"
    debug: bool = False

    # Database & Caching (PostgreSQL recommended in production; SQLite supported locally)
    database_url: str = "sqlite:///./socialpulse.db"
    database_echo: bool = False
    redis_url: str = "redis://localhost:6379/0"
    cache_enabled: bool = True
    cache_default_ttl_seconds: int = 120

    # Security & Auth
    jwt_secret_key: str = Field(
        default="dev-only-change-me-in-production-socialpulse-secret-key-32b",
        min_length=16,
    )
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    credential_encryption_key: str | None = None
    mfa_issuer: str = "SocialPulse"

    # CORS & HTTP Security
    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://localhost:3000",
        "http://127.0.0.1:5173",
    ]
    rate_limit_requests_per_minute: int = 240

    # Storage & Uploads
    upload_dir: Path = Path("backend/storage/uploads")
    reports_dir: Path = Path("backend/storage/reports")
    models_dir: Path = Path("ml_models/artifacts")
    max_upload_size_bytes: int = 25 * 1024 * 1024  # 25 MB
    allowed_upload_extensions: list[str] = [".csv", ".json", ".txt"]

    # Data Retention & Pipeline
    default_retention_days: int = 365
    pipeline_batch_size: int = 500
    worker_concurrency: int = 2

    # Optional authorized external platform APIs (never required for core features)
    reddit_client_id: str | None = None
    reddit_client_secret: str | None = None
    reddit_user_agent: str = "SocialPulse/0.1 (public analytics research)"
    youtube_api_key: str | None = None

    # Logging
    log_level: str = "INFO"
    log_json: bool = False


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    settings = Settings()
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    settings.reports_dir.mkdir(parents=True, exist_ok=True)
    settings.models_dir.mkdir(parents=True, exist_ok=True)
    return settings
