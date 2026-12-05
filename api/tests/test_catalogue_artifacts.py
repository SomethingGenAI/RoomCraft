"""Portable contracts for committed catalogue data, not retailer-truth validation.

No local acquisition cache, database, provider, current stock or wall clock is used.
Historical JSON without a registered schema has explicitly limited coverage.
"""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from pydantic import AwareDatetime, HttpUrl, TypeAdapter

from roomcraft_api.catalogue import (
    catalogue_snapshot_id,
    review_hash,
    validate_catalogue,
)
from roomcraft_schema.catalogue import (
    Approval,
    AssemblyEvidence,
    AvailabilityEvidence,
    CatalogueFile,
    CataloguePolicy,
    CatalogueProduct,
    CatalogueValidation,
    ClearanceEvidence,
    ClearanceHeuristic,
    DimensionsEvidence,
)
from roomcraft_schema.embeddings import EmbeddingSpace, EmbeddingVector

ROOT = Path(__file__).resolve().parents[2] / "data" / "catalogue"
INDEX = json.loads((ROOT / "artifact-index.json").read_text(encoding="utf-8"))
GROUPS = {group["id"]: group for group in INDEX["groups"]}
CONTRACTS = INDEX["catalogue_contracts"]
CATALOGUE = "expanded-beta-catalogue.json"
REVIEW = "expanded-beta-review-2026-11-30.json"
VECTORS = "expanded-image-vectors-2026-11-30.json"
MODELS = {
    cls.__name__: cls
    for cls in (
        Approval,
        AssemblyEvidence,
        AvailabilityEvidence,
        CatalogueProduct,
        ClearanceEvidence,
        DimensionsEvidence,
    )
}
TYPED_PAYLOADS = [
    (name, check) for name, checks in INDEX["typed_payloads"].items() for check in checks
]
RESEARCH = sorted(
    path
    for family in INDEX["product_families"]
    for path in (ROOT / family["directory"]).glob("*.json")
)


def _read(name: str) -> dict[str, Any] | list[dict[str, Any]]:
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def _integration_files(root: Path) -> list[str]:
    """Independent feature stacks may be absent, but an installed stage must be complete."""
    integrations = INDEX.get("optional_integrations", [])
    ids = [integration["id"] for integration in integrations]
    assert len(set(ids)) == len(ids), "duplicate optional integration IDs"
    files = []
    for integration in integrations:
        names = integration["files"]
        assert integration["role"] and integration["validation"] and names
        assert integration["activate_when"] in names
        if any((root / name).is_file() for name in names):
            assert all((root / name).is_file() for name in names), (
                "incomplete optional integration",
                integration["id"],
            )
            files.extend(names)
    return files


def _sha256(name: str) -> str:
    return "sha256:" + hashlib.sha256((ROOT / name).read_bytes()).hexdigest()


def _load_catalogue(name: str) -> CatalogueFile:
    return CatalogueFile.model_validate_json((ROOT / name).read_text(encoding="utf-8"))


def _validate(
    name: str, *, self_transport: bool = False, expired: bool = False
) -> CatalogueValidation:
    instant = datetime.fromisoformat(CONTRACTS[name]["as_of"])
    if expired:
        instant += timedelta(hours=721)
    return validate_catalogue(
        _load_catalogue(name),
        postal_code="80331",
        as_of=instant,
        fulfilment_mode="self_transport" if self_transport else "delivery",
        pickup_store_id="ikea_de_066" if self_transport else None,
    )


def _select(payload: object, parts: list[str]) -> list[object]:
    """Explicit registry paths; missing optional branches contribute no payload."""
    if not parts:
        return [payload]
    if parts[0] == "*":
        assert isinstance(payload, list), "wildcards only select list elements"
        return [value for item in payload for value in _select(item, parts[1:])]
    assert isinstance(payload, dict), "registered path traverses a non-object"
    if parts[0] not in payload:
        return []
    return _select(payload[parts[0]], parts[1:])


