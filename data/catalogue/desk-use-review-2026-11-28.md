# Desk construction and use review — 28 November 2026

**All 16 existing candidates were reviewed; none were changed or approved.** The strongest next
candidate is the bare **MICKE 73×50 (604.847.64)**: its stopped single-stage drawer supports a
conservative depth bound. Four JYSK drawer-only desks also have supportable bounds, but require
wall anchoring; TRAPPEDAL additionally has conflicting overall-height evidence. No measured
travel, physical usability or manufacturer approval is claimed.

The [evidence manifest](desk-use-review-2026-11-28.json) records each exact variant, original
candidate/page hashes, source times, linked manuals, page inspections, component quantities,
conditional field suggestions and remaining gaps. It covers **25 exact official PDF URLs**
representing **18 distinct files**; all 12 assembly-manual groups were visually reviewed in full.
Identical variant manuals were actually downloaded and byte-compared. Care-sheet review is
limited to the recorded pages and English/German text. Raw sources remain in ignored cache.

## Findings by family

| Family and exact article IDs | Construction / operation | Conservative finding | Remaining gate |
| --- | --- | --- | --- |
| MICKE 73×50 — 604.847.64 | Freestanding bare desk; stopped single-stage roller drawer | Normal level drawer travel T ≤ 50 cm, a geometric upper bound | Draft 120 cm front allowance needs policy/physical validation; chair and human access remain separate |
| TRAPPEDAL — 3601094, 3601264 | Wall-anchored fixed desk; simple drawer with fitted K stops | Normalize seat-facing axes to 95×48 cm; T ≤ 48 cm | Wall fasteners/permission/quantitative gaps; resolve page 76 cm vs manual 76.3 cm height |
| KNABSTRUP — 3630134, 3630135 | Wall-anchored panel desk; stopped 300 mm single-stage roller rails | Normalize axes to 100×40 cm; T ≤ 30 cm and hence ≤ 40 cm depth | Wall fasteners/permission/quantitative gaps and validation of assumed standing space |
| MICKE 105×50 — 804.847.63 | Two stopped-roller drawers plus lower hinged door | Drawer-only T ≤ 50 cm | Door leaf/hinge/handle and full front/side sweep unknown; choose cabinet side |
| MALM 140×65 — 602.141.59 | Stopped-roller drawer above hinged cabinet | Drawer-only T ≤ 65 cm | Door sweep unknown; choose cabinet side |
| TONSTAD — 205.382.12, 305.381.98 | Fixed desk with concealed soft-close drawer runners | Bare freestanding construction established | Numeric runner stroke/overtravel unknown; drawer interior depth is not travel |
| BRYTNING — 506.097.50, 806.097.44 | Fixed desk with telescopic ball-bearing drawer | Bare freestanding construction established | Numeric stroke/overtravel unknown; exclude optional add-on/rolling storage |
| MALM pull-out — 702.141.92 | Rolling extra work surface on guide rods/brackets | Bare freestanding construction; extension projects forwards at selected left/right location | No verified maximum extension/open envelope; ordinary-drawer rule does not automatically apply |
| MITTZON — 395.258.51, 495.281.18 | Bolted fixed-height main top, rear cable module/lid and flexible tray | Main worktop has no normal horizontal motion; supplied combination complete | Cable-lid/tray access/removal envelope unresolved; do not mark whole product no-motion |
| KALLAX/LAGKAPTEN — 294.816.59, 594.816.67 | Rigid open shelf/top with two locked-height legs; wall anchoring mandatory | No operating door/drawer/leaf in selected open upright combination | Wall installation and chosen seating/front/shelf retrieval sides unresolved |

## What the drawer bounds mean

For the small MICKE, manual AA-476626-10 pp. 4, 8, 10 and 15 shows a moving rear roller on a
single fixed rail within the desk footprint and tilt-over-stop insertion. The product page
also explicitly says an extraction stop prevents drawers being pulled fully out. In ordinary
level opening with correctly installed stops, that rear roller cannot move farther than the
fixed rail length, itself inside the assembled depth. This establishes **T ≤ D**, not actual
travel T = D. The same topology supports the drawer-only bound for larger MICKE and cabinet
MALM, but their separate doors still have unknown sweeps.

KNABSTRUP manual Rev. 1 pp. 9, 12, 14, 20–21 additionally dimensions the fixed/moving single
rails as 300 mm: the retained rear roller translates along at most that fixed rail length.
TRAPPEDAL Rev. 5 p. 21 instead installs and turns two physical stops after its non-telescopic
wooden drawer is inserted. Its retained level drawer cannot travel beyond the containing desk
depth. These bounds exclude tilt-out removal, incorrect assembly, damage and disengaged stops.

