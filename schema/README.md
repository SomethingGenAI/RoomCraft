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
| Outline | corners clockwise on screen, every wall horizontal or vertical; wall `i` = `outline[i]` → `outline[i+1]` |
| Openings | placed by wall index + `offset_cm` from the wall's start corner |
| Rotation | direction the front faces: 0 = down, 90 = left, 180 = up, 270 = right; only these four in v1 |
| Placement | `x_cm`, `y_cm` = top-left of the footprint **after** rotation; see `footprint()` |
| IDs | stable lowercase strings (`door_1`, `own_bed`, `it_desk`), unique within a room / plan |

## What the schema checks and what it doesn't

The models check structure: units, IDs and references, right-angle outline,
openings fit on their wall, obstacles and fixed owned items lie inside the
outline, unique item priorities, `passed` matches the violations, a passed plan
has every item placed, and `total_cents` equals price plus delivery of the items.
`check_plan_against_room()` checks that a plan matches its room (revision, owned
items kept or replaced, fixed items not moved).

**Before showing a plan**, call `can_show_plan(plan, room)`. It is true only if
the plan matches the room (`check_plan_against_room()`), the verification's
`input_hash` matches the current inputs and the check passed. The hash covers the
room and everything in the plan except preferences, so any later change makes the
verification outdated.

**Whether furniture fits is not checked here.** That is the solver and the
independent checker (ROO-19).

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
