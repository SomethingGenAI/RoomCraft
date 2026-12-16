"""Model tiers and per-model prices from ``llm_tiers.json`` (validated, read once).

``LLM_PROVIDER`` and ``LLM_TIER`` choose a primary and a fallback model. Prices are stored in
USD per million tokens as the provider publishes them; ``Settings`` converts them with the
operator-reviewed ``API_USD_TO_EUR``. Bedrock prices come from the AWS Pricing API through
``llm_prices``; a null price means the cost is logged as unknown.
"""

from __future__ import annotations

from decimal import Decimal
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, model_validator

TIERS_PATH = Path(__file__).with_name("llm_tiers.json")

Provider = Literal["bedrock", "gemini"]
Tier = Literal["budget", "balanced", "quality"]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class ModelInfo(_Strict):
    provider: Provider
    pricing_name: str | None
    route: Literal["eu", "google"]
    # False: the model rejects a forced tool choice, so tools are offered with "auto".
    forced_tool_choice: bool
    # False: the model rejects a temperature ("deprecated for this model"), so none is sent and
    # the provider default applies. Measured on Bedrock, 16 December 2026.
    accepts_temperature: bool = True
    usd_per_mtok_input: Decimal | None
    usd_per_mtok_output: Decimal | None
    price_fetched: str | None


class TierModels(_Strict):
    primary: str
    fallback: str | None


class TierFile(_Strict):
    comment: str
    models: dict[str, ModelInfo]
    tiers: dict[Provider, dict[Tier, TierModels]]

    @model_validator(mode="after")
    def _tier_models_are_listed(self) -> TierFile:
        for provider, tiers in self.tiers.items():
            for tier, models in tiers.items():
                for model in filter(None, (models.primary, models.fallback)):
                    info = self.models.get(model)
                    if info is None or info.provider != provider:
                        raise ValueError(f"{provider}/{tier}: {model} is not a {provider} model")
        return self


@lru_cache
def load_tiers(path: Path = TIERS_PATH) -> TierFile:
    return TierFile.model_validate_json(path.read_text(encoding="utf-8"))


def tier_models(provider: Provider, tier: Tier) -> TierModels:
    tiers = load_tiers().tiers.get(provider, {})
    if tier not in tiers:
        raise ValueError(f"LLM_TIER={tier} is not defined for LLM_PROVIDER={provider}")
    return tiers[tier]


def model_info(model: str) -> ModelInfo | None:
    return load_tiers().models.get(model)
