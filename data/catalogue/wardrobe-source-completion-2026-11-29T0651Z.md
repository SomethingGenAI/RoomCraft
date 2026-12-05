# Wardrobe manual source completion — 29 November 2026

The nine wardrobe candidates previously marked product_page_triage_only now have a
visual review of their exact linked assembly manuals. **Nine candidates gained front
access evidence and construction notes; zero gained numeric clearance, installation
bounds or approval. All nine still fail catalogue eligibility.** This is AI source
interpretation pending human review, not a physical or usability test.

The [follow-up manifest](wardrobe-source-completion-2026-11-29T0651Z.json) records the
exact candidate revisions, source URLs, original observation times, PDF retrieval
receipts, SHA-256 byte hashes, inspected page numbers, applied evidence and eligibility
issues. The [historical review](wardrobe-use-review-2026-11-28.md) and its JSON remain
unchanged. Its page-only labels describe that earlier review, not this completed pass.

## Acquisition and inspection scope

Ten bounded read-only GETs retrieved official IKEA manuals successfully (HTTP 200),
with a 32 MiB limit, 30-second timeout, at most two concurrent downloads and no retries.
Each URL was verified inside its exact previously saved product page, whose byte hash
and older observation time were retained. No product-page refresh, component purchase,
account, cart, provider or public import action occurred.

The ten URLs resolve to **eight distinct byte sequences and 388 unique PDF pages**
(472 pages counting duplicated variant manuals). Every page was visually inspected
in numbered contact sheets; relevant construction, fastening and mechanism details
were inspected on readable page renders. Text extraction was used to check statements
and search numeric labels; it was not substituted for the construction drawings.
GULLABERG's two variant downloads are byte-identical, as are BRIMNES's two downloads.
Applicability was checked from each exact variant's linked URL before reusing the
same manual inspection. Both different VISTHUS manuals were inspected independently.

Full PDFs, saved HTML, extracted text and renders remain in ignored caches under
.roomcraft-cache/wardrobe-source-completion-2026-11-29T0651Z/ and
.roomcraft-cache/catalogue-pages/. The committed evidence contains only facts,
interpretations and receipts. Exact claim-to-page mappings are in the manifest and
candidate use_evidence, with all new observations dated to the manual retrieval.

| Candidate | Exact manual / pages | Source-supported mechanism and components | Unresolved geometry |
| --- | --- | --- | --- |
| KLEPPSTAD 00441758 | AA-2165937-4, 36 pages; hardware pp7–8, doors/rod/shelves pp30–35, attachment pp24–29 | Three separately hinged doors, supplied knobs, rod and shelf compartments; rear top restraint and above-cabinet tool access | Individual leaf/pivot/knob sweep; numeric rear gap and overhead allowance |
| GULLABERG grey 00609903, white 80609904 | AA-2667074-1, 48 pages; hardware pp8–13, doors/drawers pp40–47, attachment pp28–39 | Three hinged doors and two external lower drawers on fixed roller runners; rod/shelves/knobs. The extra knobs/hooks on p41 are inside the upper cabinet | Door sweep, knob projection, drawer travel; rear-spacer gap and overhead allowance |
| ANKARUDDEN 50626250 | AA-2615997-6, 52 pages; sliding leaves pp35–45, drawers pp46–52, attachment pp25–34 | Two sliding leaves with track stops/retainers and two external lower drawers on fixed roller runners; handles, rods and shelves | Drawer extension and handle envelope; rear/top bracket and overhead bounds |
| RAKKESTAD 70453762 | AA-2213860-4, 36 pages; hardware pp7–8, doors/rod/shelves pp31–35, attachment pp24–30 | Three separately hinged doors, nine hinges and three supplied knobs; rear top restraint and above-cabinet tool access | Individual leaf/pivot/knob sweep; numeric rear gap and overhead allowance |
| RÅDMANSÖ 70593606 | AA-2556564-5, 44 pages; rod/shelves pp31–34, drawers pp35–38, sliding leaf pp39–44, attachment pp23–28 | One sliding door, included knob and four drawers on fixed roller runners. Stops on pp29–30 belong to the sliding-door track | Drawer extension and knob envelope; rear-spacer gap and overhead allowance |
| BRIMNES black 80400476, grey 90602803 | AA-2114674-4, 36 pages; hardware pp8–9, doors/rod/shelf pp29–34, attachment pp23–28 | Two hinged doors, six hinges, two supplied long handles, rod and shelf | Door/handle sweep; numeric rear gap and overhead allowance; sold-pack wall-fixing conflict below |
| VISTHUS 90493446 | AA-2314782-1 and AA-2731432-1, 68 pages each; old pp60–67 / newer pp59–66 distinguish drawer constructions | Three hinged leaves, four fixed-roller drawers and two floor-wheeled bottom drawers; handles, rod and shelves. Both manuals show mirrored internal arrangements with the same retrieval face | Door/handle sweep; rail and floor-wheel travel/retention; rear-spacer gap and overhead allowance; sold-pack/manual applicability |