def test_index_classifies_every_artifact_once() -> None:
    assert INDEX["version"] == 1
    assert len(GROUPS) == len(INDEX["groups"])
    declared = [name for group in GROUPS.values() for name in group["files"]]
    declared.extend(_integration_files(ROOT))
    for family in INDEX["product_families"]:
        paths = sorted((ROOT / family["directory"]).glob("*.json"))
        assert len(paths) == family["expected_records"]
        declared.extend(path.relative_to(ROOT).as_posix() for path in paths)
    assert len(declared) == len(set(declared)), "duplicate artifact classifications"
    actual = {path.relative_to(ROOT).as_posix() for path in ROOT.rglob("*") if path.is_file()}
    assert set(declared) == actual, {
        "unclassified": sorted(actual - set(declared)),
        "missing": sorted(set(declared) - actual),
    }
    assert set(CONTRACTS) == set(
        GROUPS["current-catalogue"]["files"] + GROUPS["historical-catalogues"]["files"]
    )
    assert set(INDEX["typed_payloads"]) == set(GROUPS["typed-history"]["files"])
    # Singleton contract tests below must not silently under-cover an expanded group.
    for group_id, name in {
        "current-vectors": VECTORS,
        "current-review": REVIEW,
        "store-directory": "pickup-stores-2026-11-30.json",
        "draft-heuristic": "draft-fixed-chair-heuristic.json",
    }.items():
        assert GROUPS[group_id]["files"] == [name]
    for group in GROUPS.values():
        assert group["role"] and group["validation"] and group["files"]


def test_partial_picks_stage_is_not_silently_ignored(tmp_path: Path) -> None:
    # A single real stage marker without its audit/companion files must block classification.
    (tmp_path / "picks-media.json").write_text("{}")
    with pytest.raises(AssertionError, match="incomplete optional integration"):
        _integration_files(tmp_path)


@pytest.mark.parametrize(
    "name",
    sorted(
        name
        for name in (
            [name for group in GROUPS.values() for name in group["files"]]
            + _integration_files(ROOT)
        )
        if name.endswith(".json")
    ),
)
def test_json_artifacts_have_registered_envelopes(name: str) -> None:
    # Syntax/envelope coverage only. This is NOT a schema for research prose/receipts.
    payload = _read(name)
    if name == "product-profile-dev-2026-12-03/receipts.json":
        assert isinstance(payload, list) and payload
        assert all(isinstance(receipt, dict) for receipt in payload)
    else:
        assert isinstance(payload, dict)


@pytest.mark.parametrize("name", sorted(CONTRACTS))
def test_catalogue_schema_and_content_bound_approvals(name: str) -> None:
    catalogue = _load_catalogue(name)
    expected = CONTRACTS[name]
    assert len(catalogue.products) == expected["products"]
    assert len(catalogue.delivery_rules) == expected["delivery_rules"]
    assert catalogue_snapshot_id(catalogue) == expected["snapshot_id"]
    for record in [catalogue.policy, *catalogue.products, *catalogue.delivery_rules]:
        assert record.approval is not None
        assert record.approval.content_hash == review_hash(record), record.id
        assert record.approval.reviewed_at <= datetime.fromisoformat(expected["as_of"])


@pytest.mark.parametrize("name", sorted(CONTRACTS))
@pytest.mark.parametrize("self_transport", [False, True])
def test_catalogue_eligibility_at_recorded_instant(name: str, self_transport: bool) -> None:
    result = _validate(name, self_transport=self_transport)
    rejected = [assessment for assessment in result.assessments if not assessment.eligible]
    expected = [] if self_transport else CONTRACTS[name]["delivery_rejected"]
    assert sorted(assessment.product_id for assessment in rejected) == expected
    assert sum(assessment.eligible for assessment in result.assessments) == (
        CONTRACTS[name]["products"] - len(expected)
    )
    for assessment in rejected:
        assert assessment.snapshot is None
        assert [(issue.field, issue.code) for issue in assessment.issues] == [
            ("availability", "UNAVAILABLE")
        ]


