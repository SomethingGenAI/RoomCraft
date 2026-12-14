"""Paired development CLIP measurements. This module cannot certify fit or human preference."""

from __future__ import annotations

import argparse
import json
import math
import platform
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator

from roomcraft_schema.catalogue import CatalogueProduct
from roomcraft_schema.common import Id, StrictModel
from roomcraft_schema.embeddings import EmbeddingSpace

from .prepare_data import write_immutable
from .style_clip import (
    ROOT,
    ClipSpace,
    ClipVector,
    Digest,
    LocalClip,
    VectorCache,
    canonical_hash,
    cosine,
    digest,
    download_bundle,
)


class StylePair(StrictModel):
    id: Id
    partition: Literal["dev"]
    purpose: Literal["authored_smoke", "provided_selections"]
    style_text: str = Field(min_length=1, max_length=2000)
    language: Literal["en"]
    catalogue_snapshot: Digest
    ranking_space: EmbeddingSpace
    images: dict[Id, Digest] = Field(min_length=1)
    allowed_products: dict[Id, list[Id]] = Field(min_length=1)
    required_slots: list[Id]
    roomcraft: dict[Id, Id] = Field(min_length=1)
    llm_only: dict[Id, Id] = Field(min_length=1)
    # Bind supplied selections to their retained raw evidence; not an authenticity claim.
    roomcraft_evidence: Digest
    llm_only_evidence: Digest

    @model_validator(mode="after")
    def _shared_experiment(self) -> StylePair:
        if not self.style_text.strip():
            raise ValueError("style text must not be blank")
        if len(set(self.required_slots)) != len(self.required_slots):
            raise ValueError("required slots must be unique")
        if not set(self.required_slots).issubset(self.allowed_products):
            raise ValueError("required slot has no product pool")
        for pool in self.allowed_products.values():
            if not pool or len(pool) != len(set(pool)) or not set(pool).issubset(self.images):
                raise ValueError("each product pool needs unique IDs and all image hashes")
        for selection in (self.roomcraft, self.llm_only):
            if not set(self.required_slots).issubset(selection):
                raise ValueError("selection omits a required slot")
            if any(
                product not in self.allowed_products.get(slot, [])
                for slot, product in selection.items()
            ):
                raise ValueError("selection is outside the common product/slot pool")
        return self


class ArmScore(StrictModel):
    slots: dict[Id, float]
    product_ids: dict[Id, Id]
    mean_cosine: float
    selected_item_count: int


class PairScore(StrictModel):
    case_id: Id
    case_hash: Digest
    purpose: Literal["authored_smoke", "provided_selections"]
    space: ClipSpace
    style_hash: Digest
    catalogue_snapshot: Digest
    roomcraft: ArmScore
    llm_only: ArmScore
    delta: float
    scope: Literal["automatic_style_only_no_fit_or_human_claim"] = (
        "automatic_style_only_no_fit_or_human_claim"
    )


def score_pair(pair: StylePair, text: ClipVector, images: dict[str, ClipVector]) -> PairScore:
    """Mean per selected item, then paired difference. Repeated products count per slot."""
    pair = type(pair).model_validate(pair.model_dump())
    if text.source_hash != digest(pair.style_text.encode()) or text.kind != "text":
        raise ValueError("style vector does not match the exact common brief")
    if pair.ranking_space.model == text.space.repository:
        raise ValueError("evaluation model must be independent of the ranking model")

    def arm(selection: dict[str, str]) -> ArmScore:
        scores = {}
        for slot, product in selection.items():
            vector = images.get(product)
            if vector is None or vector.source_hash != pair.images[product]:
                raise ValueError(f"missing or stale CLIP image for {product}")
            scores[slot] = cosine(text, vector)
        return ArmScore(
            slots=scores,
            product_ids=selection,
            mean_cosine=math.fsum(scores.values()) / len(scores),
            selected_item_count=len(scores),
        )

    a, b = arm(pair.roomcraft), arm(pair.llm_only)
    return PairScore(
        case_id=pair.id,
        case_hash=canonical_hash(pair.model_dump(mode="json")),
        purpose=pair.purpose,
        space=text.space,
        style_hash=text.source_hash,
        catalogue_snapshot=pair.catalogue_snapshot,
        roomcraft=a,
        llm_only=b,
        delta=a.mean_cosine - b.mean_cosine,
    )


