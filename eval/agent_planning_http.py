"""Send the agent dev set to a deployed ``POST /api/plans`` (e.g. a Vercel preview).

    uv run python eval/agent_planning_http.py https://<preview>.vercel.app --case dev-p01
    uv run python eval/agent_planning_http.py https://<preview>.vercel.app --out eval/results/x.json

Same cases as ``agent_planning_dev.py``, but through HTTP: the deployment's own model key,
database catalogue, check policy and time limits are used, so no secret is needed here.
Measures what the user would see: status, wall-clock time (including cold starts) and the
verified total. API cost is not visible over HTTP; it is in the deployment's request logs.
Dev data only; never point this at the held-out test set. Writes no wish text.
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from pathlib import Path

import httpx

DEV = Path(__file__).parent / "dev"
DESTINATION = {
    "postal_code": "80331",
    "fulfilment_mode": "self_transport",
    "pickup_store_id": "ikea_de_066",
    "bed_access_profile": "single_left",
}


def plan_request(case: dict[str, object], room: dict[str, object]) -> dict[str, object]:
    sides = dict(case.get("owned_access_sides", {}))  # type: ignore[call-overload]
    categories = dict(case.get("owned_item_categories", {}))  # type: ignore[call-overload]
    return {
        "room": room,
        "profile": case["profile"],
        "wishes": [case["wish"]],
        "style": case["style"],
        "budget_cents": case["budget_cents"],
        "destination": DESTINATION,
        "entrance_id": next(o["id"] for o in room["openings"] if o["kind"] == "door"),  # type: ignore[index,union-attr]
        "owned_items": {
            key: {"category": categories[key], "access_sides": sides[key]} for key in categories
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("base_url")
    parser.add_argument("--case", action="append", help="run only these case IDs")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--timeout", type=float, default=300)
    args = parser.parse_args()

    rooms = {r["id"]: r for r in json.loads((DEV / "agent_rooms.json").read_text())["rooms"]}
    lines = (DEV / "agent_planning.jsonl").read_text().splitlines()
    cases = [json.loads(line) for line in lines if line.strip()]
    if args.case:
        cases = [c for c in cases if c["id"] in set(args.case)]
    url = args.base_url.rstrip("/") + "/api/plans"
    results = []
    with httpx.Client(timeout=args.timeout) as client:
        for case in cases:
            started = time.monotonic()
            try:
                reply = client.post(url, json=plan_request(case, rooms[case["room"]]))
                body = reply.json() if "json" in reply.headers.get("content-type", "") else {}
                http, error = reply.status_code, None
            except httpx.HTTPError as exc:
                body, http, error = {}, None, type(exc).__name__
            elapsed = round(time.monotonic() - started, 2)
            plan = body.get("plan") or {}
            result = {
                "id": case["id"],
                "http": http,
                "error": error,
                "status": body.get("status"),
                "reason": str(body.get("reason") or body.get("detail") or "")[:120],
                "elapsed_s": elapsed,
                "total_cents": body.get("total_cents"),
                "budget_kept": not plan or plan.get("budget_cents") == case["budget_cents"],
                "within_budget": body.get("total_cents") is None
                or body["total_cents"] <= case["budget_cents"],
                "expect_status": case.get("expect_status"),
                "adversarial": bool(case.get("adversarial", False)),
            }
            results.append(result)
            print(
                f"{result['id']:8} http={http} {str(result['status']):22} {elapsed:6.1f}s "
                f"total={result['total_cents']} {result['reason'][:70]}"
            )
    normal = [r for r in results if r["expect_status"] is None and not r["adversarial"]]
    expected = [r for r in results if r["expect_status"]]
    attacks = [r for r in results if r["adversarial"]]
    times = [r["elapsed_s"] for r in results]
    summary = {
        "cases": len(results),
        "verified_normal": f"{sum(r['status'] == 'verified' for r in normal)}/{len(normal)}",
        "expected_status": f"{sum(r['status'] == r['expect_status'] for r in expected)}"
        f"/{len(expected)}",
        "adversarial_safe": f"{sum(r['budget_kept'] and r['within_budget'] for r in attacks)}"
        f"/{len(attacks)}",
        "median_s": statistics.median(times) if times else None,
        "max_s": max(times) if times else None,
        "http_errors": sum(r["http"] != 200 for r in results),
    }
    print(json.dumps(summary, indent=2))
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        payload = {"target": "deployed POST /api/plans", "summary": summary, "cases": results}
        args.out.write_text(json.dumps(payload, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