@pytest.mark.parametrize("name", sorted(CONTRACTS))
@pytest.mark.parametrize("self_transport", [False, True])
def test_recorded_catalogues_expire_without_restamping(name: str, self_transport: bool) -> None:
    catalogue = _load_catalogue(name)
    policy = catalogue.policy
    assert (
        max(
            policy.max_price_age_hours,
            policy.max_availability_age_hours,
            policy.max_delivery_age_hours,
        )
        == 720
    )
    result = _validate(name, self_transport=self_transport, expired=True)
    assert result.snapshot_id == CONTRACTS[name]["snapshot_id"]
    for assessment in result.assessments:
        assert not assessment.eligible and assessment.snapshot is None
        assert any(issue.code == "STALE" for issue in assessment.issues)


@pytest.mark.parametrize("path", RESEARCH, ids=lambda path: str(path.relative_to(ROOT)))
def test_research_product_schema_and_unapproved_lifecycle(path: Path) -> None:
    record = CatalogueProduct.model_validate_json(path.read_text(encoding="utf-8"))
    assert record.id == path.stem
    assert record.approval is None


@pytest.mark.parametrize("directory", ["candidates", "components"])
def test_research_cannot_release_solver_snapshots(directory: str) -> None:
    catalogue = _load_catalogue(CATALOGUE)
    catalogue.products = [
        CatalogueProduct.model_validate_json(path.read_text(encoding="utf-8"))
        for path in sorted((ROOT / directory).glob("*.json"))
    ]
    result = validate_catalogue(
        catalogue,
        postal_code="80331",
        as_of=datetime.fromisoformat(CONTRACTS[CATALOGUE]["as_of"]),
        fulfilment_mode="self_transport",
        pickup_store_id="ikea_de_066",
    )
    for assessment in result.assessments:
        assert not assessment.eligible and assessment.snapshot is None
        assert any(issue.code == "UNREVIEWED" for issue in assessment.issues)


@pytest.mark.parametrize(
    "name", GROUPS["historical-policy"]["files"] + GROUPS["draft-policies"]["files"]
)
def test_policy_schema_and_approval_scope(name: str) -> None:
    policy = CataloguePolicy.model_validate_json((ROOT / name).read_text(encoding="utf-8"))
    if name in GROUPS["draft-policies"]["files"]:
        assert policy.approval is None
    else:
        assert policy.approval is not None
        assert policy.approval.content_hash == review_hash(policy)


def test_draft_heuristic_schema() -> None:
    ClearanceHeuristic.model_validate(_read("draft-fixed-chair-heuristic.json"))


@pytest.mark.parametrize("name,check", TYPED_PAYLOADS)
def test_registered_historical_payloads(name: str, check: dict[str, Any]) -> None:
    values = _select(_read(name), check["path"].lstrip("/").split("/"))
    assert len(values) == check["expected_count"], (name, check["path"])
    for value in values:
        MODELS[check["model"]].model_validate(value)


def test_current_review_binds_exact_bytes_and_recorded_results() -> None:
    review = _read(REVIEW)
    catalogue = _load_catalogue(CATALOGUE)
    assert review["catalogue_path"] == "data/catalogue/" + CATALOGUE
    assert review["vector_file"] == "data/catalogue/" + VECTORS
    assert review["catalogue_sha256"] == _sha256(CATALOGUE)
    assert review["vector_file_sha256"] == _sha256(VECTORS)
    assert review["reviewed_at"] == CONTRACTS[CATALOGUE]["as_of"]
    assert review["total_products"] == len(catalogue.products) == 80
    assert review["categories"] == dict(Counter(p.category for p in catalogue.products))
    assert review["human_review"] == "pending"
    assert review["physical_validation"] == "not performed"
    for mode in ("delivery", "self_transport"):
        result = _validate(CATALOGUE, self_transport=mode == "self_transport")
        assert review["validation"][mode] == {
            "eligible": sum(a.eligible for a in result.assessments),
            "snapshot_id": result.snapshot_id,
            "rejected": {
                a.product_id: [issue.model_dump() for issue in a.issues]
                for a in result.assessments
                if not a.eligible
            },
        }
    excluded = {"ikea_70389356", "ikea_10608998", "ikea_20286638"}
    assert excluded.isdisjoint(p.id for p in catalogue.products)
    assert all("ALEX" not in p.title.upper() for p in catalogue.products)


