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
