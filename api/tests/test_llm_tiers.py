"""LLM_PROVIDER / LLM_TIER resolution, per-model prices and the Pricing API parser."""

import json
from decimal import Decimal

import pytest
from pydantic import ValidationError

from roomcraft_api.config import Settings
from roomcraft_api.llm_client import GeminiClient, make_llm_client
from roomcraft_api.llm_prices import plan_cost_usd, regional_prices
from roomcraft_api.llm_tiers import TIERS_PATH, TierFile, load_tiers


def test_committed_tier_file_is_valid_and_bedrock_tiers_are_eu_and_priced() -> None:
    tiers = TierFile.model_validate_json(TIERS_PATH.read_text())
    assert set(tiers.tiers["bedrock"]) == {"budget", "balanced", "quality"}
    for models in tiers.tiers["bedrock"].values():
        for model in filter(None, (models.primary, models.fallback)):
            info = tiers.models[model]
            assert info.route == "eu" and model.startswith("eu.")
            assert info.usd_per_mtok_input and info.usd_per_mtok_output


def test_tier_entry_must_name_a_model_of_that_provider() -> None:
    data = json.loads(TIERS_PATH.read_text())
    data["tiers"]["bedrock"]["budget"]["primary"] = "gemini-3.8-flash"
    with pytest.raises(ValidationError, match="not a bedrock model"):
        TierFile.model_validate(data)


@pytest.mark.parametrize(
    ("tier", "primary"),
    [
        ("budget", "eu.anthropic.claude-haiku-5-5"),
        ("balanced", "eu.anthropic.claude-sonnet-5-5"),
        ("quality", "eu.anthropic.claude-opus-5-5"),
    ],
)
def test_tier_chooses_primary_and_fallback(tier: str, primary: str) -> None:
    settings = Settings(_env_file=None, llm_tier=tier)
    expected = load_tiers().tiers["bedrock"][tier]  # type: ignore[index]
    assert (settings.llm_model, settings.llm_fallback_model) == (primary, expected.fallback)


def test_gemini_provider_keeps_the_previous_defaults() -> None:
    settings = Settings(_env_file=None, llm_provider="gemini")
    assert (settings.llm_model, settings.llm_fallback_model) == ("gemini-3.8-flash", None)
    assert settings.model_prices_eur(settings.llm_model) is None  # unknown, as before
    assert isinstance(make_llm_client(settings), GeminiClient)


def test_existing_gemini_env_without_provider_stays_on_gemini() -> None:
    settings = Settings(
        _env_file=None, llm_model="gemini-3.8-flash", llm_fallback_model="gemini-3.1-flash-lite"
    )
    assert settings.llm_provider == "gemini"


def test_explicit_model_overrides_the_tier() -> None:
    settings = Settings(_env_file=None, llm_model="eu.anthropic.claude-opus-5-5")
    assert settings.llm_model == "eu.anthropic.claude-opus-5-5"
    assert settings.llm_fallback_model is None


def test_contradicting_provider_and_model_fail_clearly() -> None:
    with pytest.raises(ValidationError, match="is a gemini model but LLM_PROVIDER=bedrock"):
        Settings(_env_file=None, llm_provider="bedrock", llm_model="gemini-3.8-flash")


def test_tier_missing_for_a_provider_fails_clearly() -> None:
    with pytest.raises(ValidationError, match="not defined for LLM_PROVIDER=gemini"):
        Settings(_env_file=None, llm_provider="gemini", llm_tier="quality")


def test_prices_convert_per_model_and_explicit_prices_still_win() -> None:
    settings = Settings(_env_file=None, api_usd_to_eur="0.5")
    assert settings.model_prices_eur("eu.anthropic.claude-sonnet-5-5") == (
        Decimal("1.1"),
        Decimal("5.5"),
    )
    assert Settings(_env_file=None).model_prices_eur(settings.llm_model) is None  # no rate
    explicit = Settings(
        _env_file=None,
        api_usd_to_eur="0.5",
        llm_price_input_eur_per_mtok=1,
        llm_price_output_eur_per_mtok=2,
    )
    assert explicit.model_prices_eur("eu.anthropic.claude-sonnet-5-5") == (
        Decimal("1"),
        Decimal("2"),
    )


def _product(usagetype: str, usd: str, feature: str = "On-demand Inference") -> dict:
    return {
        "product": {"attributes": {"feature": feature, "usagetype": usagetype}},
        "terms": {
            "OnDemand": {
                "t": {"priceDimensions": {"d": {"unit": "1M tokens", "pricePerUnit": {"USD": usd}}}}
            }
        },
    }


# Shapes recorded from the Pricing API (eu-central-1, 2026-12-12).
CLAUDE_5 = [
    _product("EUC1-MP:EUC1_input_tokens_standard-Units", "0.11"),
    _product("EUC1-MP:EUC1_output_tokens_standard-Units", "0.55"),
    _product("EUC1-MP:EUC1_input_tokens_global_standard-Units", "0.10"),
    _product("EUC1-MP:EUC1_output_tokens_global_standard-Units", "0.50"),
    _product("EUC1-MP:EUC1_input_tokens_long_ctx_standard-Units", "0.55"),
    _product("EUC1-MP:EUC1_cache_read_tokens_standard-Units", "0.011"),
    _product("EUC1-MP:EUC1_input_tokens_standard-Units", "9", feature="Batch Inference"),
]
CLAUDE_4 = [
    _product("EUC1-MP:EUC1_InputTokenCount-Units", "1.1"),
    _product("EUC1-MP:EUC1_OutputTokenCount-Units", "5.5"),
    _product("EUC1-MP:EUC1_InputTokenCount_Global-Units", "1.0"),
    _product("EUC1-MP:EUC1_OutputTokenCount_Global-Units", "5.0"),
]


@pytest.mark.parametrize(
    ("products", "expected"),
    [(CLAUDE_5, ("0.11", "0.55")), (CLAUDE_4, ("1.1", "5.5"))],
)
def test_pricing_parser_takes_the_regional_on_demand_rate(
    products: list[dict], expected: tuple[str, str]
) -> None:
    assert regional_prices(products) == tuple(Decimal(v) for v in expected)


def test_pricing_parser_refuses_ambiguous_or_missing_prices() -> None:
    with pytest.raises(ValueError, match="expected one regional"):
        regional_prices(CLAUDE_5[:1])
    with pytest.raises(ValueError, match="expected one regional"):
        regional_prices([*CLAUDE_5, CLAUDE_5[0]])


def test_plan_cost_uses_the_model_price() -> None:
    cost = plan_cost_usd(load_tiers(), "eu.anthropic.claude-haiku-5-5", 1_000_000, 1_000_000)
    assert cost == Decimal("0.66")
