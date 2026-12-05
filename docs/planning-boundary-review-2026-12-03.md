# Planning backend integration review — 3 December 2026

Implemented locally on ROO-103/planning-boundary-review. Base 18e5f40, ordinary merge
28912d0 of Zishan's PR44 head 0c810c6. Both parents' contribution rows survive exactly
(146 A rows and 151 B rows checked). Combined JSON/TypeScript contracts regenerated.
The existing planning service, orchestrator, solver and independent release gate are reused.
Boundary owners: Nam (A), Zishan/Ishani (B); changed-head human review remains pending.

## Confirmed defects and regressions

| Severity | Trigger / original boundary | Consequence and minimal fix |
| --- | --- | --- |
| P1 | planning_routes.py:57, default dependency caching mutable Settings | Cold HTTP request raised TypeError. Request-scoped lazy client now closes its transport in the dependency's finally block; regression leaves get_plan_client intact and fakes only the SDK transport. |
| P1 | planning_service.py:342, known unsupported must-have, pin/Pass conflict, invalid measured-owned mapping or feedback | Style producer was constructed before cheap validation. Shared turn_state_for, dispatcher input guard and recommender feedback provenance now run first, with structured reasons and zero producer/model calls or spend. Missing owned access metadata is also rejected early. No seed query vector is created. |
| P1 | planning_service.py:178, runtime uses an image_text profile | Default producer assumed legacy recipe/settings. It now consumes a defensive embedding_space copy, binds actual model/revision/dimensions/recipe and checks the returned text vector. Legacy recipe and two-argument fake factories remain supported. |
| P1 | llm_client.py:338 / agent_loop.py:106, agent config omitted max output and allowed retries outside remaining request time | Every generation now caps one candidate/output and serialized input, disables SDK retries and reduces each attempt timeout. Embedding construction/calls share the service deadline; initial embedding time is subtracted from the time passed to B's orchestrator. Failed or unreported usage retains the existing conservative reservation. |
| P2 | agent_loop.py:132, MAX_TOKENS response with valid-looking tool calls | Cut-off reply completed a proposal. Regression failed before fix; incomplete replies now dispatch no calls and release no plan. Local input-size refusal is input_limit, not a claimed provider outage. |
| P2 | planning_service.py:226, previous pinned item ID equals retained owned item ID | Schema-consistent external edit caused an uncaught duplicate-ID validation failure. It now returns invalid_input / pinned_owned_id_conflict before producer construction. |

The stateless previous plan supplies IDs and user pin constraints. Its prices/dimensions are
reloaded from current validated catalogue assessments; its verification is discarded. Existing
HTTP price-forgery and stale-room tests remain, and new tests use an unverified prior plan
with an out-of-room pin and an expired prior product. Neither releases a plan. This is fresh
verification of user-supplied positions, not authentication of prior acceptance. The production
catalogue remains the database bundle; browser/model fields cannot supply approved facts.

## Configured live-call bounds and sources

Read Google's official pages on 3 December 2026; no model request was sent:

