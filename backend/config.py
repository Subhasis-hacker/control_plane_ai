# File: backend/config.py
from functools import lru_cache
from typing import Any

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = Field(
        default="postgresql://controlplane:controlplane@localhost:5432/controlplane",
        alias="DATABASE_URL",
    )
    gemini_api_key: str = Field(default="", alias="GEMINI_API_KEY")
    demo_mode: bool = Field(default=True, alias="DEMO_MODE")
    groq_api_key: str = Field(default="", alias="GROQ_API_KEY")
    api_key: str = Field(default="cp-demo-key-2024", alias="API_KEY")
    cors_origins: list[str] = Field(default_factory=lambda: ["*"], alias="CORS_ORIGINS")
    auto_seed: bool = Field(default=True, alias="AUTO_SEED")
    app_name: str = "ControlPlane.ai API"
    app_version: str = "0.1.0"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )

    @field_validator("database_url", mode="before")
    @classmethod
    def normalize_database_url(cls, value: Any) -> str:
        raw_value = str(value or "").strip()
        if raw_value.startswith("postgresql+asyncpg://"):
            return raw_value.replace("postgresql+asyncpg://", "postgresql://", 1)
        return raw_value

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: Any) -> list[str]:
        if value is None or value == "":
            return ["*"]
        if isinstance(value, str):
            if value.strip() == "*":
                return ["*"]
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        if isinstance(value, list):
            return [str(origin).strip() for origin in value if str(origin).strip()]
        return ["*"]


@lru_cache
def get_settings() -> Settings:
    return Settings()
