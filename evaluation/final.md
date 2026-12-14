# Gated final engine evaluation

Implemented runner; **the actual held-out set has not been read, prepared, frozen or run
by this task**. Tests use authored temporary fixtures. This closes the offline engine
runner gap, not the proposal's remaining data, production-agent, baseline or human work.

## Before freezing

The data owner must prepare and review the inventory described in [freeze.md](freeze.md).
Room inputs retain the existing frozen shape: an object containing the shared Room under
room. The runner neither augments these rooms nor infers furniture from their dimensions.

For a room, its sealed expected_path needs this versioned contract:

    {
      "version": "engine-room-expectations-1",
      "requests": [
        {
          "budget_cents": 25000,
          "selection": "a full shared Plan object, not this explanatory string",
          "context": "a full trusted VerificationContext object",
          "acceptable_outcomes": ["verified"]
        }
      ]
    }

The example illustrates one request; exactly three requests are required, with distinct
budgets exactly matching the inventory's three bands. Selection and context must contain
real shared-schema objects and matching budgets. Initial selections have no placements
or verification; original pins live in the trusted context and owned positions in the
room. Source snapshots, policy, required items, access sides, entrance, delivery and all
other engine inputs are sealed in the expectation file. There is no runtime catalogue
refresh, model call, substitution callback or synthetic profile fallback.

Acceptable outcomes are optional, separately adjudicated feasibility/outcome evidence.
They never control selection, recovery or acceptance. Missing labels remain ungraded;
timeouts and failures are never converted into a verified plan. An outcome-label match
alone cannot count as K1/K2 success. Malformed/older expectation contracts retain all
three invalid slots; the runner does not repair sealed data. Complete this contract before
freezing; never reopen an actual seal for tuning.

The provenance file keeps the existing nonempty JSON contract. Its exact sealed bytes are
retained, but source truth, measurements, category appropriateness and catalogue eligibility
still require human/upstream review. A partial inventory remains partial. A proposal-sized
inventory does not make this engine-only runner the complete proposal evaluation.

## Run only after an actual team request

After the team explicitly requests final evaluation, choose and record the run limits
before examining test outcomes. Supply the independently recorded manifest digest and a
reference to that actual request:

    uv run python -m evaluation.final \
      --root docs/private/held-out \
      --manifest docs/private/held-out/freeze-manifest.json \
      --expected-sha256 'sha256:<independently recorded digest>' \
      --final-evaluation-request '<reference to actual team authorization>' \
      --time-limit 3 --max-candidates 40 \
      --output artifacts/evaluation/final-<unique-run-id>

This is documentation, **not authorization to execute the command now**. A nonempty
request string is a caller assertion, not authentication or permission in itself. The
runner has no default data paths and refuses an existing output directory. Run in a
fresh process with no concurrent runtime changes; do not repeat or tune on frozen data
unless the team authorizes that evaluation.

The request guard runs before input access. The shared freeze verifier checks the recorded
manifest digest, then each declared held-out artifact. Its new load_verified_frozen helper
captures the same bytes it verifies and returns an immutable mapping only after all checks
pass. The runner parses and executes those captured bytes without reopening original files.
Even if an original changes afterward, results remain bound to the checked bytes retained
in the new evidence directory. Current development files are never reopened. Symlinks,
unsafe paths, altered bytes, malformed JSON and nonregular/oversized files retain the freeze
rejections. Captured data is capped at 128 MB; the existing checksum-only verifier does
not acquire this new memory requirement.

## Evidence and denominators

The output contains the exact frozen manifest and held-out artifact copies, a run record
with request reference/digest/limits, raw derived engine inputs, raw CaseResults, one
JSONL row for every room-budget slot, source fingerprints before and after execution, and
a summary. Frozen evidence may contain private room information: keep it in the project's
ignored local/private paths, without participant identifiers; do not commit it. The runner
makes no external writes or network/model calls.

Every held-out room gets exactly its three declared requests, in inventory order. All
invalid inputs, errors, timeouts, search limits and substitution needs stay in all-request
denominators. Language cases are listed individually as unevaluated and counted separately,
not silently removed from an implied full-proposal denominator. An interrupted run retains
its immutable inputs and flushed rows; absence of a final summary means incomplete evidence.
It must not be treated as a completed evaluation.

The runner uses rule-first bounded engine recovery and independently rechecks released
plans. It additionally requires both release and recheck reports to match the exact room,
selection, catalogue, policy and context. Input mutation or stale/missing evidence prevents
success and preserves the original returned result for diagnosis.

- K1 mechanical evidence: independently valid released plans / every released plan.
  No released plans gives an undefined rate, not 100% success.
- K2 mechanical evidence: independently valid plans / every room-budget slot, including
  invalid/not-evaluated slots. Successful rounds and rule/agent resolver labels stay separate.
  No agent callback exists here, so unresolved substitution stays unresolved.
- First engine-solve rejection is recorded separately from the unavailable B agent
  initial-proposal rejection metric. Candidate rejection codes and full attempt reports
  remain in the raw evidence.
- Engine timings are reported for executed slots and successful plans separately. Zero
  model calls and zero engine API spend do not establish production K6 time/cost. API,
  embeddings, database, browser and chat-edit time are absent.
- Outcome-label grading has its own denominator. It is distinct from verified fit.

Source hashes, dependency versions and Git identity bind the code/configuration. If source
identity changes during execution, evidence_valid is false; retain raw outcomes but do
not cite the run as valid evaluation evidence. The CLI exits nonzero for integrity/evidence
failure, invalid input, engine error, failed release gates or outcome-label mismatch.
Ordinary unresolved/search-limited outcomes are preserved results, not program crashes.

Missing scope remains explicit: production B planning and edits, same-model LLM-only
baseline, wish/edit evaluation, blind style comparisons, physical checks in five measured
rooms, UAT/SUS and human ratings. The [human collection protocol](human-evaluation.md) and
[observation scorer](human-scores.md) prepare that later work; neither executes language
pipelines or supplies actual human evidence.