def summarize(scores: list[PairScore], failures: list[dict], requested: int) -> dict:
    """A missing pair blocks the aggregate superiority claim, not the failure record."""
    if requested < 1 or len(scores) + len(failures) != requested:
        raise ValueError("every requested pair needs a score or retained failure")
    complete = len(scores) == requested
    a = math.fsum(s.roomcraft.mean_cosine for s in scores) / len(scores) if scores else None
    b = math.fsum(s.llm_only.mean_cosine for s in scores) / len(scores) if scores else None
    return {
        "requested_pairs": requested,
        "scored_pairs": len(scores),
        "failed_pairs": len(failures),
        "comparison_complete": complete,
        "mean_roomcraft_scored_pairs": a,
        "mean_llm_only_scored_pairs": b,
        "mean_paired_delta_scored_pairs": (a - b) if scores else None,
        "higher_mean_all_requested": (a > b) if complete else None,
        "purposes": sorted({s.purpose for s in scores}),
        "k4_satisfied": None,
        "limitations": [
            "CLIP is a development proxy; no human style/layout or blind-preference ratings.",
            "These selections have no fit certification from this metric.",
            "Both blind-comparison layouts must independently pass fit/budget verification.",
            "Raw baseline geometry/provider failures must be retained in their separate results.",
            "English-only model; input language is declared, not automatically detected.",
            "No text translation, template prompt, truncation, logit scaling or positive clipping.",
            "One equal contribution per selected item; one equal contribution per paired case.",
            "Optional omissions and image backgrounds may affect means; item counts are retained.",
        ],
    }


def image_path(product: str, image_hash: str) -> Path:
    """Read existing acquisitions only; no URL fetching or retailer access during scoring."""
    for path in (
        ROOT / ".roomcraft-cache/catalogue-images" / (product + ".image"),
        ROOT / ".roomcraft-cache/images" / (image_hash.removeprefix("sha256:") + ".jpg"),
    ):
        if path.is_file():
            return path
    raise ValueError(f"no locally acquired image for {product}")


def run_pairs(pairs: list[StylePair], model_dir: Path, output: Path | None = None) -> Path:
    if not pairs or len({p.id for p in pairs}) != len(pairs):
        raise ValueError("nonempty development pairs with unique IDs required")
    if len({p.purpose for p in pairs}) != 1:
        raise ValueError("do not aggregate authored smoke fixtures with provided selections")
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    directory = output or ROOT / "artifacts/evaluation" / ("style-dev-" + stamp)
    directory.mkdir(parents=True, exist_ok=False)
    write_immutable(
        directory / "inputs.json",
        json.dumps([p.model_dump(mode="json") for p in pairs], indent=2) + "\n",
    )
    model = LocalClip(model_dir, VectorCache(ROOT / ".roomcraft-cache/clip/vectors"))
    manifest = {
        "scope": "independent_clip_development_only",
        "model": model.space.model_dump(),
        "python": platform.python_version(),
        "code_hashes": {
            p.relative_to(ROOT).as_posix(): digest(p.read_bytes())
            for p in (
                ROOT / "evaluation/style.py",
                ROOT / "evaluation/style_clip.py",
                ROOT / "uv.lock",
            )
        },
    }
    write_immutable(directory / "manifest.json", json.dumps(manifest, indent=2) + "\n")
    scores, failures = [], []
    for pair in pairs:
        try:
            text = model.text(pair.style_text)
            selected = set(pair.roomcraft.values()) | set(pair.llm_only.values())
            images = {
                pid: model.image(image_path(pid, pair.images[pid]), pair.images[pid])
                for pid in sorted(selected)
            }
            score = score_pair(pair, text, images)
            # Persist exact inference evidence for offline reproduction of the arithmetic.
            write_immutable(
                directory / "vectors" / (pair.id + ".json"),
                json.dumps(
                    {
                        "text": text.model_dump(),
                        "images": {key: vector.model_dump() for key, vector in images.items()},
                    }
                )
                + "\n",
            )
            write_immutable(
                directory / "scores" / (pair.id + ".json"), score.model_dump_json(indent=2)
            )
            scores.append(score)
        except (ValueError, OSError, RuntimeError) as exc:
            failure = {"case_id": pair.id, "error_type": type(exc).__name__, "detail": str(exc)}
            failures.append(failure)
            write_immutable(directory / "failures" / (pair.id + ".json"), json.dumps(failure))
    write_immutable(
        directory / "summary.json",
        json.dumps(summarize(scores, failures, len(pairs)), indent=2) + "\n",
    )
    return directory


