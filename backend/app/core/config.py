"""Application configuration for CineCut-Agent."""

from __future__ import annotations

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings loaded from environment variables."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = Field(default="dev", alias="APP_ENV")
    api_host: str = Field(default="0.0.0.0", alias="API_HOST")
    api_port: int = Field(default=8000, alias="API_PORT")

    database_url: str = Field(default="sqlite:///./outputs/cinecut.db", alias="DATABASE_URL")
    provider_mode: str = Field(default="auto", alias="PROVIDER_MODE")

    openai_base_url: str = Field(default="https://api.openai.com/v1", alias="OPENAI_BASE_URL")
    openai_api_key: str = Field(default="", alias="OPENAI_API_KEY")
    openai_model: str = Field(default="gpt-4.1-mini", alias="OPENAI_MODEL")

    cache_dir: str = Field(default="outputs/cache", alias="CACHE_DIR")
    output_dir: str = Field(default="outputs", alias="OUTPUT_DIR")

    default_target_durations: str = Field(default="30,60,90", alias="DEFAULT_TARGET_DURATIONS")
    max_duration_error: float = Field(default=3.0, alias="MAX_DURATION_ERROR")
    allow_reorder_default: bool = Field(default=False, alias="ALLOW_REORDER_DEFAULT")

    @property
    def repo_root(self) -> Path:
        return Path(__file__).resolve().parents[3]

    @property
    def output_path(self) -> Path:
        p = self.repo_root / self.output_dir
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def cache_path(self) -> Path:
        p = self.repo_root / self.cache_dir
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def parsed_target_durations(self) -> list[int]:
        return [int(x.strip()) for x in self.default_target_durations.split(",") if x.strip()]


settings = Settings()
