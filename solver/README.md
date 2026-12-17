# Planning engine

CP-SAT placement, an independent geometry/access/budget checker and bounded protected-item
recovery run as in-process Python libraries. [Catalogue validation and immutable
storage](../data/catalogue/README.md) now provide trusted source snapshots. Production planning
HTTP routes, a model adapter and evaluation runners remain separate work. The shared
Pydantic schema is the single contract for subgroup A and B.

## Backend integration

1. Validate room/user input and resolve selection IDs against an approved catalogue snapshot.
   Assemble `VerificationContext` in code, including budget, access sides, entrance, policy,
   original pins and required items. Candidate-provided facts do not grant authority.
2. Call `roomcraft_solver.placement.solve_layout(room, selection, context, limits)`. Code
   decides placement and verifies each candidate. Only `status=verified` contains a plan.
3. Require a complete, passed report and
   `roomcraft_solver.checker.report_is_current(report, room, plan, context)` before release.
   Identity checks alone do not mean the report passed. The plan's structural `can_show_plan`
   gate is an additional consumer check.
4. After a drag/rotation, call `checker.preview_placement` or `checker.verify_plan` with the
   unchanged trusted context. A failed preview does not mutate the accepted plan. Keep pins
   across re-solves; room/budget changes require fresh verification, not dropping pin state.
5. Use `roomcraft_solver.explanations.render_verification_explanation` for code-bound numeric
   facts. Model prose cannot change fit, prices, measurements or acceptance.

`SolveLimits` supplies a positive time budget, candidate cap, deterministic seed and worker
count. `infeasible` means proved infeasible under the model; `timeout`, `search_limit`,
`invalid_input` and `error` are separate outcomes. None releases a partial plan. The time
budget includes preprocessing and checks; a checker call is synchronous and its grid size
is separately bounded by policy. Rejection counts/codes and first rejection are returned.

`SolveResult.conflicts` contains proven facts about the selection or its fixed placements.
For example, a fixed cabinet penetrating the door reservation by 12 cm returns
`DOOR_SWING_BLOCKED`, its item/door IDs and `amount_cm=12`, without a search. Budget
overruns, excessive dimensions and an entrance with insufficient width/headroom also
have measured facts. Recovery passes these through `feedback.violations`. B can explain
them using code-bound numbers and offer changes; it cannot move protected items itself.

The entrance precheck maximises a conservative height bound across continuous threshold
positions. It ignores obstacles and partially covering roof bands, so it may leave a
failure for the full checker, but cannot reject a usable high side merely because the
other side is low. Diagonal entrances use the full checker. Roof shortfalls are rounded
up to whole centimetres, matching the checker; that value is not an exact measured ceiling
height. Fixed collisions refer to the saved position. A generic globally infeasible result
may have no measured cause; an arbitrary rejected trial or timeout cannot invent one.
In particular, generic packing/access failures for unpinned items do not yet have
quantified explanations. The 300 × 250 cm item in the synthetic 300 × 300 cm room
returns infeasible without conflict amounts. This limit is recorded for team review in
[decisions](../docs/decisions.md); proposal §5 / K2 explanation coverage remains partial.

`roomcraft_solver.recovery.solve_with_recovery` first removes the lowest-priority eligible
optional item, then requests a substitution through the caller's validated adapter if needed.
It preserves must-have, owned and pinned items and their purchase identities, never raises
budget, and stops after three revision rounds. The optional delivery resolver must re-price
each exact revised basket; it cannot change fulfilment mode, chosen store or destination.
This hook is backend code, not a new agent tool.
Without a round schedule, the initial solve keeps its candidate allowance and revisions
share unused total candidates and the request deadline. With the optional
`SolveLimits.recovery_round_candidates`, each revision has its own candidate cap and each
solve receives a share of remaining time; substitution gets half the unused time to leave
work for a new solve. The application defaults to 200 initial attempts, then 200/300/300
within one 1,000-attempt ceiling. See [the allocation and B handoff](../docs/recovery-round-budgets.md).
Complete request exhaustion stops before removal or substitution. Without an adapter,
up to three eligible optional items may be removed, one per revision. An unresolved result
after one removal can reach the substitution adapter while resources remain; its feedback
explicitly says feasibility is unknown. Returning no substitute stops rather than claiming
proven infeasibility.

Re-solving currently places unpinned items from scratch. A previous-position soft penalty
is a separate K3 follow-up in decisions; movement stability is not implemented here.

## Geometry and independent checks

Lengths use whole centimetres; money uses integer EUR cents. Room coordinates have origin at
the bounding minimum, x right and y down. Furniture remains rectangular and axis-aligned;
0/90/180/270 degrees describe its front. The solver and independent checker separately enforce:

- Complete footprint inside a simple polygon, body separation, fixed owned/pinned positions,
  explicit keep-free zones, obstacles and door/window reservations.
- Four directional operation/use rectangles, room ceiling, sloped roofs and optional standing
  headroom across required use and walking envelopes. Positive side clearances rotate with
  the item; an absent retailer fact cannot be treated as a validated zero by intake.
- Quantified permanent wall-anchor gaps and a valid ordinary supported wall section.
  The follow-up assumes suitable fixing; legacy permission fields are accepted without
  being required. This backend policy still needs merge/deployment (PR94).
  Extra installed height is applied when recorded; temporary assembly/tilting space, wall
  strength and choice of physical fixings are outside final-layout verification.
