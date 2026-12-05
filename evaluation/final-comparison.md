# Gated frozen baseline and selection comparisons

Implemented tooling; **the actual held-out set has not been read, frozen or evaluated by
this implementation**. Tests use temporary authored seals, invented provider replies and
CLIP vectors, with the actual raw grader, catalogue validation, solver and independent checker.
This supplies final execution paths for the existing [development comparison](k4-pairing.md).
It supplies no real model output, human rating, product approval or completed KPI result.

## Register before freezing

Use the existing [freeze inventory](freeze.md). Each room keeps its shared Room in input_path
and the existing engine-room-expectations-1 contract in expected_path, as described by the
[final engine runner](final.md). In that room's provenance_path JSON, retain source/measurement
provenance and add a comparisons field containing FrozenRoomComparisons from
[final_comparison.py](final_comparison.py). Generic freeze seals all provenance bytes, so
both final runners use the same seal without a manifest/shared-schema change. Complete this
registration before the first freeze; never reopen a seal to add settings or later results.

~~~json
{
  "source": "Actual anonymous source and measurement provenance goes here",
  "comparisons": {
    "version": "frozen-room-comparisons-1",
    "configuration": "A complete ComparisonConfiguration object, not this string",
    "requests": ["Exactly three FrozenRequest objects, not this string"]
  }
}
~~~

The example documents nesting, not a runnable fixture. Configuration must be identical across
participating rooms: purpose (authored_smoke or provided_evidence), provenance, complete shared
catalogue, timezone-aware as_of, ranking_space, common presentation_limits, baseline_model,
complete baseline_settings and prompt_template_sha256. Prepare and review the entire
BaselineSettings.model_dump(mode="json") snapshot, including all revision, request, time,
token, pricing and spend fields. Missing or unknown names fail before provider setup.
Runtime BASELINE_* variables cannot fill omissions or change the complete frozen snapshot.
The API credential stays in ignored local configuration and must never be frozen. The current
versioned prompt file must match its frozen digest; historical templates are not reconstructed.

Each request contains an English style_text, style_provenance, language=en and a
FrozenBaselineCase. The latter inherits baseline validators but retains partition=held_out:
exact room, initial selection, trusted context, allowed product pools, wish and optional
retailer text. Room/source group must match the inventory. Selection/context must exactly
match the corresponding sealed engine request. Initial selections have no placements or
verification; original pins remain in the trusted context. Budgets must equal the three
inventory bands, and case IDs must be globally unique across rooms/budgets.

There is one registered trial per room-budget, up to 100 rooms/300 slots. Slot IDs follow sealed
inventory order (room-000-budget-0, etc.). Every budget slot remains registered when its room
request contract is invalid. If no usable common configuration exists, setup fails without a
completed run or rate. Non-room inventory IDs remain explicitly unevaluated in
inputs/final-request.json; this is not the production wish/edit runner.

Catalogue authority is revalidated at the sealed assessment instant. All allowed products must
be eligible, have bound image identities and share declared access sides within each slot.
Heterogeneous access pools fail explicitly. Historical approval/availability assertions do not
refresh retailer facts or authorize a live product release.

## Gated baseline generation

Both commands call load_verified_frozen before reading later evidence or constructing a
provider. The request string records the actual team's request; typing one grants no permission.
The independently recorded digest must match the seal. Existing changed-byte, symlink, malformed
JSON and freeze checks apply. Execution consumes captured bytes without reopening input paths.

Generation makes paid calls when invoked for an authorized final evaluation:

~~~sh
uv run python -m evaluation.final_comparison generate \
  --root docs/private/held-out \
  --manifest docs/private/held-out/freeze-manifest.json \
  --expected-sha256 'sha256:<independently recorded digest>' \
  --final-evaluation-request '<reference to the actual team request>' \
  --output artifacts/evaluation/final-baseline-001
~~~

The provider receives the frozen model/settings. One producer owns the run's request/spend
limits. No solver, recovery or repair runs during generation. Every prompt is retained before
calls; raw provider records are written before parsing/grading. Invalid coordinates, malformed
text, no-plan replies and provider errors stay unchanged. Unexpected exceptions retain an
unknown call/cost outcome, stop further calls and leave later slots not attempted. Provider and
missing-output failures are not observations of model geometry or style quality.

