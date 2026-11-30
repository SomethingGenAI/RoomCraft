# Planning engine

Independent verification, CP-SAT placement, weighted preferences and bounded rule-first
recovery are implemented as an in-process library. Catalogue evidence validation and exact
order quotation are implemented too; see [catalogue status](../data/catalogue/README.md).
Catalogue persistence and local refresh are implemented and tested. Production product/policy
review, the real substitution adapter and application integration remain outstanding.
The shared Pydantic schema remains the single room/plan contract for A and B.

## Simple diagonal rooms

Triangles, trapezoids and simple concave diagonal outlines use the shared integer-cm
room polygon. Furniture keeps its four axis-aligned facings. The orthogonal solver path
is unchanged. In diagonal rooms CP-SAT uses exact centre-in-triangle membership plus
boundary-segment separation for complete rectangular containment. The independent checker
instead uses raw edges, separating axes and rational ray intersections; it imports no
solver triangulation or predicates.

Door/window reservations follow their actual wall direction, with physical offsets and
widths along the wall. Exact radical comparisons/integer thresholds handle irrational
wall lengths; enclosing boxes never substitute for the reservation in fit acceptance.
Diagonal opening violations omit a penetration distance because no axis-aligned measure
was established. Doorway entry projects the entire walking square along the opening and
checks its continuous approach to the wall using exact rational coordinates. The 5 cm
grid and bounding rectangle of each sweep remain conservative. A 60 cm square needs
about 85 cm of opening at a 45-degree wall; this policy is not a human-body simulation.

Roof zones and full-side wall anchors on diagonal walls are not supported. Horizontal
and vertical roof/anchor walls within such a room retain their checks. The legacy spatial-bedroom-v1
advisory is `not_assessed` and its objective is omitted for diagonal rooms; the new
spatial-room-v2 supports them. Generic
`near`/`facing` preferences use rounded opening centres only for ranking. `against_wall`
uses wall bounding-box gaps on diagonal segments, so its score is approximate; it never
establishes fit or an anchoring permission. Existing orthogonal identities are unchanged.
Boundary owners: Nam/Luis (A), Ishani (B); human review remains pending.

## Supported furniture and category limits

See the [furniture support guide](../docs/furniture-support.md) for current catalogue coverage,
floor-standing category candidates and the missing rules handed off to A. It includes
shelving/Regale, storage, bedside tables, seating, lamps, mirrors, rugs and other room items.
The existing rectangular floor model can represent many fixed configurations with complete
reviewed data; it does not establish category-specific ergonomics, electrical access,
elevated/support-surface placement or transforming/stacked furniture behavior. The active
local demo has 80 reviewed selections across 18 categories, including complete floor-lamp
recipes and stationary storage carts. All 80 support self-transport; 78 have checked
home-delivery availability at 80331. Store stock and physical/electrical use remain unverified. Category names
alone neither activate a product nor establish its physical use or installation safety.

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
- `against_wall` minimizes footprint distance to actual finite walls in orthogonal
  rooms, including concave walls. Diagonal segments use the soft bounding-box estimate
  described above.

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

For selection-dependent exact-basket quotations, recovery accepts a separate trusted backend
callback `delivery_resolver(candidate: Plan, remaining_time_s: float) -> DeliveryContext`.
It runs before every solve, including round zero and deterministic removals. The callback gets
a clone; changing it stops the attempt. Only a validated delivery context can be returned,
and existing postcode, fulfilment mode and pickup-store choice cannot change. All geometry,
products, budget, owned
items, required items, pins and access requirements stay in the original verification context.
Invalid/missing quotations, callback errors or late responses become recorded stopped attempts,
with no plan and no substitution retry. Resolver exceptions expose fixed reasons, not their
raw text. Without this callback, the legacy static-context behavior is unchanged.

The callback is code-owned catalogue plumbing, not an agent tool. Its authority must come from
current catalogue validation; the solver cannot authenticate a returned retailer fee. Callback
time consumes the same total deadline; each solve receives only the remaining time/candidates.
The overall recovery elapsed time includes resolution, while each successful solve's elapsed
time retains its existing solver meaning. A synchronous callback must enforce any own I/O
deadline; recovery can reject a late response but cannot interrupt a blocking call. Interface
owners: Nam Tran (A) and Ishani Budhwar (B); their integration review remains pending.

