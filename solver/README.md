# Planning engine

The independent verifier is implemented. CP-SAT placement, catalogue eligibility/import,
orchestration and the application integration are still to be implemented on this branch.
This work is based on the unmerged shared-schema PR #2, not a replacement for it.

## Library interface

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

## Independent evidence

The checker imports schema types but no OR-Tools, solver predicates or solver preprocessing.
`checker_walkway.py` belongs to the checker; future solver code must not reuse its geometric
helpers when building constraints. Structural schema validation may invoke schema helpers,
but the checker independently recalculates containment and every geometric test.

Run from the repository root:

```bash
uv run pytest solver/tests/test_checker.py
uv run pytest
uv run ruff check
uv run ruff format --check
```

Cases include violating and boundary inputs for each hard constraint, rotated front
clearances/access, concave rooms, one-cm walkway/budget boundaries, roof edges and opposing
slopes, thin barriers, forged verification, altered catalogue facts, fixed/owned items,
pin substitution, incomplete results and non-mutating drag previews. These are labelled
synthetic regression cases, not physical validation, catalogue evidence or the frozen
test set. Real catalogue delivery aggregation and required-category matching remain
upstream integration work; this checker currently verifies the supplied eligible product
snapshots and trusted required item IDs.
