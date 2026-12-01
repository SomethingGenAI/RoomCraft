# Four JYSK desks: canonical axes and retained height discrepancy

Four unapproved candidates now use width across the documented drawer/seating front and
depth from front to back. **All four remain ineligible; zero solver snapshots were released.**

| Candidates | Original retailer width × length × height, cm | Canonical width × depth × height, cm |
| --- | --- | --- |
| TRAPPEDAL 3601094, 3601264 | 48 × 95 × 76 | 95 × 48 × 76.3 |
| KNABSTRUP 3630134, 3630135 | 40 × 100 × 75 | 100 × 40 × 75 |

The original dimensions and dates are preserved in each candidate's source evidence and
in the [chained normalization manifest](desk-axis-normalization-2026-11-29.json).
Canonical access now names the front shown by the drawers and knee opening. No draft
clearance heuristic was activated.

## Direct source check

The cached exact-variant product pages explicitly label their dimensions “Größe montiert”.
The original manuals were byte-checked against their acquisition receipts, and pages 1–2
of each distinct manual were visually reinspected. Cover pages list the exact two article
IDs for each family. No network call or new source acquisition was made.

- TRAPPEDAL manual 7071432, Rev. 5: pages 1–2 label the long front 950 mm, short depth
  480 mm and complete floor-to-top height 763 mm. Page 2 separately labels the smaller
  under-desk clearance; that value is not the overall height.
- KNABSTRUP manual 7315254, Rev. 1: pages 1–2 label the front 1000 mm, depth 400 mm and
  complete floor-to-top height 750 mm, consistent with the retailer's 75 cm height.

These conclusions use explicit labels and dimension-arrow endpoints, not scaled pixels.
The front/side permutation preserves each rectangular footprint's area and physical extent.

## TRAPPEDAL height remains a source discrepancy

The product pages say **76 cm assembled height**, while the manual says **763 mm overall
height**. Both refer to the complete assembled desk, rather than packaging, a drawer or
under-desk clearance. The candidate therefore keeps the conservative maximum source value,
**76.3 cm**, while explicitly retaining the original 76 cm observation and the unresolved
3 mm discrepancy. This is an unapproved source bound, not a measured physical height or a
claim that the retailer has corrected its page. Physical confirmation remains pending.

The existing whole-centimetre conversion rounds that bound outward to 77 cm. The manifest
checks the resulting 95 × 48 × 77 cm grid envelope arithmetically; it does not release that
envelope as an eligible solver item. KNABSTRUP remains 100 × 40 × 75 cm on the integer grid.

## Preserved boundaries and validation

Only dimensions and their evidence, canonical access fields, and appended source evidence
changed. Existing construction notes remain intact as historical evidence; the appended
normalization supersedes their earlier axis-pending status without erasing the height
discrepancy. Price and price date, image identity, stock, packaging, installation class,
component/completeness state, delivery fields and approvals are unchanged. Original source
observation times remain distinct from the later application time.

All four remain wall-anchored candidates with unknown numeric anchoring requirements,
unknown mechanism clearances, incomplete/unknown installed usability, no delivery rule
and no approval. No wall gap, overhead allowance, fixing cost or delivery fee was invented.

The [previous source integration](reviewed-metadata-integration-2026-11-29.json) and
[desk source review](desk-use-review-2026-11-28.json) are unchanged. Each current before-hash
matches its prior integration after-hash; original bytes are archived in ignored cache.
The new manifest records the actual before/after hashes, exact changes, preserved fields,
source/manual/render receipts and application times.

Shared-schema validation, exact fractional unit conversion, axis mapping, preserved
footprint area and outward rounding passed for all four records. The real catalogue
validator resolves their former missing-front issues while still blocking all four.
Focused regression, receipt and whitespace results are recorded in the manifest. No
broad suite, live model call, held-out evaluation, external-service write or commit was made.
