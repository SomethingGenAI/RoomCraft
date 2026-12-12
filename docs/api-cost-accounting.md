# Shared API cost accounting — ROO-109

One PlanCostLedger belongs to a planning operation, spanning generation, catalogue queries,
provider retries/fallbacks and solver revision rounds. Keep the same object throughout;
constructing a new ledger per tool call defeats the cap. This is a sequential in-process
contract, not a persistent session service. B owns the operation/session lifetime.
Zero is a valid exhausted allowance: every positive paid reservation raises ApiCostLimit
before the provider attempt. Negative/nonfinite caps and nonpositive reservations are invalid.

A's GeminiEmbeddingProducer accepts this ledger and reserves before each embed attempt.
Reported token usage reconciles the estimate; failed calls or missing usage retain the
configured conservative reservation. Cache hits make no paid request and add no charge.
If usage exceeds the reserved bound, the actual cost stays recorded, no vector is released
when the operation cap is exceeded, and further calls stop. A provider can exceed an
assumed bound; the ledger cannot undo already billed work or guarantee the invoice amount.

USD prices use API_USD_TO_EUR, an explicit positive operator-reviewed conversion rate.
No exchange rate is assumed or fetched. Estimates retain Decimal sub-cent precision;
record the configured rate and provider prices alongside the operation's evidence. Missing
conversion blocks a paid embedding request when a shared ledger is attached. Existing
offline image precomputation may omit the ledger and uses its separate USD ceiling.

## B attachment to existing generation and orchestration

Boundary owners: Nam/Luis (A), Zishan/Ishani (B). A supplies the ledger and embedding hook;
B's current generation client/orchestrator has **not** been rewired by this PR.

~~~python
from decimal import Decimal
from roomcraft_api.api_cost import PlanCostLedger
from roomcraft_api.embedding_provider import GeminiEmbeddingProducer

ledger = PlanCostLedger(
    Decimal(str(settings.session_spend_cap_eur)),
    usd_to_eur=settings.api_usd_to_eur,
)
producer = GeminiEmbeddingProducer(settings, image_cache, ledger=ledger)
# Reuse producer.embed_text through the existing catalogue adapter; close producer on exit.
~~~

Around **each** generation attempt, including fallback/malformed-response retries, B reserves
its reviewed maximum EUR charge with ledger.reserve("generation", bound_eur). On success,
settle the returned ticket with the actual estimated EUR charge derived from trustworthy
usage and the selected model's configured input/output/thinking-token prices. On failure or
missing usage, settle(ticket, None) keeps the bound. Missing model pricing/bounds must block
paid operation or retain an explicitly justified reservation; zero-filled Usage fields do
not establish a free call. Native SDK retries must not bypass these reservations.

Model prices come from explicit `LLM_PRICE_*_EUR_PER_MTOK` settings when set (they apply to
every model), otherwise from the USD prices in `api/src/roomcraft_api/llm_tiers.json` times
`API_USD_TO_EUR`. `uv run python -m roomcraft_api.llm_prices --write` refreshes the Bedrock
prices from the AWS Pricing API (eu-central-1 regional on-demand rates, fetch date recorded)
and prints the estimated cost per plan for each tier. Gemini entries have no prices there.
Bedrock retries are off in botocore, so every sent attempt passes through the ledger.

ApiCostLimit means no further paid attempt; an unconnected producer or a separate cap per
tool is not sufficient. Log ledger.accounted_eur and entries once for the operation; do not
add the same embedding cost again from producer.calls. Outstanding reservations already
count. Reusing a foreign/settled ticket is rejected. No ledger entry contains prompts,
room data, catalogue text or credentials. Furniture-budget verification remains separate.

### Concurrent requests and Dennis's R2 review

The ledger is not thread-safe, durable, or shared across HTTP requests by itself. B must
serialize calls that share an operation and keep its ledger alive across retries, or own
an atomic shared reservation boundary for the session allowance. A separate ledger per
concurrent request, or a process-local lock across multiple workers, cannot enforce a
shared session limit. The HTTP/session implementation must define which requests share
allowance before claiming the configured session cap is enforced. Keep this separate from
the zero-cap and sequential accounting tests below; they do not prove concurrent safety.

Zishan confirmed on PR31 that R2 will reuse this contract and that he owns R3–R5
(attempt metrics and intake dev scoring). Acceptance still needs exhausted initial calls,
malformed-output retries, SDK/fallback attempts, combined generation/embedding spend, and
two simultaneous same-session requests contending for the same remainder. Missing usage
stays unknown/conservatively reserved; failed attempts must not disappear from metrics.

## Evidence and remaining acceptance

Run uv run pytest api/tests/test_api_cost.py api/tests/test_embedding_provider.py. Fake-provider
tests cover combined generation/embedding spend, retries, missing usage, cache hits, exact cap,
overruns and producer recreation without resetting the operation's ledger. These establish
the backend accounting contract, not a measured K6 result or B's live per-plan enforcement.
ROO-109 stays open until B attaches generation and request/session lifetime, including
failure/cancellation paths, and verifies the complete flow before live paid style queries.


## 3 December integration/review update

Zishan approved A's contract at #39 70153d5, now integrated into #35. His published
ROO-109/generation-ledger branch 7699631 attaches request generation/retry/fallback accounting.
Nam reviewed that branch offline: 193 focused tests passed. This supersedes any interpretation
that B request accounting is still wholly unimplemented; it is not a persistent session layer.
The same-session concurrency and live endpoint acceptance remain open with Zishan/Ishani.

Review found nested retry metrics lose failed attempts, and embedding PLAN_API_SPEND_LIMIT
escapes plan_room rather than producing the declared spend_limit status. The ledger retained
both attempts' charges in the metrics probe; this is a reporting gap, not evidence that the
ledger forgot those charges. Keep those B acceptance cases open before claiming the full flow.
See [the exact review evidence](pr-review-integration-round6-2026-12-03.md).

## 4 December: one final planning request record

The application service now emits the common orchestrator-format record once, after its
final source eligibility check; standalone plan_room calls still log by default. Overall
elapsed time includes preflight and initial embeddings. The single-cheaper-swap path
includes its actual JSON interpretation usage, failed provider requests, conservative
ledger total and alternative search statuses/candidates/code attempts in that same record.
Rejected or late JSON answers retain reported usage but cannot release a plan. llm_calls
counts returned answers; llm_requests adds failed generation attempts; token sums cover
answered calls only. JSON interpretation and deterministic alternatives add no fake agent
or revision rounds. Neither generation nor request log includes content or credentials.

The service checks and binds the explicit LedgerTextGenerator capability once, after
zero-call input preflight and before embedding/generation. Missing/noncallable/throwing
binding or an unusable returned view produces the structured configuration outcome
agent_unavailable / planning_ledger_binding_unavailable. The trusted adapter must still
honour the ledger contract; callable-shape validation cannot audit arbitrary adapters.
Compound/general edits use B's existing loop with the same request ledger. This is local
request accounting, not shared session/global enforcement or measured KPI achievement.
## 4 December: current B generation behavior

The A foundation now incorporates B42 e4982ed, including Zishan's d22b6c8 follow-up:
a generation answer whose reported cost overruns the allowance is retained because it was
already sent and paid for. The overrun stays charged and the next reservation refuses any
further call. The embedding producer still withholds an over-cap vector; the branches do
not silently equate these behaviors. Mandatory furniture fit/access/budget checks remain
separate. This is per-operation accounting, not a shared user/global allowance or K6 result.
