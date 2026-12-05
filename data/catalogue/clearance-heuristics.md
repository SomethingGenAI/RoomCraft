# Draft clearance heuristics

**Recommendation: use `back = max(ceil(assembled_depth_cm), 60 cm)` for the first
fixed-chair draft policy.** This is a RoomCraft engineering allowance for a single user
pulling a non-folding, non-swivelling, non-reclining chair straight backwards. It is
not an IKEA specification, a measured travel distance or an ergonomic standard. It
needs physical validation before anyone describes the resulting plan as proven usable.

Research checked 28 November 2026. This document proposes assumptions; it does not approve
a policy or product, change candidate eligibility, or claim regulatory compliance. Source
receipts, exact excerpts and interpretations are recorded in the
[evidence manifest](clearance-heuristics-evidence-2026-11-28.json).

## What the sources actually say

| Source and location | Supported statement | Scope and limit |
| --- | --- | --- |
| [NKBA Kitchen Planning Guidelines, guideline 8, pp. 8–9](https://media.nkba.org/uploads/2022/05/Kitchen-Planning-Guidelines.pdf#page=8) | Recommends 32 in / 813 mm from **counter/table edge** to a rear wall/obstruction when nobody passes behind a seated diner; 36 in / 914 mm to edge past and 44 in / 1118 mm to walk past. | General US kitchen/dining planning recommendations. These distances include the seating area; they are **not** gaps measured from the back of a chair. The access-standard recommendations on p. 9 are different and larger. |
| [NKBA guideline 9, p. 11](https://media.nkba.org/uploads/2022/05/Kitchen-Planning-Guidelines.pdf#page=11) | For a 30 in / 762 mm table, recommends knee space of 24 in / 610 mm wide × 18 in / 457 mm deep per diner. | Shows why a furniture footprint alone is insufficient: knees, table structure and person width matter. It does not prescribe 60 cm of chair pull-back. |
| [IKEA UK dining-table guidance, “How to make sure everyone can fit…”](https://www.ikea.com/gb/en/cat/dining-tables-21825/) | Estimates 60 cm **width per seat** at the table; also discusses table-leg position and legroom. | Width is not rear clearance. Do not reuse this 60 cm as if IKEA prescribed a pull-back distance. |
| [BAuA ASR A1.2, §§5.1.1–5.1.2, pp. 5–6](https://www.baua.de/DE/Angebote/Regelwerk/ASR/pdf/ASR-A1-2.pdf?__blob=publicationFile#page=5) | Workplace movement area is at least 1.50 m²; width and depth for seated/standing activities are each at least 1.00 m. Figure 2 depicts depth from the working edge, including the chair area. | A German workplace rule with a defined legal scope, not a domestic-bedroom furnishing default. A 60 cm rear strip does not establish compliance with its area, width, overlap or other requirements. |
| [Dunelm bed buying guide, “Read the room”](https://www.dunelm.com/info/buying-guides/beds-buying-guide) | Recommends at least 76 cm around the bed to open the door and walk around, and separately says storage drawers need enough room to remain accessible. | General retailer planning advice. It does not identify an exact bed's drawer travel, define a universal access-side configuration or establish accessibility. |

The source PDFs were downloaded and their cited numeric pages visually checked. No source
in this review endorses the formula `max(depth, 60)` or validates it on our eight chairs.

## Fixed-chair policy: exact interpretation

Use the full assembled depth `D`, not seat depth or package length. Canonical front faces
away from the backrest; **pull-back is behind the backrest**. Rotate this rear allowance
with the chair at 0°, 90°, 180° and 270°. The measured room/furniture axes must remain
independent of screen coordinates.

Proposed identifier: `fixed_chair_straight_pullback_v1`; method `depth_ratio`; numerator 1,
denominator 1, minimum 60 cm. Store the derived value as **assumed**, with policy/version,
source references and this rationale. A product's source-backed fixed construction is
separate evidence from its assumed use allowance.

The formula reserves at least one complete chair depth of straight rear translation,
with a 60 cm floor for small chairs. That translation can be represented by the chair
footprint plus a rear strip of the same width. The 60 cm floor is our provisional choice;
it is not calculated from a human-body measurement in these sources.

For the eight current fixed chairs, source depths are 47, 49 or 51 cm, so all receive
60 cm at the rear. If a non-overlapping chair front is flush with a desk/table edge,
the resulting table-edge-to-rear-obstruction distance is 107, 109 or 111 cm. These exceed
NKBA's no-through-traffic recommendation of 81.3 cm in that particular arrangement,
but remain below its 111.8 cm walk-past recommendation. This is a dimensional comparison,
not proof that the layout is comfortable or that a passage remains free while the chair moves.

Do not impose a generic 60 cm front gap on a desk that then prohibits its intended chair
from occupying that area. Model the chair and its use space explicitly. A chair-front
mechanical allowance of zero means no forward mechanism/translation is being reserved;
it does not mean the user's knees need no space. Likewise, zero lateral mechanism motion
does not prove sufficient shoulder width, lateral entry or standing room. The front
approach must remain reachable, and person/table pairing needs separate validation.

This first rule excludes transit behind an occupied/pulled-back chair, simultaneous use
by several people, mobility-aid access and mechanisms such as swivel, tilt or recline.
A walkway sharing this area is an assumption of sequential single-user use, not a claim
that the walkway remains clear during every activity.

## Category recommendations

All numeric user-space choices below are **draft assumptions**, even where a source
provides general planning guidance. Use a more demanding exact requirement where supplied.
Keep the closed footprint, mechanism sweep and reachable human approach distinguishable.

| Category | Concrete draft recommendation | Preconditions and limits |
| --- | --- | --- |
| Confirmed fixed table/desk | Mechanical movement 0 on each confirmed fixed side. Pair with an explicit chair and its rear-use rule for seated use. | No drawers, leaves, lifts, tilt tops or other moving accessories in the selected configuration. Installation requirements and leg/knee clearance remain separate. Fixed does not mean no human-use space. |
| Confirmed open storage | Mechanical movement 0; propose 60 cm of clear approach at each configured retrieval side. | The 60 cm is our single-user approach assumption, not a sourced shelf dimension. Confirm fixed construction, mounting and reachable sides. Do not quietly use it as an accessible-route standard. |
| Fixed chair | Rear `max(ceil(D), 60 cm)` as detailed above. | Straight backwards translation only; exact fixed construction reviewed. Human width, knee space, standing and lateral entry still require validation. |
| Ordinary hinged cabinet/wardrobe door | Prefer sourced maximum projection. Otherwise derive the swept radius from the largest actual leaf and its protrusions; round outward. If reserving a person directly beyond the open door, add a provisional 60 cm standing zone to that projection. | Leaf width alone is sufficient only for an ideal thin, flush leaf with known hinge geometry. Handles, offsets, thickness and openings beyond 90° can require extra front/side space. Dividing cabinet width by leaf count requires confirmed equal leaves. The added 60 cm is our assumption, not manufacturer evidence. Unknown mechanism geometry remains unknown. |
| Ordinary straight drawer | Prefer sourced travel `T`. If a reviewed mechanism establishes `T ≤ D`, reserve `T + 60 cm` for standing directly beyond a fully open drawer. With only the current ratio-plus-minimum form, `max(ceil(2D), 120 cm)` is a conservative substitute for `D + 60 cm`. | The bound is conditional on ordinary straight travel being no greater than the closed depth; overall depth alone does not prove it. Exclude over-travel, nested/pull-out beds, folding or extending assemblies unless their mechanisms are separately established. The 60 cm standing zone is an assumption. |
| Fixed bed without operating storage | Propose **80 cm** at configured approach/circulation sides, rounding Dunelm's general 76 cm recommendation upwards. For a single-user bed, identify at least one long access side; for two independent users, plan access on both long sides. | The 80 cm rounding and choice of required sides are our configuration decisions. The source does not approve a wall-side exception, bed-making access or mobility-aid use. Storage drawers/lifts require their own additional operating envelope. An unused headboard side needs no movement allowance only if construction/installation permits that placement. |
| Swivel, recline, tilt, folding or other moving furniture | No generic numeric fallback in this first policy. Use a source-backed or physically measured maximum envelope. | A rectangular closed footprint and a category label cannot bound an unknown mechanism. |

For drawers, `max(D, 60)` does **not** reserve a person beyond a drawer extended by `D`: it
reserves the larger quantity, whereas that use needs their sum. The suggested ratio form
works because `max(2D, 120) ≥ D + 60` for every nonnegative `D`: if `D ≥ 60`, use `2D`;
otherwise use `120`. This is an engineering bound, not a retailer rule.

No general numeric default here overrides an exact manufacturer instruction, wall-anchor
requirement, egress requirement or user-specific accessibility need. Human standing/head
space under a sloped roof is also distinct from checking the chair or bed's own height.

## Validation needed before promotion

First verify the software at every supported rotation: a footprint placed one centimetre
inside a reserved rear/side strip must be rejected; exact boundary contact should pass
under the project's chosen contact convention. Cover walls, exclusions, pinned/owned
items, stale policy/input hashes and the distinction between access and operating space.

Then tape out the full chair footprint and proposed use region beside actual desks/tables.
Record chair/desk dimensions, participant consent separately, sitting/standing, pulling
back, reaching the seat, leg/shoulder interference and measured needed extra distance.
Include the smallest-width chair and different body sizes; do not silently tune only on
the easiest chair. Bed and storage assumptions need their own corresponding tasks.
These observations must exist before reporting physical validation or general usability.

This research made no product/schema/API changes, approvals, model calls or participant
claims. Downloaded sources and rendered pages remain in the ignored
`.roomcraft-cache/clearance-research-2026-11-28/` directory.
