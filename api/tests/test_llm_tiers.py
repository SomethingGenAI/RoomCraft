"""Offline model selection and pricing across tasks and retry attempts."""

from decimal import Decimal

import pytest
from pydantic import ValidationError
from test_llm_client import FALLBACK, PRIMARY

from roomcraft_api.config import Settings
from roomcraft_api.llm import LLMResult, cost_eur
from roomcraft_api.llm_prices import token_prices
from roomcraft_api.llm_tiers import TIERS_PATH, TierFile

HAIKU = "eu.anthropic.claude-haiku-5-5"
SONNET = "eu.anthropic.claude-sonnet-5-5"
OPUS = "eu.anthropic.claude-opus-5-5"


def test_gemini_defaults_and_legacy_overrides(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_PROVIDER", "bedrock")  # draft PR setting never enabled on main
    settings = Settings(_env_file=None)
    assert settings.llm_family == "gemini"
    assert settings.models_for("planning").primary == PRIMARY
    assert settings.models_for("intake").fallback is None
    legacy = Settings(_env_file=None, llm_model="custom", llm_fallback_model=FALLBACK)
    assert legacy.models_for("planning").primary == "custom"
    assert legacy.models_for("intake").fallback == FALLBACK


def test_task_tiers_ignore_other_family_overrides() -> None:
    settings = Settings(
        _env_file=None,
        llm_family="claude",
        llm_tier="quality",
        llm_intake_tier="balanced",
        llm_planning_tier="budget",
        llm_model=PRIMARY,
        llm_fallback_model=FALLBACK,
    )
    intake = settings.models_for("intake")
    planning = settings.models_for("planning")
    assert (intake.primary, intake.fallback) == (SONNET, HAIKU)
    assert (planning.primary, planning.fallback) == (HAIKU, SONNET)
    assert settings.models_for("intake") == intake


def test_family_tier_and_explicit_model() -> None:
    settings = Settings(_env_file=None, llm_family="claude", llm_tier="quality")
    assert settings.models_for("planning").primary == OPUS
    assert settings.models_for("intake").fallback == SONNET
    override = Settings(_env_file=None, llm_family="claude", llm_model=SONNET)
    assert override.models_for("planning").primary == SONNET
    gemini = Settings(_env_file=None, llm_model=SONNET, llm_fallback_model=HAIKU)
    assert gemini.models_for("planning").primary == PRIMARY
    assert gemini.models_for("planning").fallback is None


@pytest.mark.parametrize(
    "values",
    [
        {"llm_family": "typo"},
        {"llm_family": "gemini", "llm_intake_tier": "quality"},
        {"llm_family": "claude", "llm_planning_tier": "typo"},
    ],
)
def test_invalid_selection_fails_at_configuration(values: dict[str, str]) -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, **values)


def test_missing_conversion_never_uses_gemini_prices() -> None:
    settings = Settings(
        _env_file=None,
        llm_family="claude",
        llm_price_input_eur_per_mtok=1,
        llm_price_output_eur_per_mtok=2,
    )
    assert settings.model_prices_eur(HAIKU) is None
    assert cost_eur(LLMResult("ok", HAIKU, 1, 100, 25), settings) is None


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
    assert token_prices(products, "eu") == tuple(Decimal(v) for v in expected)


def test_pricing_parser_refuses_ambiguous_or_missing_prices() -> None:
    with pytest.raises(ValueError, match="expected one eu"):
        token_prices(CLAUDE_5[:1], "eu")
    with pytest.raises(ValueError, match="expected one eu"):
        token_prices([*CLAUDE_5, CLAUDE_5[0]], "eu")


@pytest.mark.parametrize(
    "products, expected", [(CLAUDE_5, ("0.10", "0.50")), (CLAUDE_4, ("1", "5"))]
)
def test_global_prices(products: list[dict], expected: tuple[str, str]) -> None:
    assert token_prices(products, "global") == tuple(map(Decimal, expected))


@pytest.mark.parametrize("change", ["fallback", "price", "route"])
def test_broken_registry_is_rejected(change: str) -> None:
    import json

    data = json.loads(TIERS_PATH.read_bytes())
    if change == "fallback":
        data["tiers"]["claude"]["balanced"]["fallback"] = PRIMARY
    elif change == "price":
        data["models"][HAIKU]["usd_per_mtok_input"] = "-1"
    else:
        data["models"][HAIKU]["route"] = "global"
    with pytest.raises(ValidationError):
        TierFile.model_validate(data)


@pytest.mark.parametrize(
    ("tier", "primary", "fallback", "input_price"),
    [
        ("budget", "luna", "terra", "0.20"),
        ("balanced", "terra", "luna", "2.00"),
        ("quality", "sol", "terra", "5.00"),
    ],
)
def test_gpt_tiers_use_global_profiles_and_their_own_prices(
    tier: str, primary: str, fallback: str, input_price: str
) -> None:
    settings = Settings(
        _env_file=None,
        llm_family="gpt",
        llm_tier=tier,
        llm_model=HAIKU,
        llm_fallback_model=FALLBACK,
        api_usd_to_eur="0.5",
        llm_price_input_eur_per_mtok=99,
        llm_price_output_eur_per_mtok=99,
    )
    models = settings.models_for("planning")
    assert models.primary == f"global.openai.gpt-5.6-{primary}"
    assert models.fallback == f"global.openai.gpt-5.6-{fallback}"
    assert settings.model_prices_eur(models.primary) == (
        Decimal(input_price) / 2,
        Decimal(input_price) * 3,
    )
