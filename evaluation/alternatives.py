"""Offline development evidence for delivered-cheaper, independently fitting alternatives."""

from __future__ import annotations

import argparse
import json
import platform
import statistics
import subprocess
import sys
from collections import Counter
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path
from typing import Annotated, Literal

from pydantic import (
    AwareDatetime,
    Field,
    SerializerFunctionWrapHandler,
    StrictInt,
    model_serializer,
    model_validator,
)

from roomcraft_api.alternatives import find_similar_for_less
from roomcraft_api.catalogue import validate_catalogue
from roomcraft_api.catalogue_quotes import resolve_delivery
from roomcraft_api.embeddings import CatalogueVectorIndex
from roomcraft_schema import CatalogueItem, Plan, Room, VerificationContext
from roomcraft_schema.alternatives import AlternativeSearchLimits, AlternativeSearchResult
from roomcraft_schema.catalogue import BedAccessProfile, CatalogueFile
from roomcraft_schema.common import Id, StrictModel
from roomcraft_schema.embeddings import EmbeddingSpace, EmbeddingVector
from roomcraft_solver.checker import CHECKER_VERSION, report_is_current, verify_plan

from .dataset import Digest, read_regular_bytes, sha256
from .freeze import MAX_BYTES, EvaluationCase, _json_object

ROOT = Path(__file__).resolve().parents[1]
MAX_CAPTURE_BYTES = 128_000_000
LIMITATIONS = [
    "Development evidence only; no held-out, real-product sample or KPI completion certified.",
    "Catalogue approvals/vector provenance are supplied assertions, not human review by this tool.",
    "Service complete may mean three offers found, not an exhausted candidate pool.",
    "No global cheapest or nearest-product claim; invalid quotes/limited solves remain unknown.",
    "Ratings are separate observations; missing ratings are not successful style scores.",
    "Engine time excludes model, application, collection and browser costs.",
]


class RegisteredTarget(StrictModel):
    id: Id
    input_path: str

    @model_validator(mode="after")
    def _path(self) -> RegisteredTarget:
        EvaluationCase._relative_json(self.input_path)
        return self


class DevelopmentRegistry(StrictModel):
    version: Literal["alternatives-development-1"] = "alternatives-development-1"
    partition: Literal["dev"]
    purpose: Literal["authored_smoke", "provided_development"]
    provenance: str = Field(min_length=1, max_length=2000)
    catalogue_path: str
    vectors_path: str
    as_of: AwareDatetime
    targets: list[RegisteredTarget] = Field(min_length=1, max_length=100)

    @model_validator(mode="after")
    def _registry(self) -> DevelopmentRegistry:
        paths = [self.catalogue_path, self.vectors_path, *(t.input_path for t in self.targets)]
        for path in paths:
            EvaluationCase._relative_json(path)
        if len(paths) != len(set(paths)) or len({t.id for t in self.targets}) != len(self.targets):
            raise ValueError("registered IDs and input paths must be unique")
        return self


class VectorBundle(StrictModel):
    space: EmbeddingSpace
    vectors: dict[Id, EmbeddingVector]


class TargetInput(StrictModel):
    room: Room
    source: Plan
    context: VerificationContext
    target_item_id: Id
    limits: AlternativeSearchLimits
    bed_access_profile: BedAccessProfile = "catalogue_default"

    @model_serializer(mode="wrap")
    def _preserve_default_records(self, handler: SerializerFunctionWrapHandler) -> dict:
        value = handler(self)
        if value.get("bed_access_profile") == "catalogue_default":
            value.pop("bed_access_profile", None)
        return value

    @model_validator(mode="after")
    def _three(self) -> TargetInput:
        if self.limits.max_results != 3:
            raise ValueError("this study requests up to three alternatives per target")
        return self


class StyleRating(StrictModel):
    target_id: Id
    rank: Annotated[StrictInt, Field(ge=1, le=3)]
    offer_sha256: Digest
    rater_id: Id
    score: Annotated[StrictInt, Field(ge=1, le=5)]


