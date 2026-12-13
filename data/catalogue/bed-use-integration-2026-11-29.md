# Bed source metadata integration — 29 November 2026

**Implemented, research only; human review pending.** Eleven candidates now explicitly record
`complete_for_use: false`. The included BRIMNES headboard also records `installation: wall_anchored`.
No product approval or solver snapshot was created. NEIDEN and its existing assembly remain unchanged.

This applies the existing [bed review](bed-use-review-2026-11-28.md) and its
[source manifest](bed-use-review-2026-11-28.json); no sources were fetched or PDF pages newly inspected.
The [integration manifest](bed-use-integration-2026-11-29.json) records exact before/after hashes,
changed fields, source-review references, application times and validation. Original candidates,
policy bytes and validator results are retained in ignored
`.roomcraft-cache/bed-use-integration-2026-11-29/`.

| Candidate | Required additions / retained source findings |
| --- | --- |
| SLATTUM 00571245 | One 140×200 cm mattress. Frame, beam and slats included. |
| MALM 19175976 | One 140×200 cm mattress. Two loose wheeled boxes; 59 cm internal depth is not travel. |
| TÄRNKULLEN 19564339 | One 140×200 cm mattress. The 19 cm underbed gap is vertical, not approach clearance. |
| RAMNEFJÄLL 19627247 | One 160×200 cm mattress. The 22 cm underbed gap is vertical, not approach clearance. |
| FÅGELFJÄLLET 20607154 | Compatible slats and one 140×200 cm mattress. Optional boxes are not included. |
| STORKLINTA 39626765 | One 140×200 cm mattress. Two loose wheeled boxes; do not step on a box. Internal depth is not travel. |
| BRIMNES 59099136 | Compatible slats, one 140×200 cm mattress and wall-specific fasteners. Headboard anchoring required; four guided drawers and side shelves need access. |
| IDANÄS 80458976 | One 180×200 cm mattress, maximum 60 kg. Install mattress before operating foot-end lift; pinch/body-under-platform warnings retained. |
| GULLABERG 80608122 | Compatible slats and one 180×200 cm mattress. Optional boxes are not included. |
| SLÄKT 89227731 | Two 90×200 cm mattresses for the two sleeping places; underbed mattress maximum 10 cm thick. Wheel locks, nested drawers and strict wall-gap warning retained. |
| HEMNES 90349326 | Two 80×200 cm mattresses, stacked in single/sofa mode and side by side when extended. Connected bases cannot form independent singles; avoid one-sided pulling. |

Twenty-five source notes were appended, preserving every existing note as an exact prefix. Included
article quantities are now explicit: article units are distinct from package cards, and each
two-box set counts as one article unit. These contents are already included in the bundle price.
No additional component IDs or complete purchase recipes were invented.

The later independent recipe review found a transposition in the historical TÄRNKULLEN
component roles. Root then compared all included article roles against their cached product
pages and found two more transpositions. The current candidate notes now correctly identify:

- TÄRNKULLEN 005.846.72 as the cover and 005.876.37 as the upholstered frame.
- BRIMNES 202.287.09 as the storage headboard and 502.287.17 as the drawer frame.
- SLÄKT 003.627.51 as the underbed and 003.627.46 as the main frame.

The manifest retains erroneous intermediate bytes and explicit superseding corrections;
historical review files remain unchanged. Quantities, geometry and prices are unchanged.

The manual notes retain the exact earlier visual-review scope, including selected pages where
applicable; care-sheet text extraction is not a full visual review. Dimensions, prices, images,
stock evidence, packages, styles, delivery fields and original observation dates are unchanged.
Frame/configuration heights do not establish the height of a completed bed with mattresses or
the maximum height of a moving platform.

SLÄKT's source warning is exactly `gap <65 mm OR gap >230 mm`, equivalently
`gap <6.5 cm OR gap >23 cm`, with both endpoints excluded. It remains a source warning, not a
generic 23 cm clearance or an implemented solver constraint. IDANÄS's 20 cm assembly marks are
not room clearance; HEMNES's 160×200 cm sleeping surface and SLÄKT's 189 cm bed measurement do
not establish complete moving outer envelopes.

Still unresolved: compatible mattress/slat selections and complete heights; moving envelopes;
human operating and approach space; access-side policy; installation review for the other beds;
BRIMNES wall suitability, fasteners, numeric gap and overhead; and the existing catalogue approval,
style, delivery, freshness and destination-availability gates. No draft 80 cm approach policy,
freestanding/no-motion conclusion or numeric clearance was adopted.

Validation: all eleven persisted records pass `CatalogueProduct`; the real
`roomcraft_api.catalogue.validate_catalogue` under the captured unapproved draft policy for
80331 returns **0 eligible products and 0 solver snapshots**. All eleven report structural
incompleteness. Hash/length/URL/original-time checks passed for **36 source receipts**; hashes of
**141 unrelated catalogue files**, including NEIDEN, its embedded recipe and historical manifests,
remain unchanged. `uv run pytest api/tests/test_catalogue.py api/tests/test_catalogue_assembly.py`
passed **149 tests**. `git diff --check` and explicit new-file whitespace checks passed.
Browser and live-source checks were not applicable to this metadata-only, cached-source task.
