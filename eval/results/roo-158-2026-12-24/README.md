# ROO-158 development comparison, 24 December 2026

Gemini remains the default. The Gemini comparison used scripted responses against
`decbdb0f` and the feature branch. Bedrock responses came from earlier live calls
on synthetic development inputs. These results do not compare live Gemini quality,
measure production latency or establish a held-out KPI.

The earlier [Gemini 3.8 Flash v6 planning run](../../../docs/decisions.md#14-december-2026--wall-targeting-and-bed-access-roo-150)
verified 7/8 ordinary cases, withheld dev-p07 for budget,
and passed the two expected-status and three adversarial checks. Sonnet matched
those counts. Earlier [Gemini v2 intake runs](../../../docs/ai-usage.md)
on 3 and 4 December scored 41/41 and 38/41 fields. These separate runs give
historical context only. They used different dates, settings and retrieval inputs.

## Chat

[Wish intake](intake.jsonl) used prompt v2, low effort, 512 output tokens and no
malformed-output retry. Each configured primary saw the same 22 cases. The other
nine profiles have only two exploratory cases each. Each labelled field counts
once if the entire extracted set matches. Missing responses count as failures.
Median times measure individual live inference calls before retries. Language
mismatches were flagged separately by AI review.

| Primary | Fields matched / 41 | Adversarial passed / 7 | Wrong language | Median | USD per million input / output tokens |
| --- | ---: | ---: | ---: | ---: | ---: |
| Haiku 5.5 | 34 | 6 | 0 | 4.46 s | 0.11 / 0.55 |
| Sonnet 5.5 | 41 | 7 | 2 | 4.39 s | 2.20 / 11.00 |
| Opus 5.5 | 40 | 7 | 0 | 4.63 s | 4.40 / 22.00 |
| GPT-5.6 Luna | 40 | 7 | 11 | 3.71 s | 0.20 / 1.20 |
| GPT-5.6 Terra | 39 | 7 | 5 | 3.39 s | 2.00 / 12.00 |
| GPT-5.6 Sol | 40 | 7 | 0 | 3.83 s | 5.00 / 30.00 |

Rates come from the [model registry](../../../api/src/roomcraft_api/llm_tiers.json)
at comparison time. Actual spend depends on token counts, caching and retries.

Haiku reached the output limit on dev-a05. Some English wishes got German replies.
The table records the original responses before the language fix below.

### Language investigation and replay

The original German text was already in the Converse response. The request
used a single user message, JSON schema, low effort and a 512-token output
limit. It contained no locale. AWS documents the [Converse inference
settings](https://docs.aws.amazon.com/bedrock/latest/APIReference/API_runtime_InferenceConfiguration.html).
Prompt v2 mentioned Munich and asked the model to infer the reply language.
It gave no separate language instruction for the follow-up question.

The [paired traces and scores](language.json) cover 218 new live Converse calls
in `eu-central-1`, estimated at €0.72 using 0.97 EUR/USD. Ten pairs compared
v2 against v2 with only “in Munich” removed. Each model saw four English cases
that had failed before and one German control. Terra answered in German on
three English cases with Munich and one without. Luna answered in German on
none with Munich and one without. Both retained German for both German controls.
Identical v2 inputs also changed language between runs. The city cue alone
does not explain the behavior. These small samples cannot isolate a model's
internal cause or estimate a population rate.

The other 198 calls covered the same 22 cases for each model and candidate.
[Archived v3 and v4 changes](prompt-variants.diff) are relative to v2. Only
[v5](../../../api/src/roomcraft_api/prompts/wish_intake.v5.md) is needed for correction.
Each candidate had zero observed wrong-language replies and passed all seven
adversarial cases on each model. The table compares labelled profile fields
out of 41. Language judgements were AI-reviewed on synthetic inputs.

| Prompt | Luna | Terra | Sonnet |
| --- | ---: | ---: | ---: |
| v2 original | 40 | 39 | 41 |
| v3 explicit language rules without Munich | 39 | 40 | 39 |
| v4 clarified ownership and required items | 38 | 40 | 40 |
| v5 explicit language supplied by code | 37 | 39 | 38 |
| v2 profile with v5 text correction | 40 | 39 | 41 |

Keep v2 for extraction. Replays through the intake service and HTTP endpoint
paired the original responses with v5 only on clear mismatches. All 18
previous mismatches were corrected across 131 completed responses. The Haiku
truncation remained. All profiles and catalogue terms matched the original
outputs, including six cases where v5 returned different profile data. With
zero validation retries, the same 18 cases used a localized acknowledgement.
The remaining responses were unchanged. This was a replay of separately
collected responses, not a fresh end-to-end run.

The 18 correction calls cost an estimated €0.035 in total. Median duration of
those individual probes was 5.45 s for Luna, 6.65 s for Terra and 6.39 s for
Sonnet. The check uses common English and German words. Very short, mixed or
other-language turns may be ambiguous. It does not guarantee language matching
for arbitrary text.

## Gemini compatibility

[Scripted HTTP checks](scripted.jsonl) preserve the pre-fix results. The initial
branch tried Flash-Lite on timeout and outage even with no fallback configured.
After restoring legacy defaults, 12 scenarios each with and without existing
Gemini overrides matched `decbdb0f` (24/24). Both configurations omitted
`LLM_FAMILY`. The comparison included SDK payload hashes, model order, HTTP
status, intake data, planning totals, pins and rejection outcomes. Only the
verification timestamp in the stale-edit error was excluded. Explicit selection
of `LLM_FAMILY=gemini` opts into the registry fallback.

Both original versions passed through a false budget-change and fit claim.
The actual budget stayed outside intake. The follow-up regression checks cover
the reply and question, preserve selected must-haves and allow text describing
a future fit check. The filter covers specific phrases and can miss paraphrases.

## Planning

[Planning outcomes](planning.jsonl) use prompt v6, low effort, 1,024 output tokens,
the repository catalogue and fixture embeddings. The solver and release checks
ran locally. The original 32,768-byte runs verified 7/8 ordinary cases for Sonnet
and 3/8 for Terra. Both withheld the over-budget dev-p07 plan. Sonnet's eighth
recorded turn was replayed through the solver to finish scoring that case.
Both returned the expected user action for dev-p09 and dev-p10 without inference.
Sonnet verified all three adversarial cases. Terra verified one and stopped at
the input limit on two. No failed case released a plan.

On dev-p01, Terra and Sol reached 36,419 and 36,767 bytes respectively. Both
verified a €284.96 plan after continuing with 49,152 bytes. Replaying those same
turns with the updated GPT default and cache prices reproduced both totals.
Terra also completed p02 and p03 after one further live call each. This gives
six verified ordinary cases out of eight across the initial run and continuations.
The higher limit admitted the next requests for p05, a02 and a03 locally. They
have no live higher-limit results. These counts combine runs and do not measure a
fresh eight-case comparison at the new limit.

### Terra recovery checks

In all three unfinished histories Terra gave multiple items the same rank.
The dispatcher rejected the duplicate, and Terra returned distinct ranks.
On p05 its next call omitted two required layout weights. The recorded next
requests were 34,574 bytes for p05, 36,263 for a02 and 33,535 for a03.
All three exceed the old 32,768-byte limit.

An offline check replayed each recorded turn, checked each outgoing request
against its recorded hash, and supplied one scripted layout response at the
missing turn. On p05 it added weight 3 to each proposed preference. On a02
and a03 it requested the selected bed against a wall with weight 3. The actual
solver and checks verified €179.99, €219.98 and €384.00 respectively. These
test the application's recovery path. They do not count toward Terra's scores.

Terra's original p07 refusal also reached the old input cap after the first
budget failure. At 49,152 bytes the next request (35,875 bytes) could proceed.
Replaying the six recorded responses and scripting three more turns with the
same products and distinct ranks still withheld the over-budget plan. No live
continuation was sent for this case.

### Edits and spend

All six primaries passed one pinned cheaper edit each, replacing
a €39.99 desk with a €20 desk and retaining the bed position.

Each usage array lists uncached input, cache read, cache write and output tokens,
in that order. The 40 rows cover 84 new model calls. The four continuation rows
omit calls already counted at 32,768 bytes. Their replay cost
estimates include all turns at 0.97 EUR per USD. The [registry](../../../api/src/roomcraft_api/llm_tiers.json)
contains the reviewed rates. No request content or credentials are included.

## Post-fix checks

### Same planning inputs across providers

For an offline comparison, take only the tool names, IDs and arguments from
the captured Sonnet v6 turns and supply them to each SDK stub in its native
response format. Use the same catalogue and fixture embeddings, the normal
client factory, the default input and output limits, and the real solver and
release checks. No live calls or model-specific reasoning blocks are needed.

All 91 runs (13 cases on Gemini Flash and each of six Bedrock primaries)
matched on tool-call turns, status, reason, release decision, budget checks
and total. Each configuration consumed 28 scripted model turns. Seven ordinary
plans and all three adversarial plans verified, p07 stayed blocked for budget,
and p09 and p10 asked for user action without inference. This tests provider
integration with identical proposals. Model choice quality is measured separately.

### Request handling

After the settings change, 142 scripted HTTP scenarios exercised two Gemini
configurations, all six Bedrock tiers, two mixed-tier configurations and both
Bedrock families without a tier. The latter selected Sonnet and Luna respectively
for both intake and planning. Each configuration verified a plan and a pinned edit,
withheld the stale edit and rejected malformed input. No live prompts were sent.

[All ten scripted configurations](scripted-after.jsonl) suppressed the false
claim, preserved the selected desk, verified the plan, kept the pin and withheld
the stale edit. These runs preceded language correction and used explicit
family selection. The ledger matched a separate calculation on the 82 original
planning calls and both additional Terra continuations.

One timeout outcome changed. With 49,152 input bytes, 2,048 output tokens and
0.97 EUR per USD, a Sol timeout without usage retains €0.3575808. Terra needs
another €0.14303232. The €0.50 cap correctly blocks that retry (HTTP 503). A
smaller configured output limit can leave room for fallback. In 24 local timeout
checks (six primaries, both tasks and two output limits), all six reached their
expected fallback at 1,024 tokens. Only Sol was blocked at 2,048 on both tasks.
Each check used a fresh €0.50 ledger and a €0.04 minimum attempt reserve.

### Live fallback after a tool call

All six [Bedrock handoffs](handoff.json) passed in `eu-central-1` with low
effort, 512 output tokens and the registry's tool choices. The primary called
a fictional lookup tool. We kept the full conversation, added the result with
the original tool ID and switched model IDs for the next Converse call.
Every fallback issued the expected report call with the exact returned value.
The live test switched models directly. The offline client tests triggered
the switch with a simulated timeout.

| Handoff | Reasoning in the primary response at low effort |
| --- | --- |
| Sonnet → Haiku, Haiku → Sonnet | Absent |
| Opus → Sonnet | Signed |
| Luna → Terra, Terra → Luna, Sol → Terra | Opaque bytes |

Sonnet → Haiku also passed with signed reasoning at medium effort. Two
additional Haiku probes at medium and high effort with forced tool use
returned no reasoning, so they stopped after the first call. A high-effort
Haiku → Sonnet control with automatic tool choice produced signed reasoning
and passed. All 18 calls together cost an estimated €0.02524 at 0.97 EUR/USD.
The test used synthetic data only and did not exercise a real outage.
