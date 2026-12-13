# NEIDEN complete-bed assembly research

An exact frame/base/mattress configuration is now documented with official IKEA Germany
sources: **one NEIDEN 403.952.45, one LURÖY 901.602.11 and one ÅGOTNES 004.808.58**.
The observed product subtotal is **€135 excluding delivery**. A conservative configured
envelope is **94 × 205 × 79 cm**; 79 cm is a source-derived upper bound, not a measured
assembled height. This remains research pending review, with no product approval or
eligible solver input. Existing frame/slat candidates were not changed. The subsequent
importer fix added a separate unapproved mattress component, described below.

The [evidence record](neiden-assembly-research-2026-11-28.json) contains source URLs, actual
retrieval times, hashes, three schema-valid unapproved observations, compatibility evidence,
the bound's derivation and the originally discovered importer gaps. That historical JSON
remains unchanged. Full sources and rendered documents are
ignored in `.roomcraft-cache/neiden-assembly-2026-11-28/`.

## Exact configuration and source facts

| Quantity | Exact source | Assembled source dimensions | Observed ordinary price |
| --- | --- | --- | --- |
| 1 | [NEIDEN pine frame 403.952.45](https://www.ikea.com/de/de/p/neiden-bettgestell-kiefer-40395245/) | 94 cm wide × 205 cm long; headboard 65 cm, footboard 30 cm; intended mattress 90 × 200 cm | €70 |
| 1 | [LURÖY slatted base 901.602.11](https://www.ikea.com/de/de/p/luroey-federholzrahmen-90160211/) | 90 × 200 × 4 cm | €25 |
| 1 | [ÅGOTNES firm light-blue foam mattress 004.808.58](https://www.ikea.com/de/de/p/agotnes-schaummatratze-fest-hellblau-00480858/) | 90 × 200 cm; **Stärke 10 cm** | €40 |

The frame and slat pages were retrieved at 21:19 UTC on 28 November 2026; the mattress and
other source times are retained individually in the evidence record. These observations
do not establish current destination stock, freshness approval or delivered cost.

The official [NEIDEN/LURÖY combination 592.486.12](https://www.ikea.com/de/de/p/neiden-bettgestell-kiefer-luroey-s59248612/)
independently lists exactly one frame 403.952.45 and one base 901.602.11 in its two package
groups, for €95. Its note says LURÖY is included in the price but separately packed.
Therefore the proposed recipe uses either the two individual purchases (€70 + €25), or
the €95 shop combination, **never both**; then add the one €40 mattress.

Compatibility is supported by matching 90 × 200 cm nominal mattress/base sizes, LURÖY's
explicit suitability for one 90 × 200 cm IKEA frame, the exact manufacturer combination
and ÅGOTNES's instruction to complement it with a slatted base. NEIDEN requests a base
at most 4 cm thick to keep the slats hidden; this LURÖY is exactly 4 cm.

The configuration excludes pillows, bedding, toppers/protectors, risers, storage boxes and
assembly tools/services. It is a structurally complete bed recipe, not an assertion of
personal comfort, an all-inclusive bedroom budget or a guarantee that no household extras
are needed. The mattress page mentions about 72 hours for full volume; its linked care
manual says approximately 3–4 days for final shape/size. Use the expanded 10 cm specification,
not the compressed shipping roll, for the envelope.

## Assembly topology and conservative height

Codex visually reviewed all 16 pages of the linked official
[NEIDEN manual AA-2044866-4](https://www.ikea.com/de/de/assembly_instructions/neiden-bettgestell-kiefer__AA-2044866-4-2.pdf).
It shows a fixed floor-standing frame, side support ledges and an included wooden middle
cross-support. Page 11 installs that cross-support; no separate SKORVA purchase is shown.
Pages 12–13 distinguish framed bases from roll slats. The roll-slat path uses four supplied
locating dowels and unrolls the slats onto supports inside the frame. No wall attachment,
storage drawer, lift or extension mechanism appears in the assembly. These are AI visual
interpretations of the drawings, not manufacturer quotations or human approval.

The following bound uses that supported stacking relationship, rather than adding the
heights of unrelated products:

1. The support ledges/cross-support are part of the frame, whose maximum height is 65 cm.
   Their support plane therefore lies no higher than 65 cm above the floor. Its exact
   installed height is not given numerically in the examined sources.
2. Place the specified 4 cm-high base on those supports: its top is at most 69 cm.
3. Place the single 10 cm mattress on that base: its top is at most 79 cm.
4. Include the frame itself: `H ≤ max(65, 65 + 4 + 10) = 79 cm`.

For the centred, correctly aligned installation, the 90 × 200 cm components sit within
the frame's 94 × 205 cm footprint. The proposed enclosing rectangle is therefore
`max(94, 90, 90) × max(205, 200, 200) × 79 = 94 × 205 × 79 cm`. This deliberately
overestimates the sleeping surface height; it avoids guessing the support plane from
the drawing's pixel scale. A tighter total-height claim was not established.

Store the derivation and its conservative meaning with any future assembly dimensions.
Changing the mattress/base, adding a topper or risers, or using an offset/non-standard
installation invalidates this recipe. This bound addresses the furniture envelope only;
it does not establish a person's sleeping, sitting or standing headroom under a sloped roof.

## Originally discovered ingestion gaps

At the initial research stage, the importer successfully parsed the frame, slats and
manufacturer combination. The ÅGOTNES page exposed two reproducible gaps:

- **Assembled thickness:** JSON-LD has width/depth but no height; its assembled measurement
  list says `Stärke: 10 cm`. `_ikea_dimensions` then ignored that label and returned
  `None`. The initial research observation mapped this mattress-specific thickness manually,
  retaining the raw label/value.
- **Cylindrical package:** the one package is `Länge 104 cm`, `Durchmesser 30 cm`,
  `Gewicht 5.20 kg`. The package extractor raised `missing or unsupported package measurement`.
  A 30 × 104 × 30 cm enclosing box can be derived for a roll with these dimensions, but
  the raw cylindrical shape must remain explicit. This derivation was originally research
  only, not a physically rectangular carton measurement or a delivery quote.

The research JSON embeds a manually assembled, schema-valid mattress observation with
`fulfilment: null`, preserving the package facts separately. It is **not** an importer
success or an import-ready `AssemblyEvidence`: each part still lacks a reviewed delivery
rule and destination availability. All observations retain `approval: null`.

## Subsequent importer fixes and re-extraction

The two cases are now implemented and tested without changing the shared schema:

- The explicit caller category `bed_mattress` permits assembled `Stärke` to supply overall
  mattress height. The raw label/value and category mapping remain in dimension evidence.
  Missing/other categories and product titles cannot enable the mapping. Invalid thickness
  or any conflicting/unreadable supplied overall height rejects extraction. Equivalent units
  reconcile exactly; unrelated adjustable-chair maximum-height handling is unchanged.
- Exact package labels `Länge`, `Durchmesser` and `Gewicht` (or `Gewicht bis zu`) produce a
  conservative diameter × length × diameter transport box. Evidence retains all raw labels,
  the cylindrical shape, axis mapping and the explicit warning that this is not an actual
  rectangular carton. Mixed rectangular/cylindrical labels or missing/invalid diameter reject
  extraction. Existing rectangular-package evidence retains its previous representation.

The saved real ÅGOTNES source now reproduces the new
[unapproved component](components/ikea_00480858.json): assembled **90 × 200 × 10 cm**,
ordinary product price **€40**, one cylindrical package with a **30 × 104 × 30 cm**
enclosing box and **5.20 kg** mass. The box volume is 93,600 cm³ for conservative transport
checks, not a measurement of the roll's physical volume. The
[re-extraction manifest](mattress-component-reextraction-2026-11-28.json) binds original
HTML/receipt hashes, original retrieval timestamp, parser/schema hashes, candidate bytes
and the unchanged historical research JSON. Re-extraction does not renew source freshness.

Validation: **251 relevant tests passed** across source/packaging extraction, refresh,
fulfilment, assembly, delivery quotation and delivery conditions. The new transport
integration cases exercise exact and fractional source units, conservative rounding,
package quantities, valid boundary values and limits one unit below them. Both the quote
function and independent budget checker enforce every box dimension, longest side, volume
and weight. Fixtures and approvals in these tests are explicitly synthetic; they establish
code behaviour, not a real delivery service's acceptance.

Remaining work is to review the recipe/bound, associate sourced delivery terms, apply the
bed access/use policy, agree style/freshness requirements and obtain content-bound review.
The component remains `approval: null`, with no delivery rule, completeness or installation
approval. A [later availability-only source update](minimal-selection-fulfilment-2026-11-28.md)
adds positive dated home-delivery observations for all three SKUs at postcode 80331, preserving
the original price/dimension dates. It does not establish an order fee or approve the recipe.
Physical usability and mattress comfort remain untested.
