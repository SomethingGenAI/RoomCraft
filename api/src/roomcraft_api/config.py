"""All runtime settings come from environment variables or .env (see .env.example)."""

from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(".env", ".env.local"), extra="ignore")

    # Later env files win: .env.local (written by `neon env pull`) overrides .env.
    database_url: str = "postgresql://roomcraft:roomcraft@localhost:5432/roomcraft"
    # Neon direct (non-pooler) URL; use for migrations. Falls back to database_url locally.
    database_url_unpooled: str | None = None
    gemini_api_key: SecretStr | None = None
    llm_model: str = "gemini-3.8-flash"
    llm_fallback_model: str | None = None
    embedding_model: str = "gemini-embedding-2"
    llm_timeout_s: float = 30.0
    llm_max_retries: int = 2
    session_spend_cap_eur: float = 0.50
    cors_origins: list[str] = ["http://localhost:5173"]


@lru_cache
def get_settings() -> Settings:
    return Settings()
