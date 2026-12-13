"""Authored development stress cases: concave rooms, roofs and 60/59 cm routes."""

from __future__ import annotations

import argparse
import json
import platform
import subprocess
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path

from roomcraft_schema import (
    CatalogueItem,
    ItemPlacement,
    Plan,
    Preference,
    Room,
    SolveLimits,
    VerificationContext,
)

from .benchmark import (
    ROOT,
    BenchmarkCase,
    CaseResult,
    SyntheticProfile,
    evaluate_case,
    summarize,
)
from .dataset import sha256
from .prepare_data import write_immutable

PROFILE = ROOT / "evaluation/data/synthetic-engine-profile.json"
BLOCKED_VARIANTS = frozenset({"door_59", "corridor_59"})


def build_cases(profile: SyntheticProfile, limits: SolveLimits) -> list[BenchmarkCase]:
    """No dataset/held-out reads; authored scenarios retain all three budget bands."""
    cases = []
    variants = (
        "l_shape",
        "l_shape_inner_slope",
        "opposing_slopes",
        "directional_use",
        "door_60",
        "door_59",
        "corridor_60",
        "corridor_59",
    )
    for variant in variants:
        outline = [(0, 0), (600, 0), (600, 500), (0, 500)]
        if variant.startswith("l_shape"):
            outline = [(0, 0), (600, 0), (600, 250), (350, 250), (350, 500), (0, 500)]
        door = dict(
            id="entry",
            kind="door",
            wall=0,
            offset_cm=220,
            width_cm=80,
            hinge="start",
            swing="outward",
        )
        if variant.startswith("door_"):
            door["width_cm"] = int(variant.rsplit("_", 1)[1])
        obstacles, slopes = [], []
        if variant.startswith("corridor_"):
            gap = int(variant.rsplit("_", 1)[1])
            door.update(wall=3, offset_cm=260)
            obstacles = [
                dict(
                    id="upper_divider",
                    kind="pillar",
                    x_cm=120,
                    y_cm=0,
                    w_cm=20,
                    d_cm=240 - gap,
                    height_cm=250,
                ),
                dict(
                    id="lower_divider",
                    kind="pillar",
                    x_cm=120,
                    y_cm=240,
                    w_cm=20,
                    d_cm=260,
                    height_cm=250,
                ),
            ]
        if variant == "l_shape_inner_slope":
            slopes = [dict(id="inner_slope", wall=2, low_height_cm=100, full_height_at_cm=100)]
        if variant == "opposing_slopes":
            slopes = [
                dict(id=f"slope_{wall}", wall=wall, low_height_cm=100, full_height_at_cm=120)
                for wall in (1, 3)
            ]
        room = Room.model_validate(
            dict(
                schema_version="1.0",
                id=f"authored_{variant}",
                revision=1,
                name=f"Authored development case: {variant}",
                ceiling_height_cm=250,
                outline=[dict(x_cm=x, y_cm=y) for x, y in outline],
                openings=[door],
                obstacles=obstacles,
                sloped_zones=slopes,
            )
        )
        variant_profile = profile.model_copy(deep=True)
        if variant == "directional_use":
            variant_profile.products["test_chair"].back_clearance_cm = 60
            variant_profile.products["test_wardrobe"].left_clearance_cm = 20
            variant_profile.products["test_wardrobe"].right_clearance_cm = 30
        snapshot = "synthetic:" + sha256(variant_profile.model_dump_json().encode())
        for budget in profile.budgets_cents:
            case_id = f"authored_{variant}_{budget}"
            context = VerificationContext(
                policy=profile.policy.model_copy(deep=True),
                budget_cents=budget,
                catalogue_snapshot=snapshot,
                products={
                    key: value.model_copy(deep=True)
                    for key, value in variant_profile.products.items()
                },
                required_item_ids=["bed", "desk", "chair"],
                access_sides={name: ["front"] for name in ("bed", "desk", "chair", "wardrobe")},
                entrance_id="entry",
            )
            selection = Plan(
                schema_version="1.0",
                id=case_id,
                room_id=room.id,
                room_revision=1,
                catalogue_snapshot=snapshot,
                budget_cents=budget,
                preferences=[
                    Preference(type="against_wall", item="bed", weight=2),
                    Preference(type="near", item="chair", target="desk", weight=2),
                ],
                items=[
                    CatalogueItem(
                        id=name,
                        source="catalogue",
                        product_id="test_" + name,
                        snapshot=variant_profile.products["test_" + name].model_copy(deep=True),
                        role="optional" if name == "wardrobe" else "must_have",
                        priority=priority,
                    )
                    for priority, name in enumerate(("bed", "desk", "chair", "wardrobe"), 1)
                ],
            )
            if variant.startswith("corridor_"):
                # Pin a required target across the divider, so staying near the entry
                # cannot evade the complete-route requirement.
                pin = ItemPlacement(item="chair", x_cm=500, y_cm=300, rotation=0)
                selection.items[2].pinned = True
                selection.placements = [pin.model_copy()]
                context.pinned_placements = [pin.model_copy()]
                context.pinned_product_ids = {"chair": "test_chair"}
            cases.append(
                BenchmarkCase(
                    case_id,
                    room.id,
                    variant,
                    room.model_copy(deep=True),
                    selection,
                    context,
                    limits.model_copy(deep=True),
                )
            )
    return cases


