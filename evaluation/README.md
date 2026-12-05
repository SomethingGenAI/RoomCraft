# Development data and engine evaluation

**3 December preparation:** [30 synthetic rooms and 90 engine requests](prefreeze.md)
were prepared privately, without scoring, human review or sealing. Human measurements and
language inputs are still missing; the full held-out inventory remains incomplete.
Development readers continue to reject held-out IDs before access.


## 5 December review fixes

The baseline rejects solved initial selections before provider construction, while keeping
legitimate owned/pinned positions in the room/context. The report reads actual benchmark
metadata, and the alternatives audit counts placement submissions separately from quote-only
skips. Artifact reads/writes and manifest keys are portable; Git preserves byte-hashed
evidence across Windows checkout. Generation CLIs flag operational codes without discarding
usable raw replies or their grades. No new model run or held-out evaluation is claimed.

These fixes reuse existing contracts and one bounded byte reader; they do not add an
evaluation service or expand the feature scope. Published raw evidence and hashes remain
unchanged. Test/review results are recorded in PR21 and the AI usage log.

The latest explicit five-candidate recovery reserve releases **60/60 development plans**
with either 40 or 20 initial candidates. The reserve-0 comparison remains 58/60; all
historical evidence is preserved. [Limits, retention and raw results](data/dev-core-recovery-2026-12-04/README.md)
report these different configurations. All released plans pass a repeat of the release checker. This is a consistency check,
**not an additional independent K1 experiment**. The checker itself is separate from
CP-SAT. The source-rule audit below is a separate implementation of the source rules,
not evidence that RoomCraft passes every original layout or every product constraint.

| Preserved previous run: 4 December 2026, full remaining allowance | Measured result |
| --- | --- |
| Inputs | 20 development rooms × 3 budgets; four authored test products |
| Plans released / requests | 58/60 |
| Repeat release-check passes / released | 58/58 |
| Requests with no verified plan | 2; gen003715 radiator at EUR500/EUR900, search limit |
| Recovery | 38 initial; 20 after one deterministic optional-item removal |
| Median / p95 engine time | 0.0692 s / 0.3765 s |
| Limits | 3 seconds, 40 candidates, one worker, seed 0 |
| Environment | Python 3.13.13, OR-Tools 9.15.6755, arm64, 12 logical CPUs |
| Model calls / engine-only API cost | 0 / EUR0; excludes the live application |

Recorded on macOS-26.7.3-arm64-arm-64bit-Mach-O at merge commit fbcb39d, containing
core edd3e60; the saved
manifest records exact Python source and input hashes. The committed
[development evidence](evidence/README.md) preserves requests, manifests, source diagnosis
and access-side probes. The earlier 4 December run remains 60/60 with the same 60
request/input hashes and limits. Giving the initial selection the full remaining
allowance now retains the optional wardrobe in two gen001282 slope requests, but
exhausts all 40 candidates in two gen003715 radiator requests before optional removal.
This is a two-request plan-found regression, not proven infeasibility. The earlier
2 December run remains 58/60 as a separate observation. No history was overwritten;
timings and timeout/search-limit labels vary with machine load.

The slope augmentation now selects a non-door wall only when the entire doorway and walking
approach stay outside the low-roof band. If no such wall exists it retains the room with an
explicit slope_skipped_no_safe_wall variant; no case leaves the denominator. All five current
slope rooms receive safe slopes. The nine formerly obstructed doorway requests now release
plans; original imported rooms and historical failed runs remain unchanged. This change
repairs synthetic test construction, not real room measurements.

