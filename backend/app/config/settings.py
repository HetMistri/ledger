from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    DATABASE_URL: str = "sqlite:///./treatyledger.db"
    API_V1_STR: str = "/v1"
    PROJECT_NAME: str = "TreatyLedger"
    PRIVATE_STORAGE_DIR: Path = Path("./private_storage")
    TL_AUTH_MODE: Literal["local", "bearer"] = "local"
    TL_API_TOKEN_ANALYST: str | None = None
    TL_API_TOKEN_ADMIN: str | None = None

    # LLM provider selection. "openai" keeps the existing HttpLLMProvider
    # default behavior when the factory is not used; LLMClient() itself is
    # unchanged and always defaults to HttpLLMProvider.
    LLM_PROVIDER: Literal["openai", "gemini", "anthropic", "kilo"] = "openai"
    # Provider API keys are read from environment variables only by the
    # provider adapters and are never hardcoded or logged.
    OPENAI_API_KEY: str | None = None
    GEMINI_API_KEY: str | None = None
    ANTHROPIC_API_KEY: str | None = None
    KILO_API_KEY: str | None = None


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
