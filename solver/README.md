# Planning engine

Independent verification, CP-SAT placement, weighted preferences and bounded rule-first
recovery are implemented as an in-process library. Catalogue evidence validation and exact
order quotation are implemented too; see [catalogue status](../data/catalogue/README.md).
Production product/policy review, persistence, the real substitution adapter and application
integration remain outstanding.
This work is based on the unmerged shared-schema PR #2, not a replacement for it.

## Library interface

Call `roomcraft_solver.placement.solve_layout(room, selection, context, limits)` for one
selection or `roomcraft_solver.recovery.solve_with_recovery(...)` for bounded recovery.
Both consume the shared Pydantic models; `SolveLimits` requires explicit time and candidate
limits. The solver ignores proposal coordinates/verification and restores original pins
and fixed owned positions from trusted state. All accepted placements have passed the
independent checker. Failed outcomes contain no displayable plan.

Statuses distinguish `verified`, proven `infeasible` under the configured policy,
`timeout`, `search_limit`, `invalid_input` and internal `error`. A timeout or failed
independent check never becomes a success or an infeasibility claim. `SolveResult.report`
is the last actual checker report; before a candidate exists it may be incomplete and
contain unplaced items. The solver reason describes its separate feasibility conclusion.
`first_candidate_rejection`, `rejected_candidates` and `candidate_rejection_codes` retain
completed candidate failures even when a later placement succeeds. They contain no rejected
layout. Prechecks (such as over-budget selections with no placements) remain in `report`.

CP-SAT constructs its own room-complement tiles, rotated rectangles, clearance regions,
opening/obstacle exclusions and height-dependent roof strips. It also requires a local
approach square on every access side. This is necessary but insufficient for connectivity:
every candidate still goes through the independent walkway check. Failed walkway assignments
are excluded and re-solved within the shared time/candidate limits. Geometry disagreements
with the independent checker stop as errors. No checker geometry is reused by the solver.

Preference weights (1–5) multiply penalties expressed in twice-centimetres:

- `near` minimizes Manhattan centre distance to the target; `far_from` maximizes it.
- `facing` penalizes a target outside the item's forward 90-degree cone.
- `against_wall` minimizes footprint distance to an actual finite wall segment,
  including concave walls, rather than just the bounding box.

