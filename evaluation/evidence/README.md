# Preserved development baseline evidence

This publication copies saved development artifacts. It adds no provider, solver
or grader call and does not open held-out data.
[publication.json](publication.json) records source and published SHA-256 hashes
for all 15 copied files and the single sanitization transformation.

## Raw LLM-only failures, 29 November 2026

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

## Historical engine run, 2 December 2026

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

The newer **60/60** saved development run and original-source diagnosis are on
the isolated branch `ROO-22/dev-core-evidence`, under `evaluation/evidence/`.
That source diagnostic remains 5/9 product-checker passes among 20 requested
rooms, including 11 unrepresentable conversions. It is not final K1 evidence.

## Integrity and replay limitations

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
