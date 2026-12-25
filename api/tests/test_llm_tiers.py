"""Offline model selection and pricing across tasks and retry attempts."""

from datetime import date
from decimal import Decimal

import pytest
from pydantic import ValidationError
from test_llm_client import FALLBACK, PRIMARY

from roomcraft_api.config import REPO_ROOT, Settings
from roomcraft_api.llm import LLMResult, cost_eur
from roomcraft_api.llm_factory import llm_configuration_error
from roomcraft_api.llm_prices import token_prices
from roomcraft_api.llm_tiers import TIERS_PATH, TierFile, load_tiers

HAIKU = "eu.anthropic.claude-haiku-5-5"
SONNET = "eu.anthropic.claude-sonnet-5-5"
OPUS = "eu.anthropic.claude-opus-5-5"


def test_gemini_defaults_and_legacy_overrides(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_PROVIDER", "bedrock")  # draft PR setting never enabled on main
    settings = Settings(_env_file=None)
    assert settings.llm_family == "gemini"
    assert settings.models_for("planning").primary == PRIMARY
    assert settings.models_for("intake").fallback is None  # no new paid attempt on legacy setups
    explicit = Settings(_env_file=None, llm_family="gemini")
    assert explicit.models_for("intake").fallback == FALLBACK
    legacy = Settings(_env_file=None, llm_model="custom", llm_fallback_model=FALLBACK)
    assert legacy.models_for("planning").primary == "custom"
    assert legacy.models_for("intake").fallback == FALLBACK


def test_gemini_registry_prices_and_fallback_override(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_FALLBACK_MODEL", "")
    settings = Settings(_env_file=None, api_usd_to_eur="0.8")
    assert settings.models_for("planning").fallback is None
    assert settings.model_prices_eur(FALLBACK) == (Decimal("0.20"), Decimal("1.20"))
    assert settings.model_prices_eur(HAIKU) is None
    assert settings.model_prices_eur("custom") is None
    assert Settings(_env_file=None).model_prices_eur(PRIMARY) is None


def test_gemini_flash_price_change() -> None:
    flash = load_tiers().models[PRIMARY]
    assert flash.usd_prices(date(2026, 12, 31)) == (Decimal("0.75"), Decimal("3.75"))
    assert flash.usd_prices(date(2027, 1, 1)) == (Decimal("1.50"), Decimal("7.50"))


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


@pytest.mark.parametrize(
    ("family", "expected"),
    [("gemini", PRIMARY), ("claude", SONNET), ("gpt", "global.openai.gpt-5.6-terra")],
)
def test_example_switches_both_tasks_by_family_alone(
    monkeypatch: pytest.MonkeyPatch, family: str, expected: str
) -> None:
    for key in ("LLM_FAMILY", "LLM_TIER", "LLM_INTAKE_TIER", "LLM_PLANNING_TIER", "LLM_MODEL"):
        monkeypatch.delenv(key, raising=False)
    if family != "claude":
        monkeypatch.setenv("LLM_FAMILY", family)
    settings = Settings(_env_file=REPO_ROOT / ".env.example")
    assert settings.llm_family == family
    assert settings.llm_tier == "balanced"
    assert settings.models_for("planning").primary == expected
    assert settings.models_for("intake").primary == expected


def test_switch_family_without_resetting_bedrock_tiers(monkeypatch: pytest.MonkeyPatch) -> None:
    example = REPO_ROOT / ".env.example"
    monkeypatch.setenv("LLM_TIER", "quality")
    monkeypatch.setenv("LLM_INTAKE_TIER", "balanced")
    monkeypatch.setenv("AWS_BEARER_TOKEN_BEDROCK", "test-token")
    monkeypatch.setenv("GEMINI_API_KEY", "")

    monkeypatch.setenv("LLM_FAMILY", "claude")
    claude = Settings(_env_file=example)
    assert llm_configuration_error(claude) is None
    assert claude.models_for("planning").primary == OPUS
    assert claude.models_for("intake").primary == SONNET

    monkeypatch.setenv("LLM_FAMILY", "gemini")
    gemini = Settings(_env_file=example)
    assert gemini.tier_for("planning") == gemini.tier_for("intake") == "budget"
    assert gemini.models_for("planning") == gemini.models_for("intake")
    assert gemini.models_for("planning").primary == PRIMARY
    assert gemini.models_for("planning").fallback == FALLBACK

    monkeypatch.setenv("LLM_FAMILY", "gpt")
    gpt = Settings(_env_file=example)
    assert llm_configuration_error(gpt) is None
    assert gpt.models_for("planning").primary == "global.openai.gpt-5.6-sol"
    assert gpt.models_for("intake").primary == "global.openai.gpt-5.6-terra"


def test_family_tier_and_explicit_model() -> None:
    settings = Settings(_env_file=None, llm_family="claude", llm_tier="quality")
    assert settings.models_for("planning").primary == OPUS
    assert settings.models_for("intake").fallback == SONNET
    override = Settings(_env_file=None, llm_family="claude", llm_model=SONNET)
    assert override.models_for("planning").primary == SONNET
    gemini = Settings(_env_file=None, llm_model=SONNET, llm_fallback_model=HAIKU)
    assert gemini.models_for("planning").primary == PRIMARY
    assert gemini.models_for("planning").fallback == FALLBACK


@pytest.mark.parametrize(
    "values",
    [
        {"llm_family": "typo"},
        {"llm_family": "gemini", "llm_intake_tier": "typo"},
        {"llm_family": "claude", "llm_planning_tier": "typo"},
    ],
)
def test_invalid_selection_fails_at_configuration(values: dict[str, str]) -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, **values)


@pytest.mark.parametrize("key", ["llm_model", "llm_fallback_model"])
@pytest.mark.parametrize("name", ["global.openai.gpt-9", "eu.anthropic.claude-typo"])
def test_unknown_bedrock_override_is_never_silently_replaced(key: str, name: str) -> None:
    with pytest.raises(ValidationError, match="Unknown Bedrock"):
        Settings(_env_file=None, llm_family="gpt", llm_tier="quality", **{key: name})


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


def test_automatic_cache_prices_require_both_standard_global_rates() -> None:
    products = [
        _product("EUC1-MP:EUC1_cache_read_tokens_global_standard-Units", "0.20"),
        _product("EUC1-MP:EUC1_cache_write_tokens_30m_global_standard-Units", "2.5"),
        _product("EUC1-MP:EUC1_cache_write_tokens_30m_long_ctx_global_standard-Units", "5"),
    ]
    assert token_prices(products, "global", cache=True) == (Decimal("0.20"), Decimal("2.5"))
    for invalid in (products[1:], [*products, products[0]]):
        with pytest.raises(ValueError, match="expected one global"):
            token_prices(invalid, "global", cache=True)


def test_two_argument_cost_helper_keeps_gemini_overrides() -> None:
    from roomcraft_api.llm_client import attempt_cost_eur
    from roomcraft_api.llm_messages import Usage

    settings = Settings(
        _env_file=None, llm_price_input_eur_per_mtok=1, llm_price_output_eur_per_mtok=2
    )
    usage = Usage(prompt_tokens=100, output_tokens=20)
    assert attempt_cost_eur(usage, settings) == Decimal("0.00014")
