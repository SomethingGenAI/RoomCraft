# Saved style ratings for final cheaper alternatives

Implemented adapter: `evaluation.final_alternative_ratings`. It scores saved ratings against
the exact offers from a completed `evaluation.final_internal` run. It preserves the final
`held_out` scope; the existing [development scorer](alternatives.md) remains development-only.
This adapter does not generate offers, rerun the engine, call a provider, load the source
dataset or refresh catalogue facts. Its tests use authored temporary outputs and invented
ratings. No actual final evaluation or human study has been performed through this adapter.

## Authorization and retained inputs

Run only after the team explicitly requests the final evaluation, including scoring its
ratings. A nonblank `--final-evaluation-request` reference is required before any run or rating
file is read. It records a caller assertion; typing text does not grant authorization.

Keep the completed final run and its independently recorded manifest digest. Do not compute a
fresh expected digest from files that may have changed. The scorer requires
`final-internal-evidence-1`, captures every manifest-listed artifact once and checks every hash.
It also checks the archived freeze, room-budget inventory, saved target grades, raw offer
digests, summary and original code identity. Slot purposes and target registrations must match
the archived frozen settings, including partial or unknown registrations after invalid inputs.
Executed targets must match the frozen room, context, limits and catalogue/vector configuration,
and their source plan must match the captured released engine output and frozen engine input.
These are evidence consistency checks, not a solver/checker replay. Missing or changed evidence
refuses scoring.
Current scorer code or parsed-object changes during grading also refuse scoring. Run in a
fresh process without concurrent source edits.

The shared `RatingBatch` in [alternatives.py](alternatives.py) is unchanged:

- `version`: `alternative-style-ratings-1`.
- `run_sha256`: the independently recorded final run manifest digest.
- `purpose`: `provided_ratings` for saved observations, `authored_smoke` for invented tests.
  Provided ratings require every run slot to retain the purpose `provided_evidence`. Authored
  or unknown-purpose runs cannot be upgraded to human observations.
- `rater_ids`: 1–10 unique registered opaque IDs. Register the intended raters before scoring;
  removing absent raters from this list changes the denominator. IDs and purpose are assertions,
  not authenticated participation or consent.
- `ratings`: up to 3,000 unique `{target_id, rank, offer_sha256, rater_id, score}` records. Use
  target IDs, ranks and offer hashes from the retained final grades. Rank is 1–3 and score is
  an integer 1–5. Omit missing observations; never impute them.

The batch must reference this exact run and only audited, verified cheaper offers. Unknown
raters, duplicate ratings, unknown targets, changed hashes and failed offers are rejected.
Keep raw forms and consent/contact records private and separate; opaque IDs must not encode
participant names. Per-file and total capture bounds are inherited from the development
scorer (2 MB and 128 MB respectively).

```sh
uv run python -m evaluation.final_alternative_ratings \
  --run artifacts/evaluation/final-internal-<unique-id> \
  --expected-sha256 'sha256:<independently-recorded-run-digest>' \
  --ratings docs/private/final-alternative-ratings.json \
  --final-evaluation-request '<reference-to-actual-team-request>' \
  > docs/private/final-alternative-style-scores-<unique-id>.json
```

Use a new private output filename and retain the exit status. The CLI prints JSON without
changing its inputs. It does not archive them: retain the original run, independent digest and
raw rating file alongside the report. Python callers can use
`score_final_ratings(run_directory, expected_sha256, ratings_path,
final_evaluation_request=...)`.

## Read coverage before scores

The report is `final-alternative-style-scores-1` with scope
`held_out_engine_alternative_style_ratings_only`. It retains the freeze/run/rating hashes,
captured file hashes, original purposes, inventory scope and scorer identities. The original
`run_alternative_summary` is retained unchanged; its zero rating count describes the engine
run before later ratings, not the new rating batch.

Every known registered target stays in the denominator, including invalid registrations,
missing source plans, search failures, audit failures and zero offers. Unknown-registration
room-budget slots are counted separately because their number of targets cannot be inferred.
The report never silently treats those slots as successful empty requests.

An offer is fully rated only when every registered rater supplied a score. Partial offers and
missing rater slots remain explicit. Means cover fully rated offers only; without any, means
are `null`. A fully rated top-three target needs three verified offers and all their ratings.
Its three offer means receive equal weight, then each complete target receives equal weight.
Repeated products across budgets/rooms do not increase the distinct-product count. Rating
disagreements and complete targets averaging at least 4 are reported separately.

- `rating_coverage_complete`: at least one verified offer, with no missing rating slots. It
  alone does not mean every registered target produced three offers.
- `registered_top_three_coverage_complete`: at least one registered target, no unknown
  registrations, and every target has three verified, fully rated offers. CLI exit status is
  zero only for this flag; incomplete coverage still prints its report and exits nonzero.
  Invalid inputs are refused with a nonzero status and no score report.

Both flags concern coverage, not quality. Neither establishes 20 distinct eligible products,
real human observations, production application acceptance, physical fit or KPI completion.
`twenty_product_study_completed` and `kpi_completion_certified` remain false, and human review
remains pending. The team still needs its agreed rating protocol, real observations and review.
