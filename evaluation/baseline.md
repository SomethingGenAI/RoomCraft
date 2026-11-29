# LLM-only development baseline

Implemented: a versioned prompt, bounded Gemini calls, trusted-fact proposal compilation,
independent grading, raw output retention and offline replay. **No usable live model layout has
been returned yet.** Four baseline generation attempts failed at the provider; their records
are preserved below. This is not a measured geometry/style comparison against the real B agent.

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
The contract supports multiple trusted options, but real catalogue approval, B's paired input
adapter and held-out runner are still outstanding. Frozen inputs remain untouched.
Multi-option studies must also bind every candidate's access sides: the current case context
declares access by item slot. Heterogeneous candidate access requirements need an explicit
adapter/contract extension; the current singleton smoke does not test that capability.

## Provider, limits and costs

The provider uses the application's `LLM_MODEL`. Metadata for `gemini-3.8-flash` reported
revision `3.0`, generation and token-counting support on 28 Nov 2026. Token counting succeeded;
generation access is not established by metadata alone. Future paired runs must record the real
agent's exact model/configuration and inputs; using the same setting does not prove that pairing.

All baseline limits are configured with `BASELINE_*` settings in .env.example. Defaults:
three attempts, 60-second HTTP timeout, 20,000 input-token ceiling, 4,096 total output tokens
(including thoughts), low thinking level, API v1, seed zero and a US$0.05 estimate cap per run.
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

## Commands and evidence

```bash
uv run python -m evaluation.baseline run-dev --max-cases 3 --trials 1
uv run python -m evaluation.baseline replay artifacts/evaluation/<run>/results.jsonl
```

The first command makes bounded real API attempts. The second only regrades existing outputs
with the checker into a new immutable artifact; original files/cost records remain unchanged and
new API calls/cost are zero. Replay requires the matching prompt/case representation. Every run
records prompt/model/settings/code/input identity, raw calls before grading, exact candidate/check
results, timing and cost basis. Generated evidence remains ignored under artifacts/evaluation.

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

On Nam's request to diagnose access, a separate one-request diagnostic sent only “Reply exactly
OK.” to the same configured model, with a 32-token ceiling, `thinking_budget=0` requested,
no schema/tools, no retry and a 60-second timeout. It returned HTTP 503 after 9.23 s. The sanitized record is
`artifacts/provider-check/minimal-20261128T220143207985Z.json`; it is not a baseline case or
model-quality result. This makes the large baseline prompt an unlikely sole cause. Metadata
and token counting succeed, and embeddings have succeeded, while generation remains unavailable.
No authentication/quota error was observed; the exact upstream cause and billing remain unknown.
No key replacement, additional credit, automatic fallback or successful generation is claimed.
The 29 Nov documentation audit corrects the earlier interpretation of that request: budget zero
was not evidence of disabled thinking on 3.8. A tiny total-output cap can instead truncate visible
output; neither observation proves the cause of the recorded transport failure.

A later single minimal probe at 22:44 UTC used the same 32-token/no-retry configuration
and returned HTTP 504 after 58.42 s, with a deadline signal and no response/usage. Its
sanitized artifact is `artifacts/provider-check/minimal-20261128T224444237599Z.json`.
Generation remains unconfirmed. This extra connectivity check is separate from the four
baseline attempts and their reservations; its actual billing is unknown.

After about 52 minutes, one further minimal probe at 23:36 UTC returned HTTP 503 in
2.07 s, again without a response or usage. The unchanged 32-token/no-retry request is
recorded in `artifacts/provider-check/minimal-20261128T233648057111Z.json`. Generation
is still unconfirmed; this is provider-access evidence, not an additional baseline case.

On 29 Nov, the same minimal request returned503 at06:40UTC (2.49s) and, after four further
hours,504 at10:45UTC (58.81s, deadline signal). Each was one bounded request, with no
response/usage and unknown billing. Latest artifact:
`artifacts/provider-check/minimal-20261129T104528204530Z.json`. Generation remains unavailable;
these observations do not establish a key/billing cause or a model-quality result.

After the official-documentation correction, one request at 13:30 UTC used explicit API v1,
LOW thinking and a 512-token total-output ceiling, with no sampling controls, schema, tools
or retry. It still returned HTTP 504 after 59.970 s, without response or usage. The sanitized
artifact is `artifacts/provider-check/corrected-20261129T133025327680Z.json`; the US$0.01692
conservative reservation remains, while the actual charge is unknown. A metadata request
had succeeded at 13:05 UTC. These outcomes establish neither successful generation nor a
particular key, billing or server-side cause. Local ignored generation controls now explicitly
set v1/low; credentials and original failure records are unchanged.

Checks: 43 authored baseline tests and the full 815-test Python suite pass, including 18 actual
local PostgreSQL tests. Coverage includes invalid coordinates/facts, protected items, injection
delimiters, error/limit accounting, thinking usage, unexpected tool output and offline replay.
No held-out, real-catalogue/agent, K4/CLIP, physical or application-browser result is claimed.

## Registered comparisons

The [development pairing workflow](k4-pairing.md) now provides a multi-option common
registry, bounded baseline generation and a separate exact-evidence join. The
[final comparison adapter](final-comparison.md) consumes sealed room-budget inputs only
after the explicit final-evaluation gate, preserving their held-out labels. Both retain
the original raw-coordinate grade even when the exact selection later gets a separately
verified presentation for K4. All currently tested provider replies in these workflows
are authored fixtures; no successful live generation or final KPI result is claimed.
