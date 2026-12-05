# Saved development evidence — 4 December 2026

The [five-candidate recovery-reserve comparison](../data/dev-core-recovery-2026-12-04/README.md)
releases **60/60** development plans with either 40 or 20 initial candidates.
The earlier [full-remaining-allowance run](dev-core-full-remaining-2026-12-04/summary.json)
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

The raw baseline and historical engine evidence are included below. The validation
manifest retains the original core checks under `core_evidence_publication_validation`;
those historical checks are not a claim of replay against the merged code.

Required remaining evidence includes faithful source coverage/methodology review,
held-out authorization and evaluation, ten actual measured rooms with five physical
checks, reviewed human language cases, two edit raters, K4/CLIP comparisons and
eligible-user UAT. Publication neither closes ROO-22 nor certifies a full freeze.

## Preserved development baseline evidence

This publication copies saved development artifacts. It adds no provider, solver
or grader call and does not open held-out data.
[publication.json](publication.json) records source and published SHA-256 hashes
for the 15 baseline/historical engine files and the single sanitization transformation.
The same manifest retains the eight original core-evidence file hashes separately.

### Raw LLM-only failures, 29 November 2026

[baseline-dev-20261129T135139462870Z](baseline-dev-20261129T135139462870Z/summary.json)
contains three requests for one development room at EUR250/EUR500/EUR900.
All three raw responses failed their saved checker grades; zero of three passed.
All three separately recorded engine references passed. Raw violations include
door swing and walkway failures, plus one overlap and one clearance finding.
Violation counts are findings, not additional requests.

All **12 baseline files retain their original bytes**: inputs, rendered prompts,
raw calls, manifest, results and summary. Coordinates, optional omissions, failures,
token usage, historical grades and engine references were not repaired or regraded.
Prompt `llm_only_v1.txt`, Gemini `gemini-3.8-flash`, API v1, low thinking and the
original manifest's dirty-checkout/code hashes remain recorded. Reported-token
cost is US$0.00961050 across the three calls, a historical estimate rather than
billing evidence or current EUR/K6 spend.

The fixture has authored wishes and four synthetic products with singleton pools.
It demonstrates saved baseline execution, not real product/style selection, a
same-model B-agent comparison, held-out K1–K6, CLIP, human ratings or UAT.
It is separate from the 60-request development engine runs. Do not combine their
different room/request denominators into a paired performance claim.

### Historical engine run, 2 December 2026

[review-20261202-door-safe](review-20261202-door-safe/summary.json) retains
all 60 requests across 20 development rooms. Its result remains **58/60 released**,
with two unresolved gen003715 radiator requests at EUR500/EUR900; neither is
proven infeasible. Its `independently_passed` field means a repeated release
checker consistency check, not another independent K1 experiment.

Requests and summary retain their original bytes. The manifest alone normalizes
22 private absolute `input_files` keys to repository-relative paths. Digest values,
other fields, historical base commit `37c6195` and `git_dirty: true` remain unchanged.
The original manifest's hash and the sanitized manifest's hash are both recorded.
No original file in the source worktree was changed.

The core development runs and source diagnosis described above are now included
in this same checkout. Their denominators and configurations remain separate.

### Integrity and replay limitations

[validation.json](validation.json) records all 15 publication hashes, exact
input/call/prompt relationships for three raw observations, their outcome/violation/
cost aggregates, schema validation of 60 historical engine records and their
recomputed summary. No credential patterns or private absolute paths remain in
these published files. This review is bounded to the synthetic development records.

The raw baseline records retain null `feng_shui` fields from their historical
optional schema. The current lean `BaselineResult` intentionally rejects those
extra fields. Use a matching optional-schema checkout for typed replay; do not
remove fields from raw evidence to make a current validator accept it. Saved
JSON/call/prompt integrity and the original failed grades remain inspectable.
The current optional-schema engineering checkout can read the three records,
but its reconstructed prompt differs from the saved prompt hashes. A schema
match alone therefore does not establish compatible historical replay.
Historical dirty-checkout code hashes are provenance, not proof that the entire
original uncommitted source tree can be reconstructed from its base commit.
No current-code grade is claimed by this publication.

Physical validation, real room/language collection, reviewed labels, paired agent
execution, human style/edit ratings and eligible-user UAT remain outstanding.
This evidence does not complete ROO-22, a proposal freeze or the final evaluation.
