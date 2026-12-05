# Offline evaluation report export

Implemented for the engine benchmark, paired feng shui development runner and gated final-engine
runner.
This generates report evidence from saved artifacts, without running an engine, checker, model,
catalogue refresh or network request. Development export reads no held-out data. Final export
requires an explicit request before reading the saved final run and its sealed artifact copies;
it never opens original frozen-source paths.

From the repository root, choose a **new** output directory:

```bash
uv run python -m evaluation.report \
  --kind engine-dev \
  --run artifacts/evaluation/dev-20261128T211503614697Z \
  --output artifacts/evaluation/report-dev-20261129-engine-v4

uv run python -m evaluation.report \
  --kind feng-shui-dev \
  --run artifacts/evaluation/feng-shui-dev-20261128T211819421531Z \
  --output artifacts/evaluation/report-dev-20261129-feng-shui-v4
```

The kind explicitly declares the artifact contract; there is no automatic discovery or traversal
of evaluation runs. Authored stress, baseline and K4/comparison formats are not supported.
An unsupported kind is refused before opening artifacts. Selecting a development kind for final
content does not authorize reading that content.

## Gated final-engine export

Use this path only following an actual team request for final evaluation. Supply the recorded
freeze digest independently, rather than trusting the saved run to choose its own identity.
The following command is a template; its request and digest placeholders must be replaced:

```bash
uv run python -m evaluation.report \
  --kind final-engine \
  --run path/to/captured-final-engine-run \
  --expected-sha256 'sha256:<independently recorded freeze digest>' \
  --final-evaluation-request '<actual team final-evaluation request reference>' \
  --output artifacts/evaluation/new-final-engine-report
```

Both nonblank authorization and a well-formed expected digest are required **before any source
artifact is opened**. A request string records a caller assertion; it cannot authenticate or grant
permission. Tests use authored temporary seals only; implementing this exporter did not authorize
or perform a real held-out read/run.

The reader binds the expected digest to both `run.json` and exact `frozen-manifest.json` bytes.
Room cases, budgets, omitted language cases and copied-artifact identities must match the sealed
inventory. Only `sealed-artifacts/`, `engine-inputs/` and `raw-results/` beneath the captured run
are read. Byte counts and both raw/canonical hashes of copied sealed JSON are checked. Original
private source paths are never opened. Captured IDs and filenames remain in the local report's
provenance and metadata; these may be private and should be reviewed before sharing.

Every registered room-budget slot must have exactly one typed raw record. Missing/duplicate slots
or miscounted summaries fail closed. Invalid frozen contracts and execution errors remain recorded
with their existing denominators; the exporter does not invent replacements for absent rows.
Typed captured engine inputs must reproduce the sealed request, and duplicate raw engine records
must agree. Claimed successful records bind stable report fields and room/plan/context identities;
outer `evaluation_error` rows remain failures even if their retained inner report claims a pass.

`final.summarize_final` regenerates the summary, including all unexecuted/error slots, partial
inventory scope and unevaluated wish/edit counts. Recorded runtime identity changes reproduce
`evidence_valid: false` and suppress both validity rates and rate meters; remaining counts are
explicitly diagnostic. This format does not export baseline or K4 evidence, execute language
cases, or certify full proposal KPIs, physical checks or human results.

Each successful export writes four files:

- `report.md`: tables, every request, all regenerated metrics, limitations and recorded metadata.
- `report.html`: the same evidence with labelled native horizontal meters, captions and row/column
  headers. Narrow screens can scroll tables with keyboard focus. There are no scripts, remote
  styles, images, fonts or network resources. Labels are escaped in both formats.
- `summary.json`: the regenerated summary, which must match the stored summary exactly after
  canonical JSON serialization. No metric is manually transcribed.
- `provenance.json`: SHA-256 hashes of all captured input files and the other three output files.
  It excludes its own hash. Paths are relative artifact names; destination paths and export
  timestamps do not enter derived bytes. Identical inputs and exporter code give identical bytes.

