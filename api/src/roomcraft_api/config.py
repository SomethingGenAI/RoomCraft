"""All runtime settings come from environment variables or .env (see .env.example)."""

import os
from datetime import UTC, datetime
from decimal import Decimal
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from roomcraft_schema.embeddings import ContentHash, EmbeddingSpace

from .llm_tiers import Task, Tier, TierModels, load_tiers

REPO_ROOT = Path(__file__).resolve().parents[3]
MIN_ATTEMPT_S = 10.0  # Minimum usable Gemini generation window, not a startup delay.


class Settings(BaseSettings):
    # Env files are read from the repo root, so commands work from any directory.
    model_config = SettingsConfigDict(
        env_file=(REPO_ROOT / ".env", REPO_ROOT / ".env.local"),
        extra="ignore",
        hide_input_in_errors=True,
    )

    # Later env files win: .env.local (written by `neon env pull`) overrides .env.
    database_url: str = "postgresql://roomcraft:roomcraft@localhost:5432/roomcraft"
    # Neon direct (non-pooler) URL; use for migrations. Falls back to database_url locally.
    database_url_unpooled: str | None = None
    gemini_api_key: SecretStr | None = None
    aws_bearer_token_bedrock: SecretStr | None = None
    # Hosting platforms may inject AWS_REGION for the function's own location.
    bedrock_region: str = Field(default="eu-central-1", min_length=1)
    llm_family: str = "gemini"
    llm_tier: Tier = Field(
        default_factory=lambda data: "balanced" if data.get("llm_family") == "claude" else "budget"
    )
    llm_intake_tier: Tier | None = None
    llm_planning_tier: Tier | None = None
    llm_model: str = Field(default_factory=lambda: load_tiers().tiers["gemini"]["budget"].primary)
    llm_fallback_model: str | None = None
    embedding_profile: Literal["gemini", "bedrock-titan", "bedrock-cohere"] = "gemini"
    # Immutable publication pins. A newer catalogue needs matching, reviewed sidecars.
    titan_bundle_id: ContentHash = (
        "sha256:e5337de591349260b557fc09dc9d21de41fd19c89122dea6a7f6c121d8d0b82e"
    )
    cohere_bundle_id: ContentHash = (
        "sha256:57e919d0f7c49ff10debb919b2c4c47900f2a685aa9c6fc23a29100e415616fe"
    )
    titan_usd_per_image: Decimal = Field(default=Decimal("0.0001"), gt=0)
    titan_text_usd_per_million_tokens: Decimal = Field(default=Decimal("1"), gt=0)
    cohere_usd_per_million_tokens: Decimal = Field(default=Decimal("0.12"), gt=0)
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
    # Opt in for a local preview only. Cost limits and revision counts still apply.
    preview_disable_time_limits: bool = False
    preview_keep_llm_timeout: bool = False
    preview_review_layout: bool = False
    plan_solver_search_time_limit_s: float | None = Field(
        default=None, gt=0, le=120, allow_inf_nan=False
    )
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
    # Extra calls for malformed JSON or a reply in the wrong language, separate from HTTP retries.
    llm_max_malformed_retries: int = 1
    llm_temperature: float = 0.2
    llm_max_output_tokens: int = Field(default=2048, gt=0, le=8192)
    # Use the effort tested across all six Bedrock profiles. Preserve Gemini's SDK default.
    llm_thinking_level: Literal["minimal", "low", "medium", "high"] | None = Field(
        default_factory=lambda data: "low" if data.get("llm_family") in {"claude", "gpt"} else None
    )
    # Bound the complete serialized generation input, including tools/history/system text.
    llm_max_input_bytes: int = Field(
        # GPT tool turns carry opaque reasoning blocks that must survive the next call.
        default_factory=lambda data: 49152 if data.get("llm_family") == "gpt" else 32768,
        gt=0,
        le=131072,
    )
    # Legacy Gemini overrides. All default generation prices live in llm_tiers.json.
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

    @model_validator(mode="before")
    @classmethod
    def _catalogue_files(cls, values: object) -> object:
        """Keep legacy offline paths for Gemini and pair Bedrock with its exact publication."""
        if isinstance(values, dict) and values.get("embedding_profile") in (
            "bedrock-titan",
            "bedrock-cohere",
        ):
            publication = Path("data/catalogue/student-room-2026-12-17")
            values = dict(values)
            values.setdefault("catalogue_path", publication / "catalogue.json")
            values.setdefault("catalogue_media_path", publication / "media.json")
            values.setdefault(
                "catalogue_vectors_path",
                Path("data/catalogue/bedrock-2027-01-01") / f"{values['embedding_profile']}.json",
            )
        return values

    @model_validator(mode="after")
    def _preview_is_local(self) -> "Settings":
        if self.preview_disable_time_limits and (
            os.environ.get("VERCEL") == "1"
            or os.environ.get("VERCEL_ENV") == "production"
            or os.environ.get("ENVIRONMENT") == "production"
        ):
            raise ValueError("PREVIEW_DISABLE_TIME_LIMITS is only allowed in a local preview")
        return self

    @property
    def generation_timeout_s(self) -> float | None:
        if self.preview_disable_time_limits and not self.preview_keep_llm_timeout:
            return None
        return self.llm_timeout_s

    def tier_for(self, task: Task) -> Tier:
        """Bedrock tiers can stay configured while Gemini uses its single registry entry."""
        if self.llm_family == "gemini":
            return "budget"
        tier = self.llm_intake_tier if task == "intake" else self.llm_planning_tier
        return tier or self.llm_tier

    def models_for(self, task: Task) -> TierModels:
        pair = load_tiers().select(
            self.llm_family, self.tier_for(task), self.llm_model, self.llm_fallback_model
        )
        # An existing Gemini deployment without LLM_FAMILY must not acquire an
        # extra paid attempt. Explicitly blank fallbacks disable it in any family.
        legacy = "llm_family" not in self.model_fields_set
        if not self.llm_fallback_model and (
            legacy or "llm_fallback_model" in self.model_fields_set
        ):
            return TierModels(primary=pair.primary, fallback=None)
        return pair

    @model_validator(mode="after")
    def _validate_model_choices(self) -> "Settings":
        self.models_for("planning")
        self.models_for("intake")
        return self

    def model_prices_eur(self, model: str) -> tuple[Decimal, Decimal] | None:
        """EUR per million tokens for the answering model. Never assume currency parity."""
        info = load_tiers().models.get(model)
        if info is not None and info.family != self.llm_family:
            return None
        if self.llm_family == "gemini":
            incoming = self.llm_price_input_eur_per_mtok
            outgoing = self.llm_price_output_eur_per_mtok
            if incoming is not None and outgoing is not None:
                return Decimal(str(incoming)), Decimal(str(outgoing))
        rate = self.api_usd_to_eur
        if info is None or rate is None:
            return None
        input_usd, output_usd = info.usd_prices(datetime.now(UTC).date())
        return input_usd * rate, output_usd * rate

    def bedrock_embedding_space(self) -> EmbeddingSpace:
        """Pin the route, output width and exact image/query preparation together."""
        if self.embedding_profile == "bedrock-titan":
            return EmbeddingSpace(
                provider="bedrock",
                model="amazon.titan-embed-image-v1",
                model_revision="1",
                dimensions=1024,
                recipe_id="titan-image-search-v1",
            )
        if self.embedding_profile == "bedrock-cohere":
            return EmbeddingSpace(
                provider="bedrock",
                model="eu.cohere.embed-v4:0",
                model_revision="4:0",
                dimensions=1024,
                recipe_id="cohere-image-search-v1",
            )
        raise ValueError("select a Bedrock embedding profile")

    @property
    def embedding_bundle_id(self) -> str | None:
        if self.embedding_profile == "bedrock-titan":
            return self.titan_bundle_id
        if self.embedding_profile == "bedrock-cohere":
            return self.cohere_bundle_id
        return None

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


@lru_cache
def get_settings() -> Settings:
    return Settings()