The backend can bind the existing `roomcraft_api.catalogue_quotes.resolve_delivery` to a
validated catalogue snapshot without adding a service or importing API code into the solver:

```python
validation = validate_catalogue(catalogue, postal_code=postal_code, as_of=request_time)


def delivery_for_attempt(candidate: Plan, remaining_time_s: float) -> DeliveryContext:
    return resolve_delivery(candidate, validation)  # Local catalogue arithmetic, no I/O.


result = solve_with_recovery(
    room,
    selection,
    context,
    limits,
    substitute=backend_substitution,
    delivery_resolver=delivery_for_attempt,
)
```

The backend must first ensure the original context's snapshot/products and each slot's access
requirements match its validated catalogue pool. On a verified recovery result, reconstruct
the **final selection's** delivery from the latest catalogue validation and current user/room
state, then run independent `verify_plan` and `report_is_current` against that final context
before release. Reusing the original basket context gives an outdated report identity. A
catalogue change, expired/missing quote or any context mismatch blocks release; a callback or
returned context field is not independent acceptance evidence. The authored integration in
`api/tests/test_recovery_quotes.py` demonstrates reconstruction and stale-context rejection;
production HTTP/B integration remains pending.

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

`roomcraft_solver.explanations.render_verification_explanation(room, plan, context, report)`
independently rechecks and renders code-owned totals/diagnostics for the exact candidate.
`render_solve_explanation(room, context, result)` keeps failure/search statuses distinct and
does not borrow measurements from earlier candidates. These A-private fact panels are not
plan-release authority. [Contract, numeric semantics and offline audit](../evaluation/explanations.md)
describe the boundary; B prose/application integration remains pending.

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

- Footprints and every directional operating rectangle must lie inside the actual simple polygon
  outline, including concave corners. Boundary touching is allowed; positive-area
  overlap is not. Operational clearance can overlap another empty clearance area or
  a keep-free zone, but cannot overlap furniture, anchor envelopes or obstacles.
  Each positive local front/left/back/right clearance creates its own edge-wide strip;
  their diagonal corners are not filled by a single expanded bounding rectangle.
- Inward doors reserve the schema's conservative width-by-width square. Outward doors
  do not reserve an interior square. A window blocks furniture strictly taller than
  its sill in the configured inward strip. Both rules also block applicable operating
  rectangles. This is a conservative correction in independent-0.7.0 and can reject
  arrangements previously accepted when only the closed body avoided the opening.
  The window exemption still applies when assembled height is at or below sill height.
  Radiator margin expands its rectangle for body and operating checks.
- A sloped roof rises linearly from the wall. The check uses the **lowest height over
  the complete footprint**, with exact integer cross-multiplication. For inward
  distance `s` in the sloped strip, height is `low + (ceiling - low) * s / run`.
  Thus roof pitch is represented by measurable rise/run; centre-only height is
  insufficient. Multiple slopes all apply, including two sides of a gabled roof.
  The current schema models slopes along horizontal/vertical walls, including those
  walls inside mixed diagonal rooms. Diagonal-wall slopes and arbitrary roof-plane
  polygons are rejected explicitly.
- Every directional operating clearance needs roof headroom over its **whole rotated rectangle**.
  Without a separate sourced door/drawer operating height, both solver and checker
  conservatively require the full assembled furniture height throughout that rectangle.
  This can reject some low-drawer movements that would physically fit; it prevents a tall
  door from opening into a roof that clears only the closed cabinet. A violation is
  `CLEARANCE_BLOCKED`, with the slope as target and the rounded-up height deficit in cm.
  Additional installed headroom remains confined to the furniture/anchoring envelope. This is a
  conservative volume check, not a simulation of moving parts or human headroom.
- Access uses a square of the specified walkway width on a 5 cm centre grid. Four-way
  movement checks the swept footprint for every edge and the approach from the door
  and to the furniture. A path cannot jump a thin obstacle or cut a corner. Door
  reservations and empty keep-free zones remain walkable. The grid and square are
  conservative: some continuously feasible off-grid paths can be rejected.