This slice includes the source adapter, development benchmark, [freeze tooling](freeze.md),
[adversarial geometry checks](adversarial.md) and [language grading](language.md). Language
labels remain AI-authored and human-review-pending. Ten real rooms and the held-out wishes/
edits are still missing; tooling is not a freeze. No held-out, physical, style or UAT results
are claimed. This slice also supplies the isolated baseline and gated final tools below.
This slice also includes the [optional spatial-preference comparison](../docs/feng-shui.md#measured-development-comparison-and-local-demo).
Its historical standing200 run released 49/60 standard and 51/60 enabled plans;
repeat checks passed for those releases. Among 49 fully assessed pairs, the enabled
weighted penalty improved in 19, tied in 28 and worsened in two; eleven pairs remained
incomparable. Those authored slope inputs predate the corrected 2 December benchmark.
No new paired run or universal improvement is claimed. Raw outcomes remain unchanged;
see the [pre-merge scope and evidence](https://github.com/SomethingGenAI/RoomCraft/blob/c1517231ce7fc6cecdb560c747257130d4077b53/evaluation/README.md).

## Baseline and final tooling in this slice

The [LLM-only baseline/replay](baseline.md), [local CLIP evaluator](style.md),
[final engine runner](final.md), [human collection kit](human-evaluation.md) and
[human scorer](human-scores.md) are implemented tooling, not completed evaluation.
The [final language scorer](final-language.md), [final internal checks](final-internal.md),
[report exporter](report.md), [alternative evaluator](alternatives.md),
[final alternative ratings](final-alternative-ratings.md), [physical scorer](physical.md),
[numeric explanation audit](explanations.md), [K4 pairing](k4-pairing.md) and
[final comparison adapter](final-comparison.md) retain failed/missing cases and exact-input
registration. Final tools require an explicit frozen-input authorization gate; no held-out
run is authorized by this merge.

Historical baseline evidence contains three model layouts for one dev room at three budgets:
all three failed geometry/access checks and the code references passed. Raw failures and
replay remain unchanged. CLIP has only connectivity/identical-selection smoke evidence;
there is no measured style advantage or human result. Historical integration test counts
and the original detailed capability notes remain in the
[pre-merge README](https://github.com/SomethingGenAI/RoomCraft/blob/57dd7072828ee0647ea38a56511b161d69c103b4/evaluation/README.md)
and AI log. They are not new test results or current KPI scores. The historical benchmark
runs below retain their original denominators and policy context.

```mermaid
flowchart LR
  S[Development source archives] --> C[Validated conversion]
  C --> V[Authored room variants]
  V --> P[CP-SAT placement]
  P --> K[Independent release checker]
  K --> R[Repeat-check consistency log]
  S --> A[Separate source-rule audit]
  A --> E[Original-layout results]
```

The source audit implements the dataset's rules separately; the repeated release check is
not another independent K1 experiment. Synthetic product facts never enter the production catalogue.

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

## Benchmark interpretation

Each source room has one flat/slope/radiator/keep-free variant and EUR250/500/900 budgets.
The authored profile requests bed, desk and chair plus an optional wardrobe. The low budget
exercises deterministic optional removal. Solver/checker/recovery are real; catalogue facts
and language intents here are synthetic. Original failures stay in the denominator.

Grid fallback searches for feasible positions after a candidate fails reachability, preserving
hard constraints/pins but not optimizing soft preferences in that trial. Human layout-quality
review remains necessary. Logs retain revision resolver, candidate rejection codes, errors and
latency. Legacy JSON names independent_recheck and independently_passed mean the repeated
release-check consistency observation; recheck_scope makes that explicit for new summaries.

## Historical development runs

Original artifacts remain under artifacts/evaluation/. These are observations under different
policies/code and hardware conditions, not a controlled speed comparison or current KPI score.
“Recheck” below always means the same release checker run again.

| Run suffix | Released / requested; recheck | Context |
| --- | --- | --- |
| dev-20261128T170312673127Z | 51/60; 51/51 | Before grid fallback; median 0.061 s, p95 1.624 s |
| dev-20261128T171248438934Z | 58/60; 58/58 | Grid fallback; median 0.062 s, p95 0.555 s |
| dev-20261128T172328372900Z | 58/60; 58/58 | Candidate rejection logging; 409 NO_WALKWAY occurrences |
| dev-20261128T184809310593Z | 58/60; 58/58 | Anchoring-code regression; fixture has no anchored product |
| dev-20261128T190614304717Z / dev-20261128T191917456719Z | 58/60; 58/58 | Component/pin regressions; fixture has no assembly recipe |
| dev-20261128T211503614697Z | 58/60; 58/58 | Directional clearance; median 0.0405 s, p95 0.1350 s |
| dev-20261129T140357982215Z | 58/60; 58/58 | Recovery; median 0.0413 s, p95 0.1390 s |
| dev-20261129T142620227051Z | 49/60; 49/49 | 200 cm headroom exposed nine faulty slope requests; median 0.0472 s, p95 1.3931 s |

The faulty slope run put a 100 cm low roof over/near the doorway: gen003203's best
60 cm approach had only 100 cm headroom, gen001172 about 191.45 cm, gen001282 about
194.3583 cm. These were authored augmentation defects. The 2 December corrected run does
not replace those historical records or change their original search-limit/timeout labels.