- [Gemini pricing](https://ai.google.dev/gemini-api/docs/pricing#gemini-3.8-flash):
  standard Gemini 3.8 Flash input USD0.75/M and output USD3.75/M through 31 December 2026;
  output includes thinking. From 1 January 2027 the rates become USD1.50/M and USD7.50/M.
- [Thinking guide](https://ai.google.dev/gemini-api/docs/thinking#token-limits): maximum
  output includes thought and visible output tokens; a low ceiling can truncate either.
  Gemini 3.8 Flash defaults to medium, supports low/medium/high and does not support minimal.
- [GenerateContent configuration](https://ai.google.dev/api/generate-content#generationconfig):
  maxOutputTokens is a response cap; its default depends on the model. This page also says
  temperature is ignored for Gemini 3.6 Flash and newer. No prompt/thinking promotion is made.

For the parent's bounded live acceptance, keep LLM_MAX_INPUT_BYTES=32768,
LLM_MAX_OUTPUT_TOKENS=2048, LLM_TIMEOUT_S=30, EMBEDDING_TIMEOUT_S=20, and initially
LLM_MAX_RETRIES=0 / EMBEDDING_MAX_RETRIES=0. Each call's effective timeout is smaller when
its request has less time remaining. Keep first/edit limits at 110/25 seconds. Large histories
or MAX_TOKENS responses stop safely; output-cap quality needs real development acceptance.

Use the parent's explicitly reviewed USD-to-EUR rate r. Current Flash EUR/M rates are
0.75*r and 3.75*r. A conservative one-token-per-serialized-byte calculation gives
(32768*0.75 + 2048*3.75)/1000000 = USD0.032256 per call before an additional margin;
with r=0.9236 this is EUR0.029792. Recommend LLM_ATTEMPT_RESERVE_EUR=0.04 at that rate,
subject to operator review of exact deployed model/tool overhead. Bytes are a payload bound,
not an exact provider token count. Leave fallback disabled unless its access/rates are
reviewed. Review reservation and tariffs again in January; do not silently reuse December rates.

SESSION_SPEND_CAP_EUR remains one HTTP request's allowance, not a shared user/global EUR5
allowance. The root owns the EUR5 accounting and paid authorization. These offline checks
neither consume it nor claim to enforce it across independent/concurrent requests.

## Validation and remaining acceptance

Full Python: 2,332 passed, 42 PostgreSQL skipped. Final focused boundary/limit checks:
23 passed, including one embedding-deadline regression added after full collection. Earlier
broader integration checks: 227 passed. Ruff, formatting, settings JSON, whitespace and combined
schema generation/freshness passed. Web checks are left to the parent's combined UI integration. PostgreSQL cases require a parent-owned disposable test database; this subtask's
no-database-mutations scope leaves those skipped. No UI files, database contents, external
services or held-out evaluation were changed. Human A/B review, live provider output/latency
and parent-owned browser planning/edit acceptance remain open. No human approval is inferred.

A subsequent content-free service log records total request timing, accounted spend and the
stable input rejection code, including early preflight and initial embedding time. B's detailed
orchestrator/recovery metrics remain intact. This logging-only follow-up passed 31 focused
service/boundary/limit cases and five strengthened zero-provider/logging assertions. The full
2,332-pass result above precedes this follow-up; the full suite was not repeated for logging.

## 4 December follow-up: transport lifetime

Zishan's PR48 review found a regression in the historical request-scoped choice above:
recreating GeminiClient discarded primary cooldown after each HTTP request. The app now
retains one lazy client until shutdown, with locked app/SDK initialization and close. A
fake-clock HTTP regression reproduces primary failure → fallback, then direct fallback on
the next request, with independent request ledgers and no per-request transport close. Cold
startup, unsupported-must-have preflight and manual verification remain provider-free.
Changing runtime configuration requires restart; request accounting must not use a different
tariff/key from the retained client. Generation, solver/release and the existing request
deadline/spend semantics are unchanged. This development-only follow-up does not establish
K6, provider availability, human review or a shared allowance across requests.

Validation for this follow-up: 100 focused lifetime/HTTP/client/boundary cases passed;
full Python 2,600 passed, 49 PostgreSQL skipped. Full Ruff, 242-file format check,
settings JSON and whitespace passed. The first full run exposed two historical assertions
expecting per-request closure; those successful/outage cases now assert no close inside the
request and one close after shutdown. No new provider, database or held-out call occurred.
Parent integration owns the combined PostgreSQL, browser and configured CI checks.

## 4 December follow-up: final request metrics and edit routing

The earlier separate minimal service-log choice above is superseded by one common request
record after final release eligibility. Overall elapsed time, JSON interpretation answers
(including invalid/late output), sent failed requests, conservative spend and actual
alternative statuses/candidates/code attempts are retained without invented agent rounds.
Standalone orchestrator logging remains the default. The service validates explicit budget
binding before any embedding or generation and binds the request once; missing/broken
capability returns a structured configuration outcome after zero-call input preflight.

Conservative single-swap routing preserves existing target/source/price/delivered-total,
pin/Pass/dislike/preference guards. Compound, negated and general requests now reach B's
existing loop, not a second planner or an inappropriate one-item clarification. Authored
regressions use the real catalogue, placement and checker to verify routing and retained
required/pinned items; they do not establish general edit semantic correctness or human K3
acceptance. No agent tools, UI, model/prompts, catalogue facts or published embeddings change.
Final validation is recorded in the AI usage log; parent owns combined PostgreSQL/browser/CI
and publication. Nam (A), Zishan/Ishani (B) retain changed-boundary review responsibility.
