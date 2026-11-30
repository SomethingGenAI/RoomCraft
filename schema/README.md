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
  solving.py        bounded solve/recovery outcomes and feedback
  catalogue.py      source evidence, review assertions, policies and eligibility results
  commerce.py       trusted delivery rules and per-selection order summaries
  installation.py   quantified wall-restraint requirements and product-specific user confirmations
  embeddings.py     exact vector provenance and ranking results (no fit acceptance)
  alternatives.py   bounded search results with independently verified delivered savings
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
| Openings | wall index + physical `offset_cm` and `width_cm` along the wall |
| Rotation | direction the front faces: 0 = down, 90 = left, 180 = up, 270 = right; only these four in v1 |
| Placement | `x_cm`, `y_cm` = top-left of the footprint **after** rotation; see `footprint()` |
| IDs | stable lowercase strings (`door_1`, `own_bed`, `it_desk`), unique within a room / plan |

Diagonal outlines use at least three integer-centimetre vertices. They cannot cross,
self-touch, repeat the closing corner, contain redundant collinear corners, holes or
curves. The bounding minimum remains `(0, 0)`. Opening lengths are physical Euclidean
lengths along each wall; exact squared comparisons validate their spans. Furniture,
obstacles and keep-free zones remain axis-aligned rectangles. Roof zones and full-side
wall-anchor permissions currently require horizontal or vertical walls; they remain
supported on those walls inside a mixed diagonal room. Diagonal-wall slopes/anchors
are rejected explicitly. Existing orthogonal input data and hashes remain compatible.
Boundary owners: Nam/Luis (A), Ishani (B); human review remains pending.

## What the schema checks and what it doesn't

The models check structure: units, IDs and references, simple polygon outline,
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

ROO-19 adds `CheckPolicy`, `VerificationContext` and `CheckReport` in `checking.py`.
They carry explicit backend-owned constraints and the independent checker's results;
JSON Schema and TypeScript are generated with the room/plan types. A candidate's
`verification` field is never sufficient evidence: the backend must run the real
checker and ensure its report is complete, passed and current for the trusted context.
See [the verifier interface and limitations](../solver/README.md).

Current beta integrations explicitly set `CheckPolicy.walkway_width_cm=60` and
`CheckPolicy.standing_headroom_cm=200`. The latter is a strict positive whole-centimetre
value or `None`; omission/`null` preserves legacy checks without standing headroom, including
their context hashes. An explicit value binds verification identity and invalidates reports
made without that policy. Standing headroom applies to the entire entrance/route/approach
envelope and nonzero use rectangles on `VerificationContext.access_sides`, never the
furniture footprint. Other mechanical movement rectangles retain assembled-height checks.
This is a product assumption, not a physical-use or accessibility certification.

ROO-18 extends this with catalogue evidence/eligibility and explicit fulfilment. Delivery-mode
catalogue products require a trusted applicable tariff; a missing quote cannot mean free
shipping. Explicit self-transport is a separate context, described below. Order summaries
and fulfilment choices are part of verification identity. Legacy per-item plan hashes remain
stable when no order fields are used. See [catalogue intake](../data/catalogue/README.md) for
source preservation, exact normalization, unapproved candidates and current integration limits.
Catalogue policy also supports `fixed_allowance` with explicit `allowance_cm` for source-reviewed
mechanically fixed front/sides. It is marked assumed, category/review-bound and cannot replace
unknown moving geometry. Exact constants feed existing trusted directional snapshot fields;
absent new fields preserve historical hashes. See the [unapproved use proposal](../data/catalogue/extended-use-policy-review.md).