- Missing placements or trusted-input mismatches make checks incomplete. An excessive
  grid returns `GRID_LIMIT`, never success or a claim of geometric infeasibility.

Current beta integrations explicitly select a 60 cm walkway and
`CheckPolicy.standing_headroom_cm=200`. Every entrance sweep, continuous grid edge and
final approach needs that height across its complete walking envelope. Each intersecting
roof band applies; the minimum is calculated over the full band/rectangle intersection,
including internal-wall bands that contain none of the rectangle's corners. The checker
uses exact doubled-centimetre rise/run comparisons; the placement model independently
excludes low roof bands for local approaches and standing-use rectangles. Global route
failures remain `NO_WALKWAY` and use the existing bounded candidate-rejection loop.

Nonzero directional use rectangles on the item's required `context.access_sides` also need
200 cm over their whole area (reported as `CLEARANCE_BLOCKED` when too low). A zero-depth
use rectangle still needs an actually reachable standing approach. Furniture bodies can
occupy lower roof areas when their assembled/installed height fits. Non-access mechanical
rectangles retain their existing assembled-height requirements; for example, the current
chair rear pullback is not classified as a standing area when only front access is required.
This simplified rule does not certify sitting/standing ergonomics or actual physical use.

Omitted or `null` standing headroom preserves historical policy behavior and context hashes;
it does not claim a 200 cm check took place. Explicit values change context identity, so old
success reports cannot authorize the new policy. The authored development profile is now
`synthetic_benchmark_v2` with 200 cm; archived evidence remains tied to its original profile.
Boundary owners: Nam/Luis (A), Ishani (B); intake/integration review remains pending.

Source dimensions and validated heuristics are upstream responsibilities. For example,
a door-leaf width or measured drawer travel can define operational clearance; unknown
travel is not zero. A category assumption needs provenance and validation before
solver eligibility. ProductSnapshot and OwnedItem support front_clearance_cm plus
left_clearance_cm, back_clearance_cm and right_clearance_cm. The canonical front remains
unchanged: local side normals rotate by front=0, left=90, back=180 and right=270 degrees
relative to the item's facing. Chair pullback can therefore reserve the back side while
front access, soft facing preferences and headboard semantics retain their actual meaning.
A size heuristic does not establish physical or ergonomic accuracy; catalogue intake
must identify its assumption and review evidence. The engine never invents a clearance.

