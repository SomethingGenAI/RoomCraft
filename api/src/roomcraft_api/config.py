"""All runtime settings come from environment variables or .env (see .env.example)."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    # Env files are read from the repo root, so commands work from any directory.
    model_config = SettingsConfigDict(
        env_file=(REPO_ROOT / ".env", REPO_ROOT / ".env.local"), extra="ignore"
    )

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
    # After LLM_MODEL fails, try LLM_FALLBACK_MODEL first for this long (0 = off).
    llm_primary_cooldown_s: float = Field(default=60.0, ge=0)
    # Agent round limits (llm agent loop): model calls per round, tool calls per model turn.
    agent_max_steps: int = Field(default=6, ge=1, le=20)
    agent_max_calls_per_step: int = Field(default=6, ge=1, le=20)
    # Extra model calls when the reply does not match the schema (separate from HTTP retries).
    llm_max_malformed_retries: int = 1
    llm_temperature: float = 0.2
    llm_max_output_tokens: int = 2048
    # Prices for cost logging (K6); cost is logged as unknown while these are unset.
    llm_price_input_eur_per_mtok: float | None = None
    llm_price_output_eur_per_mtok: float | None = None
    wish_intake_prompt_version: str = "v1"
    session_spend_cap_eur: float = 0.50
    cors_origins: list[str] = ["http://localhost:5173"]

    @field_validator("gemini_api_key", mode="before")
    @classmethod
    def _empty_key_is_unset(cls, value: object) -> object:
        """`GEMINI_API_KEY=` copied from .env.example means no key, not an empty one."""
        return None if isinstance(value, str) and not value.strip() else value


@lru_cache
def get_settings() -> Settings:
    return Settings()