def summarize_stress(results: list[CaseResult]) -> dict[str, object]:
    """Separate deliberately blocked requests from ordinary capability cases."""
    summary = summarize(results)
    capable = [r for r in results if r.variant not in BLOCKED_VARIANTS]
    blocked = [r for r in results if r.variant in BLOCKED_VARIANTS]
    summary.update(
        scope="authored_adversarial_engine_development_only",
        expected_withheld_requests=len(blocked),
        unsafe_releases_in_blocked_cases=sum(r.released for r in blocked),
        expected_verified_requests=len(capable),
        verified_capability_cases=sum(r.released and r.recheck_passed for r in capable),
        per_variant={
            variant: summarize([r for r in results if r.variant == variant])
            for variant in sorted({r.variant for r in results})
        },
    )
    summary["limitations"].extend(
        [
            "Eight authored rooms, not additional measured or dataset-derived rooms.",
            "The 59 cm entrance/divider gaps cannot pass the explicit 60 cm policy.",
            "Withholding a plan is a safety observation, not an infeasibility proof.",
            "Roof checks cover furniture/use envelopes, not human standing headroom.",
        ]
    )
    return summary


def _code_hashes() -> dict[str, str]:
    paths = [
        Path(__file__),
        ROOT / "evaluation/benchmark.py",
        ROOT / "evaluation/dataset.py",
        ROOT / "evaluation/prepare_data.py",
        ROOT / "uv.lock",
    ]
    for folder in ("solver/src", "schema/roomcraft_schema"):
        paths.extend((ROOT / folder).rglob("*.py"))
    return {path.relative_to(ROOT).as_posix(): sha256(path.read_bytes()) for path in sorted(paths)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--time-limit", type=float, default=3.0)
    parser.add_argument("--max-candidates", type=int, default=40)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    raw = PROFILE.read_bytes()
    profile = SyntheticProfile.model_validate_json(raw)
    limits = SolveLimits(time_limit_s=args.time_limit, max_candidates=args.max_candidates)
    cases = build_cases(profile, limits)
    before = _code_hashes()
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    output = args.output or ROOT / "artifacts/evaluation" / ("adversarial-dev-" + stamp)
    if output.exists() or any(p.is_symlink() for p in (output, *output.parents)):
        parser.error("output must be a new nonsymlink directory")
    resolved = output.resolve()
    if (
        resolved.is_relative_to(ROOT)
        and subprocess.run(
            ["git", "check-ignore", "-q", str(resolved)], cwd=ROOT, check=False
        ).returncode
    ):
        parser.error("generated repository output must be ignored")
    output.mkdir(parents=True)
    write_immutable(output / "profile.json", raw.decode("utf-8"))
    results, input_mutations = [], []
    with (output / "requests.jsonl").open("x", encoding="utf-8", newline="\n") as handle:
        for case in cases:
            original_hash = case.input_hash()
            write_immutable(
                output / "inputs" / (case.id + ".json"),
                json.dumps(
                    dict(
                        case_id=case.id,
                        source_group=case.source_group,
                        variant=case.variant,
                        expected_release=case.variant not in BLOCKED_VARIANTS,
                        input_hash=case.input_hash(),
                        room=case.room.model_dump(mode="json"),
                        selection=case.selection.model_dump(mode="json"),
                        context=case.context.model_dump(mode="json"),
                        limits=case.limits.model_dump(mode="json"),
                    ),
                    indent=2,
                )
                + "\n",
            )
            result = evaluate_case(case)
            if case.input_hash() != original_hash or result.input_hash != original_hash:
                input_mutations.append(case.id)
            results.append(result)
            handle.write(result.model_dump_json() + "\n")
            handle.flush()
            print(f"{case.id}: {result.outcome}", flush=True)
    after = _code_hashes()
    summary = summarize_stress(results)
    summary["code_unchanged_during_run"] = before == after
    summary["input_mutations"] = input_mutations
    summary["positive_results_usable"] = before == after and not input_mutations
    write_immutable(output / "summary.json", json.dumps(summary, indent=2) + "\n")
    manifest = dict(
        version="authored-adversarial-dev-1",
        started_at=stamp,
        python=platform.python_version(),
        ortools=version("ortools"),
        pydantic=version("pydantic"),
        code_before=before,
        code_after=after,
        profile_sha256=sha256(raw),
        files={
            p.relative_to(output).as_posix(): sha256(p.read_bytes())
            for p in sorted(output.rglob("*"))
            if p.is_file()
        },
    )
    write_immutable(output / "manifest.json", json.dumps(manifest, indent=2) + "\n")
    print(json.dumps({"output": str(output), "summary": summary}, indent=2))
    return int(
        before != after
        or bool(input_mutations)
        or summary["release_gate_failures"]
        or summary["unsafe_releases_in_blocked_cases"]
        or summary["verified_capability_cases"] != summary["expected_verified_requests"]
        or any(r.error_type or r.outcome == "invalid_input" for r in results)
    )


if __name__ == "__main__":
    raise SystemExit(main())
