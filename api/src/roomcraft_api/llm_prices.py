"""Refresh Bedrock input and output prices with AWS Pricing credentials.

Run python -m roomcraft_api.llm_prices to preview or add --write to save all rates.
"""

import argparse
import json
import re
from contextlib import closing
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

import boto3

from .config import get_settings
from .llm_tiers import TIERS_PATH, TierFile, load_tiers

# Standard context only. Automatic GPT cache writes use the 30-minute rate.
_USAGE = re.compile(
    r"_(input|output)(?:_tokens(?:_global)?_standard|TokenCount(?:_Global)?)-Units$", re.I
)
_CACHE_USAGE = re.compile(
    r"_cache_(read_tokens|write_tokens_30m)(?:_global)?_standard-Units$", re.I
)


def token_prices(
    products: list[dict[str, Any]], route: str, *, cache: bool = False
) -> tuple[Decimal, Decimal]:
    """USD per million tokens for exactly one region and inference route."""
    pattern = _CACHE_USAGE if cache else _USAGE
    first, second = ("read_tokens", "write_tokens_30m") if cache else ("input", "output")
    found: dict[str, list[Decimal]] = {first: [], second: []}
    for product in products:
        attributes = product["product"]["attributes"]
        if attributes.get("feature") != "On-demand Inference":
            continue
        match = pattern.search(attributes.get("usagetype", ""))
        if not match or ("_global" in match[0].lower()) != (route == "global"):
            continue
        for term in product["terms"].get("OnDemand", {}).values():
            for dimension in term["priceDimensions"].values():
                if dimension["unit"] != "1M tokens":
                    raise ValueError(f"unexpected price unit {dimension['unit']!r}")
                found[match[1].lower()].append(Decimal(dimension["pricePerUnit"]["USD"]))
    if any(len(values) != 1 for values in found.values()):
        raise ValueError(f"expected one {route} {first} and {second} price, got {found}")
    return found[first][0], found[second][0]


def refreshed(region: str) -> TierFile:
    data = load_tiers().model_dump(exclude_unset=True)
    today = datetime.now(UTC).date()
    with closing(boto3.client("pricing", region_name="us-east-1")) as client:
        paginator = client.get_paginator("get_products")
        for model in data["models"].values():
            if model["route"] == "google":
                continue
            pages = paginator.paginate(
                ServiceCode="AmazonBedrockFoundationModels",
                Filters=[
                    {"Type": "TERM_MATCH", "Field": "regionCode", "Value": region},
                    {"Type": "TERM_MATCH", "Field": "model", "Value": model["pricing_name"]},
                ],
            )
            products = [json.loads(item) for page in pages for item in page["PriceList"]]
            incoming, outgoing = token_prices(products, model["route"])
            if "usd_per_mtok_cache_write" in model:
                read, write = token_prices(products, model["route"], cache=True)
                model.update(usd_per_mtok_cache_read=read, usd_per_mtok_cache_write=write)
            model.update(
                usd_per_mtok_input=incoming, usd_per_mtok_output=outgoing, price_fetched=today
            )
    return TierFile.model_validate(data)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="update llm_tiers.json")
    args = parser.parse_args()
    tiers = refreshed(get_settings().bedrock_region)
    content = tiers.model_dump_json(indent=2, exclude_unset=True) + "\n"
    if args.write:
        TIERS_PATH.write_text(content, encoding="utf-8")
    else:
        print(content, end="")


if __name__ == "__main__":
    main()
