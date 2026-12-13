# Five proposed fixed-bed recipes

Source-backed research prepared on 29 November 2026. **None is approved or solver-eligible.**
The [JSON manifest](fixed-bed-recipes-2026-11-29.json) contains five real-schema derivations
and proposed fields, not extra copies of the base catalogue records. The base records and
existing NEIDEN recipe were not changed by this task.

| Base variant | Additional purchases only | Dated goods subtotal | Conservative W × D × H bound, cm |
| --- | --- | ---: | --- |
| SLATTUM 00571245 | ÅGOTNES 20480843, 140 × 200 × 10, ×1 | €99 + €60 = **€159** | 144 × 206 × 95 |
| TÄRNKULLEN 19564339 | ÅGOTNES 20480843, 140 × 200 × 10, ×1 | €249 + €60 = **€309** | 159 × 210 × 126 |
| RAMNEFJÄLL 19627247 | ÅGOTNES 10480848, 160 × 200 × 10, ×1 | €229 + €80 = **€309** | 174 × 210 × 114 |
| FÅGELFJÄLLET 20607154 | LURÖY 50160208, 70 × 200 × 4, ×2; ÅGOTNES 20480843 ×1 | €149 + 2 × €25 + €60 = **€259** | 152 × 207 × 115 |
| GULLABERG 80608122 | Existing LURÖY 90160211, 90 × 200 × 4, ×2; ÅBYGDA 60481478, 180 × 200 × 16, ×1 | €299 + 2 × €25 + €299 = **€648** | 191 × 208 × 133 |

Prices exclude unknown delivery. Base prices retain their 28 November observation dates;
new component observations are dated 29 November UTC. The reused 90 cm slats retain their
28 November source date. No price was refreshed by changing its timestamp. Stock is unknown
for the intended destination. These are structural configurations, not a shopping promise,
comfort recommendation, or claim that the chosen mattress is the cheapest available.

## Exact component observations

Five new candidates were produced directly by the existing IKEA extractor and validated
against the shared CatalogueProduct schema:

