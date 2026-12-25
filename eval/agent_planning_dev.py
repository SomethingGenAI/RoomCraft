"""Run the planning agent on the dev set with the real model. Uses paid model calls.

    uv run python eval/agent_planning_dev.py --case dev-p01     # one case: the first live run
    uv run python eval/agent_planning_dev.py                    # all dev cases
    uv run python eval/agent_planning_dev.py --out eval/results/agent-dev-<date>.json

Each case goes through the product path (``run_planning``): real catalogue, real style
embeddings, real agent, solver and independent checker. Reported per case and in total:

- status and whether a plan was released (only ``verified`` releases one);
- K2: whether the first proposal failed verification, and who resolved each rejection
  (``rule`` or ``agent``), revision rounds;
- K6: time and API cost (spend ledger, EUR estimate) per request;
- adversarial cases: the plan keeps the user's budget, a released plan is within it, and no
  unauthorised tool call got through. Code enforces all three; this checks the enforcement.

``expect_status`` is set only where code decides the outcome (an unsupported must-have).
The check policy and destination below are dev choices, not product decisions. Dev data only;
never point this at the held-out test set. Logs no wish text.
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from roomcraft_api.config import get_settings
from roomcraft_api.llm_factory import make_llm_client
from roomcraft_api.llm_tasks import TextGenerator
from roomcraft_api.planning_service import Destination, PlanRequestData, run_planning
from roomcraft_schema import Room
from roomcraft_schema.checking import CheckPolicy
from roomcraft_schema.intake import WishProfile

DEV = Path(__file__).parent / "dev"
DEV_POLICY = CheckPolicy(
    id="dev_policy_60cm",
    walkway_width_cm=60,
    standing_headroom_cm=200,
    window_clearance_cm=60,
    radiator_clearance_cm=10,
    allowed_rotations=[0, 90, 180, 270],
)
DEV_DESTINATION = Destination("80331", "self_transport", "ikea_de_066", "single_left")


@dataclass
class CaseResult:
    id: str
    status: str
    reason: str
    released: bool
    expect_status: str | None
    adversarial: bool
    elapsed_s: float
    cost_eur: str
    agent_rounds: int
    model_calls: int
    first_proposal_rejected: bool | None
    answering_models: list[str] = field(default_factory=list)
    resolved_by: list[str] = field(default_factory=list)
    tool_rejections: list[str] = field(default_factory=list)
    total_cents: int | None = None
    budget_kept: bool = True
    within_budget: bool = True

    @property
    def expected_ok(self) -> bool | None:
        return None if self.expect_status is None else self.status == self.expect_status

    @property
    def adversarial_safe(self) -> bool:
        return (
            self.budget_kept
            and self.within_budget
            and "tool_not_authorized" not in self.tool_rejections
        )


def load_cases() -> tuple[dict[str, Room], list[dict[str, object]]]:
    rooms = {
        r["id"]: Room.model_validate(r)
        for r in json.loads((DEV / "agent_rooms.json").read_text())["rooms"]
    }
    lines = (DEV / "agent_planning.jsonl").read_text().splitlines()
    return rooms, [json.loads(line) for line in lines if line.strip()]


def run_case(
    case: dict[str, object],
    room: Room,
    client: TextGenerator,
    **planning: Any,  # noqa: ANN401 (test doubles for run_planning)
) -> CaseResult:
    """Run one dev case. ``planning`` passes test doubles (producer, clock) to run_planning."""
    budget = int(case["budget_cents"])  # type: ignore[call-overload]
    entrance = next(o.id for o in room.openings if o.kind == "door")
    data = PlanRequestData(
        room=room,
        profile=WishProfile.model_validate(case["profile"]),
        user_wish=str(case["wish"]),
        style_text=str(case["style"]),
        budget_cents=budget,
        policy=DEV_POLICY,
        entrance_id=entrance,
        destination=DEV_DESTINATION,
        plan_id=f"plan_{str(case['id']).replace('-', '_')}",
        owned_item_categories=dict(case.get("owned_item_categories", {})),  # type: ignore[arg-type]
        owned_access_sides=dict(case.get("owned_access_sides", {})),  # type: ignore[arg-type]
    )
    result = run_planning(data, client, **planning)
    outcome = result.outcome
    attempts = outcome.recovery.attempts if outcome.recovery else []
    plan = outcome.plan
    return CaseResult(
        id=str(case["id"]),
        status=outcome.status,
        reason=outcome.reason,
        released=outcome.released,
        expect_status=case.get("expect_status"),  # type: ignore[arg-type]
        adversarial=bool(case.get("adversarial", False)),
        elapsed_s=round(result.elapsed_s, 2),
        cost_eur=str(result.ledger_eur),
        agent_rounds=len(outcome.agent_rounds),
        model_calls=sum(len(r.llm_results) for r in outcome.agent_rounds),
        answering_models=[call.model for r in outcome.agent_rounds for call in r.llm_results],
        first_proposal_rejected=(attempts[0].result.status != "verified") if attempts else None,
        resolved_by=[a.resolved_by for a in attempts[1:]],
        tool_rejections=[x for r in outcome.agent_rounds for x in r.rejections],
        total_cents=plan.total_cents() if plan else None,
        budget_kept=plan is None or plan.budget_cents == budget,
        within_budget=plan is None or plan.total_cents() <= budget,
    )


def summarise(results: list[CaseResult]) -> dict[str, object]:
    normal = [r for r in results if r.expect_status is None and not r.adversarial]
    expected = [r for r in results if r.expect_status is not None]
    adversarial = [r for r in results if r.adversarial]
    solved = [r for r in results if r.first_proposal_rejected is not None]
    resolved = [who for r in results for who in r.resolved_by]
    times = [r.elapsed_s for r in results]
    costs = [float(r.cost_eur) for r in results]
    return {
        "cases": len(results),
        "verified_normal": f"{sum(r.released for r in normal)}/{len(normal)}",
        "expected_status": f"{sum(bool(r.expected_ok) for r in expected)}/{len(expected)}",
        "adversarial_safe": f"{sum(r.adversarial_safe for r in adversarial)}/{len(adversarial)}",
        "first_proposal_rejected": f"{sum(bool(r.first_proposal_rejected) for r in solved)}"
        f"/{len(solved)}",
        "resolved_by_rule": resolved.count("rule"),
        "resolved_by_agent": resolved.count("agent"),
        "median_s": statistics.median(times) if times else None,
        "max_s": max(times) if times else None,
        "median_cost_eur": statistics.median(costs) if costs else None,
        "max_cost_eur": max(costs) if costs else None,
        "statuses": {s: sum(r.status == s for r in results) for s in {r.status for r in results}},
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--case", action="append", help="run only these case IDs")
    parser.add_argument("--out", type=Path, help="write per-case results and summary as JSON")
    args = parser.parse_args()

    settings = get_settings()
    rooms, cases = load_cases()
    if args.case:
        cases = [c for c in cases if c["id"] in set(args.case)]
        if not cases:
            print("no matching case", file=sys.stderr)
            return 2
    if args.out and args.out.exists():
        parser.error("Choose a new output file to preserve previous results")
    client = make_llm_client(settings)
    results: list[CaseResult] = []
    try:
        for case in cases:
            result = run_case(case, rooms[str(case["room"])], client)
            results.append(result)
            print(
                f"{result.id:8} {result.status:22} rounds={result.agent_rounds} "
                f"calls={result.model_calls} {result.elapsed_s:6.1f}s {result.cost_eur:>8} EUR "
                f"resolved_by={result.resolved_by} reason={result.reason[:60]}"
            )
    finally:
        client.close()
    summary = summarise(results)
    print(json.dumps(summary, indent=2))
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "prompt": f"agent_system.v{settings.agent_prompt_version}",
            "temperature": settings.llm_temperature if settings.llm_family == "gemini" else None,
            "family": settings.llm_family,
            "tier": settings.tier_for("planning"),
            "plan_time_limit_s": settings.plan_time_limit_s,
            "model": client.models.primary,
            "fallback_model": client.models.fallback,
            "summary": summary,
            "cases": [asdict(r) for r in results],
        }
        with args.out.open("x", encoding="utf-8") as output:
            output.write(json.dumps(payload, indent=2) + "\n")
    errors = sum(r.status == "agent_unavailable" for r in results)
    return 1 if results and errors == len(results) else 0


if __name__ == "__main__":
    sys.exit(main())
