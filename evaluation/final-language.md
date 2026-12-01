# Gated final language grading

Implemented software support for saved wish/edit interpretations. No real held-out data,
labels, B outputs or model predictions were supplied or run. Tests use authored temporary
seals and explicitly invented replies. The actual final evaluation still needs the team's
request, reviewed frozen inputs and real saved predictions.

The adapter in [final_language.py](final_language.py) reuses the development scorer's
field/set arithmetic and boundary checks. The development reader still accepts only its
two checked-in files and rejects held-out cases. No agent, model call or edit execution
is added; interpretation accuracy cannot establish K3 execution success.

## Prepare before freezing

Use the existing [freeze inventory](freeze.md) with `kind: wish` or `edit`. Each input file
contains `text` and the full `SemanticContext` from [language.py](language.py). Each
`expected_path` contains the typed `LanguageExpectations` envelope:

- `version: language-expectations-1`.
- `expected`: the complete `WishAnswer` or `EditAnswer` matching the inventory kind.
- `label_notes`: the rationale for the label.
- `label_review`: `pending` or `reviewed`, asserted by the data owner.

Keep original authorship, collection and review evidence in each `provenance_path`.
The adapter binds all three files and the independently recorded freeze digest. It does
not certify that review occurred or that inputs are real. The existing proposal inventory
requires at least 40 held-out wishes and 40 edits; partial inventories stay labelled partial.
No production language contract is established here; B mapping/methodology review remains.

## Run only when final evaluation is requested

```bash
uv run python -m evaluation.final_language \
  --root docs/private/held-out \
  --manifest docs/private/held-out/freeze-manifest.json \
  --expected-sha256 'sha256:<independently recorded digest>' \
  --final-evaluation-request '<reference to actual team request>' \
  --predictions docs/private/language-final-predictions.json \
  --output artifacts/evaluation/final-language-001
```

Authorization and seal verification precede every frozen/prediction read. Execution uses
the exact captured bytes, with no reopening, label repair or silent case exclusion. The
output directory must be new. It retains the seal, language source bytes, captured valid-JSON
prediction file (including structurally invalid batches), run code hashes and full result.
Keep these artifacts private; they can contain raw participant/model text.

Omit `--predictions` to produce a missing-coverage report with the `suite_sha256` and
canonical `input_sha256` values needed by the saved-response adapter. This intentionally
exits nonzero. It grants no permission for another run or for prompt tuning on held-out data.

`FinalPredictions` extends the saved-response contract with:

- `version: language-final-predictions-1`; the exact `freeze_sha256` and `suite_sha256`.
- Unique predictions: `case_id`, `input_sha256`, and the unchanged saved `raw_response`.
- Optional provider/model/prompt/settings provenance and caller-reported elapsed time/EUR
  cost, using the existing development types. Metadata is not authenticated or generated.

Record and retain the external prediction/normalization pipeline. Do not fill missing
responses from labels, strip unauthorized fields or infer provider identity. This scorer
does not generate predictions or enforce a provider-side frozen model configuration.

## Counts and limits

Every registered language case retains its full defined-field denominator. Missing,
malformed, unsafe and stale-input replies receive zero credit. Invalid frozen labels or
contexts remain explicit rows with zero field credit; nonempty-field accuracy is then
undefined because the expected nonempty fields cannot be established. An absent task kind
has zero cases and undefined rates. Room inventory remains explicitly unevaluated.

Wrong suite/freeze identity, duplicate/unknown prediction IDs, unreadable or invalid
batches retain all case rows and invalidate aggregate rates. Code/captured-object changes
also invalidate evidence. Errors expose exception types without echoing input text.
Ordinary malformed/unsafe model replies are measurable failures, so a complete batch of
such replies can exit zero with zero scores. Missing/stale replies, unusable labels,
invalid batches or no registered language cases exit nonzero.

`evaluation_complete` means all registered interpretations were gradable, including
measured failures. It does not certify label quality, provider provenance, proposal-wide
coverage, the 90% wish target, successful execution, UAT or any final KPI. Reports always
set `kpi_completion_certified` and `execution_success_assessed` to false. The provisional
vocabulary, conservative boundary scoring and exact-match methodology need human review.
