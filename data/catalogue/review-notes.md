# Candidate review findings — 28 November 2026

Source observations and implementation findings, not product/policy approval. Catalogue owners:
Nam/Luis (A); shared contract reviewer: Ishani (B). None of these observations establish physical
safety, current destination stock or a buyable plan. All 98 candidates remain unapproved.

## Components and installation

| Exact source | Observed requirement | Consequence / next evidence |
| --- | --- | --- |
| [NEIDEN 403.952.45](https://www.ikea.com/de/de/p/neiden-bettgestell-kiefer-40395245/) | “Federholzrahmen, Matratze und Bettwäsche sind separat erhältlich.” The product notes specify a slatted base at most 4 cm thick for it to remain hidden within the frame. | The observed €70 is a frame price. Acquire compatible slats/mattress, their full prices and assembled envelope before treating this as a usable bed. The 4 cm note is not a measurement of an included component. |
| [BILLY 002.638.50](https://www.ikea.com/de/de/p/billy-buecherregal-weiss-00263850/) | “Das Produkt muss sicher verankert werden.” Notes require enough space between the top and ceiling to anchor it to the wall. | Freestanding placement is unsupported. Exact mounting side/offset and installation clearance need evidence; wall suitability and permission need human confirmation. An assembled footprint/height check alone cannot validate installation, including under a roof slope. |
| [BRIMNES 590.991.36](https://www.ikea.com/de/de/p/brimnes-bettgestell-kopfteil-und-schublade-weiss-s59099136/) | “Das Kopfteil muss mit dem beigepackten Beschlag an der Wand befestigt werden.” Slats/mattress are separate; SKORVA is included in price but separately packed. | Preserve the combination identity and distinguish included separately packed components from additional purchases. Headboard attachment is a hard installation requirement, not a soft against-wall preference. |
| [HEMNES 903.493.26](https://www.ikea.com/de/de/p/hemnes-tagesbettgestell-3-schubladen-weiss-90349326/) | Two 80×200 cm mattresses are needed; notes distinguish stacked single-bed use from extended double-bed use. Slats are included. | The closed frame alone does not cover its extended operating envelope or full usable cost. Do not price only one mattress or infer drawer/extension clearance from its title. |

The versioned candidate records preserve the exact URLs, acquisition times and source excerpts.
Browser inspection confirmed the NEIDEN component statement and BILLY anchoring/overhead notes.
Cached-source enrichment added notes for all 98 candidates without updating any original price,
dimension or image observations. A keyword audit flagged mounting-related language in 45 records
(19 shelves, 12 storage units, 11 wardrobes, 2 desks and 1 bed). These are **review flags**, not
45 approved classifications; absence of a matching keyword does not establish freestanding use.
JYSK notes currently cover selected technical rows; exact assembly/safety documents still need review.

Code now requires sourced component/installation evidence and a content-bound installation
review. Floor-standing wall anchoring now has separately implemented solver/checker support for
sourced attachment side, gap limits and overhead plus user-confirmed wall spans. Unknown,
elevated wall-mounted and other unsupported installation types cannot release snapshots.
The real candidates still lack reviewed numeric requirements; geometry support does not
approve them or establish structural safety. No default drilling permission or overhead
allowance has been invented. A fresh observation resets installation/anchoring/completeness
conclusions. See [the implemented contract](../../solver/README.md#wall-anchoring-and-installation).

The software now supports reviewed complete assembly recipes and independent component
cost/delivery reconstruction. The [component manifest](component-acquisition-2026-11-28.json)
adds the actual LURÖY 901.602.11 source: EUR 25, 90×200×4 cm, linked from NEIDEN's official page.
This is a separate unapproved part observation. Selecting the mattress, establishing the full
usable envelope, confirming quantity/compatibility and delivery, and reviewing the complete
recipe remain necessary before any of these frames can enter a buyable verified plan.

## Fixed-desk construction reviewed from official instructions

The [construction review manifest](construction-review-2026-11-28.json) adds source-backed,
**unapproved** construction, access-side and completeness classifications for nine desks.
Codex inspected the linked official assembly PDFs; this is AI source curation, not a human
approval, physical test or claim of ergonomic suitability. The manual bytes, receipts and
rendered contact sheets are retained under the ignored `.roomcraft-cache/catalogue-manuals/`.
The manifest chains the packaging-stage candidate hashes to each updated record.

| Exact candidate | Reviewed construction | Front and configuration |
| --- | --- | --- |
| IKEA TORALD 904.939.55 | Fixed top and open shelf, side panels and rear cross braces; complete floor-standing assembly in AA-2292844-5, pp. 1–8. | Open 65 cm seating edge, opposite the rear braces; bare desk. |
| IKEA KALLAX 005.824.42 | Fixed desk with open cubbies; both mirrored assembly options in AA-2713546-1, pp. 1–36. | Open 111 cm seating/cubby edge; optional doors, drawers and inserts excluded. |
| IKEA LAGKAPTEN/ADILS 594.172.52 and 694.168.84 | Exact sold combinations each include one top and four ADILS legs; AA-844478-7, pp. 1–8, shows fixed mounting and initial foot levelling. | Respectively 140 cm and 120 cm seating edges, 60 cm deep; bare desks at the declared 73 cm height. The long edges are equivalent. |
| IKEA UTESPELARE 805.076.27 and 105.715.32 | AA-2262321-2, pp. 1–12, shows screw-fixed leg height and tabletop orientation; changing either requires assembly work. Both exact variant links returned identical manual bytes. | 160 cm seated edge opposite the rear mesh, 80 cm deep. Existing sourced maximum height of 78 cm covers the six 68–78 cm settings; equipment/monitor arms excluded. |
| JYSK ASTRUP 3650044 and 3650045 | Exact IDs in manuals 5246701/5246702; fixed top, side frames, rails and rear cross braces, pp. 1–11. | Respectively 120 cm and 60 cm open seating edges opposite the braces; 60 cm and 40 cm deep. |
| JYSK STAUNING 3670089 | Manual 8150358, Rev.5 dated 04.11.2025, pp. 1–15: fixed top/frame, initial foot levelling and 40 kg distributed load limit. Earlier linked Rev.1 manual also retained. | Open 120 cm seating edge, 60 cm deep; bare desk at the declared 75 cm height. |

The `no_motion` records establish zero **furniture operating projection** from these fixed
constructions. They do not turn chair pull-back, approach width, setup/levelling motion or
seated knee clearance into zero. `access_sides: [front]` records the seated approach side;
the production access policy and suitability still need review. A candidate's
`complete_for_use: true` means the specified bare desk is included in the observed sale,
not that optional storage, a chair or other room furniture is included.

Four raw source axis mappings needed correction: LAGKAPTEN/ADILS 594.172.52 and all three
JYSK desks above used the retailer's short dimension as “width”. Their candidate dimensions
now place the long seating edge along local width and the front-to-back extent along depth.
The original raw values and observation dates remain in evidence; only the mapping changes.
The generic extractor still preserves retailer axes, so future refresh must receive this
same orientation review before approval. No solver/checker convention changed.

The LAGKAPTEN pages also contain promotional video descriptions mentioning drawer units,
although these exact combinations list a tabletop and four legs. That text was excluded
from the reviewed component configuration; exact combination/package identity and the
linked assembly instructions decide these records. Do not infer components from generic
promotional imagery or video alternative text.

All nine keep `approval: null`, unknown destination availability, no delivery-rule identity
and empty style tags. They are **not solver eligible**. Prices, price timestamps, images,
embedding identities and packaging observations are unchanged. Remaining release dependencies
include product review, style vocabulary/tags, a reviewed policy and destination-specific
availability/delivery. The other 89 candidates still await construction/access review;
swivel/reclining chairs cannot inherit this no-motion classification.
The two MITTZON desks were not given a no-motion record: their source descriptions include
a cable-management compartment with a lid. Its operating envelope still needs inspection.

## Delivery observations

[IKEA Germany delivery service](https://www.ikea.com/de/de/customer-service/services/delivery/),
read in Chrome on 28 November 2026, publishes distinct conditions:

- Parcel: normal price €4.99 below 16 kg or €19.99 for 16–30 kg; maximum 60×60×120 cm;
  €15 minimum order, plus item eligibility. Member prices differ. Assembled dimensions cannot
  prove package size/weight or eligibility.
- Standard kerbside: normal price €59, subject to simultaneous limits on order weight/volume
  and each package's weight, volume and length. This is not a universal furniture-order tariff.
- Standard delivery into a room: normal fees €89/€99/€159 across published order-value bands.
  The headings say “bis 400”, “bis 1000” and “ab 1000”; the exact €1,000 boundary remains
  ambiguous in those headings. The opened footnote also says
  reduced-price/second-chance goods use original goods value plus a packaging charge, and
  orders above 3,000 kg require an agreed price. These conditions need representation/review
  before installing a tariff.
- The site says available services, times and prices are shown during ordering. Destination,
  eligible goods, possible split deliveries and special conditions remain material.

The anonymous product page was checked with demo postcode **80331**; it displayed home delivery
and München-Brunnthal pickup options, but no complete priced order was established. No cart,
purchase or account was created. This observation has not been promoted to catalogue availability
or a delivery rule.

Implementation following this review now supports per-order/per-item flat fees, explicit
price bands, sourced reference values/surcharges and simultaneous package/order limits, with
independent reconstruction and bounded selection recovery. Unknown pricing coverage has no
fallback. These capabilities do not supply the missing source facts or approve the public tariff.
Exact price-band boundaries, weight-priced service choice, complete package evidence, split-order
conditions and applicable destination quotes remain outstanding. No member status, universal
€4.99 delivery, or universal free shipping is assumed. See [the delivery contract](README.md#conditional-delivery-quotation).

## Packaging evidence acquired from the saved pages

The next source pass reconciled the explicit package cards and declared counts for every one
of the 91 IKEA candidates (191 cards, 223 units), with source/candidate hashes preserved in
[the packaging manifest](packaging-evidence-2026-11-28.json). These are observed source facts,
not human approval or confirmation of complete usable furniture. Existing facts/observation
dates and image identities were preserved.

LAGKAPTEN/ADILS 594.172.52 lists one tabletop and four legs: two measurement cards represent
five package units. BRIMNES 590.991.36 lists five packages across its headboard, three frame
boxes and middle beam. The parser reconciles counts and numbered cards instead of counting
only rows or treating every component quantity as one. BILLY's source package (30×206×13 cm,
36.85 kg) was also inspected visually in Chrome; it exceeds both the advertised kerbside
per-package length (200 cm) and weight (31.5 kg) ceilings. No delivery option was purchased
or quoted for a full order.

JYSK partial observations remain source notes. Four products provide an unassembled size,
generic weight and count of one package; these labels do not establish gross packed mass.
One product has no package count, and two lack both weight and count. Do not treat missing
packing weight as product weight plus an invented allowance. Reference-price and surcharge
terms, destination/service applicability, installation and other catalogue review remain open.