class RatingBatch(StrictModel):
    version: Literal["alternative-style-ratings-1"]
    run_sha256: Digest
    purpose: Literal["authored_smoke", "provided_ratings"]
    rater_ids: list[Id] = Field(min_length=1, max_length=10)
    ratings: list[StyleRating] = Field(max_length=3000)

    @model_validator(mode="after")
    def _unique(self) -> RatingBatch:
        keys = [(r.target_id, r.rank, r.rater_id) for r in self.ratings]
        if len(keys) != len(set(keys)) or len(self.rater_ids) != len(set(self.rater_ids)):
            raise ValueError("duplicate rating or rater")
        if any(r.rater_id not in self.rater_ids for r in self.ratings):
            raise ValueError("rating uses an unregistered rater")
        return self


def _bytes(path: Path) -> bytes:
    return read_regular_bytes(path, max_bytes=MAX_BYTES)


def _encoded(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def _digest(value: object) -> str:
    return sha256(_encoded(value))


def _write(path: Path, raw: bytes) -> None:
    if len(raw) > MAX_BYTES:
        raise ValueError("output artifact exceeds size limit")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(raw)


def _identity() -> dict[str, object]:
    paths = [Path(__file__), ROOT / "evaluation/freeze.py", ROOT / "evaluation/dataset.py"]
    for folder in ("api/src", "solver/src", "schema/roomcraft_schema"):
        paths.extend((ROOT / folder).rglob("*.py"))
    paths.extend([ROOT / "uv.lock", ROOT / "pyproject.toml"])
    return {
        "source_hashes": {
            p.relative_to(ROOT).as_posix(): sha256(p.read_bytes()) for p in sorted(paths)
        },
        "checker_version": CHECKER_VERSION,
        "python": platform.python_version(),
        "packages": {name: version(name) for name in ("pydantic", "ortools")},
        "git_head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT)
        .decode()
        .strip(),
    }


def audit_result(
    target: TargetInput,
    catalogue: CatalogueFile,
    vectors: VectorBundle,
    as_of: datetime,
    raw: dict,
    *,
    target_id: str,
    input_sha256: str,
) -> dict[str, object]:
    """Reconstruct authority from captured input; never trust a returned replacement context."""
    result = AlternativeSearchResult.model_validate(raw)
    item = next((i for i in target.source.items if i.id == target.target_item_id), None)
    if not isinstance(item, CatalogueItem) or target.context.delivery is None:
        raise ValueError("a catalogue target and explicit delivery context are required")
    validation = validate_catalogue(
        catalogue,
        postal_code=target.context.delivery.postal_code,
        as_of=as_of,
        bed_access_profile=target.bed_access_profile,
    )
    products = {p.id: p for p in catalogue.products}
    eligible = {a.product_id: a.snapshot for a in validation.assessments if a.eligible}
    assessed_access = {a.product_id: a.access_sides for a in validation.assessments}
    access = dict(target.context.access_sides)
    for existing in target.source.items:
        if isinstance(existing, CatalogueItem) and existing.product_id in eligible:
            access[existing.id] = list(assessed_access[existing.product_id])
    source_delivery_available = True
    try:
        source_delivery = resolve_delivery(target.source, validation)
    except ValueError:
        source_delivery_available = False
        source_delivery = validation.delivery
    trusted = VerificationContext.model_validate(
        {
            **target.context.model_dump(),
            "products": eligible,
            "delivery": source_delivery,
            "access_sides": access,
        }
    )
    source_report = verify_plan(target.room, target.source, trusted)
    source_current = bool(
        source_delivery_available
        and source_report.passed
        and target.source.catalogue_snapshot == validation.snapshot_id
        and trusted.catalogue_snapshot == validation.snapshot_id
        and not item.pinned
        and item.id not in trusted.pinned_product_ids
        and result.source_report is not None
        and result.source_report.passed
        and report_is_current(result.source_report, target.room, target.source, trusted)
        and result.source_report.total_cents == source_report.total_cents
    )
    vector = vectors.vectors.get(item.product_id)
    pool = []
    ranking_valid = bool(
        item.product_id in eligible
        and vector is not None
        and vector.space == vectors.space
        and vector.input_kind == "image"
        and vector.source_hash == products[item.product_id].image_sha256
    )
    if ranking_valid:
        pool = [
            hit
            for hit in CatalogueVectorIndex(catalogue, validation, vectors.space, vectors.vectors)
            .rank(
                vector, limit=len(catalogue.products), category=products[item.product_id].category
            )
            .hits
            if hit.product_id != item.product_id
        ]
    pool_ids = [hit.product_id for hit in pool]
    attempts = [a.product_id for a in result.attempts]
    issues = []
    if result.status in {"complete", "limited"} and not source_current:
        issues.append("source_verification_not_current")
    if result.status in {"complete", "limited"} and not ranking_valid:
        issues.append("invalid_ranking_source")
    if attempts != pool_ids[: len(attempts)]:
        issues.append("attempts_do_not_match_ranked_pool")
    # Quote-only skips emit no solver report, candidates or elapsed time. Zero-candidate
    # infeasible/error results still represent a product submitted to placement.
    submitted = sum(
        attempt.outcome not in {"not_cheaper", "invalid_input"}
        or attempt.report is not None
        or attempt.solver_candidates > 0
        or attempt.elapsed_s > 0
        for attempt in result.attempts
    )
    if submitted > target.limits.max_products:
        issues.append("placement_product_limit_exceeded")
    if len(result.alternatives) > min(3, target.limits.max_results, target.limits.max_products):
        issues.append("too_many_offers")
    offered_ids = [option.product_id for option in result.alternatives]
    if len(offered_ids) != len(set(offered_ids)):
        issues.append("duplicate_offer")
    if offered_ids != [pid for pid in attempts if pid in offered_ids]:
        issues.append("offer_order_not_rank_order")
    offers = []
    for rank, option in enumerate(result.alternatives, 1):
        problems = []
        expected_items = []
        for original in target.source.items:
            data = original.model_dump()
            if original.id == item.id and option.product_id in eligible:
                data.update(
                    product_id=option.product_id,
                    snapshot=eligible[option.product_id].model_dump(),
                )
            expected_items.append(data)
        expected_selection = Plan.model_validate(
            {
                **target.source.model_dump(exclude={"verification", "placements", "delivery"}),
                "items": expected_items,
            }
        )
        expected = trusted.model_copy(deep=True)
        try:
            expected.delivery = resolve_delivery(expected_selection, validation)
        except ValueError:
            problems.append("replacement_delivery_unavailable")
        product = products.get(option.product_id)
        if product is not None:
            expected.access_sides[item.id] = list(assessed_access[product.id])
        if option.context != expected:
            problems.append("replacement_context_changed")
        plan, report = option.result.plan, option.result.report
        recheck = verify_plan(target.room, plan, expected) if plan is not None else None
        if (
            recheck is None
            or not recheck.passed
            or report is None
            or not report.passed
            or not report_is_current(report, target.room, plan, expected)
            or report.total_cents != recheck.total_cents
        ):
            problems.append("replacement_verification_failed")
        if plan is not None:
            if [i.model_dump() for i in plan.items] != expected_items or any(
                getattr(plan, key) != getattr(target.source, key)
                for key in (
                    "room_id",
                    "room_revision",
                    "budget_cents",
                    "catalogue_snapshot",
                    "preferences",
                )
            ):
                problems.append("selection_or_requirements_changed")
        if option.product_id not in pool_ids or not any(
            a.product_id == option.product_id and a.outcome == "verified" for a in result.attempts
        ):
            problems.append("offer_not_in_verified_ranked_attempts")
        else:
            hit = next(hit for hit in pool if hit.product_id == option.product_id)
            if option.cosine_similarity != hit.cosine_similarity:
                problems.append("ranking_score_changed")
        savings = (
            source_report.total_cents - recheck.total_cents
            if source_report.passed and recheck is not None and recheck.passed
            else None
        )
        if savings is None or savings <= 0 or option.delivered_savings_cents != savings:
            problems.append("not_strictly_cheaper_delivered")
        if option.product_id in eligible:
            replacement = eligible[option.product_id]
            if (
                option.unit_price_difference_cents
                != replacement.price_cents - item.snapshot.price_cents
            ):
                problems.append("unit_price_difference_changed")
            if option.size_difference.model_dump() != {
                key: getattr(replacement, key) - getattr(item.snapshot, key)
                for key in ("w_cm", "d_cm", "height_cm")
            }:
                problems.append("size_difference_changed")
        offers.append(
            {
                "rank": rank,
                "product_id": option.product_id,
                "offer_sha256": _digest(
                    {
                        "target_id": target_id,
                        "input_sha256": input_sha256,
                        "rank": rank,
                        "offer": option.model_dump(mode="json"),
                    }
                ),
                "audit_issues": problems,
                "independent_report": recheck.model_dump(mode="json") if recheck else None,
                "delivered_savings_cents": savings,
                "valid_cheaper_offer": source_current
                and ranking_valid
                and not problems
                and not issues,
            }
        )
    unknown = sum(
        a.outcome not in {"verified", "infeasible", "not_cheaper"} for a in result.attempts
    )
    return {
        "service_status": result.status,
        "source_product_id": item.product_id,
        "source_eligible": item.product_id in eligible,
        "source_current": source_current,
        "source_recheck": source_report.model_dump(mode="json"),
        "ranked_pool_ids": pool_ids,
        "attempted_products": len(attempts),
        "unattempted_products": max(0, len(pool_ids) - len(attempts)),
        "unknown_attempt_outcomes": unknown,
        "pool_exhausted_with_known_outcomes": bool(
            source_current
            and ranking_valid
            and not issues
            and result.status == "complete"
            and attempts == pool_ids
            and unknown == 0
        ),
        "audit_issues": issues,
        "offers": offers,
        "audit_passed": not issues and all(not o["audit_issues"] for o in offers),
    }


def summarize(rows: list[dict]) -> dict[str, object]:
    """Coverage first; zero offers and missing style ratings cannot become successful top threes."""
    audited = [r for r in rows if r["state"] == "evaluated" and r.get("audit_passed")]
    valid = [o for r in audited for o in r["offers"] if o["valid_cheaper_offer"]]
    three = [
        r
        for r in audited
        if len(r["offers"]) == 3 and all(o["valid_cheaper_offer"] for o in r["offers"])
    ]
    return {
        "scope": "development_cheaper_alternatives_only",
        "registered_targets": len(rows),
        "target_states": dict(Counter(r["state"] for r in rows)),
        "service_statuses": dict(Counter(r.get("service_status", "not_run") for r in rows)),
        "eligible_source_targets": sum(bool(r.get("source_eligible")) for r in rows),
        "current_source_targets": sum(bool(r.get("source_current")) for r in rows),
        "unassessed_source_eligibility_targets": sum(
            r.get("source_eligible") is None for r in rows
        ),
        "unassessed_source_currentness_targets": sum(r.get("source_current") is None for r in rows),
        "unidentified_source_product_targets": sum(
            r.get("source_product_id") is None for r in rows
        ),
        "distinct_source_products": len(
            {r["source_product_id"] for r in rows if r.get("source_product_id")}
        ),
        "reported_offer_count_distribution": dict(
            Counter(r.get("reported_offers", 0) for r in rows)
        ),
        "reported_offers": sum(r.get("reported_offers", 0) for r in rows),
        "independently_valid_cheaper_offers": len(valid),
        "targets_with_verified_top_three": len(three),
        "distinct_products_with_verified_top_three": len({r["source_product_id"] for r in three}),
        "targets_with_at_least_one_verified_offer": sum(
            any(o["valid_cheaper_offer"] for o in r["offers"]) for r in audited
        ),
        "exhausted_rankable_pool_searches": sum(
            bool(r.get("pool_exhausted_with_known_outcomes")) for r in audited
        ),
        "unknown_attempt_outcomes": sum(r.get("unknown_attempt_outcomes", 0) for r in rows),
        "style_rated_offers": 0,
        "style_missing_offer_ratings": len(valid),
        "mean_style_rating": None,
        "twenty_product_study_completed": False,
        "kpi_completion_certified": False,
        "model_calls": 0,
        "limitations": LIMITATIONS,
    }


def run_development(registry_path: Path, output: Path) -> dict[str, object]:
    """Capture registered development inputs before actual service calls; preserve each outcome."""
    if output.exists() or any(p.is_symlink() for p in (output, *output.parents)):
        raise ValueError("output must be a new nonsymlink directory")
    if (
        output.absolute().is_relative_to(ROOT)
        and subprocess.run(
            ["git", "check-ignore", "-q", str(output.absolute())], cwd=ROOT, check=False
        ).returncode
        != 0
    ):
        raise ValueError("repository output must be ignored")
    registry_raw = _bytes(registry_path)
    registry = DevelopmentRegistry.model_validate(_json_object(registry_raw))
    base = registry_path.parent
    shared_raw = {
        "catalogue": _bytes(base / registry.catalogue_path),
        "vectors": _bytes(base / registry.vectors_path),
    }
    catalogue = CatalogueFile.model_validate(_json_object(shared_raw["catalogue"]))
    vectors = VectorBundle.model_validate(_json_object(shared_raw["vectors"]))
    captured, failures = {}, {}
    byte_count = len(registry_raw) + sum(map(len, shared_raw.values()))
    for registered in registry.targets:
        try:
            raw = _bytes(base / registered.input_path)
            byte_count += len(raw)
            if byte_count > MAX_CAPTURE_BYTES:
                raise MemoryError("development capture limit exceeded")
            captured[registered.id] = raw
        except (ValueError, OSError) as exc:
            failures[registered.id] = type(exc).__name__
    before = _identity()
    output.mkdir(parents=True, exist_ok=False)
    _write(output / "inputs/registry.json", registry_raw)
    for name, raw in shared_raw.items():
        _write(output / f"inputs/{name}.json", raw)
    for case_id, raw in captured.items():
        _write(output / f"inputs/targets/{case_id}.json", raw)
    run = {
        "version": "alternative-run-1",
        "started_at": datetime.now(UTC).isoformat(),
        "purpose": registry.purpose,
        "registry_sha256": sha256(registry_raw),
        "shared_sha256": {key: sha256(raw) for key, raw in shared_raw.items()},
        "registered_targets": [t.id for t in registry.targets],
        "capture_failures": failures,
        "code_before": before,
        "git_dirty": bool(subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT)),
        "limitations": LIMITATIONS,
    }
    _write(output / "run.json", _encoded(run))
    rows = []
    with (output / "targets.jsonl").open("x", encoding="utf-8", newline="\n") as stream:
        for registered in registry.targets:
            row = {
                "target_id": registered.id,
                "state": "invalid_input",
                "input_sha256": None,
                "reported_offers": 0,
                "offers": [],
            }
            raw = captured.get(registered.id)
            if raw is None:
                row["error_type"] = failures[registered.id]
            else:
                row["input_sha256"] = _digest(
                    {
                        "registry_sha256": run["registry_sha256"],
                        "shared_sha256": run["shared_sha256"],
                        "target_sha256": sha256(raw),
                    }
                )
                try:
                    target = TargetInput.model_validate(_json_object(raw))
                except (ValueError, TypeError) as exc:
                    row["error_type"] = type(exc).__name__
                else:
                    row["state"] = "evaluation_error"
                    row["source_product_id"] = next(
                        (
                            item.product_id
                            for item in target.source.items
                            if isinstance(item, CatalogueItem) and item.id == target.target_item_id
                        ),
                        None,
                    )
                    target_copy = target.model_copy(deep=True)
                    catalogue_copy = catalogue.model_copy(deep=True)
                    vectors_copy = vectors.model_copy(deep=True)
                    try:
                        result = find_similar_for_less(
                            target_copy.room,
                            target_copy.source,
                            target_copy.context,
                            catalogue_copy,
                            vectors_copy.vectors,
                            vectors_copy.space,
                            target_copy.limits,
                            target_item_id=target_copy.target_item_id,
                            as_of=registry.as_of,
                            bed_access_profile=target_copy.bed_access_profile,
                        )
                        raw_result = result.model_dump(mode="json")
                        _write(output / f"raw/{registered.id}.json", _encoded(raw_result))
                        row["service_status"] = result.status
                        row["reported_offers"] = len(result.alternatives)
                        row["state"] = "audit_failed"
                        grade = audit_result(
                            target,
                            catalogue,
                            vectors,
                            registry.as_of,
                            raw_result,
                            target_id=registered.id,
                            input_sha256=row["input_sha256"],
                        )
                        if (
                            target_copy != target
                            or catalogue_copy != catalogue
                            or vectors_copy != vectors
                        ):
                            grade["audit_issues"].append("service_mutated_input")
                            grade["audit_passed"] = False
                            for offer in grade["offers"]:
                                offer["valid_cheaper_offer"] = False
                        row.update(grade)
                        row["state"] = "evaluated" if grade["audit_passed"] else "audit_failed"
                    except Exception as exc:
                        row["error_type"] = type(exc).__name__
            _write(output / f"grades/{registered.id}.json", _encoded(row))
            stream.write(
                json.dumps(
                    {
                        "target_id": registered.id,
                        "state": row["state"],
                        "grade_sha256": sha256(_encoded(row)),
                        "reported_offers": row["reported_offers"],
                    },
                    allow_nan=False,
                )
                + "\n"
            )
            stream.flush()
            rows.append(row)
    after = _identity()
    summary = summarize(rows)
    summary.update(
        purpose=registry.purpose,
        code_unchanged_during_run=before == after,
        evidence_valid=before == after and len(rows) == len(registry.targets),
    )
    if not summary["evidence_valid"]:
        for key in (
            "independently_valid_cheaper_offers",
            "targets_with_verified_top_three",
            "distinct_products_with_verified_top_three",
            "targets_with_at_least_one_verified_offer",
        ):
            summary[key] = None
    _write(output / "summary.json", _encoded(summary))
    manifest = {
        "version": "alternative-evidence-1",
        "code_after": after,
        "files": {
            p.relative_to(output).as_posix(): sha256(p.read_bytes())
            for p in sorted(output.rglob("*"))
            if p.is_file()
        },
    }
    manifest_raw = _encoded(manifest)
    _write(output / "manifest.json", manifest_raw)
    return {"run_sha256": sha256(manifest_raw), "summary": summary}


