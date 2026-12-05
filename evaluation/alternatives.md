# Development evaluation of cheaper alternatives

Implemented offline runner and optional rating scorer. The runner uses the actual
`find_similar_for_less` service, catalogue validation, vector ranking, solver and independent
checker. No model calls, networking or application endpoints are used. Production modules
do not import this evaluator.
Tests use explicitly invented products, approvals, image vectors and ratings. **No real
20-product study or human style result is claimed.**

## Register development inputs

Choose targets and limits before seeing results. Keep the files in ignored local storage.
The registry below is illustrative; the referenced files contain real shared-schema objects,
not placeholders. No fixture catalogue or fabricated vector is supplied by this CLI.

```json
{
  "version": "alternatives-development-1",
  "partition": "dev",
  "purpose": "provided_development",
  "provenance": "Reference to the actual development selection and catalogue evidence",
  "catalogue_path": "catalogue.json",
  "vectors_path": "vectors.json",
  "as_of": "2026-11-28T12:00:00+00:00",
  "targets": [{"id": "desk_case", "input_path": "targets/desk.json"}]
}
```

- `catalogue_path`: shared `CatalogueFile`. Validated approvals, freshness, exact complete
  product facts and destination/delivery evidence remain required; the evaluator grants none.
- `vectors_path`: `{"space": EmbeddingSpace, "vectors": {product_id: EmbeddingVector}}`, using
  existing local image vectors. Exact model/recipe/image identity and vector bytes are retained.
- Each target file contains `room`, `source`, `context`, `target_item_id`, and `limits`, using
  existing `Room`, solved `Plan`, `VerificationContext` and `AlternativeSearchLimits`.
  `limits.max_results` must be 3; this requests **up to** three verified replacements.
  `max_products` and shared solver time/candidate limits are explicit. The original plan is
  rechecked, including pins, owned furniture, requirements and current catalogue facts.
  The product cap counts submissions to placement, including zero-candidate failures;
  quote-only skips do not consume it. The auditor checks that cap separately from rank
  order and still rejects more offers than the requested limits permit.
- `as_of` is the explicit catalogue assessment instant, not an invented current observation.
  Choose it before running; do not move it backward to make stale live facts pass.
- Use `authored_smoke` for artificial fixtures and `provided_development` for actual retained
  development inputs. These labels and provenance are caller assertions, not authenticated
  human review, model provenance or proof of development/test disjointness.

IDs and paths must be unique. Paths are relative JSON paths under the registry directory;
traversal, symlinks and nonregular files are refused. Each artifact is bounded at 2 MB, and
captured input/evidence is bounded at 128 MB. Duplicate JSON keys and nonfinite numbers fail.
Split a larger development study explicitly, preserving each batch's coverage, instead of
silently dropping targets. Do not use this command on held-out inputs.

Malformed registry/common catalogue/vector setup fails preflight without a result claim.
Once the registry and common inputs validate, missing or malformed **target** files remain
registered error rows. Readable malformed target bytes are preserved unchanged.

```sh
uv run python -m evaluation.alternatives run-dev \
  --registry artifacts/alternative-inputs/registry.json \
  --output artifacts/evaluation/alternatives-dev-<unique-id>
```

## Evidence and accounting

The output directory must be new, with no symlink parent. Within this checkout it must be
Git-ignored; external local/private temporary directories are also supported. Existing files
are never overwritten. Run in a fresh process without concurrent source changes. All registered
target bytes are captured before the first service call.
The run copies the original registry, catalogue, vectors and target files, then retains:

- Unmodified service results and every attempted/excluded product.
- Separate per-target grades and fresh source/offer independent reports.
- A flushed JSONL index, summary and manifest of exact artifact hashes.
- Code, checker, package and Git identities before/after execution, input/limit/policy identity,
  and original vector/model/catalogue evidence.

The auditor reconstructs the expected source/replacement context from captured catalogue and
trusted input. A returned context cannot raise the budget, remove requirements or pins, change
the access policy, or authorize a different snapshot. It rechecks exact report identity, actual
delivered totals/savings, target-only item changes, ranking order/score and size differences.
Input mutation or any bad offer invalidates the target's success credit; raw output survives.

Each offer has a digest binding its target input, rank and full returned offer. That digest
and the run-manifest digest printed by the CLI bind later ratings. Preserve the printed run
digest independently with the retained study record. A digest proves byte consistency, not
the truth of supplied approvals or the identity of a human rater.