def test_current_purchase_review_and_whole_pack_arithmetic() -> None:
    catalogue = _load_catalogue(CATALOGUE)
    checks = _read(REVIEW)["purchase_checks"]
    amounts = {}
    for check in checks:
        cents = Decimal(str(check["price_eur"])) * 100
        assert cents == Decimal(str(check["regular_eur"])) * 100
        assert cents == cents.to_integral_value()
        assert amounts.setdefault(check["sku"], int(cents)) == cents
    purchases = [
        purchase
        for p in catalogue.products
        for purchase in [p, *(p.assembly.parts if p.assembly else [])]
    ]
    assert set(amounts) == {purchase.variant_id for purchase in purchases}
    for purchase in purchases:
        assert Decimal(purchase.price.amount) * 100 == amounts[purchase.variant_id]
        assert (
            Decimal(purchase.fulfilment.reference_price.amount) * 100
            == amounts[purchase.variant_id]
        )
    snapshots = {
        a.product_id: a.snapshot for a in _validate(CATALOGUE, self_transport=True).assessments
    }
    for p in catalogue.products:
        expected = Decimal(p.price.amount) * 100
        if p.assembly:
            expected += sum(
                Decimal(part.price.amount) * 100 * part.quantity for part in p.assembly.parts
            )
            assert {line.product_id: line.quantity for line in snapshots[p.id].purchase_lines} == {
                p.id: 1,
                **{part.product_id: part.quantity for part in p.assembly.parts},
            }
        assert snapshots[p.id].price_cents == expected
    lamp = snapshots["ikea_00541526"]
    assert lamp.price_cents == 3999 + 2 * 299 == 4597
    assert [
        (line.product_id, line.quantity, line.unit_price_cents) for line in lamp.purchase_lines
    ] == [("ikea_00541526", 1, 3999), ("ikea_30584034", 2, 299)]


def test_actual_gemini_vectors_bind_catalogue_images_and_model_space() -> None:
    export = _read(VECTORS)
    catalogue = _load_catalogue(CATALOGUE)
    assert export["catalogue_sha256"] == _sha256(CATALOGUE)
    assert export["catalogue_snapshot_id"] == catalogue_snapshot_id(catalogue)
    records = {record["product_id"]: record for record in export["products"]}
    assert len(records) == len(export["products"]) == len(catalogue.products)
    assert set(records) == {p.id for p in catalogue.products}
    space = EmbeddingSpace.model_validate(export["gemini_space"])
    exported_at = TypeAdapter(AwareDatetime).validate_python(export["exported_at"])
    for p in catalogue.products:
        record = records[p.id]
        vector = EmbeddingVector.model_validate(record["gemini"])
        assert vector.space == space
        assert vector.input_kind == "image"
        assert vector.source_hash == record["image_sha256"] == p.image_sha256
        assert vector.created_at <= exported_at


def test_store_directory_has_unique_choices_not_stock() -> None:
    directory = _read("pickup-stores-2026-11-30.json")
    TypeAdapter(HttpUrl).validate_python(directory["source_url"])
    TypeAdapter(AwareDatetime).validate_python(directory["observed_at"])
    assert len(directory["stores"]) == 55
    ids = []
    for store in directory["stores"]:
        assert set(store) == {"id", "label", "url"}
        assert isinstance(store["id"], str) and store["id"].isdigit()
        assert store["label"].strip()
        TypeAdapter(HttpUrl).validate_python(store["url"])
        ids.append(store["id"])
    assert len(set(ids)) == len(ids)
