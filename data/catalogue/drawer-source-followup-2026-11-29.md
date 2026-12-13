# Drawer source completion — 29 November 2026

The twelve drawer units previously covered only by product-page triage now have an exact
assembly-manual follow-up. Fourteen official PDFs were acquired with hashes and receipts
(484 pages). All pages were indexed as thumbnails; **only the readable pages listed in the
[manifest](drawer-source-followup-2026-11-29.json) were inspected in detail**. This is AI source
interpretation pending human review, not a physical test or product approval.

The follow-up supersedes only the twelve storage records' page-only construction and
completeness observations in [the earlier review](wardrobe-use-review-2026-11-28.md).
It preserves each historical candidate hash, the current pre-edit hash and the follow-up hash.
The earlier review and its original timestamps remain unchanged.

## Applied candidate changes

| Exact article | Source drawer extension | Manual finding and change |
| --- | ---: | --- |
| KULLEN 003.092.35 | Not stated | Fixed slotted guides and explicitly retained stop screws support the conditional bound below. Six supplied drawer/front assemblies; furniture component completeness recorded. |
| RÅDMANSÖ 205.936.04 | 22.9 cm | Separate cabinet/drawer roller rails, included knobs and adjustable feet; furniture component completeness recorded. |
| FÅGELFJÄLLET 205.986.06 | 24.7 cm | Roller rails, supplied cup pulls and linked drawer controller; furniture component completeness recorded. |
| LASTARE 205.993.52 | 20.5 cm | Corrected source height from 100 to **100.7 cm with supplied feet**. The maximum foot adjustment is still unknown. Handles are separate, so completeness remains false. |
| STOREMOLLA 305.717.72 | 26 cm | Extending under-drawer guides with catches, supplied knobs, five adjustable feet and wall-fixing-linked unlocking; furniture component completeness recorded. |
| HAVSTA 305.994.79 | 23.4 cm | Extending under-drawer guides, included knobs/base and adjustable feet; furniture component completeness recorded for the chest alone. An upper cabinet shown in the manual is an optional different configuration. |
| BRIMNES 306.028.01 | 21.2 cm | Roller rails, supplied handles and glass front; furniture component completeness recorded. Existing glass-edge warnings retained. |
| KILBERGET 706.099.14 | 21.9 cm | Roller rails, supplied knobs/floor caps and wall-fixing-linked drawer control; furniture component completeness recorded. |
| HEMNES 706.107.38 | 29.4 cm | Both carcass and separate drawer manuals reviewed; roller rails and six supplied knobs identify the complete furniture assembly. |
| NORDLI 792.117.02 | Not stated | Exact saved bundle: one top/base 203.660.03 and four two-drawer modules 603.658.55. Both manuals reviewed; bundle completeness recorded. Extending-guide stroke remains unknown. |
| ANKARUDDEN 806.271.49 | 21 cm | Roller rails, supplied full-width drawer grip strips and protective caps; furniture component completeness recorded. |
| LILLBERGET 806.304.77 | 20.0 cm | Roller rails, supplied drawer fronts and linked controller; furniture component completeness recorded. |

The ten extension values come from the exact product pages' **Schubladenauszug** field,
rechecked against cached HTML. They are distinct from **Schubladentiefe (innen)** and retain
their original 28 November observations. They are stored as source notes, not as approved
clearances. Their datum, coverage of all drawer sizes and relationship to the complete handle
and standing/retrieval envelope still need review.

Eleven complete_for_use flags now describe the furniture components supplied by the selected
article or bundle. They do not establish suitable wall fasteners for a particular substrate,
safe installation, full geometric clearance or physical usability. Required installation and
catalogue checks still block release. Optional felt pads, organisers and optional upper units
are not silently added to a purchase.

### Conditional KULLEN bound

AA-2239075-3 p8 identifies fixed guide 149842, p10 mounts it inside the cabinet side, and
pp36–37 require stop screw 102323 to stay inside its slot. In correctly assembled, retained
horizontal use, the drawer's screw can translate no farther than the fixed slot. Therefore:

**drawer translation T ≤ fixed slot length ≤ complete cabinet depth D = 40 cm.**

This uses the inspected connection topology and the sourced cabinet depth, not scaled drawing
pixels or the 34 cm internal drawer depth. It is a derived conservative bound pending review
and physical confirmation, not an exact manufacturer stroke. It excludes removed stops,
dismantling and user space. The candidate's full clearance remains null. The same proof is
**not** transferred to NORDLI's extending guides; its 37 cm internal depth does not establish
maximum extension.

## Exact inspection scope

Numbers below are PDF page numbers, not assembly step numbers. Each manual's URL, byte count,
acquisition date, hash and receipt/cache path are in the manifest. Thumbnail indexing of other
pages is not counted as detailed inspection.

| Article / manual | Readable visual pages |
| --- | --- |
| KULLEN AA-2239075-3 | 8, 10, 12, 26, 27, 34, 35, 36, 37 |
| RÅDMANSÖ AA-2555066-7 | 8, 18, 21, 31, 32 |
| FÅGELFJÄLLET AA-2622614-2 | 8, 10, 23, 35, 36 |
| LASTARE AA-2590407-8 | 11, 12, 23, 28, 41, 44 |
| STOREMOLLA AA-2484089-4 | 9, 24, 25, 30, 41, 44 |
| HAVSTA AA-2578724-4 | 8, 28, 32, 36, 37, 40 |
| BRIMNES AA-2019978-10 | 8, 10, 21, 23, 27, 28 |
| KILBERGET AA-2622577-3 | 8, 12, 30, 31, 36, 38 |
| HEMNES AA-2129457-9 | 9, 14, 26, 27, 28 |
| HEMNES AA-2542325-1 | 3, 9, 10 |
| NORDLI AA-2026086-4 | 8, 9, 10, 11, 20, 23 |
| NORDLI AA-2015956-5 | 3, 5, 15, 16, 17, 18 |
| ANKARUDDEN AA-2616084-2 | 9, 11, 25, 31, 35, 37 |
| LILLBERGET AA-2629174-4 | 8, 10, 21, 26, 38, 40 |

## Remaining limits and validation

All twelve still require wall restraint. The manuals show slotted brackets, straps or spacer
arrangements, but the inspected evidence does not establish the complete numeric allowable
rear-gap interval or installation/maintenance overhead. HEMNES's 4 cm wall-hole locating mark
is not one of those clearances. Drawer interlocks do not remove the anchoring requirement.
These unknowns remain null, as do all full clearances and approvals. No retailer source
approves our proposed standing-space allowance.

Shared Pydantic validation passed for all twelve records. The real catalogue validator was
replayed before and after at one recorded instant for postcode 80331, using the captured,
unapproved draft beta policy: **zero eligible products and zero released solver snapshots**.
The manifest preserves exact assessments. Original price, availability, fulfilment, delivery,
style, image, identity and approval data are unchanged; original use notes remain an exact
prefix. Candidate/page/manual hashes and the untouched historical manifest were checked.

Focused checks: **145 passed** with:

    uv run pytest api/tests/test_catalogue.py api/tests/test_catalogue_sources.py api/tests/test_catalogue_clearance.py -q

Scoped git diff --check passed. No model calls, policy approvals, external writes, cart actions
or held-out evaluation occurred. Ignored original PDFs, receipts, before-images and readable
renders remain under .roomcraft-cache/drawer-source-followup-2026-11-29/.