def cache_candidates(model_dir: Path, output: Path | None = None) -> Path:
    """Prepare research image vectors; this cannot approve a product or claim a K4 score."""
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    directory = output or ROOT / "artifacts/evaluation" / ("clip-images-" + stamp)
    directory.mkdir(parents=True, exist_ok=False)
    records = []
    for path in sorted((ROOT / "data/catalogue/candidates").glob("*.json")):
        data = path.read_bytes()
        candidate = CatalogueProduct.model_validate_json(data)
        records.append(
            {
                "product_id": candidate.id,
                "image_hash": candidate.image_sha256,
                "candidate_hash": digest(data),
            }
        )
    if not records or len({r["product_id"] for r in records}) != len(records):
        raise ValueError("candidate set must be nonempty with unique product IDs")
    write_immutable(directory / "inputs.json", json.dumps(records, indent=2) + "\n")
    model = LocalClip(model_dir, VectorCache(ROOT / ".roomcraft-cache/clip/vectors"))
    results = []
    for record in records:
        try:
            if record["image_hash"] is None:
                raise ValueError("missing acquired image hash")
            path = image_path(record["product_id"], record["image_hash"])
            vector = model.image(path, record["image_hash"])
            result = {
                **record,
                "outcome": "cached",
                "vector_hash": canonical_hash(vector.model_dump()),
            }
        except (ValueError, OSError, RuntimeError) as exc:
            result = {
                **record,
                "outcome": "failed",
                "error_type": type(exc).__name__,
                "detail": str(exc),
            }
        results.append(result)
        write_immutable(
            directory / "records" / (record["product_id"] + ".json"),
            json.dumps(result, indent=2) + "\n",
        )
    manifest = {
        "scope": "research_image_cache_not_product_approval_or_k4",
        "model": model.space.model_dump(),
        "requested_images": len(records),
        "cached_images": sum(r["outcome"] == "cached" for r in results),
        "failed_images": sum(r["outcome"] == "failed" for r in results),
        "code_hash": digest((ROOT / "evaluation/style_clip.py").read_bytes()),
        "lock_hash": digest((ROOT / "uv.lock").read_bytes()),
    }
    write_immutable(directory / "summary.json", json.dumps(manifest, indent=2) + "\n")
    return directory


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("download-model", "score-dev", "cache-candidates"))
    parser.add_argument("--model-dir", type=Path, default=ROOT / ".roomcraft-cache/clip/model")
    parser.add_argument("--input", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.command == "download-model":
        print(download_bundle(args.model_dir))
        return 0
    if args.command == "cache-candidates":
        output = cache_candidates(args.model_dir, args.output)
        print(output)
        return int(
            json.loads((output / "summary.json").read_text(encoding="utf-8"))["failed_images"] > 0
        )
    if args.input is None:
        parser.error("score-dev requires --input with a JSON array of labelled dev pairs")
    raw = json.loads(args.input.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        parser.error("input must be a JSON array")
    pairs = [StylePair.model_validate(value) for value in raw]
    output = run_pairs(pairs, args.model_dir, args.output)
    print(output)
    return int(
        not json.loads((output / "summary.json").read_text(encoding="utf-8"))["comparison_complete"]
    )


if __name__ == "__main__":
    raise SystemExit(main())
