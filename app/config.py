"""Application configuration loaded from environment variables and .env."""

from pathlib import Path

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE_PATH = Path(__file__).resolve().parent.parent / ".env"


class Settings(BaseSettings):
    """Runtime settings for the object detector backend."""

    app_name: str = "Reverse Engine Object Detector API"
    app_version: str = "0.1.0"
    api_prefix: str = "/api/v1"
    debug: bool = False
    default_confidence_threshold: float = 0.25
    max_upload_bytes: int = 25 * 1024 * 1024  # 25 MB
    cors_origins: list[str] = ["*"]
    gemini_api_key: str | None = Field(
        default=None,
        validation_alias=AliasChoices("REOD_GEMINI_API_KEY", "GEMINI_API_KEY"),
    )
    gemini_model: str = Field(
        default="gemini-4-hydrogen",
        validation_alias=AliasChoices("REOD_GEMINI_MODEL", "GEMINI_MODEL"),
    )

    model_config = SettingsConfigDict(
        env_prefix="REOD_",
        env_file=ENV_FILE_PATH,
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