These are soft preferences and cannot override hard constraints. Finding a verified
candidate does not imply optimality when CP-SAT returns a feasible incumbent at its limit.
After a failed walkway candidate, the solver may try a cloned model with movable origins
aligned to the walkway grid and the preference objective removed. This is a bounded
feasibility search: all hard constraints and exact original pins remain. An infeasible
grid trial falls back to unrestricted search; it cannot prove full infeasibility. Every
returned candidate still passes independent verification. `grid_search_attempted` records
this tradeoff; an accepted fallback is not a preference optimum. See the measured
[development benchmark](../evaluation/README.md#benchmark-scope-and-measured-development-result).

Recovery records the initial solve as round zero and allows at most three revisions.
After proven infeasibility, code first drops the lowest-priority eligible optional item
(largest priority number); it removes dangling preferences as well. Required, must-have,
owned and pinned items are protected. If the rule cannot resolve it, an optional backend
substitution adapter receives structured facts and the remaining resources. A subsequent
proposal is revalidated and solved from scratch. Without the adapter, the result explicitly
says `needs_substitution`. It never invents an agent response. The same global time and
candidate limits cover all solver retries/revisions; incomplete search stops recovery.

The synchronous substitution adapter is Subgroup B's integration point, not a new agent
tool. It must implement network timeout/cancellation, configured model access, request/API
cost logging and spend limits. Late responses cannot release plans, but this library cannot
interrupt a synchronous network call. Each attempt records resolver, revision, any removal,
actual solver timing and rejection evidence for K2/K6; persistent request logging remains
an API responsibility. No model/provider or production policy is assumed by the library.

`roomcraft_solver.checker.verify_plan(room, plan, context)` reconstructs the geometry from
the shared models and returns a `CheckReport`. It revalidates structures, ignores any
candidate-supplied verification and does not mutate the plan. A report passes only when
all checks completed with no input mismatches or violations. Pydantic errors represent
malformed input, not a geometric result.

`preview_placement(room, plan, context, proposed)` returns a candidate and its report for
one drag/rotation. The original plan remains unchanged. An invalid drop must leave the
last accepted state in place. User confirmation, replacement modes and unpinning are
separate trusted-input actions; this function cannot relax them. No agent tool is added.

`report_is_current(report, room, plan, context)` binds the report to the exact plan and
room, trusted original requirements and pins, product data, policy and checker version.
It checks identities, not authenticity; accept reports only from backend code. This
function does not replace running the checker, nor does a hash prove geometry is valid.

The existing schema `can_show_plan()` is only a structural/currentness check on its old
verification fields. Application integration must run the independent checker and enforce
its complete, passed, current report before constructing an accepted response. There is
no HTTP route accepting a client-supplied `VerificationContext` or `CheckReport`.

## Trusted input and policy

Application code must build `VerificationContext` from validated catalogue and user state:
the budget, immutable catalogue snapshot, eligible product snapshots, required item IDs,
original pin positions **and product identities**, required access sides, entrance door
and explicit `CheckPolicy`. All required access sides must be reachable. Directions are
local to the item and rotate with it. Missing access information blocks acceptance.

New catalogue snapshots are explicitly order-priced. Pass their validated DeliveryContext;
missing context cannot fall back to zero delivery. The solver discards candidate quotations
and recalculates flat-order/per-item charges and subtotal thresholds after every selection
change. The independent checker computes the total separately and rejects mismatched groups,
destinations or fees. Plan.total_cents() includes order fees and refuses an unquoted order-priced
selection. Existing per-item snapshots are an explicit legacy format, not an import fallback.

For complete assemblies, `purchase_lines` carries the base SKU and all required component
purchases inside one trusted product snapshot. Quotation counts each unit for per-item fees,
reference values, surcharges and package/order limits. The independent budget checker sums
the raw line prices and quantities separately. Geometry uses the reviewed whole assembly
envelope; recovery/pinning operates on that indivisible selection. A partially stripped
purchase list differs from the trusted snapshot and cannot pass. Checker version 0.5.0
also checks original pinned assembly SKU/quantity pairs from `pinned_assemblies`, preventing
component substitutions across catalogue refreshes; changed prices still require fresh checks.
Source compatibility and complete assembly measurements are catalogue-review responsibilities.
See [the recipe contract](../data/catalogue/README.md#complete-furniture-assemblies).

There are no production defaults for walkway width, window depth, radiator margin or
allowed rotations. Tests use explicit synthetic policies, not team-approved physical
measurements. The shared schema uses whole cm, whole euro cents, a top-left domain
origin and x-right/y-down axes; pixels are not used in these calculations.

Current geometric semantics, to review with A+B before application integration:

- Footprints and operational front clearance must lie inside the actual orthogonal
  outline, including concave corners. Boundary touching is allowed; positive-area
  overlap is not. Operational clearance can overlap another empty clearance area or
  a keep-free zone, but cannot overlap furniture or obstacles.
- Inward doors reserve the schema's conservative width-by-width square. Outward doors
  do not reserve an interior square. A window blocks furniture strictly taller than
  its sill in the configured inward strip. Radiator margin expands its rectangle.
- A sloped roof rises linearly from the wall. The check uses the **lowest height over
  the complete footprint**, with exact integer cross-multiplication. For inward
  distance `s` in the sloped strip, height is `low + (ceiling - low) * s / run`.
  Thus roof pitch is represented by measurable rise/run; centre-only height is
  insufficient. Multiple slopes all apply, including two sides of a gabled roof.
  The current schema models wall-aligned slopes, not arbitrary roof-plane polygons.
- Operational front clearance also needs roof headroom over its **whole rotated rectangle**.
  Without a separate sourced door/drawer operating height, both solver and checker
  conservatively require the full assembled furniture height throughout that rectangle.
  This can reject some low-drawer movements that would physically fit; it prevents a tall
  door from opening into a roof that clears only the closed cabinet. A violation is
  `CLEARANCE_BLOCKED`, with the slope as target and the rounded-up height deficit in cm.
  Installation overhead remains confined to the furniture/anchoring envelope. This is a
  conservative volume check, not a simulation of moving parts or human headroom.
- Access uses a square of the specified walkway width on a 5 cm centre grid. Four-way
  movement checks the swept footprint for every edge and the approach from the door
  and to the furniture. A path cannot jump a thin obstacle or cut a corner. Door
  reservations and empty keep-free zones remain walkable. The grid and square are
  conservative: some continuously feasible off-grid paths can be rejected.
- Missing placements or trusted-input mismatches make checks incomplete. An excessive
  grid returns `GRID_LIMIT`, never success or a claim of geometric infeasibility.

Source dimensions and validated heuristics are upstream responsibilities. For example,
a door-leaf width or measured drawer travel can define operational clearance; unknown
travel is not zero. A category assumption needs provenance and validation before
solver eligibility. The current product schema supplies front clearance only; metadata
requiring unsupported side/back operational clearance must not be treated as covered.

## Wall anchoring and installation

Floor-standing anchored furniture has a hard `wall_anchoring` requirement. It is distinct
from the agent's soft `against_wall` preference. Catalogue data supplies the local attachment
side, inclusive minimum/maximum gap and additional overhead space. Owned furniture can carry
the same measured requirements. There are no implicit gap/headroom defaults.

The room carries `wall_anchor_permissions`: user-confirmed permitted and suitable spans for
one exact product or owned item. Both confirmations are required. A missing confirmation is
`MISSING_ANCHOR_PERMISSION` / `invalid_input`, not proof that the furniture cannot fit. These
fields belong to trusted room intake; no agent tool gains permission to invent them. B must
collect confirmation for the relevant furniture/fixings and clear it if that input changes.

Both CP-SAT and the independent checker require the attachment side to face the correct wall,
its entire projected side to fit within one confirmed span, and its gap to satisfy both limits.
Any overlapping window or door projection blocks anchoring, even below a sill or beside an
outward-swinging door. This full-side rule is conservative: isolated attachment points above
openings are not represented. Four facings and concave/internal walls are supported.

The full rectangle from that side to the wall is reserved together with the footprint. It
must stay inside the room and cannot overlap furniture, obstacles, operating clearances or
keep-free zones; walkway search cannot pass through it. Across this full envelope, ceiling
height must cover assembled height plus the specified overhead. Every intersecting roof slope
applies, using the lowest height across the envelope rather than its centre.
`ANCHOR_WALL_UNAVAILABLE` and `INSTALLATION_CLEARANCE_BLOCKED` identify measured failures.
Dragging uses the same mandatory checker and cannot reuse acceptance after confirmations,
requirements or positions change. `independent-0.6.0` invalidates older backend reports,
including reports that predate the operational roof-clearance check.

Geometry does not certify structural wall capacity, anchors/fasteners, hidden services,
drilling permission, or the moving/tilting sequence for assembly. Suitability is a user
confirmation, not a result the solver claims to measure. Elevated wall-mounted objects and
multiple attachment sides are not modelled. No numeric requirement or real product approval
was inferred from a vague retailer warning. A+B boundary review (Nam/Luis and Ishani), real
source completion, physical checks and the real intake/drag UI integration remain pending.

## Independent evidence

The checker imports schema types but no OR-Tools, solver predicates or solver preprocessing.
`checker_walkway.py` and `checker_installation.py` belong to the checker; solver code must not reuse their geometric
helpers when building constraints. Structural schema validation may invoke schema helpers,
but the checker independently recalculates containment and every geometric test.

Run from the repository root:

```bash
uv run pytest solver/tests/test_checker.py
uv run pytest solver/tests/test_placement.py solver/tests/test_recovery.py
uv run pytest
uv run ruff check
uv run ruff format --check
```

Cases include violating and boundary inputs for each hard constraint, rotated front
clearances/access, concave rooms, one-cm walkway/budget boundaries, roof edges and opposing
slopes, thin barriers, forged verification, altered catalogue facts, fixed/owned items,
pin substitution, incomplete results and non-mutating drag previews. These are labelled
synthetic regression cases, not physical validation, catalogue evidence or the frozen
test set. Order delivery aggregation is covered by test_delivery.py; approved real tariffs,
required-category matching, persistent request logging and browser integration remain work.
The checker still requires backend-owned eligible snapshots and trusted required item IDs.

## Conditional delivery verification

Catalogue-backed requests use the shared delivery rules and product terms described in
[the catalogue contract](../data/catalogue/README.md#conditional-delivery-quotation).
Quotation handles flat/banded costs, purchase/reference bases, surcharges and packed-goods
limits. The independent checker reconstructs them without importing quotation predicates.
A known delivery-limit violation can enter bounded recovery; missing conditional facts or
unknown band coverage cannot become a free quote or proof of general infeasibility.
Checker version independent-0.3.0 requires fresh verification after this contract change.

The 60-request development benchmark was rerun after these changes:
58 verified, all 58 independently passed; the same two search-limited requests remain.
Evidence: artifacts/evaluation/dev-20261128T181817434893Z. This regression run overlapped
local unit/build checks; its timings are not used as a performance comparison. It still
uses the synthetic engine profile, so conditional tariffs are exercised by dedicated tests,
not claimed as evaluated on real orders. No held-out test was read or run.
