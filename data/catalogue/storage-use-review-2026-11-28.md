# Shelf construction and use review — 28 November 2026

The 19 existing shelf variants have now been reviewed against their exact official assembly
manuals: **17 fixed open shelves and 2 BRIMNES shelves with two moving drawers**. All 19
require wall anchoring. This is source curation pending human review; no candidate, policy,
approval, price/stock timestamp or database record was changed.

The [evidence manifest](storage-use-review-2026-11-28.json) records each unchanged candidate
hash, exact product page/manual links, source acquisition dates, PDF hashes, diagram pages
and interpretation. All 19 cached page hashes matched the previous acquisition evidence.
All 19 exact manual URLs returned complete HTTP 200 PDFs; repeated document IDs across
colour variants also had identical acquired bytes. The 11 distinct manuals contain 212
pages, rendered and visually inspected as contact sheets, with mounting text checked in
English/German. Raw pages, PDFs, receipts and images remain ignored under
`.roomcraft-cache/storage-use-review-2026-11-28/`.

Only the current product's labelled assembly-document anchors were used. Unrelated BESTÅ
and METOD manuals embedded in recommendation data on two BILLY pages were excluded.

## Exact configurations and mounting evidence

Dimensions below are the existing source width × depth × height in centimetres. The review
retains those axes. The canonical front is the open retrieval face opposite the rear panel;
BRIMNES drawer handles and forward travel are on that same front. Optional doors, inserts,
extension units and adjoining furniture are excluded. “Fixed” describes ordinary use after
assembly; adjustable shelf positions and levelling feet still need setup space.

| Exact variants | Source dimensions | Manual revision; useful pages | Construction and anchoring interpretation |
| --- | --- | --- | --- |
| BILLY white `00263850` | 80 × 28 × 202 | AA-1823127-9; pp. 6, 12–14 | Open shelves; two slotted L-brackets over the top panel to the rear wall. |
| BILLY walnut `10508625`, oak `20477379` | 40 × 28 × 106 | AA-2287622-4; pp. 7, 12–15 | Open shelves; two brackets below the upper panel, secured through the upper interior. |
| BILLY oak `10508932`, walnut `50508652` | 80 × 28 × 202 | AA-2289108-3; pp. 7, 14–16 | Open shelves; two top L-brackets. |
| BILLY walnut `30508648` | 80 × 28 × 106 | AA-2289105-4; pp. 7, 13–15 | Open shelves; two brackets below the upper panel. |
| BILLY blue `40594928`, walnut `80508641` | 40 × 28 × 202 | AA-2287624-3; pp. 7, 14–16 | Open shelves; two top L-brackets. The walnut page separately specifies a 205 cm minimum ceiling. |
| HEMNES `20452294`, `40596159`, `60413502`, `90371765` | 90 × 37 × 197 | AA-2326990-3; pp. 6, 23–28 | Open shelves; level feet first, then secure two top brackets. |
| SKRUVBY black-blue `20520354`, white `40503546` | 60 × 37.5 × 140 | AA-2313530-5; pp. 7–8, 16–24 | Open shelves; two rear fixing points reached from the front interior, with spacer/no-spacer and long/short screw alternatives. |
| BAGGEBO `20436713` | 50 × 25 × 160 | AA-2235394-5; pp. 10, 13, 18–19 | Open shelves fixed to side panels; two adjustable slotted brackets below the upper shelf at the rear sides. |
| GNEDBY `40277143` | 20 × 17 × 202 | AA-987289-9; pp. 12, 16–18 | Open media shelves; standalone configuration uses one top wall bracket. The adjacent-shelf connection option is excluded. |
| BRIMNES black `40301223`, white `90301225` | 60 × 35 × 190 | AA-1357641-10; pp. 7–8, 19–26 | Open upper shelves plus two supplied drawers on paired roller runners; two top wall brackets. |
| GERSBY `70261131` | 60 × 24 × 180 | AA-987869-12; pp. 7, 11–12 | Open shelves; two top wall brackets. |