`ClearanceEvidence.method=motion_with_allowance` adds an explicit source-reviewed mechanical
upper bound (`extent`) to the category-matched `fixed_allowance` rule named by `heuristic_id`.
The bound describes extension beyond the complete closed assembly; it is not automatically
drawer-interior depth, an exact stroke or human space. Both fields are required, and conflicting
leaf-count derivation is rejected. Exact rational unit conversion precedes outward rounding:
The synthetic 58 cm motion plus an assumed 60 cm human allowance produces 118 cm; this is
not an approved ALEX source bound. A reviewed zero external
extension is possible for retained internal sliding; missing motion is never zero. Compilation
preserves method/source/policy provenance and `assumed=true`, feeding the unchanged trusted
directional snapshot fields. Existing source/review/installation gates and historical hashes
remain intact. See [support and source limits](../docs/furniture-support.md#reviewed-motion-plus-human-use).

Floor-standing restraint requirements travel as `ProductSnapshot.wall_anchoring` or
`OwnedItem.wall_anchoring`. `Room.wall_anchor_permissions` identifies explicit confirmed wall
spans for one product/owned item at a time; this is trusted user intake, not an agent preference.
Source quantities, confirmations and any edits participate in verification identity. Old
catalogue/plan hashes remain readable when new optional fields are absent; checker version
`independent-0.7.0` requires current backend verification, including operational roof clearance. See
[installation semantics and limits](../solver/README.md#wall-anchoring-and-installation).
Attachment side and minimum/maximum final wall gaps remain required.
`WallAnchoringEvidence.clearance_above` and `WallAnchoring.clearance_above_cm` are optional:
`null` or omission means no additional installed-headroom constraint recorded, distinct from
a sourced zero. A numeric value adds a permanent/manufacturer minimum-ceiling requirement
above assembled height; known numeric limits must not be discarded. Explicit historical
values retain their review, catalogue, input and context hashes. Temporary assembly/tool/raising
workspace is outside final-layout verification.
Boundary owners for review: Nam/Luis (A), Ishani (B); reviews and B intake integration are pending.

Curated complete assemblies add optional `CatalogueProduct.assembly` and trusted
`ProductSnapshot.purchase_lines`. One plan item is one indivisible usable configuration;
purchase lines retain each required SKU, quantity, source date and conditional delivery terms.
The base is first, quantity one. A recipe uses one retailer/service group; separate furniture
selections may use different groups.
Research AssemblyPart.delivery_rule_id may be omitted or null while a component's
delivery service remains unknown. In delivery mode, the compiler reports each such missing
reference and cannot release a trusted snapshot/context, including after reapproval.
Explicit self-transport still requires every component's price, complete use configuration
and source evidence, but does not require retailer delivery or claim store availability.
Complete existing recipe hashes and trusted commerce types are unchanged.
`VerificationContext.pinned_assemblies` preserves original SKU/quantity pairs for pinned
assemblies, so refreshed component choices cannot silently change while the base ID stays fixed.
Old hashes omit empty new fields. Checker `independent-0.7.0` independently reconstructs costs
and requires a fresh report.
See [complete-assembly rules](../data/catalogue/README.md#complete-furniture-assemblies).

Exact delivery quotes may specify DeliveryRule.exact_basket: unique purchased SKU quantities
and EUR unit prices for the retailer's entire selected basket, after complete-assembly expansion.
Quotation and the independent checker separately reject subsets, additions, price/quantity changes
or splitting the same retailer across service groups. Generic tariffs omit this field and retain
historical hashes. Only complete flat per-order quotes support this scope. Boundary owners:
Nam Tran (A), Ishani Budhwar (B; review pending). See [the real beta quote](../data/catalogue/minimal-beta.md).

Products and assembly parts can declare unique `delivery_rule_ids` as alternatives to the legacy
singular reference. Catalogue validation retains individually valid exact flat quotes in
`CatalogueQuoteOptions`, separate from unresolved `DeliveryContext` mappings. The backend resolves
one complete retailer basket before the unchanged solver/checker gate; components must explicitly
support the chosen option. Conditional/package options are unsupported. Empty new fields preserve
historical catalogue/review hashes. See [selection resolution](../data/catalogue/README.md#several-observed-basket-quotes).

## Delivery scope and self-transport

`DeliveryRule` supports either a nonempty unique `postal_codes` list or explicit
`country_scope="DE"` with an empty list. `postal_code_surcharges` adds nonnegative integer
EUR cents once per order, in addition to any per-unit extras, after a base free-shipping
threshold. Exact-basket quotes already contain the complete charge and reject extra postcode
surcharges. `regular_price_only=true` requires purchase prices to equal sourced regular
reference prices; it cannot silently price discounted goods under an ordinary-price tariff.
The quotation and independent checker enforce these conditions separately. Country tariff
scope does not establish destination product availability. Omitted new defaults preserve
legacy review, catalogue and verification identities.

`DeliveryContext.fulfilment_mode` is `delivery` by default, or explicitly `self_transport`.
The latter has no tariff mappings/terms; `DeliverySummary` has no delivery orders and carries
the complete product subtotal. `pickup_store_id` is an optional bounded store identifier
available only in that mode. It is not stock evidence. Product/assembly totals are independently
reconstructed; personal transport and Click & Collect costs are outside this mode. Existing
delivery serialization remains unchanged when the new fields are absent/default. Changes to
mode, store or postcode invalidate report identity; recovery cannot alter the user's choice.

`CatalogueProduct.configuration_note` records a reviewed use restriction or a material
difference from the retailer image. Changing it invalidates product review and catalogue
identity; consumers should show it with the selection. An absent note preserves old identity.
The local catalogue has 80 reviewed selections across 18 categories; 78 pass home-delivery
availability at 80331, and all 80 support self-transport with store stock unconfirmed.
[Furniture support](../docs/furniture-support.md) separates catalogue readiness
from schema capability. Boundary owners: Nam/Luis (A), Ishani (B); human/physical and B
integration reviews remain pending.

## Commands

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

## Optional spatial bedroom preferences

The trusted backend context has optional FengShuiConfig in VerificationContext.feng_shui;
None preserves existing behaviour and historical context hashes. The profile is
spatial-bedroom-v1. Each bed target supplies the plan item_id, exactly one product_id or
owned_item_id, a local headboard_side (front/left/back/right), and explicit
semantics_confirmed. Confirming a catalogue bed also binds catalogue_snapshot; confirming
an owned bed binds room_revision. Missing or changed confirmation is not assessed. No
bed role or headboard is inferred from the product ID, footprint or canonical front.
These are trusted user facts, not agent tool arguments.

SolveResult.feng_shui is a separate optional FengShuiReport for the final verified layout.
It includes input_hash/context_hash, per-rule statuses and measured facts, source IDs,
counts, weighted penalty, limitations and the final objective mode. It cannot release a
plan or substitute for CheckReport. Dropped/unknown targets remain not_assessed instead
of contributing successes. Generated standalone schemas include feng-shui-config and
feng-shui-report; Python and TypeScript types share these models.

After an accepted drag, call roomcraft_solver.feng_shui.score_feng_shui with the new room,
plan, trusted context and successful current backend CheckReport. It defaults to
objective_mode=recheck_only and raises if verification failed or is stale. Do not retain
a report after changing its inputs. The scoring profile does not assess compass bearing,
occupant visibility, desks, mirrors, overhead beams or health/luck outcomes.

Schema review owners: Nam/Luis (A), Ishani (B). Human review and B integration remain
pending; the independent engineering demo consumes this same contract. See the exact
application policy and geometry in the solver README and research in docs/feng-shui.md.


## Directional operation clearances

ProductSnapshot and OwnedItem preserve front_clearance_cm and add left_clearance_cm,
back_clearance_cm and right_clearance_cm as nonnegative whole centimetres, defaulting to
zero for compatibility. The local front is the physical front; a chair's back pullback
must not be modelled by rotating that front. Each positive side defines its own full-edge
operating rectangle, rotating with the item by the same four-facing convention. Default
zero does not validate absent retailer/user evidence; that remains an intake responsibility.

Plan input hashes and trusted context hashes omit the added sides when zero, retaining
historical identities. Every nonzero value participates in identity, including owned
furniture. Checker independent-0.7.0 requires a fresh report and independently enforces
all side rectangles, their full-height roof envelope, obstacles, other bodies/anchors,
and applicable inward-door/window strips. Operation-operation and keep-free overlap
remain allowed. The opening-strip enforcement is a conservative tightening of the older
front-only behaviour, documented in the solver README. Boundary review owners remain
Nam/Luis (A) and Ishani (B); human review is pending.

## Role-aware spatial-room-v2

The separate FengShuiRoomConfig joins the optional context union without changing
FengShuiConfig/spatial-bedroom-v1 or its serialized defaults. Its targets confirm roles
and local support/facing/use sides against an exact product/catalogue snapshot or owned
item/room revision. Relationships are explicit confirmed source/target pairs; no nearest
neighbour is inferred. Policy contains typed versioned provisional lengths.
FengShuiRoomReport is a separate result union member with common hashes/counts, a policy
snapshot and clear titles/reasons/facts. V1 rule enums remain unchanged.

All selected furniture receives the entry-buffer preference. Missing/stale role semantics
remain unassessed. V2 supports diagonal rooms. Entrance direction is a 2D proxy, not
visibility. Coffee-table proximity defaults to 40–60 cm and never relaxes independently
checked access. See [rules, research and limits](../docs/feng-shui.md#role-aware-spatial-room-v2-30-november-2026).
Boundary owners: Nam/Luis (A), Ishani (B); human/physical validation remains pending.