- Continuous access from the selected entrance to every declared access side. The policy
  sets walking width and a 5 cm search grid; the whole moving square and sweeps are checked.
  Grid exhaustion is unknown, not a valid plan or proof of infeasibility.
- Complete purchase and delivery totals reconstructed from trusted facts, including package
  limits, applicable ordinary-price rules and postcode surcharges. Exact basket quotes fail
  after a SKU, quantity or unit-price change. Explicit self-transport carries goods cost and
  no retailer shipping fee; it establishes neither store stock nor personal transport cost.

The checker uses raw inputs and schema, not solver predicates or triangulation. Diagonal-room
placement uses triangle/segment constraints; checking uses independent edge/rational geometry.
Doors/windows follow the actual wall direction. Diagonal-wall sloped roofs and full-side wall
anchors are rejected; horizontal/vertical ones inside mixed polygons remain supported.

The walking-square policy is conservative and does not simulate a human body. For example,
a 60 cm square requires about 85 cm of opening on a 45-degree wall. Generic weighted `near`,
`far_from`, `facing` and `against_wall` preferences are soft; approximate diagonal-wall scores
never establish fit or anchoring. Curved walls, multiple rooms, elevated/support-surface items,
transforming furniture and physical usability are not validated by this model.

`in_corner` prefers a small Manhattan distance from the item footprint to any convex
vertex on the room outline. It ignores inward notches and nonexistent bounding-box
corners. Like `against_wall`, it takes no target and can yield to access, pins or
competing preferences.

`long_side_against_wall` takes no target. It scores the gap from the longer
footprint edge to a parallel wall and any overhang past the wall ends. Either
edge works for a square. Diagonal walls cannot be parallel to these items.

Both wall preferences accept an optional `wall_side` of `left`, `right`, `top`
or `bottom` on the floor plan. This selects the outermost wall on that side
for scoring. The item's access requirements still apply.

`side_light` takes a window ID. Use the seat as the subject and link it to
the desk as usual. It prefers the seat close to the window centre and facing
along the wall. Turning across the wall costs one walkway width in the soft
objective. Diagonal windows use the closer axis. This approximates direction
without modelling actual daylight or glare.

When the caller supplies catalogue categories and there is one front-access desk and
one front-access chair, `near` in either direction or chair-to-desk `facing` scores
one relationship at the strongest supplied weight. The solver prefers opposite fronts,
centred seating and an edge gap from the walkway width to 80 cm (or the walkway width
if larger). The upper target is provisional. A request to separate the pair, a chair
facing another target or the optional Feng Shui mode keeps the generic scoring.

Other furniture-to-furniture `near` requests prefer a 10–30 cm edge gap with the shorter
edge fully alongside the longer one. Floor lamps and side tables prefer either side
of a catalogue desk, sofa, armchair or bed. This soft preference permits contact when space
is tight. Unlinked pieces have no default gap. Targets such as windows still use centre
distance. Optional Feng Shui mode retains its previous scoring.

`beside_left` and `beside_right` use that same gap and alignment on a specific
side of another plan item. The target's front sets the viewpoint. For example,
when a sofa faces down the plan, a lamp on the seated person's left appears on
the right of the drawing. These preferences work with owned furniture too.
They can yield to a blocked side or a pin.

If both the initial candidate and the first scored grid candidate fail walkway
verification, the solver can try one more scored layout with furniture kept
one walkway width off the entrance wall. This trial applies to straight,
axis-aligned entrance walls. Each scored retry gets at most a quarter of
the remaining time. A timeout returns to ordinary grid search within
the original time and candidate limits. Edits that score movement keep their
existing search. Every candidate still needs independent access verification.

A fixed desk's zero mechanical extension does not mean zero approach space: the declared
front still needs the continuous walkway. It also does not verify a seated workstation.
The engine currently has no hard desk–chair pairing, knee-space or shared-use-area constraint;
a separately placed purchased or owned chair does not establish that relationship. In an
authored 2 December check, a desk with a 60 cm front gap passed and the same 59 cm gap failed
with NO_WALKWAY. This is access evidence only. A sitting/pull-back rule needs an explicit
paired configuration and reviewed measurements; adding a full desk strip alone can double
count the chair's use area. Physical product checks are tracked in ROO-108 and room checks
in ROO-38. Neither has been performed by this software check.

## Local verification and provenance

Run `uv sync` then `uv run pytest` from the repo root. Tests use authored synthetic room and
product facts; they need no database, Gemini key or real catalogue. Tests include violations
and valid boundary cases for hard geometry, access, delivery and protected recovery. They do
not establish real-room measurements, physical fit, retailer truth or user acceptance.

This slice extracts the hard engine from engineering commit
`4f4fa68ec993deaef6888bbb4ed6904c78319389` (last engine implementation `2d94178`) onto main
`18de075`, preserving the main web welcome/navigation work. Optional Feng Shui fields/scoring
and their exclusive tests are deferred to their own PR; core hard semantics are retained.
Original contribution history remains on `ROO-19/verified-engine`.
Boundary owners: Nam/Luis (A), Ishani (B); human review and production integration are pending.