The supplied parts and completed diagrams establish a complete **shelf body configuration**,
not a ready-to-use installation. For 17 variants, the manuals expressly exclude wall screws
and plugs. Those fixings require appropriate selection and cost evidence for the actual wall.
SKRUVBY supplies fixings: p. 20 says they cover most solid/hollow walls, with screws without
plugs for solid wood, and calls for professional advice when uncertain. That does not certify
an unknown room wall or make additional fixings universally unnecessary.

## Clearance assumptions and the remaining numeric gaps

For the 17 confirmed open configurations, normal-use **mechanical extension is zero** in each
direction: the bodies have no doors, drawers or other extending mechanisms. Human retrieval
still needs room. The prospective [open-storage rule](clearance-heuristics.md#category-recommendations)
would reserve **60 cm at the front**, explicitly as an unapproved single-user approach
assumption. This is neither an IKEA specification nor physical/ergonomic validation. No
clearance field or policy was changed by this review.

The two BRIMNES variants cannot receive that open-shelf rule. Their drawings establish
straight forward drawer motion, but neither product measurements nor the reviewed manual
quantify maximum front projection. If a reviewer establishes `T ≤ D`, including handles and
the installed stops, the conditional draft `max(ceil(2D), 120)` would give 120 cm for the
source depth of 35 cm. That remains an assumed use-space bound; it is not a measured 120 cm
drawer travel and is not approved here. Measure or source the projection first.

**None of the 19 has a complete numeric wall-anchor record yet.** The drawings establish
which side attaches and how. They do not quantify an allowed rear-gap interval or sufficient
extra installation height. A bracket slot, depicted flush wall or inside-access screw is
insufficient evidence for a numeric zero. SKRUVBY's 8/3 mm drill diameters and 70/approximately
30 mm drilling depths are hole specifications, not wall gaps or overhead clearance.

The exact walnut BILLY `80508641` product page says “Erfordert eine Deckenhöhe von mind.
205 cm.” Its source body height is 202 cm, so 3 cm is the arithmetic difference. The page
also separately requires enough space above the unit for anchoring. Preserve the 205 cm
minimum as a useful lower bound; the subtraction alone does not prove that a 3 cm allowance
suffices for the bracket, tools or assembly route. Do not transfer this statement to the
blue variant merely because it shares the body manual.

## Concrete validation and integration work

For each exact mounting arrangement, obtain manufacturer dimensions or a documented
installation measurement of the allowed rear-gap interval, hardware protrusion and required
hand/tool space. Measure from the same outer rear body plane used by the solver. Include
skirting, spacers and levelling settings; record which bracket/screw arrangement was used.
The manifest points to the relevant diagram pages, so this can be done by configuration
group with explicit checks before applying a measurement to another variant.

Separately confirm the room's wall material, safe fixing locations and permission to drill.
Those structural and permission checks cannot be replaced by geometry. The solver can
later check the reviewed numeric gap, overhead envelope and permitted wall span; it does
not certify wall strength or select anchors.

For the approach rule, tape out the front footprint and 60 cm depth and observe standing,
bending and retrieval at useful shelf heights. Check lateral shoulder space, especially
beside the 20 cm-wide GNEDBY; a strip as narrow as the shelf is not proof of human fit.
Check the approach route and standing headroom under slopes separately from furniture
height. For BRIMNES, test both fully opened drawers without lifting/removing them and retain
their maximum projection plus the human use zone. No such physical tests were performed.

Once the missing installation numbers and use policy are reviewed, these source
classifications can be added to the candidates without changing their old price/image/stock
observation dates. Products still require reviewed style tags, destination availability,
delivery terms, policy and approval. Shelving stays in scope; the remaining work is specific
installation/clearance evidence rather than a blanket exclusion of anchored furniture.

Validation checked all 19 candidates against the shared schema, the unchanged candidate
hashes, cached-page/manual hashes, exact source-link bindings, 19/11 acquisition/group counts,
the 17/2 mechanism split and null approvals. This batch made no model calls, candidate
changes, source freshness claims, participant claims or product approvals.