def score_ratings(
    run_directory: Path, expected_sha256: str, ratings_path: Path
) -> dict[str, object]:
    """Bind saved ratings to completed run bytes; no authentication of human fieldwork."""
    manifest_raw = _bytes(run_directory / "manifest.json")
    if sha256(manifest_raw) != expected_sha256:
        raise ValueError("run manifest digest changed")
    manifest = _json_object(manifest_raw)
    if (
        set(manifest) != {"version", "code_after", "files"}
        or manifest["version"] != "alternative-evidence-1"
    ):
        raise ValueError("invalid run manifest")
    captured = {}
    size = 0
    for relative, digest in manifest["files"].items():
        if relative == "targets.jsonl":
            # Rows also exist as bounded, independently retained grade objects.
            path = Path(relative)
        else:
            EvaluationCase._relative_json(relative)
            path = Path(relative)
        raw = _bytes(run_directory / path)
        size += len(raw)
        if size > MAX_CAPTURE_BYTES or sha256(raw) != digest:
            raise ValueError("run evidence changed or exceeds capture limit")
        captured[relative] = raw
    run = _json_object(captured["run.json"])
    summary = _json_object(captured["summary.json"])
    if not summary["evidence_valid"]:
        raise ValueError("run evidence was invalidated")
    rows = [
        _json_object(captured[f"grades/{case_id}.json"]) for case_id in run["registered_targets"]
    ]
    if len(rows) != summary["registered_targets"]:
        raise ValueError("registered target coverage changed")
    rating_raw = _bytes(ratings_path)
    batch = RatingBatch.model_validate(_json_object(rating_raw))
    if batch.run_sha256 != expected_sha256:
        raise ValueError("ratings refer to a different run")
    if run["purpose"] == "authored_smoke" and batch.purpose != "authored_smoke":
        raise ValueError("synthetic study cannot be presented as provided human ratings")
    return {
        "version": "alternative-style-scores-1",
        "run_sha256": expected_sha256,
        "rating_file_sha256": sha256(rating_raw),
        "scorer_sha256": sha256(Path(__file__).read_bytes()),
        "purpose": batch.purpose,
        "eligible_source_targets": summary["eligible_source_targets"],
        **_score_rating_rows(rows, batch),
        "kpi_completion_certified": False,
        "human_review": "pending",
        "limitations": LIMITATIONS
        + ["Rater IDs, observations and purpose are assertions, not verified human fieldwork."],
    }


