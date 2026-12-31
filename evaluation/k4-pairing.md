# Registered development selection pairing

Implemented: a common development-input registry, a bounded registered baseline runner,
and an offline evidence join that produces independently verified A/B presentation layouts
and independent CLIP scores. This does not implement subgroup B, collect human ratings, or
establish K4 or same-model superiority. Authored test doubles are explicitly synthetic.

The registry is fixed **before generation**. A separate join file can be assembled afterwards
without changing the registered wishes, products, source groups, trials or scoring brief.
Missing inputs, arms and observations remain in the registered denominator.

## Register common inputs

Create an ignored study directory, for example `artifacts/evaluation/my-k4-dev/`.
`registry.json` follows `K4DevelopmentRegistry` in [k4_pairing.py](k4_pairing.py):

```json
{
  "version": "k4-development-1",
  "partition": "dev",
  "purpose": "authored_smoke",
  "provenance": "Authored smoke inputs; not human or actual B evidence.",
  "catalogue_path": "catalogue.json",
  "as_of": "2026-11-28T12:00:00Z",
  "ranking_space": {
    "provider": "google",
    "model": "synthetic-test",
    "model_revision": "fixture",
    "recipe_id": "authored",
    "dimensions": 2
  },
  "presentation_limits": {"time_limit_s": 5, "max_candidates": 40},
  "entries": [{
    "id": "room_a_trial_1",
    "case_path": "case-a.json",
    "case_id": "authored_room_a",
    "source_group": "authored-k4-dev",
    "trial": 1,
    "style_text": "A cozy white room.",
    "language": "en",
    "style_provenance": "Authored before generation; not a human style rating."
  }]
}
```

This is a registry example, not a supplied catalogue or runnable model-quality study. Use
`provided_evidence` only for supplied comparable source evidence and record its provenance.
The ranking space must describe the actual selection model; the independent CLIP identity is
recorded separately. Neither label authenticates that an agent or a reviewer participated.

Each case uses the existing [BaselineCase](baseline_contract.py): shared `Room`, initial
`Plan`, authoritative `VerificationContext`, allowed product pools per slot, wish text and
optional catalogue text. Multiple alternatives per slot are supported. The case's ID/source
group must match its registration. A known held-out source group is rejected using only split
metadata **before opening its case or arm evidence**. Missing registered identity also fails
before opening a case and remains an explicit row. The tool cannot authenticate a false
source-group declaration; contributors must supply accurate provenance.

The explicit catalogue and `as_of` must reproduce the case's complete eligible product
snapshots, catalogue identity and delivery context through real catalogue validation. Every
allowed product must be eligible and have an image hash. For each slot, **every candidate
must have the same access-side set as the common context**. Differing access requirements
are rejected; the evaluator does not assume every item has front access. Approvals in the
unit tests are invented fixture evidence and must never be copied to real catalogue records.

A catalogue with multiple exact-basket quotes additionally requires the case's optional
`catalogue_validation`, produced by `validate_catalogue` at the registered `as_of` and postal
code. Capture checks the entire compiled validation against the captured catalogue, including
quote fees, memberships and rejected options. `selection_context(case, selection)` retains
the common hard constraints and resolves delivery for each exact basket. The initial context
must match its original basket; it is never reused for a different selection. Existing static
records omit the optional field and retain their original serialized/prompt shape.

Repeated trials require unchanged exact case bytes and style text/provenance. Trial numbers
are 1–10, with at most 100 registered slots. Relative JSON paths cannot contain traversal or
symlinks. Duplicate JSON keys, oversized files and capture totals above 128 MB are rejected.
Malformed/missing cases retain their registered rows; a malformed registry or catalogue
cannot define a valid experiment and aborts setup.

## Generate the baseline — makes paid provider calls

Only run the following command when live baseline generation is intended:

```sh
uv run python -m evaluation.baseline run-registered-dev \
  --registry artifacts/evaluation/my-k4-dev/registry.json \
  --output artifacts/evaluation/my-k4-dev/baseline-001
```

It uses Gemini by default. Add `--provider bedrock` for the app's Claude model. Limits are the
`BASELINE_*` or `BASELINE_BEDROCK_*` settings described in [baseline.md](baseline.md).

It captures all case bytes and rendered prompts before the first call, then retains each
original `GenerationCall` before grading. There is one bounded generation per eligible slot, no
solver/reference run, no recovery and no output repair. Setup failures and exhausted limits
become unattempted rows. An unexpected provider exception stops subsequent calls and retains an
explicit unknown attempt/cost outcome; it does not manufacture a raw call record. Completed
invalid geometry is an evaluation outcome, not a command execution error.

Retain the returned `run_sha256` independently with the run; it binds the exact final
`manifest.json` bytes. Changing the inputs after generation prevents their later join.
Legacy `run-dev` and `replay` remain available, but their singleton-pool runs are not silently
converted into this registered experiment.

## Supply source evidence and its join

`RoomcraftEvidence` is a thin evaluation envelope around an existing shared plan and context:

| Field | Required evidence |
| --- | --- |
| `version` | `k4-roomcraft-evidence-1` |
| `input_sha256` | `capture_study(registry_path).input_hash(registered_slot_id)` |
| `purpose`, `provenance` | Same registry purpose and honest source description |
| `plan`, `context` | Shared selection/layout and `selection_context(case, plan)` |
| `report` | Optional saved shared check report; fresh checking always occurs |
| `model`, `model_revision` | Optional source assertions, not proof of model execution |
| `source_artifact_hashes` | Optional named digests of independently retained source records |

