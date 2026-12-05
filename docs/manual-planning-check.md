# Deterministic manual planning check

Implemented for the required catalogue-to-Furnish integration. Boundary owners:
Nam (A backend/schema), Zishan/Ishani (B planning) and Dennis (frontend). Changed-head human
review remains pending; the [4 December real-Neon browser check](testing/furnish-neon-live-2026-12-04.md)
verified the manual flow, clearance rotations and drag/rejection behavior. No new agent tool
or model loop is added.

POST /api/plans/check accepts ManualPlanRequest and returns the existing PlanResponse:

    {
      "request": { ...existing PlanRequest... },
      "candidate": {
        "id": "manual_draft",
        "room_id": "room_1",
        "room_revision": 1,
        "items": [
          {"id": "item_desk", "source": "catalogue", "product_id": "ikea_59417252",
           "priority": 1, "pinned": false}
        ],
        "placements": [
          {"item": "item_desk", "x_cm": 220, "y_cm": 135, "rotation": 0}
        ]
      }
    }

The ID-only candidate is ManualPlanDraft. Initial catalogue cards do not need ProductSnapshot,
clearance, price, delivery or verification fields. Owned pieces use the existing OwnedRef shape
with item ID equal to their measured room owned-item ID. At most 50 items/positions are accepted;
lengths are whole centimetres and rotation is 0, 90, 180 or 270 degrees. Include every retained
owned piece, including its position; missing positions never trigger automatic rearrangement.

An existing full Plan is also accepted as candidate, preserving the proposed wrapper and
verified-plan edit compatibility. Clear candidate.delivery and candidate.verification after a
selection/price edit: stale internal totals can otherwise fail structural Pydantic parsing before
the server can rebuild facts. Full-plan snapshots, budget, delivery, roles and verification
have no acceptance authority. Never manufacture placeholder snapshots for initial drafts.

The candidate must name the current request room/revision. For an initial manual draft omit
request.previous. For edits, use request.previous for declared pins; rebind an explicitly edited
room context or omit previous when starting a new draft. Previous positions are user input,
not proof of acceptance. Declared previous pins preserve product ID, position and rotation;
removal, movement or a colour SKU swap requires explicit unpinning. New candidate pinned flags
are explicit new user pins. To unpin, remove the previous pin ID and clear the candidate flag.

The backend loads the current database catalogue bundle, validates it at the current time and
requested destination/fulfilment, reconstructs all selected snapshots, required assemblies,
owned retention, hard must-have category requirements and actual user pins, then rebuilds
whole-basket delivery. Unknown/ineligible products and unmet/protected input requirements
block release. Exact SKU identity governs colour swaps and the shopping list.

Manual geometry uses the existing independent checker, also used by the checker's
preview_placement path. Every position remains exact: there is no placement search, model,
embedding, substitute, optional-item removal or temporary all-item pin context. A successful
candidate gets fresh verification under the actual user-pin context and a final current-report/
can_show_plan gate. This keeps this user-geometry operation distinct from the existing agent
proposal → solver → independent verification loop, which remains intact.

Only status=verified carries a plan, shopping totals and verified_against measurements.
Failed complete checks use the existing code-written measured explanation facts; incomplete
checks release no plan or numeric acceptance facts. Rendering and source-photo rights remain
separate from geometry acceptance. Model credentials and API cost settings are unnecessary
for /check. The operation logs zero API cost and request timing and never persists a plan.

Offline regressions cover valid drafts, wall/budget/clearance/walkway/roof boundaries, forged
facts and stale passed verification, unknown/real colour SKUs, protected pins/owned pieces,
missing positions, grid-incomplete checking and current basket delivery despite claimed free
delivery. These synthetic cases establish backend checks, not real-user or browser acceptance.

Historical implementation validation: full Python 2,359 passed, 42 PostgreSQL skipped; final 27 manual regressions
passed (one delivery case added after full collection). Combined route/boundary/schema checks
57 passed. Node22 build/lint and 174 unchanged web tests passed. Shared schema regeneration/
freshness, Ruff, formatting, settings JSON and whitespace checks passed. No paid/provider
call, database mutation, UI source change, external write or held-out evaluation was performed.
