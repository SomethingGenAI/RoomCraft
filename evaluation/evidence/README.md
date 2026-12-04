# Saved development evidence — 4 December 2026

These are development fixtures and diagnostics. They do not establish held-out K1–K6,
physical fit, catalogue truth, human style preference or user acceptance. No benchmark,
provider call or source acquisition was repeated to publish them. Original source
records and all eight saved artifact files retain their existing bytes;
[publication.json](publication.json) records their SHA-256 hashes.

## Engine requests

[dev-core-2026-12-04](dev-core-2026-12-04/summary.json) contains all **60 requests**:
20 development source groups, each at EUR250/EUR500/EUR900, using four synthetic
products and authored room augmentations. All 60 released plans passed a repeated
release check. The legacy `independently_passed` field means this consistency
recheck; it is not an additional independent K1 experiment.

Thirty-six requests passed initially; 24 passed after one deterministic removal of
an optional item. No agent/model was involved. The earlier saved 2 December run
remains **58/60**, including two unresolved radiator requests; the new run uses
the bounded recovery correction at commit `7365410`. These are separate observations,
not a retrospective repair or a full agent comparison.

Saved median/p95 engine time is 0.0428216/0.2566873 seconds with three seconds,
40 candidates, one worker and seed zero. API/model cost is zero for this engine
scope; product API, database, embeddings, browser and provider work are excluded.

## Original source discrepancy

The separate [source comparison](source-core-2026-12-04/summary.json) retains
every original development room in its denominator.

| Observation | Exact denominator |
| --- | ---: |
| Source-policy audit passed | 20/20 rooms |
| Representable integer-cm product-checker fixtures | 9/20 rooms |
| Product diagnostic passed | 5/9 checked rooms; 5/20 requested rooms |
| Product diagnostic failed | 4/9 checked rooms, with 5 NO_WALKWAY findings |
| Conversion unrepresentable | 11/20 rooms |
| Unexpected source/checker errors | 0/20 rooms |
| Source items/windows audited | 122 items / 30 windows |
| Elevated source items excluded from product diagnostic | 20/122 items |
| Floor items actually checked in representable rooms | 49 items across 9 rooms |

**Quantization:** the [diagnostic rows](source-core-2026-12-04/diagnostics.json)
identify 16 outward-rounded item boundaries across the 11 unrepresentable rooms.
Room extents round inward; item extrema round outward. Five records fail
nonnegative Placement validation and six fail room containment. Eight of these
rooms also have tiny raw boundary overruns, at most 0.00000713 cm, below the source
containment tolerance of 0.0001 cm. Three have no raw overrun but become outside
after conservative integer rounding. These are representation/tolerance
differences, not proof that the original source layout violates product geometry.
Clamping coordinates, shrinking furniture, enlarging rooms or importing source
tolerances into the production checker would change the claim being checked.
Faithful original-layout coverage remains an unmet requirement for team review.

**Access:** source rules exempt chairs/nightstands and allow any-side access to
other target items. The product diagnostic requires each included item's declared
front, with swept edges and final approach checked continuously on a 5 cm grid.
The source audit samples free vertices/adjacency and a nearest entrance; matching
the nominal 50 cm body width does not make these methods equivalent. The source
door audit also samples 13 angles and three radii, rather than guaranteeing the
entire swing. No production predicates were changed.

Twenty saved [single-side probes](source-core-2026-12-04/access-side-probes.json)
change only one target item's declared side per probe, keeping all geometry fixed.
They are counterfactual diagnosis, not repaired plans or accepted access policies.

| Source / target | Original front | Other sides with target access | Entire diagnostic passes on another side |
| --- | --- | --- | --- |
| gen000000 / chair source_7 | Fails | left, back, right | Yes |
| gen002226 / nightstand source_1 | Fails | none | No |
| gen001295 / nightstand source_1 | Fails | none | No |
| gen001295 / bookshelf source_4 | Fails | left | No; nightstand still fails |
| gen001172 / chair source_7 | Fails | left, back | Yes |

The two nightstands fail on every tested side under the unchanged product
diagnostic. Source exemptions and the different route/approach checks explain
why source acceptance is insufficient; the probes do not isolate every effect
of rounding, entrance sampling or route discretization. The bookshelf's left
side being reachable supports a declared-side difference for that target only.

## Publication validation and remaining evidence

[validation.json](validation.json) records offline checks of the saved artifacts:
recorded code/input hashes, all 60 rebuilt development request identities, release
report/context identity, 60 saved plans, nine saved source reports, both summaries
and all 20 access-side probes. Rechecking saved inputs makes no solver/model call
and adds no timing measurement. It does not strengthen the experiment's scope.

The manifest's historical `git_dirty` values remain unchanged: false for the
engine run, true for the source run. Matching recorded Python/input hashes,
rather than rewriting that metadata, establishes the captured code identity.
The publication scan found no credential patterns, email addresses or private
absolute local paths in these eight files; no sanitization was needed.

The byte-preserved 29 November raw LLM-only development outputs and the sanitized
historical 2 December engine manifest are prepared on the separate compatible
branch `ROO-40/raw-baseline-dev-evidence`, under `evaluation/evidence/`. Raw LLM
grades stay failed: three requests, one room, three budgets, zero passing layouts.
Those singleton-product authored fixtures are not a paired real-agent or final
KPI comparison. Only the historical engine manifest's private path keys change.

Required remaining evidence includes faithful source coverage/methodology review,
held-out authorization and evaluation, ten actual measured rooms with five physical
checks, reviewed human language cases, two edit raters, K4/CLIP comparisons and
eligible-user UAT. Publication neither closes ROO-22 nor certifies a full freeze.