def _score_rating_rows(rows: list[dict], batch: RatingBatch) -> dict[str, object]:
    """Shared exact offer/rater binding and arithmetic; no file access or scope relabelling."""
    batch = RatingBatch.model_validate(batch.model_dump())
    if len({row["target_id"] for row in rows}) != len(rows):
        raise ValueError("duplicate target identity")
    for row in rows:
        offers = row["offers"]
        if not isinstance(offers, list) or len(offers) > 3:
            raise ValueError("invalid offer inventory")
        ranks = [offer["rank"] for offer in offers]
        if any(type(rank) is not int for rank in ranks) or ranks != list(range(1, len(offers) + 1)):
            raise ValueError("duplicate or nonsequential offer rank")
        if len({offer["product_id"] for offer in offers}) != len(offers):
            raise ValueError("duplicate offered product identity")
        if len({offer["offer_sha256"] for offer in offers}) != len(offers):
            raise ValueError("duplicate offer digest")
        if any(type(offer["valid_cheaper_offer"]) is not bool for offer in offers):
            raise ValueError("offer verification must be explicit")
    offers = {
        (row["target_id"], offer["rank"]): offer
        for row in rows
        if row["state"] == "evaluated" and row.get("audit_passed")
        for offer in row["offers"]
        if offer["valid_cheaper_offer"]
    }
    by_offer = {key: [] for key in offers}
    for rating in batch.ratings:
        key = (rating.target_id, rating.rank)
        if key not in offers or rating.offer_sha256 != offers[key]["offer_sha256"]:
            raise ValueError("rating refers to an unknown, changed or unverified offer")
        by_offer[key].append(rating.score)
    complete = {
        key: statistics.mean(values)
        for key, values in by_offer.items()
        if len(values) == len(batch.rater_ids)
    }
    full_targets = [
        row
        for row in rows
        if len(row["offers"]) == 3
        and all((row["target_id"], o["rank"]) in complete for o in row["offers"])
    ]
    target_means = [
        statistics.mean(complete[(row["target_id"], rank)] for rank in (1, 2, 3))
        for row in full_targets
    ]
    return {
        "registered_targets": len(rows),
        "verified_offers": len(offers),
        "registered_raters": len(batch.rater_ids),
        "rating_slots": len(offers) * len(batch.rater_ids),
        "received_ratings": len(batch.ratings),
        "missing_rating_slots": len(offers) * len(batch.rater_ids) - len(batch.ratings),
        "fully_rated_offers": len(complete),
        "partly_rated_offers": sum(0 < len(v) < len(batch.rater_ids) for v in by_offer.values()),
        "mean_style_fully_rated_offers": statistics.mean(complete.values()) if complete else None,
        "fully_rated_top_three_targets": len(full_targets),
        "distinct_products_fully_rated_top_three": len(
            {r["source_product_id"] for r in full_targets}
        ),
        "mean_style_fully_rated_top_three_targets": statistics.mean(target_means)
        if target_means
        else None,
        "fully_rated_top_three_targets_at_least_four": sum(mean >= 4 for mean in target_means),
        "rating_disagreement_offers": sum(len(set(v)) > 1 for v in by_offer.values()),
        "offers": [
            {
                "target_id": key[0],
                "rank": key[1],
                "offer_sha256": offers[key]["offer_sha256"],
                "received_ratings": len(values),
                "mean_if_complete": complete.get(key),
            }
            for key, values in by_offer.items()
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run-dev")
    run.add_argument("--registry", type=Path, required=True)
    run.add_argument("--output", type=Path, required=True)
    score = commands.add_parser("score-ratings")
    score.add_argument("--run", type=Path, required=True)
    score.add_argument("--expected-sha256", required=True)
    score.add_argument("--ratings", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "run-dev":
            value = run_development(args.registry, args.output)
            summary = value["summary"]
            failed = (
                not summary["evidence_valid"]
                or any(
                    state != "evaluated" and count
                    for state, count in summary["target_states"].items()
                )
                or any(
                    summary["service_statuses"].get(state, 0)
                    for state in ("invalid_input", "error")
                )
            )
        else:
            value = score_ratings(args.run, args.expected_sha256, args.ratings)
            failed = False
        print(json.dumps(value, indent=2, allow_nan=False))
        return int(failed)
    except (ValueError, OSError, KeyError, TypeError, MemoryError) as exc:
        print(f"Alternative evaluation failed: {type(exc).__name__}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
