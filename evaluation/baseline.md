# LLM-only development baseline

Implemented: a versioned prompt, bounded Gemini calls, trusted-fact proposal compilation,
independent grading, raw output retention and offline replay. **Gemini 3.8 generation now works.**
The first live development run returned three layouts for one room at three budgets; all three
failed independent fit/access checks, while all three code-generated references passed. This
small fixture run is not a held-out KPI or a comparison against the real B agent.

The baseline lives entirely in evaluation code. Product API/solver/UI code imports none of it.
The permitted LLM-only exception lets the model choose coordinates here; no proposal is sent
to an application response. No model tool, automatic function execution, solver feedback,
output repair or retry occurs inside a trial. A separately recorded engine reference runs only
after the raw response is saved and graded.

## Input and grading contract

`BaselineCase` uses the shared Room, Plan and VerificationContext. It adds a development source
group, wishes, allowed product IDs per existing slot and optional retailer/style text. It checks
room/budget/catalogue identities, trusted initial snapshots, retained owned items, required slots,
access declarations and the entrance before calling the model. Invalid experiment input is not
counted as a model mistake. The development runner uses the existing source-allocation guard.

Generation requires an **unsolved initial selection**: no placements and no verification.
Both development runners check this before constructing the provider. Genuine fixed-owned
positions remain in the room, and pins remain in the trusted context; those are input
constraints, not a solved layout to copy. Grading still retains the model's original
coordinates without repair. This input guard does not change the provisional v1 template
or normal unsolved prompt serialization.

The prompt wraps JSON data in delimiters and escapes characters that could close them; one-pass
template substitution does not expand templates embedded in user/retailer text. Version
`llm_only_v1.txt` is **provisional**, with no model-quality score or promotion claimed.

The reply contains only selected item/product IDs and shared ItemPlacement values, or no_plan.
Code attaches dimensions, prices, quantities, roles and protection flags from trusted input;
it does not accept model-supplied facts or verification. It removes soft preferences referring
to omitted optional slots so the assembled plan remains structurally valid; no geometry, hard
requirement or budget is changed. The independent checker then runs once on those exact inputs.
After an omission or product swap, code recalculates delivery for the exact selected items
from the trusted tariff context. It discards the initial selection's quote; free-shipping
thresholds and fees cannot carry over to a different order. Unsupported delivery remains
an explicitly unquoted failed candidate and still receives the raw-coordinate check. This
attaches commercial facts, without solving or repairing the model's layout. Nine synthetic
regressions cover omission, threshold/budget boundaries and missing tariff evidence. Historical
raw outputs and their saved grades remain unchanged.

For catalogues with multiple exact-basket quotes, an optional `catalogue_validation` carries
the typed compiled product/quote authority. Registered development and final adapters must
reproduce it exactly from their captured catalogue at the declared `as_of`; fee, membership,
snapshot or timestamp differences reject the input. The initial context must resolve from
that authority, and every subsequent selection resolves independently through the same
backend quote resolver. An unquoted combination retains its raw geometry and failed grade.
Absent optional authority is omitted from serialization, preserving historical static case
and rendered-prompt bytes. No model-supplied fee is accepted and no raw layout is repaired.

Missing must-haves/owned items, moved pins and invalid fit/budget remain failures. Unknown IDs,
extra fields, duplicate keys, nonfinite numbers, Markdown-wrapped JSON and invalid coordinates
are not silently repaired. No-plan, malformed, truncated, blocked and unattempted requests stay
in the request denominator. The checked-candidate rate is undefined when no candidate was checked.

The current CLI supplies authored wishes and four synthetic products, with one product option
per slot. This exercises placement/optional omission; it does not test real product/style choice.
Registered studies also support the reviewed real multi-option catalogue. B's paired input
adapter and actual frozen-data evaluation remain outstanding; frozen inputs remain untouched.
Multi-option studies must also bind every candidate's access sides: the current case context
declares access by item slot. Heterogeneous candidate access requirements need an explicit
adapter/contract extension; the current singleton smoke does not test that capability.

