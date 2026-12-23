"""Model families, fallback pairs and prices from the reviewed registry."""

from datetime import date
from decimal import Decimal
from functools import lru_cache
from pathlib import Path
from typing import Literal, Self

from pydantic import BaseModel, model_validator

TIERS_PATH = Path(__file__).with_name("llm_tiers.json")
Tier = Literal["budget", "balanced", "quality"]
Task = Literal["planning", "intake"]


class ModelInfo(BaseModel, frozen=True, extra="forbid"):
    family: str
    route: Literal["google", "eu", "global"]
    forced_tool_choice: bool
    accepts_temperature: bool = True
    pricing_name: str | None = None
    usd_per_mtok_input: Decimal | None = None
    usd_per_mtok_output: Decimal | None = None
    price_fetched: date | None = None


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
            if (
                not info.pricing_name
                or not info.price_fetched
                or not all(
                    price is not None and price > 0
                    for price in (info.usd_per_mtok_input, info.usd_per_mtok_output)
                )
            ):
                raise ValueError(f"{name}: missing or invalid Bedrock pricing")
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
            return info.family == family if info else family == "gemini"

        return TierModels(
            primary=primary if primary and matches(primary) else pair.primary,
            fallback=fallback if fallback and matches(fallback) else pair.fallback,
        )


@lru_cache
def load_tiers() -> TierFile:
    return TierFile.model_validate_json(TIERS_PATH.read_bytes())