Known source product IDs stay in the distinct-product denominator even when the service or
audit fails. Unidentified products and unassessed eligibility/currentness are counted explicitly;
unknown assessment is not evidence that a source was ineligible or stale.

The summary distinguishes all registered targets, catalogue-eligible source targets, currently
verified/unpinned sources, actual offers, independently verified cheaper offers, zero/one/two/
three-offer coverage, and distinct source products. Repeating one source product across rooms
does not increase the distinct-product sample. The source eligibility count refers to the
catalogue; it alone does not establish that a requested swap is valid.

`complete` is the service's status: it can mean three offers were found before checking the
whole pool. `pool_exhausted_with_known_outcomes` is stricter: all candidates in the eligible,
same-category **image-rankable** pool were attempted, with only verified/infeasible/not-cheaper
outcomes. Missing/stale vectors and other excluded products remain in raw exclusions; even an
exhausted rankable pool does not mean the whole retailer catalogue was searched. Invalid quotes,
timeouts and search limits leave candidate feasibility unknown. No global cheapest or nearest
product claim is made. Zero offers is not a successful top-three result.

Every registered target remains in coverage, including input errors, protected targets, search
limits and zero offers. Exit status is nonzero for malformed/error/audit-failed targets or code
identity changes. An ordinary limited search remains an explicit outcome. An interrupted run
without the final manifest is incomplete and cannot be scored as a completed study.

## Optional style ratings

Collect actual 1–5 style-similarity ratings against the source product for each displayed offer.
Keep participant consent/contact information and raw forms private and separate. Use opaque
rater IDs; the ID syntax does not itself anonymize identifying labels. Agree the rater protocol
and aggregation method with the team. The implementation below is provisional arithmetic.

`RatingBatch` in [alternatives.py](alternatives.py) accepts:

- `version`: `alternative-style-ratings-1`.
- `run_sha256`: the independently recorded completed-run manifest digest.
- `purpose`: `provided_ratings` for saved observations, or `authored_smoke` for test values.
  An `authored_smoke` run cannot be relabelled as provided human observations.
- `rater_ids`: unique registered opaque IDs.
- `ratings`: unique `{target_id, rank, offer_sha256, rater_id, score}` records. Rank is 1–3,
  score is a strict integer 1–5. Missing observations are omitted, never imputed.

```sh
uv run python -m evaluation.alternatives score-ratings \
  --run artifacts/evaluation/alternatives-dev-<unique-id> \
  --expected-sha256 'sha256:<independently-recorded-digest>' \
  --ratings docs/private/alternative-ratings.json
```

This command verifies all retained evidence bytes before scoring and prints a hash-bound report
without changing files. Wrong run/offer identities, duplicate/unknown ratings, invalid values
and changed evidence reject the batch. An invalid or incomplete run cannot be rated. The scorer
binds historical run verification; it does not refresh retailer facts or certify that an older
plan is safe to show today.

An offer is fully rated only when every declared rater supplied a score. Report means over fully
rated offers separately from missing/partial coverage. A top-three target contributes only when
all three verified offers are fully rated; target means weight its three offers equally, then
each complete target equally. Distinct products, rating disagreements and targets averaging at
least 4 are reported separately. No overall KPI pass is certified, and absent ratings yield
undefined means. These conditional means never erase failed or unscored registered targets.

The proposal's actual 20 distinct eligible-product study, style ratings, accepted methodology
and production application integration remain pending. This evaluation module does not approve
catalogue products or turn an engineering fixture into buyable furniture.

## Retained development smoke

`artifacts/evaluation/alternatives-dev-20261128T221256546242Z` exercised three registered
synthetic targets against the actual service: one complete three-offer search, one limited
two-offer search and one limited zero-offer search. All five returned offers independently
passed and saved delivered cost. These are three scenarios for **one** invented source product,
not three real study products. Code identity stayed unchanged. The empty-rating CLI report at
`artifacts/evaluation/alternatives-rating-smoke-20261128T221256546242Z.json` retains five missing
rating slots and undefined style means. No human ratings or provider calls occurred.

After correcting the failure-path distinct-product denominator, the same saved inputs ran in
`artifacts/evaluation/alternatives-dev-denominator-review-20261128` with the same three/two/zero
offer counts, five independent passes and no ratings. Its manifest digest is
`sha256:a1316908173ff373da53bfc24ea73f66ae8a739946226a03e1cc160e1e08bbd0`.
Separate regression tests retain known product IDs on service/validation failures and keep both
products in a mixed successful/failed two-product run. The original smoke remains unchanged.