- [ÅGOTNES 20480843](https://www.ikea.com/de/de/p/agotnes-schaummatratze-fest-hellblau-20480843/): 140 × 200 × 10 cm, €60.
- [ÅGOTNES 10480848](https://www.ikea.com/de/de/p/agotnes-schaummatratze-fest-hellblau-10480848/): 160 × 200 × 10 cm, €80.
- [LURÖY 50160208](https://www.ikea.com/de/de/p/luroey-federholzrahmen-50160208/): 70 × 200 × 4 cm, €25 per half. Two serve a 140 cm frame, explicitly stated by the source.
- [LURÖY 30160209](https://www.ikea.com/de/de/p/luroey-federholzrahmen-30160209/): 80 × 200 × 4 cm, €25 per half. This is evidence for RAMNEFJÄLL's included pair, not an additional purchase in that recipe.
- [ÅBYGDA 60481478](https://www.ikea.com/de/de/p/abygda-schaummatratze-mittelfest-weiss-60481478/): 180 × 200 × 16 cm, €299.

The original cached ÅGOTNES selector supplied exact 140 and 160 cm links but listed no 180 cm
variant. A checked ÅFJÄLL page also listed no 180 cm variant. The sourced ÅBYGDA selector
supplied its exact 180 cm link. The 90 cm ÅFJÄLL and ÅBYGDA pages were discovery observations
only and were not added to the catalogue. GULLABERG's complete recipe is substantially more
expensive; a cheaper full-width alternative remains further research, not an invented SKU.

Candidate files live under components/. They preserve extracted assembled axes, EUR amounts,
ordinary-offer validity, source excerpts and timestamps, package quantities, image URLs,
and unknown destination availability/delivery. No image bytes were fetched or image hash
fabricated. Mattress height uses assembled **Stärke**, never rolled package diameter. Raw
cylindrical packaging and its enclosing shipping box remain packaging evidence. The mattress
source says full volume develops after approximately 72 hours.

## Included parts and topology

SLATTUM includes its beam and slats in the one article price. TÄRNKULLEN includes one frame,
one cover and two 70 cm LURÖY halves; RAMNEFJÄLL includes one frame, one cover and two 80 cm
LURÖY halves. Those slats/covers are not charged again. FÅGELFJÄLLET and GULLABERG include
their centre beam but explicitly sell slats and mattress separately. Proposed quantities
count articles, not the number of package cards. No optional storage boxes are selected.

The exact TÄRNKULLEN page identifies **00587637 as the upholstered frame** and **00584672 as
the cover** via its subproduct names and links. Earlier bed-use research reversed these roles.
This proposal uses the source-supported roles and records the correction; quantities and the
bundle price are unchanged. Owners were notified separately; this task did not rewrite
historical research or another agent's base-record changes.

Cached assembly manuals were visually checked on existing contact-sheet pages:
SLATTUM pages 1–2 and 11–16; TÄRNKULLEN 1–2 and 15–20; RAMNEFJÄLL 1–2 and 11–16;
FÅGELFJÄLLET and GULLABERG 1–2 and 27–32. Empty end pages do not supply evidence. The source
ledger names exact revisions, receipt hashes and narrower pages supporting each construction
claim. Unlisted pages were not visually reviewed by this task.

The drawings establish internal support ledges/centre beams and side-by-side slat halves.
They establish topology only: no pixels are scaled into dimensions. The support plane is
bounded by the source frame maximum, yielding these conservative upper bounds:

- SLATTUM: sourced complete article includes its supplied base; 85 + 10 = 95 cm.
- TÄRNKULLEN: 112 + 4 + 10 = 126 cm.
- RAMNEFJÄLL: 100 + 4 + 10 = 114 cm.
- FÅGELFJÄLLET: 101 + 4 + 10 = 115 cm.
- GULLABERG: 113 + 4 + 16 = 133 cm.

The two slat halves are side by side; their 4 cm heights are added **once**. Counting included
LURÖY height on top of the entire frame bound is deliberately conservative. Width accounts
for both half-widths and the full mattress width; depth accounts for their sourced length.
Matching nominal openings and manufacturer slat-use notes support centered installation.
A different base/mattress, topper, riser, optional box, or nonstandard configuration needs a
new recipe. These upper bounds may reject a low-roof location where a measured bed would fit.
They do not establish the actual mattress support plane or sleeping height.

## Validation and remaining work

The proposed AssemblyEvidence/AssemblyPart payloads are typed and schema-valid. Each was
applied only to an in-memory copy of its exact base record and passed through the real
catalogue validator with the existing unapproved draft policy and no delivery rules. All five
remain **ineligible with no solver snapshot**. Required delivery references for every extra
purchase remain null and appear in validation failures.

Checks covered five new extractor replays, exact base identity/dimension/price/package
replays, 20 source-byte and receipt-hash pairs, matching nominal mattress/slat sizes,
quantities, decimal EUR-to-cent arithmetic and all five upper-bound formulas. No runtime or
schema changed; no new application tests, paid model calls, or held-out data were needed.
Seven ordinary public product GETs succeeded, initially spaced by 1.1 seconds; the remainder
of the twelve-request allowance was unused. No cart/account/order requests, new manuals, or
image acquisitions were made. Full source bytes and working scripts stay in ignored caches;
only bounded evidence and the provenance ledger are retained here.

Each recipe still needs configured approach sides and an accepted human-use clearance policy,
installation review, destination fulfilment and shipping, agreed freshness/style-tag policy,
and content-bound human catalogue review. No generic bed allowance or no-motion clearance
was activated. Source geometry does not establish sitting-up headroom, physical usability,
comfort, assembly path, or real room fit.

| Date | Operator / model | Work | Checks | Human review |
| --- | --- | --- | --- | --- |
| 29 Nov 2026 | Nam Tran / Codex, exact model unknown | Five new component observations and five proposed fixed-bed recipes; sourced quantities, cost and conservative height arithmetic | Existing extractor/schema replays; 20 source/receipt hashes; five actual catalogue eligibility checks, all blocked without snapshots; JSON and whitespace checks | Pending; no physical measurements, approval or UAT claimed |
