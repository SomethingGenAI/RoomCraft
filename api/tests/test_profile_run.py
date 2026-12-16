"""Synthetic SDK/source fixtures prove operator flow; no real model or KPI evidence."""

from __future__ import annotations

import argparse
import json
import os
from datetime import datetime, tzinfo
from decimal import Decimal
from pathlib import Path

import pytest
from catalogue_fixtures import NOW, approve_record
from test_catalogue_media import _manifest, _record
from test_embedding_provider import JPEG, FakeClient
from test_embedding_provider import sdk as sdk
from test_embedding_provider import settings as settings

from roomcraft_api import profile_run
from roomcraft_api.catalogue import catalogue_snapshot_id
from roomcraft_api.catalogue_bundle import read_bundle
from roomcraft_api.config import Settings
from roomcraft_api.embedding_profiles import (
    ENGLISH_PROFILE_RECIPE_ID,
    IMAGE_RECIPE_ID,
    PROFILE_RECIPE_ID,
)
from roomcraft_api.embeddings import content_hash
from roomcraft_api.profile_dev_comparison import DevQuery, ProfileDevSet
from roomcraft_schema import CatalogueFile, EmbeddingSpace, EmbeddingVector

pytestmark = pytest.mark.skipif(os.name != "posix", reason="operator cost journal requires POSIX")


@pytest.fixture
def inputs(
    catalogue: CatalogueFile, settings: Settings, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> tuple[argparse.Namespace, CatalogueFile]:
    record = _record(catalogue)
    product = catalogue.products[0]
    product.image_sha256 = record.photo.source_hash = content_hash(JPEG)
    approve_record(product)
    media = _manifest(catalogue, record)
    configured = settings.model_copy(update={"api_usd_to_eur": Decimal("0.97")})
    monkeypatch.setattr(profile_run, "get_settings", lambda: configured)

    class FixtureClock(datetime):
        @classmethod
        def now(cls, tz: tzinfo | None = None) -> datetime:
            return NOW

    monkeypatch.setattr(profile_run, "datetime", FixtureClock)
    space = EmbeddingSpace(
        provider="google",
        model=settings.embedding_model,
        model_revision=settings.embedding_model_revision,
        dimensions=settings.embedding_dimensions,
        recipe_id=IMAGE_RECIPE_ID,
    )
    vector = EmbeddingVector(
        space=space,
        input_kind="image",
        source_hash=product.image_sha256,
        values=[1.0] * space.dimensions,
        created_at=NOW,
    )
    dev = ProfileDevSet(
        version="synthetic-dev",
        catalogue_snapshot=catalogue_snapshot_id(catalogue),
        status="synthetic offline fixture",
        scorer_version="source-relevance-v1",
        k=1,
        queries=[
            DevQuery(
                id="one",
                text="a modern storage piece",
                coverage=["category"],
                relevant_product_ids=[product.id],
                required_categories=[product.category],
                rationale="Synthetic test label, not human style ground truth",
            )
        ],
    )
    args = argparse.Namespace(
        catalogue=tmp_path / "catalogue.json",
        media=tmp_path / "media.json",
        image_vectors=tmp_path / "images.json",
        dev_set=tmp_path / "dev.json",
        dev_set_hash=dev.id,
        image_paths=tmp_path / "paths.json",
        cache=tmp_path / "cache",
        ledger=tmp_path / "spend.json",
        cap_eur=Decimal("5"),
        output=tmp_path / "output",
        postal_code="80331",
        product_limit=500,
    )
    args.catalogue.write_text(catalogue.model_dump_json())
    args.media.write_text(media.model_dump_json())
    args.image_vectors.write_text(
        json.dumps(
            {
                "catalogue_snapshot_id": dev.catalogue_snapshot,
                "gemini_space": space.model_dump(),
                "products": [{"product_id": product.id, "gemini": vector.model_dump(mode="json")}],
            }
        )
    )
    image = tmp_path / "original.body"
    image.write_bytes(JPEG)
    args.image_paths.write_text(json.dumps({product.image_sha256: str(image)}))
    args.dev_set.write_text(dev.model_dump_json())
    return args, catalogue


@pytest.mark.parametrize("recipe", [PROFILE_RECIPE_ID, ENGLISH_PROFILE_RECIPE_ID])
def test_precomputation_comparison_and_resume_share_one_allowance(
    inputs: tuple[argparse.Namespace, CatalogueFile], sdk: FakeClient, recipe: str
) -> None:
    args, catalogue = inputs
    args.recipe = recipe
    summary = profile_run.execute(args)
    assert summary["status"] == "provisional_dev_comparison_not_promoted"
    assert summary["products"] == 1 and len(sdk.requests) == 3
    assert summary["profile_precision_at_k"] == summary["image_precision_at_k"] == 1
    bundle = read_bundle(catalogue, args.media, args.output / "profile-vectors.json")
    assert next(iter(bundle.vectors.values())).input_kind == "image_text"
    assert bundle.space.recipe_id == recipe
    assert json.loads((args.output / "registration.json").read_text())["recipe"] == recipe
    first_cost = Decimal(summary["accounted_total_eur"])
    resumed = profile_run.execute(args)
    assert len(sdk.requests) == 5  # Product cache reused; two new query calls accounted.
    assert Decimal(resumed["accounted_total_eur"]) > first_cost
    receipts = json.loads((args.output / "receipts.json").read_text())
    assert len(receipts) == 5
    assert "synthetic-test-key" not in (args.output / "registration.json").read_text()


def test_changed_image_stops_before_any_paid_call(
    inputs: tuple[argparse.Namespace, CatalogueFile], sdk: FakeClient
) -> None:
    args, _ = inputs
    path = Path(next(iter(json.loads(args.image_paths.read_text()).values())))
    path.write_bytes(b"changed image")
    with pytest.raises(ValueError, match="recorded source hash"):
        profile_run.execute(args)
    assert sdk.requests == [] and not args.ledger.exists()


def test_invalid_registered_labels_stop_before_any_paid_call(
    inputs: tuple[argparse.Namespace, CatalogueFile], sdk: FakeClient
) -> None:
    args, _ = inputs
    dev = ProfileDevSet.model_validate_json(args.dev_set.read_bytes())
    dev.queries[0].relevant_product_ids = ["unknown"]
    args.dev_set.write_text(dev.model_dump_json())
    args.dev_set_hash = dev.id
    with pytest.raises(ValueError, match="unknown catalogue IDs"):
        profile_run.execute(args)
    assert sdk.requests == [] and not args.ledger.exists()


def test_fulfilment_scope_is_registered_and_cannot_change_on_resume(
    inputs: tuple[argparse.Namespace, CatalogueFile], sdk: FakeClient
) -> None:
    args, _ = inputs
    args.fulfilment_mode = "self_transport"
    profile_run.execute(args)
    registration = json.loads((args.output / "registration.json").read_text())
    assert registration["fulfilment_mode"] == "self_transport"
    attempts = len(sdk.requests)
    args.fulfilment_mode = "delivery"
    with pytest.raises(ValueError, match="registered run inputs/configuration"):
        profile_run.execute(args)
    assert len(sdk.requests) == attempts