Existing output directories are refused without modification. Outputs must be outside the input
run, and input/output paths must not contain symlinks. Repository outputs belong under ignored
`artifacts/`; no generated reports are committed. Writing with exclusive creation prevents
overwriting files. A successful export includes its final `provenance.json`; an I/O-interrupted
directory without it is incomplete and must not be used. Use a different output directory to retry.

## What is checked

The exporter captures bounded bytes once, rejects duplicate JSON keys/non-finite values, and
validates strict shared raw-row types plus the runner's manifest shape. Registered case IDs,
selected/full counts, budgets, source groups, variants and input hashes must agree. Missing,
duplicate or extra rows fail before creating output. Recorded release flags, recovery history,
plan identity and embedded report evidence must be internally consistent.

For paired runs, both captured room/selection/context/limits bundles are parsed with the shared
schema. Existing input-hash and hard-input-parity helpers check their registration; each arm must
also match its separate raw engine artifact. Released room/plan hashes are recomputed from
captured data, without geometry predicates. Assessment/check identities and rule uniqueness are
checked, and recorded alternating run order is retained. Both scoring reports bind the captured
enabled context; each engine report binds its own arm context. Claimed independent passes compare
all stable report fields, including money totals, while allowing check timestamps to differ.
Scoring the unchanged layout must retain the original fit findings and money. Recorded failed
or stale rechecks stay failures; missing rule assessments remain missing.

The exporter uses `benchmark.summarize`, `feng_shui.summarize` or `final.summarize_final`, then requires exact agreement
with the claimed summary. Paired before/after code/input maps determine the recorded stability
flags. A changed identity produces an explicit **positive results unusable** diagnostic report;
it cannot present those counts as usable positive evidence. The simpler benchmark did not record
after-run identities, so its stability is explicitly unknown.

The development manifest accepts the actual benchmark's platform, machine and logical-CPU
metadata, while retaining compatibility with older manifests that omit it. A regression
executes the real benchmark writer and exports its output, rather than using only a
simplified manifest fixture. Captured reads use the same portable bounded binary reader
as freeze/alternatives; aggregate report byte limits remain enforced.

The exporter uses benchmark.summarize or final.summarize_final, then requires exact
agreement with the claimed summary. The simpler benchmark did not record after-run identities,
so its stability is explicitly unknown. Final-engine records retain captured code identity and
suppress positive rates when that recorded evidence changed.

All failed requests stay in the all-request denominator. Released-plan rates remain undefined
when no plan was released. Explicit partial selections are labelled partial. The penalty comparison
keeps its narrower denominator of pairs where both plans passed and every rule was assessed;
incomparable pairs and every per-rule missing category remain visible. Zero outcome/resolver/round
categories are displayed. Candidate rejection counts retain their occurrence semantics.

Limits: 1,000 raw rows, 16 MiB per captured file, 64 MiB total captured bytes. Required files must
exist and be regular files. CLI failures return status 2 with a concise message, without echoing
untrusted artifact content or a traceback. The Python function raises an exception for the caller.

## What this does not establish

This checks recorded evidence and arithmetic, **not geometry afresh**. The old engine benchmark
does not contain per-case raw input bundles; its input-hash registration cannot independently
reconstruct the original inputs. Manifest source paths/hashes are retained as producer assertions
and never dereferenced. Unsigned artifacts could be consistently rewritten, so hashes are byte
identities, not source authentication, catalogue approval or physical validation.

No full held-out KPI, human study, buyability or universal feng shui improvement follows. Engine
timing and zero API cost exclude the production agent, embeddings, API, database and browser.
The reports preserve the runners' original limitations and conditional comparisons.

Focused checks: `uv run pytest evaluation/tests/test_report.py`, Ruff and format checks for the
two Python files, and whitespace checks. Tests use authored captured artifacts; stored development
runs additionally exercise real saved records without rerunning their solvers. Final-format tests
construct authored temporary captured runs; no actual held-out source or solver is used. Chrome visual and
DOM checks cover report tables/meters and desktop/narrow-screen rendering; they are not UAT.