## Provider, limits and costs

Choose the provider with `--provider gemini` (default) or `--provider bedrock`. This section
covers Gemini; [Claude on Bedrock](#claude-on-bedrock) lists what differs.

The provider uses the application's `LLM_MODEL`. Metadata for `gemini-3.8-flash` reported
revision `3.0`, generation and token-counting support on 28 Nov 2026. Token counting succeeded;
generation access is not established by metadata alone. Future paired runs must record the real
agent's exact model/configuration and inputs; using the same setting does not prove that pairing.

The offline Gemini baseline has its own [defaults](baseline_provider.py), independent
of the live provider and tiers. Only add the `BASELINE_*` settings you want to override
to your local environment. These values reproduce the current defaults.

```dotenv
BASELINE_MODEL_REVISION=3.0
BASELINE_PRICING_MODEL=gemini-3.8-flash
BASELINE_PRICING_VALID_UNTIL=2026-12-31
BASELINE_INPUT_USD_PER_MILLION_TOKENS=0.75
BASELINE_OUTPUT_USD_PER_MILLION_TOKENS=3.75
BASELINE_SPEND_CAP_USD=0.05
BASELINE_MAX_REQUESTS=3
BASELINE_TIMEOUT_S=60
BASELINE_MAX_PROMPT_BYTES=100000
BASELINE_MAX_INPUT_TOKENS=20000
BASELINE_MAX_OUTPUT_TOKENS=4096
BASELINE_API_VERSION=v1
BASELINE_THINKING_LEVEL=low
BASELINE_SEED=0
```

SDK retries and automatic function calling are disabled. Count/input failures consume an attempt
without a paid generation. Each paid attempt reserves the input and total-output ceilings first
(US$0.03036 at defaults). Verified usage counts replace that reservation; missing/inconsistent
usage or a provider exception retains
it and stops further calls in that run. Exceptions expose sanitized codes/status, not SDK messages
or credentials. Visible candidate output is retained; hidden thinking/signatures are excluded,
while reported thinking tokens count toward cost.

Observed standard paid rates: US$0.75 per million input tokens and US$3.75 per million output
tokens, including thinking, through 31 Dec 2026. Source:
[Google pricing](https://ai.google.dev/gemini-api/docs/pricing), retrieved 28 Nov; cached bytes
SHA-256 `25c38f04bee177640f35fa4dc8b88bdd5c140574bd500fd91110d18b476160db`.
Pricing/model mismatches and expired rates fail preflight. These are USD estimates/reservations,
not billing statements or the full product's EUR/K6 ledger. Model output is not guaranteed
to repeat; multiple trials can be requested and remain separate observations.

New execution currently supports the documented `gemini-3.8-flash` configuration: `low`,
`medium` or `high` thinking, no numeric thinking budget, no ignored temperature and no unsupported
candidate-count argument. The API's default is one candidate. Remove `BASELINE_THINKING_BUDGET`
and `BASELINE_TEMPERATURE` from local environment files before a new run; supplying either fails
before client construction, including zero. Other generation models require a separately reviewed
configuration; changing a model string alone cannot reuse this profile. `BASELINE_API_VERSION`
accepts `v1` or `v1beta` and is explicitly supplied, independent of SDK/environment defaults.
Each attempted call records its actual model, API version, timeout, retry count, thinking level,
output cap, seed and JSON response mode. A 402 is recorded as `CREDITS_EXHAUSTED` with its HTTP
status; no SDK message or credential-bearing URL is logged.

Historical settings remain readable with their original numeric-budget/temperature fields and
unknown API version/thinking level; no current defaults are filled into captured settings. They
cannot authorize new execution without explicit migration. Existing call records omit the new
request-settings field when none was originally recorded. All original bytes, charges, failures
and settings stay unchanged in offline replay. Current source identities still apply to new runs.

Sources checked 29 Nov 2026: [3.8 migration](https://aistudio.google.com/docs/whats-new-gemini-3.8#migrate-to-gemini-3-8-flash),
[thinking and total output](https://aistudio.google.com/docs/thinking?generate-content=true#token-limits),
[November API-version change](https://aistudio.google.com/api-reference/api-versions).
The old SDK overview still says beta is the default; the installed locked SDK 3.6.1 and current
version guide establish v1. These corrections do not establish the cause of historical 503/504
responses or prove generation access or billing.

The price guard stops Gemini runs after 31 December 2026. The rates in the app's
[price registry](../api/src/roomcraft_api/llm_tiers.json) double on 1 January 2027, and one
reservation (US$0.06072) then exceeds the default cap. To run Gemini in 2027, check the current
price first, then set all four values:

```dotenv
BASELINE_INPUT_USD_PER_MILLION_TOKENS=1.50
BASELINE_OUTPUT_USD_PER_MILLION_TOKENS=7.50
BASELINE_PRICING_VALID_UNTIL=<date you confirmed the price for>
BASELINE_SPEND_CAP_USD=0.20
```

### Claude on Bedrock

Implemented and tested with a fake client only; **no live Claude baseline call has been made**.
[The provider](baseline_provider_bedrock.py) uses the app's Bedrock client, its
`AWS_BEARER_TOKEN_BEDROCK` and `BEDROCK_REGION`, and the model IDs and prices in
[llm_tiers.json](../api/src/roomcraft_api/llm_tiers.json). The default model is the app's
balanced Claude model, currently `eu.anthropic.claude-sonnet-5-5`. This is a working assumption
until the team confirms it. Only Claude models in that registry are accepted.

```dotenv
BASELINE_BEDROCK_MODEL=eu.anthropic.claude-sonnet-5-5
BASELINE_BEDROCK_SPEND_CAP_USD=0.25
BASELINE_BEDROCK_MAX_REQUESTS=3
BASELINE_BEDROCK_TIMEOUT_S=60
BASELINE_BEDROCK_MAX_PROMPT_BYTES=100000
BASELINE_BEDROCK_MAX_OUTPUT_TOKENS=4096
BASELINE_BEDROCK_EFFORT=low
```

The rules are the same as for Gemini: one attempt per request, no retry, no output repair, the
raw reply saved before grading, and a stop after any provider error or unconfirmed usage.
The differences are:

- **Reservation.** There is no token count before the call. Each attempt reserves one input
  token per prompt byte plus 1,000, and the full output limit. Reported usage replaces it.
- **Model identity.** Bedrock reports no model version. Each call records the requested model,
  region, limits and effort. There is no fallback model, unlike in the app.
- **Thinking.** Claude counts thinking as output tokens, so `thinking_tokens` is null, not zero.
  Thinking text is not saved.
- **JSON.** Gemini runs request a JSON reply through the API. The Claude request only asks for
  JSON in the prompt. A reply inside a Markdown code block counts as malformed.
- **Temperature and seed.** Neither is sent. The registered Claude models reject a temperature.

## Commands and evidence

```bash
uv run python -m evaluation.baseline run-dev --max-cases 3 --trials 1
uv run python -m evaluation.baseline run-dev --provider bedrock --max-cases 3 --trials 1
uv run python -m evaluation.baseline replay artifacts/evaluation/<run>/results.jsonl
```

The first two commands make bounded real API attempts. The third only regrades existing outputs
with the checker into a new immutable artifact; original files/cost records remain unchanged and
new API calls/cost are zero. Replay requires the matching prompt/case representation. Every run
records prompt/model/settings/code/input identity, raw calls before grading, exact candidate/check
results, timing and cost basis. Generated evidence remains ignored under artifacts/evaluation.

Both generation commands return a nonzero status for operational/provider/limit codes,
including unconfirmed usage even when a retained reply passes geometry checks. Raw replies
and their grades are still saved. Malformed/no-plan/invalid model answers without an
operational error are quality observations, not command failures; they remain in the
denominator. Offline replay preserves original call records rather than making a new call.

Actual 28 Nov observations (same first dev room; no prompt/placement repairs):

| Run suffix under baseline-dev- | Requested / generated | Result |
| --- | ---: | --- |
| 20261128T195153007931Z | 3 / 1 | Provider unavailable after 28.30 s; two unattempted. Exact HTTP status was not yet recorded. |
| 20261128T195335977416Z | 1 / 1 | HTTP 504 after 28.30 s, with the original 30-second timeout. |
| 20261128T195552564611Z | 1 / 1 | HTTP 503 after 2.93 s, after configuring a 60-second timeout. |
| 20261128T215902200264Z | 1 / 1 | HTTP 504 after 58.58 s; token counting succeeded (3,313 input tokens), no response or usage returned. |

No response text or usage counts were returned. Each attempt retains US$0.0342 of conservative
reservation, US$0.1368 across all four baseline runs; actual charges are unknown. These transport failures
cannot establish a model geometry-failure rate or support an engine-superiority claim. All six
separately run engine references passed, but they contain no model/real-catalogue integration.
The final offline replay at `baseline-replay-20261128T200102074379Z` preserves the first run's
failed/unattempted observations and explicitly reports no checked candidates (rate undefined).
An additional replay at `baseline-replay-20261128T200535747328Z` records the complete current
grader/checker/schema code hashes after the final provenance audit; outcomes remain unchanged.

### Current live evidence

Run `baseline-dev-20261129T135139462870Z`: one existing development room, three budgets
(EUR 250/500/900), one uncorrected Gemini 3.8 Flash response each, prompt `llm_only_v1.txt`,
API v1 and LOW thinking. All three calls completed with STOP in 2.89–3.62 seconds. All three
raw layouts failed independent checks: door swing and walking access in every case, plus one
overlap and one operational-clearance violation. All three separate engine references passed.
Reported-token cost estimate: **US$0.00961050** total; this is not a billing statement.

Inputs, prompts, raw calls, grades and engine references are retained in the ignored run
directory. Offline replay `baseline-replay-20261129T135331825693Z` retains the three failures
without new API calls or coordinate repair. The sample uses authored wishes and synthetic
products with singleton pools. It establishes working baseline execution, not general model
quality, real-product style preference, final KPIs or a same-model B comparison. No prompt
was tuned or promoted from this run.

### Provider diagnosis

Earlier diagnostics returned 503/504; the corrected v1/LOW/512-token request still timed out
at 13:30 UTC on 29 November. A separate 3.5 Flash-Lite comparison returned OK in 0.99 seconds
at 13:46 UTC. After Nam reported changing billing, the requested single 3.8 retry returned OK
in 2.25 seconds at 13:48 UTC. The configured model remains **gemini-3.8-flash**, with no automatic
fallback. The billing change is consistent with recovery; the exact earlier server cause was
not independently isolated.

Sanitized diagnostic records remain ignored in `artifacts/provider-check/`; historical baseline
failures above retain their original bytes, settings and reservations. The repeated diagnostic
narrative and abandoned temporary probe scripts were removed at Nam's cleanup request. The
actual provider adapter and regression tests remain. Historical `thinking_budget=0` requests
do not establish that thinking was disabled; current requests use documented thinking levels.

## Registered comparisons

The [development pairing workflow](k4-pairing.md) now provides a multi-option common
registry, bounded baseline generation and a separate exact-evidence join. The
[final comparison adapter](final-comparison.md) consumes sealed room-budget inputs only
after the explicit final-evaluation gate, preserving their held-out labels. Both retain
the original raw-coordinate grade even when the exact selection later gets a separately
verified presentation for K4. Registered-pairing tests still use authored provider fixtures;
the live singleton-pool development run above is separate. No live paired K4 or final KPI
result is claimed.

## Saved evidence publication, 4 December 2026

The [committed development evidence](evidence/README.md) preserves all 12 files
from the successful 29 November generation run byte-for-byte, including its
three failed raw layouts and original grades. It also preserves the historical
2 December engine requests/summary and sanitizes only that manifest's private
path keys. Source/published hashes, exact denominators and replay compatibility
limitations are recorded. No new model, solver or grader call occurred.