## Findings that must survive integration

A sliding-door label cannot justify zero front clearance when the wardrobe also has
external drawers. ANKARUDDEN and RÅDMANSÖ have both mechanisms. For GULLABERG, both
hinged doors and drawers need an envelope. The inspected fixed roller construction
is useful evidence, but the cabinet's overall depth alone is not a sourced numeric
travel distance including handles and retention.

VISTHUS must keep its two drawer types separate. In AA-2731432-1, pp61–62 show four
floor wheels per bottom drawer and small rear-side fittings; pp65–66 show the separate
rail drawers and tilted insertion. AA-2314782-1 shows the corresponding operations on
pp62–63 and pp66–67. The bottom drawers are rolled straight into the bottom openings.
Neither review establishes a numeric pull-out limit or positive retention for those
floor-wheeled drawers. The product-page phrase “Schubladen mit Ausziehsperre” does not
identify an operating limit for every drawer. In particular, the **STOP pictogram on
old p65 / newer p64 concerns seating the drawer-back panel during assembly**; it is
not a drawer-travel stop measurement. No fixed-rail heuristic was applied to the
floor-wheeled configuration.

BRIMNES's exact product pages say wall screws/plugs are separately available, while
manual p2 explicitly describes supplied screws/plugs and p8 depicts the hardware.
VISTHUS's exact page likewise says separately available, while both linked hardware
lists depict wall screws/plugs. Those contradictions remain visible. Existing
complete_for_use: false stays false for these three records. The other six retain
null: documenting included rods, handles and shelves does not approve wall-specific
fixing suitability or completeness. No new component SKU or cost was invented.

All nine require wall restraint. Rear spacers, top brackets and tools shown in drawings
do not supply minimum/maximum gaps or numeric overhead clearance. Drill diameters and
hole depths are not installation-clearance measurements. Horizontal carcass assembly
followed by lifting upright also does not establish a tested assembly path under a
sloping ceiling. No measurements were scaled from drawings; no equal-leaf dimensions,
opening angles, zero gaps or unrelated-variant bounds were assumed.

## Applied changes and checks

Only access_sides, access_evidence and appended use_evidence changed in each of
the nine candidate JSONs. The front is the door/drawer retrieval face; width/depth
remain in the existing source axes. This access classification is separate from
quantifying movement. Existing evidence entries, completeness flags, installation
class, price/dimensions/style/image/fulfilment observations, observation dates and
null approvals are preserved exactly as JSON values. Numeric clearance and
wall_anchoring remain unset.

Validation used the real CatalogueProduct schema and validate_catalogue gate
with the unchanged, unapproved draft-beta-policy.json, postcode 80331, the manifest's
explicit as_of time, and no invented delivery rules. **9/9 records parse; 0/9 are
eligible; 0 snapshots are released.** The access-evidence/access-side missing issues
are resolved; required completeness, clearance, anchoring, approval, style and
commerce issues remain in the per-product gate results. Candidate old/new byte hashes,
the three-field change allowlist, all ten PDF receipt hashes/lengths, the nine exact
product-page hashes/links and unchanged historical review bytes were checked.
The whitespace check passed for this work. The broad project suite was not repeated
for these source-only edits.

Remaining work is source or physical evidence for the unresolved envelopes and mounting
quantities, exact sold-pack/fixing conflict resolution, agreed human-use policy, product
review, and applicable fresh destination/delivery evidence. No human evidence, policy
acceptance or product approval is claimed by this batch.
