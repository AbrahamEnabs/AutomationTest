import json
from functools import lru_cache
from pathlib import Path
from typing import List, Optional

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


# Locate the backend directory.
BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """
    Central configuration manager for ReconX.

    Configuration values are loaded from:
    1. Environment variables.
    2. The backend/.env file.
    3. Default values defined below.
    """

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )

    # --------------------------------------------------
    # APPLICATION SETTINGS
    # --------------------------------------------------

    APP_NAME: str = "ReconX"

    APP_VERSION: str = "1.0.0"

    APP_DESCRIPTION: str = (
        "A configurable transaction reconciliation platform."
    )

    ENVIRONMENT: str = "development"

    DEBUG: bool = True

    LOG_LEVEL: str = "INFO"

    # --------------------------------------------------
    # API SETTINGS
    # --------------------------------------------------

    API_V1_PREFIX: str = "/api/v1"

    HOST: str = "127.0.0.1"

    PORT: int = 8000

    CORS_ORIGINS: List[str] = ["http://localhost:8501"]

    # --------------------------------------------------
    # APPLICATION DATABASE SETTINGS
    # --------------------------------------------------

    DATABASE_URL: str = (
        "postgresql+psycopg2://postgres:password@localhost:5432/reconx"
    )

    DATABASE_POOL_SIZE: int = 10

    DATABASE_MAX_OVERFLOW: int = 20

    DATABASE_POOL_TIMEOUT: int = 30

    DATABASE_POOL_RECYCLE: int = 1800

    DATABASE_ECHO: bool = False

    # --------------------------------------------------
    # REDIS SETTINGS
    # --------------------------------------------------

    REDIS_URL: str = "redis://localhost:6379/0"

    # --------------------------------------------------
    # CELERY SETTINGS
    # --------------------------------------------------

    CELERY_BROKER_URL: Optional[str] = None

    CELERY_RESULT_BACKEND: Optional[str] = None

    # --------------------------------------------------
    # SECURITY SETTINGS
    # --------------------------------------------------

    SECRET_KEY: str = "change-this-secret-key-before-production"

    JWT_ALGORITHM: str = "HS256"

    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # --------------------------------------------------
    # RECONCILIATION SETTINGS
    # --------------------------------------------------

    DEFAULT_BATCH_SIZE: int = 100_000

    MAX_BATCH_SIZE: int = 500_000

    DEFAULT_RECONCILIATION_WINDOW_DAYS: int = 3

    MAX_RECONCILIATION_WINDOW_DAYS: int = 90

    AMOUNT_TOLERANCE: float = 0.00

    DATE_TOLERANCE_DAYS: int = 0

    # --------------------------------------------------
    # FILE PROCESSING SETTINGS
    # --------------------------------------------------

    MAX_UPLOAD_SIZE_MB: int = 500

    ALLOWED_FILE_EXTENSIONS: List[str] = [
        ".csv",
        ".xlsx",
        ".xls"
    ]

    UPLOAD_DIRECTORY: str = "uploads"

    EXPORT_DIRECTORY: str = "exports"

    # --------------------------------------------------
    # PAGINATION SETTINGS
    # --------------------------------------------------

    DEFAULT_PAGE_SIZE: int = 100

    MAX_PAGE_SIZE: int = 1000

    # --------------------------------------------------
    # VALIDATION
    # --------------------------------------------------

    @field_validator("ENVIRONMENT")
    @classmethod
    def validate_environment(cls, value):
        allowed = {"development", "testing", "staging", "production"}

        value = value.lower()

        if value not in allowed:
            raise ValueError(
                f"ENVIRONMENT must be one of {allowed}"
            )

        return value

    @field_validator("LOG_LEVEL")
    @classmethod
    def validate_log_level(cls, value):
        allowed = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}

        value = value.upper()

        if value not in allowed:
            raise ValueError(
                f"LOG_LEVEL must be one of {allowed}"
            )

        return value

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, value):
        if isinstance(value, str):
            try:
                return json.loads(value)
            except json.JSONDecodeError:
                return [
                    origin.strip()
                    for origin in value.split(",")
                    if origin.strip()
                ]

        return value

    @field_validator("ALLOWED_FILE_EXTENSIONS", mode="before")
    @classmethod
    def parse_file_extensions(cls, value):
        if isinstance(value, str):
            return [
                extension.strip().lower()
                for extension in value.split(",")
                if extension.strip()
            ]

        return value

    @field_validator("DEFAULT_BATCH_SIZE")
    @classmethod
    def validate_default_batch_size(cls, value):
        if value < 1:
            raise ValueError("DEFAULT_BATCH_SIZE must be greater than zero")

        return value

    @field_validator("MAX_BATCH_SIZE")
    @classmethod
    def validate_max_batch_size(cls, value):
        if value < 1:
            raise ValueError("MAX_BATCH_SIZE must be greater than zero")

        return value

    # --------------------------------------------------
    # COMPUTED CONFIGURATION
    # --------------------------------------------------

    @property
    def effective_celery_broker_url(self) -> str:
        return self.CELERY_BROKER_URL or self.REDIS_URL

    @property
    def effective_celery_result_backend(self) -> str:
        return self.CELERY_RESULT_BACKEND or self.REDIS_URL

    @property
    def upload_path(self) -> Path:
        return BASE_DIR / self.UPLOAD_DIRECTORY

    @property
    def export_path(self) -> Path:
        return BASE_DIR / self.EXPORT_DIRECTORY


@lru_cache()
def get_settings() -> Settings:
    """
    Return a cached application settings instance.

    This avoids repeatedly loading environment variables
    throughout the application.
    """

    return Settings()


settings = get_settings()