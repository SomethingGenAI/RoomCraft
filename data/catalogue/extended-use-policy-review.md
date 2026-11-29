# Proposed fixed and dimension-derived use allowances

**Unapproved proposal, 29 November 2026.** The separate
[v2 policy](draft-extended-use-policy.json) retains v1's freshness limits, 24 source-attribute
tokens and chair rule, and adds three explicit use rules. The original
[v1 review](beta-policy-review.md) and its policy bytes are unchanged. Acceptance of v1
would not accept these additions or approve individual products.

| Rule | Proposed reservation | Required construction evidence |
| --- | --- | --- |
| Fixed chair, retained from v1 | Rear `max(ceil(D), 60 cm)` | Reviewed fixed chair; straight pull-back only, no swivel/tilt/recline/folding. |
| Fixed/open storage, new | 60 cm at each configured retrieval side | No operating mechanism on that side; a fixed allowance cannot replace an unknown door/drawer envelope. |
| Fixed complete bed, new | 80 cm at each configured long approach side | Exact frame/base/mattress recipe without storage, lifts, wheels or transformation. |
| Stopped ordinary drawer, new | Front `max(ceil(2D), 120 cm)` | Complete front movement bound `T ≤ D`, supported by the exact source measurement or reviewed mechanism; no unbounded additional mechanism. |

`D` is complete assembled depth, never package or drawer-interior depth. For the drawer
rule, `max(2D,120) ≥ D+60 ≥ T+60`; the added 60 cm is an assumed standing zone. A drawer
measurement does not bound a separate hinged leaf, external hook or wheeled unit.

The 60 cm storage/standing values are provisional engineering choices. The bed's 80 cm
rounds general retailer advice of 76 cm upwards; applying it only to selected sides is
our configuration choice. The sources and actual findings are in
[clearance research](clearance-heuristics.md) and [desk construction](desk-use-review-2026-11-28.md).
The schema's `validation_evidence` URLs are contextual/source references here, not a claim
that those publishers or real participants validated these formulas. None is an ergonomic,
accessibility, human-headroom or physical-usability certification.

## Exact fixed allowances in code

`ClearanceHeuristic.method = fixed_allowance` requires an explicit `allowance_cm`. It
does not derive a fictitious ratio from the furniture dimensions. The compiler can apply
it at the front or through an explicitly named left/back/right rule and always marks the
result as assumed. Category, evidence, complete-side and current product/policy review
requirements still apply. A different allowance changes the policy/catalogue identity.

The method asserts source-reviewed mechanically fixed construction on the affected side.
It cannot quantify an unknown mechanism, and its front form rejects conflicting travel/leaf
fields. Code validates these assertions and approval identities; the controlled catalogue
review must establish their truth from the sources. No new agent authority is introduced.

## Six concrete bed configurations

The [integration manifest](fixed-bed-use-integration-2026-11-29.json) applies the same
**draft both-long-side profile** to NEIDEN, SLATTUM, TÄRNKULLEN, RAMNEFJÄLL, FÅGELFJÄLLET
and GULLABERG. Their existing complete recipes and conservative heights are unchanged.
Both local left and right sides need a route and each reserves 80 cm. This is an explicit
conservative profile, not an inference about how many people use a particular bed.
Head/foot mechanical extension stays zero; foot-end circulation and headboard direction
are not inferred. A one-sided or other configuration needs its own reviewed facts.

The five newer frame records now also state freestanding, fixed construction. Inspection
of 76 additional assembly pages completes the previous partial review of their five
frame manuals; the eight-page TÄRNKULLEN cover manual retains its earlier full review.
One shared care-leaflet page was additionally viewed for English/German care guidance.
That is 77 newly viewed pages, not new source downloads or physical observations. NEIDEN's
earlier full construction review is reused. The manifest distinguishes earlier and new
page coverage, exact cached source/receipt hashes and every changed candidate field.

Under the real compiler and unapproved v2 policy, all six derive 80 cm on each long side
with `assumed = true`, and **all six remain ineligible with no solver snapshot**. Original
dimensions, assembly recipes, components, prices, availability dates, packaging, images,
tags, approvals and historical source records are preserved. Delivery facts, accepted
policy, content-bound review and physical checks remain outstanding. No real buyable
plan, test-room result or human approval is supplied by this proposal.

## Seventeen fixed open shelves

The later [shelf integration](fixed-shelf-use-integration-2026-11-29.json) binds the draft
60 cm front-approach rule to the 17 exact fixed open configurations from the existing
[shelf construction review](storage-use-review-2026-11-28.md). The front mechanical
extension remains zero; the added 60 cm is explicitly assumed space for retrieval.
Original source interpretation, dates and zero-mechanism scope remain in the evidence.
The two BRIMNES shelves with drawers are unchanged and cannot inherit this fixed-use rule.

All 17 derive `front_cm = 60`, unchanged zero mechanical extension on the other sides,
and `assumed = true` under the actual compiler. All remain ineligible. No wall gap, mounting
overhead, missing fixing purchase, standing headroom or physical retrieval result is supplied.
Completeness, access sides, dimensions, prices, source attributes and approvals are unchanged.
This reuses prior manual review; it is not a new visual inspection or retailer observation.

## Six stopped drawer configurations

The [drawer integration](stopped-drawer-integration-2026-11-29.json) now binds the existing
draft drawer rule to six exact configurations. Source review supports ordinary retained
forward movement and the complete closed front, including plain/integral grip details:

| Configuration | Conditional translation bound | Draft front reservation |
| --- | --- | --- |
| MICKE 60484764 | At most 50 cm, from the single fixed rail within the desk | 120 cm |
| TRAPPEDAL 3601094 and 3601264 | At most 48 cm, with fitted stops retained | 120 cm |
| KNABSTRUP 3630134 and 3630135 | At most 30 cm, from labelled 300 mm single-stage rails | 120 cm |
| KULLEN 00309235 | At most 40 cm, from the fixed-slot/retained-screw arrangement | 120 cm |

These are conservative conditional bounds, not measured strokes. No extra side/back
mechanical extension occurs in the reviewed fixed assemblies during ordinary straight
opening. The 60 cm human-space component remains a policy assumption. Stops must be
correctly assembled; removal, extra handles/accessories, standing headroom and simultaneous
chair use are outside this interpretation. Products with other unknown mechanisms are excluded.

KULLEN also gains explicit source-backed front access; its previously empty access list
was not silently treated as front. Other fields, including all completeness, installation,
height-discrepancy, price and approval facts, are preserved. All six derive assumed 120 cm
front clearance under the real compiler and **all six remain ineligible**. The JYSK desks
and KULLEN still lack numeric wall-anchoring evidence.
