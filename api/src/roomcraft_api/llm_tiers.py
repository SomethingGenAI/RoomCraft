"""Model families, fallback pairs and prices from the reviewed registry."""

from datetime import date
from decimal import Decimal
from functools import lru_cache
from pathlib import Path
from typing import Literal, Self

from pydantic import BaseModel, Field, model_validator

TIERS_PATH = Path(__file__).with_name("llm_tiers.json")
Tier = Literal["budget", "balanced", "quality"]
Task = Literal["planning", "intake"]


class PriceChange(BaseModel, frozen=True, extra="forbid"):
    effective_from: date
    usd_per_mtok_input: Decimal = Field(gt=0)
    usd_per_mtok_output: Decimal = Field(gt=0)


class ModelInfo(BaseModel, frozen=True, extra="forbid"):
    family: str
    route: Literal["google", "eu", "global"]
    forced_tool_choice: bool
    accepts_temperature: bool = True
    pricing_name: str | None = None
    usd_per_mtok_input: Decimal = Field(gt=0)
    usd_per_mtok_output: Decimal = Field(gt=0)
    usd_per_mtok_cache_read: Decimal | None = Field(default=None, gt=0)
    usd_per_mtok_cache_write: Decimal | None = Field(default=None, gt=0)
    price_fetched: date
    price_change: PriceChange | None = None

    def usd_prices(self, on: date) -> tuple[Decimal, Decimal]:
        change = self.price_change
        if change and on >= change.effective_from:
            return change.usd_per_mtok_input, change.usd_per_mtok_output
        return self.usd_per_mtok_input, self.usd_per_mtok_output


class TierModels(BaseModel, frozen=True, extra="forbid"):
    primary: str
    fallback: str | None


class TierFile(BaseModel, frozen=True, extra="forbid"):
    models: dict[str, ModelInfo]
    tiers: dict[str, dict[Tier, TierModels]]

    @model_validator(mode="after")
    def check_models(self) -> Self:
        for name, info in self.models.items():
            if info.route == "google":
                if info.family != "gemini":
                    raise ValueError(f"{name}: invalid Google family")
                continue
            if info.family == "gemini" or not name.startswith(f"{info.route}."):
                raise ValueError(f"{name}: inconsistent inference route")
            if info.family == "gpt" and (
                info.usd_per_mtok_cache_read is None or info.usd_per_mtok_cache_write is None
            ):
                raise ValueError(f"{name}: missing automatic cache prices")
            if not info.pricing_name:
                raise ValueError(f"{name}: missing Bedrock pricing name")
        for family, tiers in self.tiers.items():
            for tier, pair in tiers.items():
                for name in (pair.primary, pair.fallback):
                    if name is not None and (
                        name not in self.models or self.models[name].family != family
                    ):
                        raise ValueError(f"{family}/{tier}: invalid model {name}")
        return self

    def select(self, family: str, tier: Tier, primary: str, fallback: str | None) -> TierModels:
        """Only apply explicit model IDs within their family. Legacy aliases are Gemini."""
        pair = self.tiers.get(family, {}).get(tier)
        if pair is None:
            raise ValueError(f"Unknown LLM family/tier: {family}/{tier}")

        def matches(name: str) -> bool:
            info = self.models.get(name)
            if info is None and name.strip().lower().startswith(("eu.", "global.")):
                raise ValueError(f"Unknown Bedrock model ID: {name}")
            return info.family == family if info else family == "gemini"

        return TierModels(
            primary=primary if primary and matches(primary) else pair.primary,
            fallback=fallback if fallback and matches(fallback) else pair.fallback,
        )


@lru_cache
def load_tiers() -> TierFile:
    return TierFile.model_validate_json(TIERS_PATH.read_bytes())
