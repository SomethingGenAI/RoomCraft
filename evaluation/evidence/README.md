# Saved development evidence — 4 December 2026

The latest [full-remaining-allowance run](dev-core-full-remaining-2026-12-04/summary.json)
releases **58/60** development plans after core `edd3e60` was merged as `fbcb39d`.
It retains all 60 original case/input hashes, all 22 raw input-file hashes and the
same limits. The earlier **60/60** run and source diagnosis below retain their bytes.

These are development fixtures and diagnostics. They do not establish held-out K1–K6,
physical fit, catalogue truth, human style preference or user acceptance. The
original eight files were published from saved runs without repeating them. Original source
records and all eight saved artifact files retain their existing bytes;
[publication.json](publication.json) records their SHA-256 hashes.
The explicitly authorized follow-up ran the existing development benchmark once
for the core change; it made no model/source call and opened no held-out records.

## Earlier engine requests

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

## Full remaining allowance comparison

Core `edd3e60` gives each solve the full remaining shared time/candidate allowance,
including its initial attempt. An exhausted request stops before removal or
substitution; an early unresolved result remains explicitly unknown feasibility.
Only `solver/src/roomcraft_solver/recovery.py` changed among recorded Python
source hashes. The placement/checker/input hashes are unchanged.

The new run uses the existing CLI with the same 20 development rooms and three
budgets, three seconds, 40 candidates, one worker and seed zero. Its clean
manifest binds merge head `fbcb39d`; raw artifacts were first written to the
ignored run directory, then copied here byte-for-byte.

| Observation | Earlier 4 December | Full remaining allowance |
| --- | ---: | ---: |
| Requests / released / repeat-check passes | 60 / 60 / 60 | 60 / 58 / 58 |
| Initial successes / successes after one optional removal | 36 / 24 | 38 / 20 |
| Unresolved search-limit requests | 0 | 2 |
| Median / p95 engine seconds | 0.0428216 / 0.2566873 | 0.0691598 / 0.3765124 |
| Model calls / engine-only API cost | 0 / EUR0 | 0 / EUR0 |

The [60-row comparison](dev-core-full-remaining-2026-12-04/comparison.json)
retains all cases and identifies both effects. At EUR500/EUR900, gen001282 slope
now keeps the optional wardrobe, verifying the entire selection on its initial
attempt after 11 candidates. The old run removed that wardrobe after ten candidates.
At EUR500/EUR900, gen003715 radiator instead uses all 40 candidates and stops
without a plan or removal; the old run verified a three-item selection after
optional removal. Those two regressions stay in the denominator.

Neither failed request establishes infeasibility. Stored walkway findings describe
rejected candidates, not a proof that no full selection fits. The full-allowance
policy improves optional retention in two requests while reducing plans found
in two others. This single observation does not establish a general timing or
success-rate effect. No tuning or additional trial was performed.

[publication-full-remaining.json](publication-full-remaining.json) records the
new files and preserved hashes of all eight older artifacts. The earlier
`validation.json` remains a historical check at the previous code version;
[validation-full-remaining.json](validation-full-remaining.json) records the
current exact-input/hash, summary and 58-plan rechecks. Source-policy and
product-checker diagnostics below are unchanged and were not rerun.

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
