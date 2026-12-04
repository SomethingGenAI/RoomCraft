# RoomCraft shared schema (v1)

One format for rooms and plans, shared by the floor-plan editor, the solver, the
agent loop, the independent checker and the LLM-only baseline.

**Source of truth: the Pydantic models in `roomcraft_schema/`.** Everything in
`json/` and `ts/` is generated. Don't edit it by hand; CI fails if it is out of date.

```
roomcraft_schema/   Pydantic models (edit these)
  common.py         units, IDs, rotation, Placement, footprint()
  room.py           Room, openings, obstacles, sloped zones, keep-free zones, owned items
  plan.py           Plan, selection, preferences, placements, verification,
                    check_plan_against_room(), compute_input_hash(), can_show_plan()
  checking.py       trusted verification context, policy and independent reports
  solving.py        bounded placement/recovery outcomes and structured feedback
  commerce.py       trusted purchase lines, delivery rules and order summaries
  installation.py   quantified wall anchors and user-confirmed permitted wall spans
json/               generated JSON Schema (room, plan, bundle)
ts/roomcraft.ts     generated TypeScript types for the frontend
examples/           a valid room, a verified plan and a rejected plan
tests/              structural rules; run on every PR
```

## Conventions

| | |
|---|---|
| Lengths | whole centimetres, `*_cm`; floats are rejected |
| Money | whole euro cents, `*_cents`; EUR only |
| Origin | top-left of the room's bounding box; x right, y down (SVG) |
| Outline | simple polygon corners clockwise on screen, including diagonal walls; wall `i` = `outline[i]` → `outline[i+1]` |
| Openings | wall index + physical `offset_cm` and `width_cm` along that wall |
| Rotation | direction the front faces: 0 = down, 90 = left, 180 = up, 270 = right; only these four in v1 |
| Placement | `x_cm`, `y_cm` = top-left of the footprint **after** rotation; see `footprint()` |
| IDs | stable lowercase strings (`door_1`, `own_bed`, `it_desk`), unique within a room / plan |

## What the schema checks and what it doesn't

The models check structure: units, IDs and references, simple polygon outline,
openings fit on their wall, obstacles and fixed owned items lie inside the
outline, unique item priorities, `passed` matches the violations, a passed plan
has every item placed, and `total_cents` equals price plus delivery of the items.
`check_plan_against_room()` checks that a plan matches its room (revision, owned
items kept or replaced, fixed items not moved).

**Before showing a plan**, server code calls can_show_plan(plan, room, context) with
its current trusted VerificationContext. Both the input hash and context hash must
match and verification must have passed. Missing context and legacy verifications
without a context hash require a fresh check. is_verification_current(plan, room)
is a structural identity helper, not a release gate. Hashes do not authenticate
client/model-created results.

**Whether furniture fits is not checked here.** That is the solver and the
[independent checker](../solver/README.md) (ROO-19). Before backend release, also require
`report_is_current(report, room, plan, context)`: the context binds the exact budget,
trusted catalogue snapshot, access policy, delivery choice, required items and pins.
The browser's structural display gate cannot authenticate trusted product facts.

## Core engine contract

`VerificationContext` is assembled by trusted backend code from validated catalogue facts
and user intake. It is never supplied by a model as evidence that its own selection fits.
`SolveResult` releases a plan only with an independently passed report; timeout, exhausted
search and errors release no plan. `RecoveryResult` records at most three revisions.
`SolveResult.conflicts` is optional for existing callers and holds proven selection/fixed
placement violations only on an infeasible outcome. Its `report` instead describes the
particular checked placements; unplaced items are not proof of a geometric conflict.
Recovery prefers proven conflict facts when assembling `feedback.violations`.

Product snapshots and owned furniture carry four local directional clearances, rotated with
the footprint. Each access side is explicit. Optional standing headroom applies to the entire
walking/use envelope. Required wall anchoring needs quantified gaps and matching user-confirmed
permission spans; an omitted extra installed-headroom value is distinct from a sourced zero.
Polygons may be concave, but cannot self-intersect, contain holes or curves. Sloped zones and
full-side anchors currently require horizontal/vertical walls even inside diagonal rooms.

Purchase lines keep complete assemblies indivisible. Trusted delivery rules support order
pricing, package limits and exact basket quotes; explicit self-transport is a separate mode.
Missing delivery evidence never means free shipping. Changes to source facts, mode/store or
protected assemblies invalidate verification. Source acquisition and approval policy are
separate catalogue work; these contract types do not approve retailer data.

Boundary owners: Nam/Luis (A), Ishani (B); human boundary review remains pending.

## Commands

Intake request/response contracts are shared in roomcraft_schema/intake.py and generated
into JSON/TypeScript with the room/plan contracts. API compatibility imports use the same
classes. The private model extraction and prompts remain API-owned; see the
[intake/catalogue boundary](../docs/intake-catalogue-boundary.md).

```bash
uv sync                      # from the repo root; schema/ is a uv workspace member
cd schema
uv run pytest -q

# after changing a model:
uv run python scripts/export_json_schema.py
npm ci && npm run gen:ts
```

Frontend: `import type { Room, Plan } from "../schema/ts/roomcraft";`
Python: `from roomcraft_schema import Room, Plan`
