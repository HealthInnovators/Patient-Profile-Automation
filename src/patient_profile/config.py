"""Application configuration using pydantic settings."""
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="PPA_", env_file=".env", extra="ignore")

    environment: Literal["local", "staging", "production"] = "local"
    api_prefix: str = "/api"
    upload_dir: Path = Path("storage/uploads")
    voice_upload_dir: Path = Path("storage/voice-notes")
    queue_backend: Literal["inline", "rabbitmq"] = "inline"
    database_url: str = (
        "postgresql+psycopg://ppa_user:ppa_password@localhost:5432/patient_profile"
    )
    redis_url: str = "redis://localhost:6379/0"
    rabbitmq_url: str = "amqp://guest:guest@localhost:5672/"
    rabbitmq_queue: str = "ppa.document_ingest"
    enable_background_workers: bool = True
    medgemma_model: str = "google/medgemma-2b"
    layout_model: str = "microsoft/layoutlmv3-base"
    status_channel_prefix: str = "ppa:documents"


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    settings.voice_upload_dir.mkdir(parents=True, exist_ok=True)
    return settings


settings = get_settings()
