"""All runtime settings come from environment variables or .env (see .env.example)."""

from decimal import Decimal
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from .llm_tiers import Provider, Tier, model_info, tier_models

REPO_ROOT = Path(__file__).resolve().parents[3]
MIN_ATTEMPT_S = 10.0  # Minimum usable Gemini generation window, not a startup delay.


class Settings(BaseSettings):
    # Env files are read from the repo root, so commands work from any directory.
    model_config = SettingsConfigDict(
        env_file=(REPO_ROOT / ".env", REPO_ROOT / ".env.local"), extra="ignore"
    )

    # Later env files win: .env.local (written by `neon env pull`) overrides .env.
    database_url: str = "postgresql://roomcraft:roomcraft@localhost:5432/roomcraft"
    # Neon direct (non-pooler) URL; use for migrations. Falls back to database_url locally.
    database_url_unpooled: str | None = None
    # Text generation provider and model tier (llm_tiers.json). Embeddings stay on Gemini.
    llm_provider: Provider = "bedrock"
    llm_tier: Tier = "budget"
    gemini_api_key: SecretStr | None = None
    # Bedrock API key; without it, boto3's default AWS credential chain is used.
    aws_bearer_token_bedrock: SecretStr | None = None
    aws_region: str = "eu-central-1"
    # Unset: taken from the tier. Set: overrides the tier.
    llm_model: str = ""
    llm_fallback_model: str | None = None
    embedding_model: str = "gemini-embedding-2"
    # This adapter requires the confirmed multimodal model revision, not an alias alone.
    embedding_model_revision: str = "2"
    embedding_dimensions: int = 768
    embedding_timeout_s: float = Field(default=20, gt=0, le=120, allow_inf_nan=False)
    embedding_max_retries: int = Field(default=0, ge=0, le=2)
    embedding_retry_delay_s: float = Field(default=1, ge=0, le=10, allow_inf_nan=False)
    embedding_max_image_bytes: int = Field(default=2_000_000, gt=0, le=10_000_000)
    embedding_max_text_bytes: int = Field(default=8_000, gt=0, le=8_000)
    embedding_max_requests: int = Field(default=200, gt=0, le=10_000)
    # Offline precomputation budget in USD; this is not the full plan's EUR/K6 cost.
    embedding_spend_cap_usd: Decimal = Field(default=Decimal("0.05"), gt=0)
    embedding_text_usd_per_million_tokens: Decimal = Field(default=Decimal("0.20"), gt=0)
    embedding_image_usd_per_million_tokens: Decimal = Field(default=Decimal("0.45"), gt=0)
    # Reserve at least the documented per-request token ceiling, even if usage is absent.
    embedding_reservation_tokens: int = Field(default=8192, ge=8192)
    catalogue_like_weight: float = Field(default=0.5, ge=0, le=5, allow_inf_nan=False)
    catalogue_pass_weight: float = Field(default=0.25, ge=0, le=5, allow_inf_nan=False)
    catalogue_path: Path = Path("data/catalogue/expanded-beta-catalogue.json")
    # Picks media and the precomputed image vectors the planning service ranks with (ROO-94).
    # Relative paths resolve from the repository root, like catalogue_path.
    catalogue_media_path: Path = Path("data/catalogue/picks-media.json")
    catalogue_vectors_path: Path = Path("data/catalogue/expanded-image-vectors-2026-11-30.json")
    llm_timeout_s: float = Field(default=30, ge=MIN_ATTEMPT_S, le=120, allow_inf_nan=False)
    llm_max_retries: int = Field(default=2, ge=0, le=2)
    # After LLM_MODEL fails, try LLM_FALLBACK_MODEL first for this long (0 = off).
    llm_primary_cooldown_s: float = Field(default=60.0, ge=0)
    # Agent round limits (llm agent loop): model calls per round, tool calls per model turn.
    agent_max_steps: int = Field(default=6, ge=1, le=20)
    agent_max_calls_per_step: int = Field(default=6, ge=1, le=20)
    # One planning request (orchestrator): agent rounds, solve, checks and substitutions share
    # the time limit. K6 targets medians (120 s first plan, 30 s edit), not per-request caps.
    # 110 s leaves room under 120 s for intake and the response; Vercel's function limit must
    # be at least as long, or the platform cuts the request off first.
    plan_time_limit_s: float = Field(default=110, gt=0, le=120, allow_inf_nan=False)
    plan_edit_time_limit_s: float = Field(default=60, gt=0, le=60, allow_inf_nan=False)
    # Planning agent prompt version (agent_system.v<N>.md); promote only after a dev-set run.
    agent_prompt_version: int = Field(default=6, ge=1)
    plan_max_candidates: int = Field(default=200, ge=1, le=1000)
    # Extra candidates for all recovery revisions together; the first solve keeps its
    # full allowance and the complete planning request still shares one deadline.
    plan_max_recovery_candidates: int = Field(default=800, ge=0, le=1000)
    # Round caps do not reset the overall candidate/deadline allowance. JSON in .env.
    plan_recovery_round_candidates: list[Annotated[int, Field(ge=1, le=1000)]] | None = Field(
        default_factory=lambda: [200, 300, 300], min_length=3, max_length=3
    )
    # Extra model calls when the reply does not match the schema (separate from HTTP retries).
    llm_max_malformed_retries: int = 1
    llm_temperature: float = 0.2
    llm_max_output_tokens: int = Field(default=2048, gt=0, le=8192)
    # Optional provider setting; leave unset to preserve the model's default.
    llm_thinking_level: Literal["minimal", "low", "medium", "high"] | None = None
    # Bound the complete serialized generation input, including tools/history/system text.
    llm_max_input_bytes: int = Field(default=32768, gt=0, le=131072)
    # Prices for cost logging (K6); cost is logged as unknown while these are unset.
    llm_price_input_eur_per_mtok: float | None = None
    llm_price_output_eur_per_mtok: float | None = None
    wish_intake_prompt_version: str = "v2"
    session_spend_cap_eur: float = 0.50
    # Reserved from the operation's ledger before every generation attempt (retries and
    # fallback included); a reviewed upper bound for one call. Paid calls with a ledger are
    # blocked while unset. Settled down to the real cost when usage and prices are known.
    llm_attempt_reserve_eur: Decimal | None = Field(default=None, gt=0, allow_inf_nan=False)
    # Operator-reviewed conversion for shared embedding/generation accounting; no assumed rate.
    api_usd_to_eur: Decimal | None = Field(default=None, gt=0, allow_inf_nan=False)
    cors_origins: list[str] = ["http://localhost:5173"]
    # Shared classroom password. While set, every /api route except /api/health and
    # /api/access needs the signed session cookie that POST /api/access issues.
    app_access_password: SecretStr | None = None
    app_access_session_hours: int = Field(default=12, ge=1, le=168)
    # "classroom_demo" also shows original retailer photos whose rights are unconfirmed,
    # labelled as such (team decision, docs/decisions.md). It never marks a photo licensed
    # and is refused unless the app is password-protected.
    photo_display_mode: Literal["licensed_only", "classroom_demo"] = "licensed_only"

    @field_validator("embedding_dimensions")
    @classmethod
    def supported_embedding_dimensions(cls, value: int) -> int:
        if value not in {768, 1536, 3072}:
            raise ValueError("embedding dimensions must be 768, 1536 or 3072")
        return value

    @field_validator("app_access_password")
    @classmethod
    def _access_password_length(cls, value: SecretStr | None) -> SecretStr | None:
        if value is not None and not 8 <= len(value.get_secret_value()) <= 200:
            raise ValueError("APP_ACCESS_PASSWORD must have 8 to 200 characters")
        return value

    @model_validator(mode="after")
    def _classroom_photos_need_access_control(self) -> "Settings":
        if self.photo_display_mode == "classroom_demo" and self.app_access_password is None:
            raise ValueError("PHOTO_DISPLAY_MODE=classroom_demo requires APP_ACCESS_PASSWORD")
        return self

    @field_validator(
        "gemini_api_key", "aws_bearer_token_bedrock", "app_access_password", mode="before"
    )
    @classmethod
    def _empty_key_is_unset(cls, value: object) -> object:
        """`GEMINI_API_KEY=` copied from .env.example means no key, not an empty one."""
        return None if isinstance(value, str) and not value.strip() else value

    @model_validator(mode="after")
    def _models_from_tier(self) -> "Settings":
        """Fill unset LLM_MODEL / LLM_FALLBACK_MODEL from LLM_PROVIDER and LLM_TIER.

        An explicit LLM_MODEL (else LLM_FALLBACK_MODEL) from the tier file without LLM_PROVIDER
        selects that model's provider, so an existing Gemini .env keeps working. An explicit
        contradiction fails.
        """
        named = self.llm_model or self.llm_fallback_model
        explicit = model_info(named) if named else None
        if explicit is not None and "llm_provider" not in self.model_fields_set:
            self.llm_provider = explicit.provider
        if not self.llm_model:
            tier = tier_models(self.llm_provider, self.llm_tier)
            self.llm_model = tier.primary
            if "llm_fallback_model" not in self.model_fields_set:
                self.llm_fallback_model = tier.fallback
        chosen = (("LLM_MODEL", self.llm_model), ("LLM_FALLBACK_MODEL", self.llm_fallback_model))
        for name, model in chosen:
            info = model_info(model) if model else None
            if info is not None and info.provider != self.llm_provider:
                raise ValueError(
                    f"{name}={model} is a {info.provider} model but LLM_PROVIDER="
                    f"{self.llm_provider}; change LLM_PROVIDER or unset {name}"
                )
        return self

    def model_prices_eur(self, model: str) -> tuple[Decimal, Decimal] | None:
        """(input, output) EUR per million tokens for ``model``; None while unknown.

        Explicit LLM_PRICE_* settings apply to every model, as before tiers existed.
        Otherwise the tier file's USD price is converted with API_USD_TO_EUR.
        """
        explicit = (self.llm_price_input_eur_per_mtok, self.llm_price_output_eur_per_mtok)
        if None not in explicit:
            return Decimal(str(explicit[0])), Decimal(str(explicit[1]))
        info = model_info(model)
        rate = self.api_usd_to_eur
        if info is None or rate is None:
            return None
        if info.usd_per_mtok_input is None or info.usd_per_mtok_output is None:
            return None
        return info.usd_per_mtok_input * rate, info.usd_per_mtok_output * rate


@lru_cache
def get_settings() -> Settings:
    return Settings()
