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

# Only regular on-demand tokens. Exclude long context, caching and batch rates.
_USAGE = re.compile(
    r"_(input|output)(?:_tokens(_global)?_standard|TokenCount(_Global)?)-Units$", re.I
)


def token_prices(products: list[dict[str, Any]], route: str) -> tuple[Decimal, Decimal]:
    """USD per million tokens for exactly one region and inference route."""
    found: dict[str, list[Decimal]] = {"input": [], "output": []}
    for product in products:
        attributes = product["product"]["attributes"]
        if attributes.get("feature") != "On-demand Inference":
            continue
        match = _USAGE.search(attributes.get("usagetype", ""))
        if not match or bool(match[2] or match[3]) != (route == "global"):
            continue
        for term in product["terms"].get("OnDemand", {}).values():
            for dimension in term["priceDimensions"].values():
                if dimension["unit"] != "1M tokens":
                    raise ValueError(f"unexpected price unit {dimension['unit']!r}")
                found[match[1].lower()].append(Decimal(dimension["pricePerUnit"]["USD"]))
    if any(len(values) != 1 for values in found.values()):
        raise ValueError(f"expected one {route} input and output price, got {found}")
    return found["input"][0], found["output"][0]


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
            model.update(
                usd_per_mtok_input=incoming, usd_per_mtok_output=outgoing, price_fetched=today
            )
    return TierFile.model_validate(data)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="update llm_tiers.json")
    args = parser.parse_args()
    tiers = refreshed(get_settings().aws_region)
    content = tiers.model_dump_json(indent=2, exclude_unset=True) + "\n"
    if args.write:
        TIERS_PATH.write_text(content, encoding="utf-8")
    else:
        print(content, end="")


if __name__ == "__main__":
    main()
