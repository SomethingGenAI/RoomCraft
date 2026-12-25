# RoomCraft shared schema (v1)

The additive CatalogueMedia and recommendation/RAG request/result
contracts support the [Picks integration handoff](../docs/picks-rag-handoff.md). Source facts,
media rights and style ranking remain distinct; none replaces plan verification. The unused
proposed theme schema/tooling is parked in [PR28](https://github.com/SomethingGenAI/RoomCraft/pull/28),
with its [historical catalogue gap analysis](../data/catalogue/picks-theme-coverage.md) retained.
Runtime style retrieval still uses source attributes and the same compatible vector space.

The [exact-photo permission gate](../docs/photo-permission-gate.md) requires sourced affirmative
operator grant assertions, intended RoomCraft use/audience and exact SKU/image subject binding.
Original-URL display, rehosting and derivative display are separate uses. Absent new grant
fields are omitted to preserve unchanged legacy media/bundle identities. Shared owners: Nam
(A), Zishan/Ishani (B), Dennis for rendering review; real rights review remains human work.

One format for rooms and plans, shared by the floor-plan editor, the solver, the
agent loop, the independent checker and the LLM-only baseline.

`CatalogueView` and `StyleRecommendationsRequest/Response` also define the database-backed
HTTP boundary for Picks/Furnish. The browser sends style text, IDs and revisions; it never
supplies vectors or approved facts. See [the import and HTTP runbook](../docs/live-catalogue.md).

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
  installation.py   quantified wall anchors and legacy wall-permission fields
  catalogue.py      source evidence, review policy, eligibility and complete assembly recipes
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
`SolveLimits.max_candidates` remains the complete initial/standalone allowance.
Optional `max_recovery_candidates` defaults to 0 and adds a shared revision-only pool;
the total request bound is their sum, with one unchanged deadline. The application configures
200 initial candidates and 800 revision candidates, with revision caps of 200/300/300; the
development CLI exposes the settings explicitly.
Boundary reviewers: Nam/Luis (A), Zishan/Ishani (B); combined policy review is pending.
`SolveResult.conflicts` is optional for existing callers and holds proven selection/fixed
placement violations only on an infeasible outcome. Its `report` instead describes the
particular checked placements; unplaced items are not proof of a geometric conflict.
Recovery prefers proven conflict facts when assembling `feedback.violations`.

Product snapshots and owned furniture carry four local directional clearances, rotated with
the footprint. Each access side is explicit. Optional standing headroom applies to the entire
walking/use envelope. Under the ordinary-wall planning policy, required anchoring needs a
suitable horizontal/vertical wall relationship and quantified installed gaps. Separate drilling
permission and wall-suitability confirmation are not required; legacy fields remain readable.
Openings, obstacles and headroom stay checked. An omitted extra installed-headroom value is
distinct from a sourced zero.
Polygons may be concave, but cannot self-intersect, contain holes or curves. Sloped zones and
full-side anchors currently require horizontal/vertical walls even inside diagonal rooms.

Purchase lines keep complete assemblies indivisible. Trusted delivery rules support order
pricing, package limits and exact basket quotes; explicit self-transport is a separate mode.
Missing delivery evidence never means free shipping. Changes to source facts, mode/store or
protected assemblies invalidate verification. Source acquisition is separate work; these
contract types do not approve retailer data.

Boundary owners: Nam/Luis (A), Ishani (B); human boundary review remains pending.

## Catalogue intake

`CatalogueFile` contains typed source records, policy and delivery evidence. Missing/unverified
required facts remain ineligible research data. `CatalogueValidation` releases trusted snapshots
only after content-bound review, expiry, destination, assembly and clearance checks. A record
can be structurally valid while releasing no solver product. See [intake and local
storage](../data/catalogue/README.md).

Mechanical motion and provisional human-use allowances remain distinct. `motion_with_allowance`
requires an explicit supported extension bound plus a category-matched fixed allowance; exact
rational conversion precedes outward rounding. Neither the source depth nor a drawer stop alone
establishes travel. Accepted one-person bed profiles change only reviewed approach-side use
space; they do not erase moving/installation facts or renew source timestamps.

Complete assemblies charge every required component and keep original purchase identities.
Several exact basket quotes remain separate validated options until backend selection resolves
one complete basket. All resulting plans still require the independent engine checks. No
new agent-facing catalogue approval or policy tool is introduced.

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

## Catalogue retrieval contracts (ROO-34)

The optional `image_text` vector input carries `ProductEmbeddingInput`: actual bounded
descriptor text, descriptor hash and image hash. Its combined source hash is validated;
legacy vectors omit this optional field when serialized, preserving old immutable bundle
IDs. The recipe binds query/document preprocessing. See
[the sourced-profile protocol](../docs/product-profile-embeddings.md). New profile boundary
owners: Nam (A), Zishan/Ishani (B); human review and recipe promotion remain pending; the actual development comparison is recorded in [the evidence](../data/catalogue/product-profile-dev-2026-12-03/README.md).

The additive EmbeddingSpace/EmbeddingVector and RankingResult contracts preserve source,
model revision, dimensions, input kind and catalogue identity. AlternativeSearchResult binds
its complete replacement plan to independent verification and delivered savings. These are
validated backend results; a model may propose IDs/preferences but cannot supply fit or budget
acceptance. The optional Feng Shui contract and evaluation code remain separate slices.
Regenerate JSON/TypeScript with the existing commands above. Boundary owners: Nam/Luis (A),
Ishani (B); human integration review is pending.

## Price observation dates

ShoppingLine.price_checked_at is an additive optional source date. Current backend output
retains each verified component purchase date; missing legacy dates stay unavailable.
CatalogueProductView.price_checked_at is the oldest actual included price observation for
the complete product, not the frame date alone. Plan verification does not renew prices.
Owners: Nam (A), Zishan/Ishani (B); Dennis for rendering review.

## Furnish clearance preview

`CatalogueProductView.planning_snapshot` optionally projects the existing validated
`ProductSnapshot` for initial manual drafts, with dimensions/price and assembly base checked
against the exact displayed product. It carries directional use/operating clearances, never a
room-fit certificate or an ergonomic assessment. The canvas labels catalogue-policy fallback
and uses a matching released plan's snapshot when available; missing legacy data stays
unavailable. Neither drawing nor this projection changes the backend release gate.
Owners: Nam (A), Zishan/Ishani (B); Dennis rendering review pending.

## Intake alias normalization

Request-only aliases are normalized and deduplicated in input order only for at most
seven raw supplied entries. Eight raw entries remain invalid, even when duplicated.
Responses and model profiles retain canonical category IDs; unknown/non-string inputs
still fail validation before model calls. Owners: Nam (A), Zishan/Ishani (B).
