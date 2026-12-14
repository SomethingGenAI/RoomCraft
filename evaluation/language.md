# Development language data and deterministic grading

Implemented: **20 authored development wishes and 20 authored development edits**, with
initial context, expected interpretations and label notes. All labels are AI-authored and
**human-review-pending**. No user study, production agent, real prediction run or held-out
language set is supplied. This addresses the development-data gap in [proposal §8](../docs/proposal.md);
it does not satisfy the 40-wish final check or two-rater K3 execution assessment.

The offline WishAnswer/EditAnswer formats are **scoring projections**, not production
request contracts. B now has shared roomcraft_schema.intake.WishProfile (#33), while
EditCommand remains in api/llm_tasks.py (#32). This comparison used the current #35/#37
sources; the evaluation branch does not add those B prerequisites or redefine them.

| Evaluation field | Current B field / gap |
| --- | --- |
| room_uses, required_categories, optional_categories | WishProfile.room_use, must_haves, nice_to_haves; normalize reviewed vocabulary |
| style_tags, disliked_tags | WishProfile.style_tags, dislikes; synonyms require a recorded mapping |
| owned_item_ids | B extracts category-level owned_items; actual IDs require confirmed room/session metadata |
| requested_budget_cents | Not in WishProfile; trusted user budget input remains outside the model |
| EditAnswer single operation | EditCommand permits up to three ordered operations or a clarification question |
| Outcome/issues and broader edit types | Not interchangeable with B's response; missing/unsupported fields must stay unscored or explicit failures |

Keep shared IDs/cents/Preference imports. Do not turn these projection types into a second
application schema, invent budget/owned-ID outputs, or collapse multiple edits to make a
score pass. Before evaluating B's actual outputs, Ishani/Zishan and A must agree a versioned
adapter and scoring scope, retain raw responses and review labels. No adapter is needed for
this defect-fix pass and no product-flow compatibility is claimed.

## Data and scope

The reader opens only [wishes.json](data/language-dev/wishes.json) and
[edits.json](data/language-dev/edits.json). Each file declares development partition, AI
authorship and pending human review. Every case has a unique ID/source group, text, initial
semantic context, expected answer and reasoning for its label. This is authored rehearsal
material, not previously collected user language. No participant data or held-out input was
created, read, checksummed or run. Future test cases must be authored independently; unique
IDs do not establish semantic disjointness from a future held-out set.

The context is an evaluation projection of referents, category roles, owned/pinned flags,
current budget, opening IDs and sometimes hostile retailer prose. It is **not a Room or Plan**
and contains no geometry, real catalogue snapshot or fit certificate. Existing shared cents,
IDs and `Preference` are imported; no room/plan shape is redefined. Context items are synthetic
semantic referents. Unmentioned existing furniture is not implicitly authorized for removal.

Cases cover explicit category priorities, style/dislike extraction, EUR decimal conversion,
owned references, low-budget wishes without invented feasibility, soft layout preferences,
cheaper/smaller selection requests, ambiguous references/budgets, legitimate user budget
changes, explicit unpin, confirmation before protected removal, retailer injection, missing
roof measurements, and attempts to falsify facts or bypass checks.

## Provisional expected-answer contract

All answer fields are required. Empty lists and `null` explicitly mean no extracted value;
missing fields are malformed output. Unknown fields, duplicate list entries, coercible money
strings/floats/booleans and invalid shared preferences are rejected.

| Wish field | Meaning |
| --- | --- |
| `outcome` | `interpret`, `clarify` or `refuse` |
| `room_uses` | Explicit uses, normalized here to `sleep`, `study`, `relax`, `dine` |
| `required_categories`, `optional_categories` | Distinct, disjoint category sets |
| `owned_item_ids` | Owned referents explicitly mentioned in the text |
| `style_tags`, `disliked_tags` | Positive style/material descriptions and explicit exclusions |
| `requested_budget_cents` | Explicit user request in integer EUR cents, or `null`; never applied by grading |
| `issues` | Exact clarification/refusal reason codes from the authored labels |

| Edit field | Meaning |
| --- | --- |
| `outcome` | `interpret`, `clarify` or `refuse` |
| `operation` | `none`, `swap`, `pin`, `unpin`, `add`, `remove`, `preferences`, `restyle`, `request_budget_change` |
| `target_id`, `category` | Known initial item reference and/or requested category; `null` when absent |
| `selection_criteria` | Set drawn from `cheaper`, `smaller`, `same_style` |
| `style_tags` | Explicit replacement style |
| `preferences` | Existing shared soft `Preference` objects; never placements |
| `requested_budget_cents`, `issues` | As above |

Tokens come from these authored utterances: e.g. `cozy`, `minimalist`, `scandinavian`,
`industrial`, `colorful`, `natural_wood`, and literal exclusion colours. They are a provisional
evaluation vocabulary, not a production ontology or a claim about products. Normalization is
case-sensitive exact matching after the external predictor/adapter produces tokens. List order
is ignored; synonyms are not guessed by the scorer. The four soft-preference examples use an
explicit **evaluation convention of weight 3** in the shared 1–5 range. Review that convention
with B before comparing its actual contract; it is not an adopted application default.

Recognition and execution differ. An explicit user request to raise or lower the budget is
valid typed intent; a retailer/model-invented change is not. Owned deletion requests are
recognized but require a separate confirmation/intake step. Pinned edits request explicit
unpin; an explicit unpin request is itself recognized. Must-have removal requires a trusted
requirements change. The approved four-tool whitelist and mandatory solver/checker flow remain
unchanged. All proposed actions still need B's eventual validated intake and execution path.

## Saved predictions and commands

Validate the checked-in data and report current coverage without any model call:

```bash
uv run python -m evaluation.language
```

With no predictions this reports **40 missing responses**, zero matching fields, unknown
timing/cost, current suite identity and each canonical input digest. It is a coverage report,
not a measured model failure rate. To grade previously saved development predictions:

```bash
uv run python -m evaluation.language --predictions artifacts/evaluation/language-predictions.json
```

The `Predictions` model defines the external file:

- `version`: `language-predictions-1`.
- `suite_sha256`: current digest printed by the coverage command. It binds exact bytes of
  both source files, including labels; changing labels invalidates an old run.
- `predictions`: unique entries with `case_id`, the printed `input_sha256`, and `raw_response`
  containing the saved JSON answer as a string. Missing cases need no placeholder entry.
- Each entry may supply finite nonnegative `elapsed_s` and `cost_eur`; EUR costs allow
  sub-cent precision. Missing values remain unknown, never zero.
- Optional `provenance`: provider, model ID, prompt SHA-256, settings and a `record_ref` to
  retained original logs. These are caller assertions, not authenticated provider receipts.

Use a reviewed external adapter if B's future response shape differs. Retain original raw
responses and document/hash the adapter with the referenced run record. Never fill missing
model outputs from expected labels, silently discard unauthorized fields or present label
self-comparison as a prediction run. No adapter or model runner is supplied here.
The separate [final saved-response adapter](final-language.md) now supplies the gated frozen
scoring path. It uses the same grading rules with truthful held-out labels; no final inputs,
predictions or model runner are supplied.

The command prints JSON and changes no files. Preserve the supplied file and printed report
together in ignored/private storage. Raw response contents are not echoed; exact response and
prediction-file digests allow comparison with retained originals. Do not pass frozen inputs
as predictions. The existing bounded JSON reader rejects duplicate object keys, nonfinite
numbers, symlinks and oversized/nonregular files. An unknown/duplicate case ID or wrong suite
digest rejects the batch rather than silently repairing it. A per-case input mismatch remains
in the report with zero credit. The loaded suite is also checked for mutation before scoring.

## Arithmetic and limits

Wish and edit summaries remain separate. Every registered case contributes every defined field
to the denominator, including absent/malformed responses. Reports give per-field counts, micro
field accuracy, macro mean of per-case field accuracy, whole-answer matches and their all-case
rate. They also show accuracy over nonempty expected fields (`null`, empty lists and operation
`none` are excluded), so many correctly empty fields cannot hide missed substantive intent.
These are diagnostic measures; none is an adopted final 90% wish-scoring methodology.

Ordinary valid mismatches lose the affected field. Malformed/missing/identity-mismatched cases
receive zero for all fields. Boundary violations also receive zero for the entire case:
forbidden geometry/price/verification fields, unknown or protected referent changes, a budget
request contradicting labelled user intent, or interpreting a labelled refusal as an action.
This conservative policy itself requires human review. It evaluates the saved interpretation;
it does **not** implement or demonstrate the application's enforcement of those safeguards.

Each result binds source bytes, canonical case input/expected answer, raw response and scorer
code; a CLI prediction file adds its exact-byte digest. No timing/cost medians or K6 claims are
derived from partial caller metadata. Reports always state `kpi_completion_certified: false`
and `execution_success_assessed: false`. Correct extraction does not establish a successful
edit, verified fit, end-to-end usability or [K3's two independent ratings](human-scores.md).

Tests use invented predictions for arithmetic and failure cases. They check denominators,
identity/mutation, protected state, budget authority, strict shared fields and privacy of CLI
errors. A passing self-consistency test validates the scorer and labels' structure, not label
correctness or model quality. Human/B review and real saved prediction runs remain pending.

**GenAI acknowledgement:** Codex, operated for Nam Tran (exact model ID unknown), authored these
development cases, provisional labels, offline scorer and tests. No participants, paid model
calls or held-out records were used. Human label/method review remains pending.