It accepts authored selections for an authored smoke or real supplied selections for provided
evidence. It never creates a B response. A supplied report must match the fresh report in
every field except `checked_at`, including failures and completeness. No report is also an
explicit supported state; independent checking still records the original geometry.

Create `join.json` with `EvidenceJoin`. All digests use `sha256:` followed by 64 lowercase
hex characters, and paths below are relative to the join's directory:

```text
version: k4-evidence-join-1
registry_sha256: SHA-256 of the original registry.json bytes
entries:
  - id: room_a_trial_1
    baseline_manifest: {path: baseline-001/manifest.json, sha256: retained run_sha256}
    roomcraft: {path: roomcraft-a.json, sha256: SHA-256 of its exact bytes}
```

Encode this shape as JSON. An omitted entry or null arm remains missing evidence. An
unregistered ID is rejected. Baseline manifests, captured common inputs, prompt template,
rendered prompt, trial, raw visible candidates, saved result and request hash must all bind
to the same registry. Merely supplying an arbitrary baseline selection map is insufficient.
The original grade is preserved; a fresh raw regrade is stored separately.

## Pair offline — no provider calls or downloads

```sh
uv run --group evaluation python -m evaluation.k4_pairing \
  --registry artifacts/evaluation/my-k4-dev/registry.json \
  --evidence artifacts/evaluation/my-k4-dev/join.json \
  --output artifacts/evaluation/my-k4-dev/pairing-001
```

The pinned CLIP model and exact product images must already be local; see [style.md](style.md).
`--model-dir` selects the existing local bundle. `--skip-clip` runs pairing without scoring;
its missing scores stay in the denominator and cannot count as successful observations.
Outputs must be new nonsymlink directories and must be ignored when inside the repository.

Both arms use the same code solver once under registered limits, common preferences and
authority. Presentation solving retains exact products, optional omissions, owned references,
roles and pins; it cannot restore, substitute or remove items to rescue an invalid selection.
Unknown/out-of-pool choices and missing protected items therefore block presentation. A raw
baseline geometry failure may produce a verified presentation of its exact selection, while
the original raw geometry remains a failure. Delivery is quoted for the exact selection.

A fresh independent check, full report comparison, unchanged inputs, exact selected items,
common preferences and the time limit gate each presentation. No recovery loop runs. CLIP
scoring uses the bound selection and catalogue image identities, independent of whether
presentation solving succeeded. A basket with unavailable delivery cannot bind a positive
style selection; its failed raw record and registered denominator remain. Missing images
can block style scoring while leaving valid
presentations available; solver timeouts can block presentation while retaining style scores.

## Read outputs without mixing claims

The output retains captured inputs/source bytes, raw regrades, source bindings, solver results,
CLIP vectors/scores, per-slot grades, summary and final exact-byte manifest. A source/code
change during the run invalidates aggregate positive claims and removes presentation exports
created by that invocation. Originals are never edited.

`presentations/<id>.json` exists only when **both** presentation arms pass. It contains one
common room, generic A/B plans and fresh reports for a shared viewer. Legacy static cases use
one `context`; cases with compiled quote authority use `contexts.A` and `contexts.B`, each
matching that arm's selection and independently checked report. Registry order
alternates RoomCraft=A, then RoomCraft=B. `private-mapping/<id>.json` retains the arm mapping
separately. These are presentation inputs, not a completed blind study: do not show the private
mapping, source provenance, other evidence directories or model labels to raters. The consumer
still needs an identical viewer and a reviewed human-rating protocol.

`summary.json` separates registered trials, known distinct cases/source groups, arm binding
states, raw baseline outcomes, checked-candidate and all-registered raw validity, presentation
states and CLIP completeness. Repeated trials are not distinct rooms. Missing/corrupt evidence
cannot disappear from the all-registered denominator. Raw outcomes are available only for
successfully joined sources; missing outcomes remain explicit source states. Human ratings
and `k4_satisfied` stay null; same-model actual-agent certification stays false.

The authored tests use real catalogue validation, delivery quoting, solver and independent
checker, with explicit invented catalogue approvals, provider replies and CLIP vectors.
They validate evidence integrity and arithmetic, not model quality, actual agent behavior,
retailer availability, human preferences or the frozen final evaluation.

## Internal execution reuse

`run_captured_pairing` executes the same comparison over inputs already captured and validated
by a trusted adapter. It does not discover source files, read a freeze or authorize final-test
access. The development `run_pairing`, `capture_study` and source manifest reader retain their
strict development schemas and held-out rejection.

A gated final adapter can supply explicit inherited baseline-result and style-pair model
classes, plus its expected baseline run version, through internal Python arguments. No JSON
input can select a class. The helper checks captured bytes against the validated study and
preserves its actual partition in style pairs, run/summary metadata and presentation exports.
Final execution uses distinct final version/scope labels; it never relabels held-out inputs as
development data. Source-digest validation, final authorization and freeze integrity remain
the final adapter's responsibility. Raw failures and missing observations retain the same
meaning in either partition; human ratings and K4 completion are still separate evidence.

Authored in-memory subclass tests verify this reuse without opening actual held-out content
or constructing a live provider. They also confirm that the original development models
still reject the final fixtures, changed captured inputs stop before output, and the final
baseline source version must match explicitly.