The [draft clearance recommendation](clearance-heuristics.md) proposes a **60 cm assumed
standing zone beyond an open drawer**. With verified T ≤ D, a ratio-only policy can reserve
**max(2D, 120) cm**, because that is at least D + 60 and therefore at least T + 60. This gives
120 cm for MICKE and the normalized JYSK depths, and 130 cm for the cabinet MALM drawer alone.
The draft is not a manufacturer specification, physical test or approved ergonomics standard.
**max(D, 60) does not add standing space beyond the open drawer.** Do not apply a drawer-only
number to a product whose hinged door still has an unknown envelope.

A full front operating strip can also collide with a desk's intended chair. Chair pairing,
removing/repositioning the chair, sequential use, reachable entry and human standing/headroom
need an explicit supported model and validation. Furniture height under a slope does not
establish headroom for the person opening a drawer or standing from a chair.

## Configuration and installation details

TRAPPEDAL's manufacturer drawing on p. 2 says **950×480×763 mm**. The cached product pages and
candidates say **48×95×76 cm**. The front is the 95 cm drawer/knee edge, so canonical depth must
be 48 cm before applying a ratio. The 763 mm versus 76 cm height discrepancy is retained as a
conflict. If the team accepts the manual's conservative envelope, 76.3 cm rounds outward to
77 cm; this review did not make that decision or edit the candidates.

Both JYSK families explicitly require permanent wall attachment and separately selected
wall screws/plugs (TRAPPEDAL p. 7, KNABSTRUP p. 5). KALLAX AA-2703433-1 p. 2 likewise requires
wall fixing. None establishes the quantitative minimum/maximum wall gap or overhead assembly
clearance required by the current WallAnchoringEvidence type. Unknown gaps remain unknown;
zero is not inferred. Actual wall type, restraint location and permission remain room inputs.

KALLAX's **76.5×159×146.5 cm** rectangle follows the shelf-width/projecting-table arrangement.
Sitting at the free narrow end can retain those axes, whereas sitting along a long tabletop
edge changes the canonical front and swaps width/depth. Shelf anchoring and retrieval sides
must rotate consistently. The tabletop obstructs some direct cubby access; a single generic
front-access flag would not demonstrate those cubbies are reachable. The upright open
configuration excludes optional inserts and the manual's alternative horizontal shelf setup.

MITTZON is not the powered sit/stand variant: height changes require leg reassembly, and
closed height ranges from 65–85 cm. The current maximum-height envelope is conservative for
the fixed worktop, but does not establish the height of an opened cable lid. Manufacturer text
expressly describes a compartment with a lid and tray access from above and the sides. Main
worktop motion zero is supportable; whole-product motion zero still needs a scoped decision
or further opening/removal evidence. No invented rear or overhead service gap is supplied.

The four combinations' listed packages include the following components; these are already
included in the sold combination and must not be charged again as extra purchases:

| Combination | Included article IDs × quantity |
| --- | --- |
| KALLAX/LAGKAPTEN 294.816.59 | KALLAX 802.758.87 ×1; LAGKAPTEN 104.606.66 ×1; INLÄGG 505.223.75 ×1; OLOV 102.643.02 ×2 |
| KALLAX/LAGKAPTEN 594.816.67 | KALLAX 003.245.18 ×1; LAGKAPTEN 504.606.69 ×1; INLÄGG 505.223.75 ×1; OLOV 102.643.02 ×2 |
| MITTZON 395.258.51 | Top 505.278.15 ×1; frame 305.279.20 ×1; rear module 105.312.68 ×1 |
| MITTZON 495.281.18 | Top 505.277.59 ×1; frame 705.279.23 ×1; rear module 305.312.67 ×1 |

Bare MICKE, MALM, TONSTAD, BRYTNING and MITTZON construction supports freestanding installation
for the reviewed configuration; full manuals contain no mandatory wall-restraint step for those
bare desks. The MICKE high add-on is explicitly excluded: the source requires its combination
to stand against a wall. BRYTNING's source safety advice (care PDF pp. 4–5) remains relevant:
age 7+, no placement near child hazards such as blinds/stairs, 50 kg evenly distributed maximum
and no more than 15 kg concentrated. This review does not certify compliance with any standard.

## Validation and handoff

All 16 original candidate files remain byte-identical. Their original cached page hashes,
25 manual receipts/byte lengths, per-variant manual membership and three inspected image
hashes were checked. Both the 16 originals and in-memory copies with the suggested typed
fields validate against CatalogueProduct. Every suggested clearance and wall_anchoring field
remains null; no draft assumption became a production value.

Only this Markdown and its JSON manifest are proposed repository additions. There were no
runtime/schema/candidate changes, model calls, database writes or external service writes.
No full regression/UI suite was rerun for evidence-only additions. No physical room/furniture
measurements, human review, policy/product approval, stock verification or delivery quotation
was performed. Existing catalogue eligibility gates still apply.