Output includes original seal/captured files, derived registry/cases, prompts, request identities,
raw calls, grades, every outcome, summary and manifest. Source changes invalidate positive
credit. Interrupted output without a final manifest is incomplete. Output paths must be new;
repository outputs must be ignored. Do not delete failures to reuse their directories.

## Offline pairing

Later outputs stay outside the seal. FrozenEvidenceJoin uses version k4-evidence-join-1,
registry_sha256 (the exact generated inputs/registry.json digest) and up to 300 entries. Each
entry supplies its registered slot id and optional baseline_manifest/roomcraft references;
each reference has a normalized relative JSON path and exact sha256. Missing arms stay missing;
unknown/duplicate slots or a wrong registry digest fail setup.

Baseline references must identify completed baseline-final-evidence-1 manifests. Every listed
file is captured and hash-checked; seal, provider/settings, purpose, registry, case, trial,
prompt, raw reply and visible provider candidate must bind the same frozen experiment.
Development baseline records are refused. RoomCraftEvidence uses the existing envelope:
exact derived slot input_sha256, purpose/provenance, shared plan/context, optional original
report, model/revision and source hashes. Provided-evidence mode requires declared model and
revision to match the sealed baseline configuration. These labels are assertions, not proof
that a model/person produced the output. A supplied report must match a fresh check.

The offline command makes no generation calls or model downloads:

~~~sh
uv run --group evaluation python -m evaluation.final_comparison pair \
  --root docs/private/held-out \
  --manifest docs/private/held-out/freeze-manifest.json \
  --expected-sha256 'sha256:<independently recorded digest>' \
  --final-evaluation-request '<reference to the actual team request>' \
  --evidence docs/private/final-comparison-join.json \
  --model-dir .roomcraft-cache/clip/model \
  --output artifacts/evaluation/final-pairs-001
~~~

Omit --model-dir to prepare/check layouts without CLIP. Requested inference uses the pinned
local model and hash-bound image cache; missing/incompatible assets remain failures. Each used
image must match its sealed product hash, and vector/model identities are retained.

The shared K4 helper independently regrades original replies, then solves both exact product
selections under common constraints/preferences/limits. It cannot remove optional items,
substitute products or repair missing protected items. Raw baseline geometry failures remain
failed; only the separately recorded presentation can become valid. Every presentation requires
a fresh successful report, unchanged selection/preferences and preserved pins/owned items.

Generic A/B exports require both presentations to pass. Assignment alternates by sealed slot
order; private mappings stay separate. Final metadata, style pairs and exports retain
partition=held_out. Development readers still reject held-out inputs. Trusted internal model
subclasses enable reuse; external files cannot select a Python type. Viewer/human blinding
procedures remain separate; keep private mappings and raw sources away from raters.

## Counts, exits and limits

Registered slots, invalid inputs, missing arms, provider errors, raw validity, presentation
success and CLIP completeness have separate counts. All slots stay in the outer denominator;
incomplete style comparisons have no aggregate superiority claim. Human ratings/K4 completion
remain unset. Declared model identity does not certify an actual same-model B comparison.
USD estimates/reservations are not billing or production EUR K6 evidence.

Generation exits nonzero for invalid input, unknown provider outcomes, transport/limit/
not-attempted states, checker errors or invalidated evidence. Complete replies grading valid,
invalid, malformed, invalid-selection or no-plan are legitimate measured outcomes and may exit
zero. Pairing exits nonzero unless every registered pair is presentation-ready and requested
CLIP scoring is complete. Raw failures/counts survive regardless of exit status.

Tests use temporary authored seals only. They cover both runners sharing one seal, gate and
byte integrity, truthful partitions, frozen settings under changed environments, missing/error
counts, malformed/rehashed sources, unchanged raw failures, actual paired solver/checker
execution, CLIP arithmetic doubles, capture limits and CLI exits. They are software evidence,
not actual final, physical or human evaluation.