Catalogue intake now also supports `motion_with_allowance`: an explicit reviewed upper bound
on extension beyond the complete closed assembly plus a separate category-matched fixed
human-use allowance. Exact unit conversion and outward rounding produce the same directional
snapshot fields used by every item. A synthetic example of 58 cm motion plus provisional
60 cm use space reserves 118 cm; real ALEX travel remains unresolved and is not approved. A source-reviewed
zero external extension for retained internal sliding differs from unknown movement.
Product/policy/source changes invalidate review and verification identity. The solver has
no new category-specific predicate and the independent checker shares no compiler/solver
clearance derivation. Both independently enforce the compiled envelope at all four facings,
including wall/obstacle, operating-roof, standing-roof and continuous-route boundaries.
See [source limits and category handoff](../docs/furniture-support.md#reviewed-motion-plus-human-use).

The three added sides default to zero for schema compatibility, not as a claim that an
unknown real product needs no space. Catalogue eligibility and user intake own that
validation. Whole-cm nonnegative integers are enforced; negative, fractional, string and
boolean values fail. New zero-valued sides are omitted from legacy plan/context hashes;
nonzero values bind the exact plan, owned input and trusted catalogue context. Checker
independent-0.7.0 requires fresh verification even for preserved historical input hashes.
Body/anchor and all operating-side volumes are checked independently in solver and checker;
operating volumes may overlap each other or keep-free zones, and remain walkable. They
cannot enter an item's own reserved anchoring gap. Additional installed headroom applies only to
the body/anchoring envelope; operating rectangles use assembled item height and required
access-side rectangles also apply any configured standing height.

## Wall anchoring and installation

Floor-standing anchored furniture has a hard `wall_anchoring` requirement. It is distinct
from the agent's soft `against_wall` preference. Catalogue data supplies the local attachment
side and inclusive minimum/maximum final wall gap. Owned furniture can carry the same
measured requirements. There are no implicit wall-gap defaults. Optional `clearance_above_cm`
records additional permanent installed headroom, including a sourced manufacturer's minimum
ceiling as the excess above assembled height. `None` means no additional installed constraint
recorded, distinct from an evidenced zero; it does not assert that assembly needs no space.
Known numeric limits must remain explicit and enforced.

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
height must cover assembled height plus any explicit installed-headroom requirement. Without
an extra requirement, assembled height still applies across the entire body-to-wall envelope.
Every intersecting roof slope applies, using the lowest height across the envelope rather
than its centre.
`ANCHOR_WALL_UNAVAILABLE` and `INSTALLATION_CLEARANCE_BLOCKED` identify measured failures.
Dragging uses the same mandatory checker and cannot reuse acceptance after confirmations,
requirements or positions change. `independent-0.7.0` invalidates older backend reports,
including reports that predate directional operation or opening-reservation checks.

Geometry does not certify structural wall capacity, anchors/fasteners, hidden services,
drilling permission, temporary assembly/tool workspace, or the moving/tilting/raising sequence
for assembly. Those temporary activities do not reserve permanent floor or ceiling volume.
Suitability is a user confirmation, not a result the solver claims to measure. Elevated
wall-mounted objects and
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

Cases include violating and boundary inputs for each hard constraint, rotated directional
clearances/access, concave rooms, one-cm walkway/budget boundaries, roof edges and opposing
slopes, thin barriers, forged verification, altered catalogue facts, fixed/owned items,
pin substitution, incomplete results and non-mutating drag previews. These are labelled
synthetic regression cases, not physical validation, catalogue evidence or the frozen
test set. Order delivery aggregation is covered by `test_delivery.py` and the conditional,
country-scope and regular-price suites. Real tariffs still need source review; passing these
tests does not approve a retailer rate. Persistent production request logging, category
intake and B application integration remain separate work.
The checker still requires backend-owned eligible snapshots and trusted required item IDs.

## Conditional delivery verification

Catalogue-backed requests use the shared delivery rules and product terms described in
[the catalogue contract](../data/catalogue/README.md#conditional-delivery-quotation).
Quotation handles flat/banded costs, purchase/reference bases, surcharges and packed-goods
limits. The independent checker reconstructs them without importing quotation predicates.
A known delivery-limit violation can enter bounded recovery; missing conditional facts or
unknown band coverage cannot become a free quote or proof of general infeasibility.
Current checker version `independent-0.7.0` requires fresh backend verification.

Country-wide German tariffs require explicit `country_scope="DE"`; listed-postcode tariffs
retain their original restriction. Postcode surcharges apply once per order, after any
base free threshold, while product extras apply per purchased unit. `regular_price_only`
separately requires sourced reference and purchase prices to match. Complete assembly
quantities and package limits remain enforced. A tariff's destination scope supplies no
product stock evidence, and public tariff estimates do not book a delivery.

Explicit self-transport has no retailer delivery orders or fee. Both quotation and independent
checking reconstruct the complete selected product subtotal, including required purchased
components. Context/report identities include mode and optional pickup store; recovery may
reprice a basket but cannot switch those user choices. Store availability stays unconfirmed,
and personal transport/Click & Collect charges are outside this mode. These additions omit
their absent/default fields from legacy identities.

The 60-request development benchmark was rerun after these changes:
58 verified, all 58 independently passed; the same two search-limited requests remain.
Evidence: artifacts/evaluation/dev-20261128T181817434893Z. This regression run overlapped
local unit/build checks; its timings are not used as a performance comparison. It still
uses the synthetic engine profile, so conditional tariffs are exercised by dedicated tests,
not claimed as evaluated on real orders. No held-out test was read or run.

## Optional spatial bedroom profile

The spatial-bedroom-v1 mode is off by default (VerificationContext.feng_shui=None).
It accepts only explicitly designated beds with confirmed local headboard sides and
current product/owned identity, including the catalogue snapshot or room revision.
A replacement product, refreshed snapshot, removed target or missing confirmation is
not_assessed and adds no objective cost. Source provenance and traditions/limits are
recorded in [the research note](../docs/feng-shui.md). Source IDs in reports map to
cho-bed-position-2021 (Anjie Cho's 2021 bed-position article) and
roomcraft-spatial-bedroom-v1 (the following application policy).

All coordinates and projections below use the shared whole-cm axes. The headboard's
outward normal is (rotation + local-side offset) mod 360; offsets are front=0, left=90,
back=180, right=270. The foot normal is the opposite direction. This does not establish
an occupant's position, gaze or ability to see the door.

| Rule | Exact implemented spatial approximation | Weight |
| --- | --- | --- |
| solid_headboard_support | A wall facing the headboard normal must cover the complete headboard edge projection within that single wall segment. Its perpendicular gap must be from 0 to 5 cm inclusive. Any positive overlap with a door/window span disqualifies support, regardless of sill height or swing. Mere endpoint contact is not overlap. | 3 |
| avoid_headboard_window | No window on a wall facing the headboard normal may positively overlap its projected edge when the perpendicular gap is from 0 to 5 cm inclusive. This is separate from hard window/sill clearance. | 2 |
| avoid_foot_door_alignment | Project the complete foot edge forward without widening it. A door on a wall facing the foot normal is aligned if its span has positive projection overlap and the wall is at or beyond the foot edge. This covers every room door, not only the entrance. | 1 |

The 5 cm threshold and 3/2/1 weights are explicit application choices; the sources do
not establish universal tolerances or weights. Each failed applicable rule contributes
200 times its weight to the existing CP-SAT soft objective (200 is 100 cm in the existing
doubled-cm distance cost). These binary costs trade off against existing preferences;
they are not hard constraints or a claim that all layouts will improve. The whole
headboard edge, including its rotated width, is used rather than a nearest corner.
Concave outline wall segments are supported. Door alignment ignores intervening walls,
furniture, eye height and visibility, and only assesses doors on perpendicular-facing
walls; this intentionally limited 2D relation is not line-of-sight analysis.

The existing hard containment, door/roof/operating/installation clearance, walking access,
budget and pin/owned protections are unchanged. In particular, this cultural wall-support
preference grants no installation, anchoring or drilling permission.

Only after the final candidate passes current independent verification does
score_feng_shui produce measured facts and satisfied/unsatisfied/not_assessed results.
The report carries the exact input and context hashes, explicit counts and source IDs.
Missing/dropped targets never count as satisfied. The report's weighted_penalty sums
3/2/1 weights of assessed unsatisfied rules; multiply by 200 for this part of the solver
objective. It excludes generic preference costs and is not a hard verification score.

The grid feasibility fallback clears all soft objectives. A final solution accepted from
that model reports objective_mode=grid_feasibility_without_soft_objective and the explicit
limitation. A later unrestricted solution reports spatial_soft_objective even if a grid
trial was attempted earlier. Accepted drag rechecks use recheck_only and recompute all
rule results for the newly verified layout. A stopped/infeasible solve exposes no spatial
report. No compass, luck/health, occupant visibility, desk command position, mirrors,
overhead beams or balanced bedside furnishing are assessed by this profile.

Synthetic unit cases compare the CP objective and code report, four rotations and
reflections, complete and partial concave wall support, strict opening boundaries,
missing/stale identities, owned revisions, protected poses, budgets/access, changed drag
inputs and final grid-fallback reporting. They are regression evidence, not human ratings,
physical measurements or proof of the proposal's no-loss K1/K2 criterion.

## Role-aware spatial preferences

Optional spatial-room-v2 covers confirmed beds, desks and seating, explicit desk/chair and
table/seating relationships, and a local clear-entry preference for all selected furniture.
Typed role/source confirmations and policy distances live in the shared schema. Diagonal
wall/opening geometry uses exact projections; no rule changes hard fit, access or budget.
V1 remains compatible. See the [rule and policy matrix](../docs/feng-shui.md#role-aware-spatial-room-v2-30-november-2026).

The geometry interpreter in feng_shui_room_geometry.py is shared only by the soft objective
and its final score. The independent hard checker imports none of it. Tests compare actual
measurements and objective values against explicit boundaries, actual on/off solves and
fallback provenance. Entrance direction is not visibility, wall proximity is not anchoring
permission, and lighting/reflection/storage-content facts remain unassessed.
