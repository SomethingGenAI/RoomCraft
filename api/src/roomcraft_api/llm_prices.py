"""Refresh Bedrock token prices in ``llm_tiers.json`` and estimate cost per tier.

    uv run python -m roomcraft_api.llm_prices                      # show prices and estimates
    uv run python -m roomcraft_api.llm_prices --write              # also update llm_tiers.json
    uv run python -m roomcraft_api.llm_prices --input-tokens 40000 --output-tokens 4000

Prices come from the AWS Pricing API (``AmazonBedrockFoundationModels``, on-demand, in-region
``eu.*`` profile in ``AWS_REGION``; not the global or long-context rate). The Pricing API needs
AWS credentials from boto3's default chain; a Bedrock API key does not work for it. Gemini
prices are not fetched (Google has no pricing API); fill them in by hand with a source.

The per-plan estimate is tokens x price for the tier's primary model, in USD and, when
API_USD_TO_EUR is set, EUR against the K6 target of EUR 0.50 per plan. Token counts are
inputs: take them from a dev-set run's logs, not from this script.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from .config import get_settings
from .llm_tiers import TIERS_PATH, TierFile, load_tiers

# Regional (eu.*) on-demand rate: not "Global", not long context, not cache.
_USAGE = re.compile(r"_(input|output)(?:_tokens_standard|TokenCount)-Units$", re.IGNORECASE)
K6_EUR_PER_PLAN = Decimal("0.50")


def regional_prices(products: list[dict[str, Any]]) -> tuple[Decimal, Decimal]:
    """(input, output) USD per million tokens from Pricing API products for one model."""
    found: dict[str, list[Decimal]] = {"input": [], "output": []}
    for product in products:
        attributes = product["product"]["attributes"]
        if attributes.get("feature") != "On-demand Inference":
            continue
        match = _USAGE.search(attributes.get("usagetype", ""))
        if match is None:
            continue
        for term in product["terms"].get("OnDemand", {}).values():
            for dimension in term["priceDimensions"].values():
                if dimension.get("unit") != "1M tokens":
                    raise ValueError(f"unexpected price unit {dimension.get('unit')!r}")
                found[match.group(1).lower()].append(Decimal(dimension["pricePerUnit"]["USD"]))
    if len(found["input"]) != 1 or len(found["output"]) != 1:
        raise ValueError(f"expected one regional input and output price, got {found}")
    return found["input"][0], found["output"][0]


def fetch_products(pricing_name: str, region: str) -> list[dict[str, Any]]:
    import boto3

    client = boto3.client("pricing", region_name="us-east-1")  # the Pricing API endpoint
    pages = client.get_paginator("get_products").paginate(
        ServiceCode="AmazonBedrockFoundationModels",
        Filters=[
            {"Type": "TERM_MATCH", "Field": "regionCode", "Value": region},
            {"Type": "TERM_MATCH", "Field": "model", "Value": pricing_name},
        ],
    )
    return [json.loads(item) for page in pages for item in page["PriceList"]]


def refreshed(tiers: TierFile, region: str) -> TierFile:
    """``tiers`` with every Bedrock model's price fetched now."""
    today = datetime.now(UTC).date().isoformat()
    models = {}
    for model_id, info in tiers.models.items():
        if info.provider == "bedrock" and info.pricing_name:
            usd_in, usd_out = regional_prices(fetch_products(info.pricing_name, region))
            info = info.model_copy(
                update={
                    "usd_per_mtok_input": usd_in,
                    "usd_per_mtok_output": usd_out,
                    "price_fetched": today,
                }
            )
        models[model_id] = info
    return tiers.model_copy(update={"models": models})


def plan_cost_usd(tiers: TierFile, model: str, input_tokens: int, output_tokens: int) -> Decimal:
    info = tiers.models[model]
    if info.usd_per_mtok_input is None or info.usd_per_mtok_output is None:
        raise ValueError(f"{model} has no price")
    return (
        input_tokens * info.usd_per_mtok_input + output_tokens * info.usd_per_mtok_output
    ) / 1_000_000


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--write", action="store_true", help="update llm_tiers.json")
    parser.add_argument("--input-tokens", type=int, help="input tokens of one plan")
    parser.add_argument("--output-tokens", type=int, help="output tokens of one plan")
    args = parser.parse_args()
    settings = get_settings()
    tiers = refreshed(load_tiers(), settings.aws_region)
    for model_id, info in tiers.models.items():
        if info.provider == "bedrock":
            print(
                f"{model_id}: ${info.usd_per_mtok_input} in / ${info.usd_per_mtok_output} out "
                f"per million tokens ({settings.aws_region}, fetched {info.price_fetched})"
            )
    if args.input_tokens is not None and args.output_tokens is not None:
        rate = settings.api_usd_to_eur
        for tier, models in tiers.tiers["bedrock"].items():
            usd = plan_cost_usd(tiers, models.primary, args.input_tokens, args.output_tokens)
            eur = f"EUR {usd * rate:.4f}" if rate else "EUR unknown (API_USD_TO_EUR unset)"
            within = "" if not rate else (" ok" if usd * rate <= K6_EUR_PER_PLAN else " OVER K6")
            print(f"{tier:9} {models.primary}: ${usd:.4f} per plan, {eur}{within}")
    if args.write:
        data = json.loads(tiers.model_dump_json())
        TIERS_PATH.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        print(f"wrote {TIERS_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
