# Development data and engine evaluation

Implemented: a pinned dataset adapter, 20 imported development rooms, source-level
development/held-out allocation, a three-budget engine benchmark, independent rechecks and
[test-set sealing/integrity tooling](freeze.md), and the original-layout comparison below.
An [isolated LLM-only dev baseline and replay tool](baseline.md) is also implemented.
Gemini 3.8 generation now works: a first live run returned three layouts for one development
room at three budgets. All three failed independent geometry/access checks; all three code
references passed. Raw failures and a matching offline replay are retained. This small sample
does not establish general model quality or a final KPI.
An [independent local CLIP evaluator](style.md) now scores comparable development selections;
all 106 acquired catalogue images have actual CLIP vectors. Only connectivity/identical-selection
smoke checks have run, so no style superiority or human-rating claim is made.
A [paired optional feng shui comparison](../docs/feng-shui.md#measured-development-comparison-and-local-demo)
also runs on the existing dev cases via `uv run python -m evaluation.feng_shui`. Both modes
with the current standing200 policy released 49/60 standard and 51/60 enabled plans, all
independently passed; among 49 fully assessed pairs the enabled weighted penalty improved in
19, tied in 28 and worsened in two. Eleven pairs remain incomparable. Raw failures/missing
scores remain; this does not establish universal improvement or a final KPI.
The [final engine runner](final.md) now executes exact sealed room requests after the explicit
final-evaluation gate, preserving failures and all three budget slots. Only authored temporary
fixtures have tested it; the actual held-out set is not frozen. A [human collection kit](human-evaluation.md)
and [scorer](human-scores.md) prepare K3/K4/K5 arithmetic without supplying human results.
[Development language data and grading](language.md) now supplies 20 authored wishes and
20 edits, initial contexts and a strict saved-response scorer. Labels are provisional and
human-review-pending; no actual B/model predictions or extraction accuracy have been measured.
This contract belongs to evaluation, not the production API. Missing outputs remain explicit.
The [gated final language scorer](final-language.md) reuses these graders for saved responses
bound to exact frozen inputs and labels. It preserves invalid/missing case denominators and
does not generate predictions or execute edits. Only authored temporary seals have tested it.
The [gated final internal checks](final-internal.md) similarly consume sealed engine requests
and settings, then exercise the actual numeric renderer and cheaper-alternative service.
Failed sources and invalid target registrations remain explicit. These library checks do
not evaluate arbitrary B prose or supply human ratings.
The [offline report exporter](report.md) turns captured engine-dev, paired feng-shui-dev
and gated final-engine runs into reproducible Markdown/HTML tables and rate charts. It
checks saved registrations and summaries, retains failed and missing slots, and suppresses
positive rates when recorded evidence changed. Final export reads only captured sealed
copies after its explicit authorization/digest gate. It does not rerun geometry or certify KPIs.
The [cheaper-alternatives evaluator](alternatives.md) runs the actual service and independently
checks every offered replacement, retaining failed targets and missing human ratings. Only
authored synthetic cases have run; the real 20-product study is pending. The
[gated final alternative-rating scorer](final-alternative-ratings.md) binds saved ratings
to exact offers, frozen purposes and registered targets without rerunning the service.
Missing raters, failed targets and unknown registrations remain explicit; invented tests
cannot be relabelled as provided observations by changing only the captured output. The
[physical measurement scorer](physical.md) compares registered observations with explicit
uncertainty/tolerance and preserves missing checks. No real measurements have been supplied.
The [numeric explanation renderer and auditor](explanations.md) now bind code-owned fact
packets to fresh exact-input checker results. Unsupported/stale amounts stay unavailable;
arbitrary model prose and B application integration are outside this component's coverage.
The latest local development run, with explicit **200 cm standing headroom**, found
**49/60 plans**, all independently valid. Eleven requests remain recorded as search-limited.
Independent doorway calculations show nine have no possible 60 cm-wide, 200 cm-high entrance
under their authored slope; the other two radiator search limits existed under the prior policy.
All requests remain in the denominator. This is not held-out KPI or real buyable-plan evidence.
The separate [authored geometry stress suite](adversarial.md) now covers eight further
development scenarios: L-shaped rooms, inner/opposing slopes, directional use space and
60/59 cm entrance/divider routes. All 18 intended capability requests independently passed;
six deliberately undersized passages stayed blocked. These are 24 authored requests,
kept separate from the dataset benchmark and its denominator.
The [registered K4 development pairing](k4-pairing.md) preserves raw baseline failures
while separately verifying presentation layouts for the exact selections. Its current
smoke uses authored source/model evidence; live B/baseline comparisons remain pending.
The [gated final comparison adapter](final-comparison.md) now reuses these grading and
presentation paths with honest held-out labels and exact captured frozen inputs. Baseline
generation settings must be fully sealed; missing/invalid source evidence retains every
registered budget row. Only authored temporary freezes have exercised it. The latest full
integration run on 29 November passed **2,486 Python tests**, including 20 actual local
PostgreSQL tests, in 73.47 seconds, after installed/standing headroom and bed-use
integration. Registered baseline/K4 reconstructs each arm's exact quote from captured
catalogue authority while preserving raw geometry failures. Web build/lint/two tests and
schema regeneration passed for the shared-schema changes; final repository Ruff/format
(193 files), settings and whitespace checks also passed. These checks cover authored fixtures
and development behavior; they do not establish real catalogue eligibility or final KPIs. Live
generation has separate evidence above. Historical
test results, including the previously corrected flaky assertion, remain in the AI usage log.

Current standing-policy run: `artifacts/evaluation/dev-20261129T142620227051Z`, with
`synthetic_benchmark_v2`, 60 cm walkway and 200 cm standing height. It retained 49/60 released
and 49/49 independent passes; median engine time 0.0472 s, p95 1.3931 s, zero model calls.
The nine newly blocked requests are the three budgets for gen003203, gen001172 and gen001282.
Their best possible 60 cm doorway envelopes have minimum heights of 100 cm, 191.45 cm and
194.3583 cm respectively, calculated independently of placement. Empty-room diagnostic targets
were reachable without the new rule and unreachable with it. The two gen003715 radiator
search limits are unchanged. This explains a changed-policy result; it does not relabel the
recorded search-limit outcomes or repair the authored rooms. Earlier results below did not
include standing headroom and cannot establish compliance with the new rule.

The earlier recovery regression `artifacts/evaluation/dev-20261129T140357982215Z` retained
58/60 released and 58/58 independent passes, with the same two search limits below. Median
engine time was 0.0413 s and p95 0.1390 s; 18 requests used grid fallback and 269 NO_WALKWAY
candidate violations were retained. This uses the same synthetic development facts, with zero
model calls; the actual exact-basket recovery path has separate real-catalogue integration checks.

Earlier directional-clearance regression:
`artifacts/evaluation/dev-20261128T211503614697Z`: 58/60 released, 58/58 independent passes,
median 0.0405 s, p95 0.1350 s; 18 requests used grid fallback and 269 NO_WALKWAY violation
occurrences were retained. Current search limits are hf_gen003715_radiator_50000 and
hf_gen003715_radiator_90000; the previously limited gen001198 cases pass. The paired run
is artifacts/evaluation/feng-shui-dev-20261128T211819421531Z. Both runs use synthetic products
whose side/rear clearances remain zero; dedicated boundary tests cover non-front geometry.

This directory is offline evaluation code. The product API/agent/solver do not import it.
`data/synthetic-engine-profile.json` contains explicitly authored test products, prices,
fees and policy. These are never seeded into the production catalogue. The cases call
the actual solver/checker/recovery; no fake successful application or model response exists.

## Source and conversion

[Synthetic Bedroom Layouts](https://huggingface.co/datasets/Spatial1ntelligence/synthetic-bedroom-layouts),
by Spatial1ntelligence, pinned at `25e84b957e096691dc93531856561cc0c351ee37`, is licensed
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Furniture originates from
Amazon Berkeley Objects (ABO). [Attribution](data/attribution.json) retains the dataset
reference and upstream licence rows for all 92 distinct assets in these development rooms.
No meshes are bundled. The original source archives and acquisition receipts are cached
outside Git; each committed derivative records both archive hashes and transformations.

The adapter independently reads numeric NPZ arrays; it does not import or execute source
code and refuses pickle/object arrays, oversized archives and oversized array headers.
It checks shape, finiteness, class labels, source identity, rectangular room bounds and
door/window references. Unsupported data fails rather than being silently repaired.

- Source X/Z become domain x/y, source Y is height; shift the minimum X/Z to zero.
- Source item sizes are **half-extents**, retained as such in the raw evidence fields.
  No source item is automatically treated as owned furniture or a production product.
- The source's positive yaw turns its +Z front toward +X. Domain facing is negative
  yaw in degrees modulo 360. Float32 cardinal angles have a 0.00001-radian tolerance;
  non-cardinal angles are retained with unsupported domain rotation, not snapped.
- Floor room extents, ceiling and doorway width to cm; round door offset to nearest cm.
  Expand projected window intervals outward and floor sill height. Do not clamp invalid
  boundary cases. These are **quantized derivatives**, not exact original-layout results.
- Door swing/hinge come from the pinned generator: inward, hinged at the opening's higher
  source coordinate. The product's square reservation remains more conservative than
  the upstream sampled quarter-circle check.
- Elevated/ceiling items remain in source metadata; flattening them onto the floor would
  create invented collisions. The current benchmark starts with an empty adapted room.

The original-layout comparison records these source/specification differences:
the proposal says door swings are absent, but the current dataset contains a swing check;
its access check uses a 50 cm body envelope, any-side contact and exemptions for chairs
and nightstands. RoomCraft requires every explicitly declared access side, and its
development profile uses 60 cm. Do not interpret the upstream “zero violations” claim
as a measured result of RoomCraft's stricter checker. The offline source-rule audit and the
actual product-checker diagnostic are separate below; no predicate is imported from upstream.

## Original-layout comparison

Run `uv run python -m evaluation.compare_source` against the existing development archives.
It makes no network/model calls. Source IDs are checked against allocation before cache reads;
raw archive hashes and reproduced derivatives must agree. The source auditor uses original
metres, half-extents and yaw, including elevated objects. It implements oriented-box overlap,
containment, floor/support, window blocking, sampled door swing and access independently.
It neither imports nor executes the generator or its checkers. The four specification files
were re-fetched from the pinned revision and matched the cached bytes on 28 Nov; their hashes
and URLs are retained in each run manifest.

For reproducibility, the source audit follows its declared numerical/sampling policy:

- Box overlap allows 0.00001 m storage tolerance; horizontal containment uses 0.000001 m.
- Floor penetration/support thresholds are 0.005/0.02 m. Window blocking uses a 0.60 m
  wall distance and the raw sill height, without introducing a new rounding tolerance.
- Access uses the source's endpoint-inclusive grid with a nominal 0.05 m count, 0.25 m
  expansion along each box's axes, nearest free entry within seven cells, four-neighbour
  connectivity and any-side adjacency. Chairs/dressing chairs/nightstands are exempt targets
  but still block passage. Objects with bottoms above 1.2 m are excluded from access blocking.
- Door swing is sampled at 13 angles and three radii, with the same 1.2 m bottom threshold.
  These sampled checks do not establish continuous movement or a continuous swing guarantee.

A separate diagnostic calls the **actual RoomCraft independent checker**. It rounds footprint
extrema outward and the room inward to whole cm, preserves source facings, and explicitly
represents floor objects as fixed test-owned inputs. This creates no production ownership or
catalogue data and leaves the imported room unchanged. All included objects require front
access at 50 cm; operational clearances are zero and commerce is not evaluated. Elevated
items are excluded by ID because the product schema cannot represent their mounting height.
Non-cardinal or out-of-schema rounded layouts remain unrepresentable, without clamping,
repairing positions or dropping offending floor objects. Checker exceptions are retained as
errors separately from schema limitations.

Measured development run: `artifacts/evaluation/source-20261128T193849660755Z`.

| Observation | Result |
| --- | ---: |
| Original source rooms audited / requested | 20/20 |
| Original objects / windows | 122 / 30 |
| Rooms passing the implemented source rules | 20/20 |
| Rounded layouts representable by the product schema | 9/20 |
| Product-checker passes / representable layouts | 5/9 |
| Product access failures | 4 rooms; 5 NO_WALKWAY occurrences |
| Unrepresentable rounded layouts retained | 11/20 |
| Elevated objects excluded from the rounded diagnostic | 20 |
| Unexpected source/checker errors | 0 |

The 11 schema limitations arise from negative rounded boundary coordinates or fixed objects
extending past the inward-rounded room. The original run at
`artifacts/evaluation/source-20261128T193429280716Z` is retained; it initially labelled those
same limitations as errors. No input or placement was altered to improve these numbers.
Manifests bind code/input/specification hashes; raw results include the actual checker inputs,
reports and failures. This validates the implemented source-policy audit on development data;
it does **not** establish that the whole-cm product checker passes all original layouts, or
satisfy held-out/physical K1. Mesh, composition/style and installation safety are outside this audit.

## Partitions and commands

`data/source-split.json` allocates 20 source IDs to development and 20 different source IDs
to held-out work **before importing or augmenting**. SHA-256 ordering of IDs plus a recorded
seed makes allocation repeatable. Room 0 had already been inspected and is explicitly kept
in development. All derivatives and budgets retain their parent source group.

The held-out **contents have not been downloaded, read, run or frozen**. Allocation is not
completion of the proposal's test set: real rooms, language cases, labelled expected outcomes
remain required. Freeze/checksum tooling is implemented; the actual curated set and freeze
remain pending. After freezing, the team must
explicitly request final evaluation before anyone reads or runs held-out inputs.

From the repository root:

```bash
uv run python -m evaluation.prepare_data allocate
uv run python -m evaluation.prepare_data import-dev
uv run python -m evaluation.prepare_data validate-dev
uv run python -m evaluation.benchmark
```

Allocation/import are idempotent and refuse to overwrite different artifacts. Download receipts
bind the pinned URL and bytes. The development reader checks filenames against allocation
before opening records. A held-out source is refused before any file/network read. Raw cache:
`.roomcraft-cache/dataset-npz/`; generated run diagnostics: `artifacts/evaluation/` (both ignored).

Each run has a unique directory, immutable manifest, raw request JSONL and summary. The
manifest records input/code hashes, git head/dirty state, Python/OR-Tools versions, solver
limits and case identities. A partial smoke run (`--max-cases N`) records its smaller
denominator. There is no silent skipping or repair of failed requests.

## Benchmark scope and measured development result

Each of the 20 source rooms gets one explicit variant—flat, slope, radiator or keep-free zone—
and EUR 250/500/900 budgets. The authored additions are in `benchmark.py`, separate from
the original derivative. The profile requests a must-have bed, desk and chair plus an optional
wardrobe. The low budget deliberately exercises deterministic optional removal. The source
selection and required items remain intact unless the actual recovery rule removes that
optional item. This is a stress scenario, not labelled human intent or ground-truth layout quality.

Measured 28 Nov 2026, same 60 cases, 3 seconds/40 candidates per request, one worker, seed 0:

| Development observation | Before refinement | After refinement |
| --- | ---: | ---: |
| Plans found / all requests | 51/60 (85%) | 58/60 (96.7%) |
| Independent passes / released plans | 51/51 | 58/58 |
| Search-limited requests | 9 | 2 |
| Median engine time | 0.061 s | 0.062 s |
| P95 engine time, nearest rank | 1.624 s | 0.555 s |

Original run: `artifacts/evaluation/dev-20261128T170312673127Z`. After refinement:
`artifacts/evaluation/dev-20261128T171248438934Z`. Raw failures and manifests are retained
locally; both runs record a dirty worktree and exact source hashes. The unresolved cases are
`hf_gen001198_radiator_50000` and `hf_gen001198_radiator_90000`. No infeasibility is claimed.

The refinement tries grid-aligned movable positions after a weighted candidate fails
reachability. It searches for feasibility without optimizing preferences in that trial,
retains every hard constraint and original pin, and still requires independent acceptance.
An infeasible grid trial falls back to the unrestricted model. The result records
`grid_search_attempted`; 26 requests used it in the later run. Human layout-quality evaluation
is still needed to assess this preference tradeoff.

Every request remains in the plan-found denominator; K1-like release checks use only released
plans, and their rate is undefined when none were released. Logs retain each revision, actual
rule/agent attribution, rejection codes, latency and errors. Solver results now also retain
the first failed candidate report and aggregate candidate rejection counts, so a successful
later placement does not erase its earlier failures. This runner makes zero model calls;
its zero API cost is labelled **engine-only**, excluding precomputation and the future live agent.

After adding candidate-rejection logging, run
`artifacts/evaluation/dev-20261128T172328372900Z` reproduced 58/60 verified plans,
58/58 independent passes and the same two search-limited cases. Median engine time was
0.060 s; p95 was 0.540 s. Its raw records retain 409 `NO_WALKWAY` violation occurrences
across rejected candidates, including attempts preceding successful layouts. These are
violation occurrences, not 409 distinct requests. The two earlier runs predate this logging.

Not yet covered: a real catalogue/agent/browser flow;
actual held-out preparation/freeze; successful real-agent-paired baseline runs;
real paired CLIP evidence; blind ratings, physical checks
and UAT. The proposal's real rooms, human language sets and ratings cannot be manufactured here.

The wall-anchoring/checker-0.4.0 regression run on 28 Nov,
`artifacts/evaluation/dev-20261128T184809310593Z`, again released 58/60 plans, with 58/58
independent passes and the same two search-limited requests. Its median engine time was
0.039 s and p95 0.339 s; these are local observations, not a controlled speed comparison.
The existing benchmark products do not require anchors: new anchoring boundaries are covered
by synthetic unit/integration tests, not claimed as real installation evaluation.

The complete-component-costing regression
`artifacts/evaluation/dev-20261128T190614304717Z` likewise released 58/60 with 58/58 independent
passes and the same two search limits. Existing benchmark selections have no assembly recipes;
component quantities, conditional shipping, protected recovery and complete-price alternatives
are covered by the new synthetic catalogue/engine integration tests. No assembled-bed KPI or
real product approval follows from either result.
The final run after preserving original pinned assembly purchases,
`artifacts/evaluation/dev-20261128T191917456719Z`, reproduced the same counts and search limits.
