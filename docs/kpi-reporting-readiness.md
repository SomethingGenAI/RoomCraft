# KPI status: what is done and what we still need

**Published evidence: 0 KPIs met, 3 partially met, 3 not met.** Software is implemented, but the full proposal evaluation and human studies are incomplete.

Checked **8 December 2026** against GitHub main [be94a2c][snapshot] and [proposal §§6/8][proposal]. Check for newer private team results before collecting again.

- **Met:** the complete target is demonstrated with the required data.
- **Partially met:** early measurements support part of the target; required tests remain.
- **Not met:** the required assessment is unfinished. This does not mean the feature is broken.

## Quick overview

| KPI | Status | Main work still required |
| --- | --- | --- |
| **K1 — Furniture fits** | **Partially met** | Compare both planning methods on the same inputs; check five rooms physically. |
| **K2 — A plan is found** | **Partially met** | Measure current app success, including failed requests and recovery rounds. |
| **K3 — Edits work correctly** | **Not met** | Execute 40 commands; two teammates rate each result. |
| **K4 — Style and layout match** | **Not met** | User ratings, comparison without method labels, and CLIP scores. |
| **K5 — Easier to use** | **Not met** | Five target users; time their usual approach and collect a usability questionnaire. |
| **K6 — Fast and affordable** | **Partially met** | Measure complete first-plan/edit processing time and API cost. |

## How RoomCraft normally makes a plan

1. **AI (Gemini)** interprets wishes and chooses real catalogue furniture.
2. **Solver:** code calculates where each item goes while respecting room and budget rules.
3. **Checker:** separate code checks the finished plan for collisions, access and cost. Only a passing plan may be shown.

A plan means selected furniture **plus its positions**. The experiments below sometimes test only part of this flow; their results must say which part was tested.

## What each KPI means

### K1 — Does the furniture fit? · Partially met

**Target:** all shown plans pass the checker on 30 rooms ×3 budgets. Report AI-without-solver failures and physically check five real rooms.

**Computer test:** 20 generated rooms were each tested at €250, €500 and €900: **60 requests**. A script supplied **four invented furniture records: bed, desk, chair and optional wardrobe**. Their fixed dimensions, prices and clearances are in the [test-product file][test-products]; they are not IKEA products. There was no Gemini call. The solver arranged the supplied items; a recovery rule could drop the optional wardrobe after an unsuccessful attempt. The checker accepted **60/60 finished plans**. [Results][engine]

**Why check twice?** After a plan passed, the test ran the same checking function again on that unchanged plan and room. All passed again. This checks consistency of the software result; it adds no new real-world measurement.

**Physical testing:** No tape measurements checking these layouts in actual rooms are published.

**AI-only experiment ("LLM-only" in the proposal):** Gemini was asked to choose positions itself for the invented furniture, instead of using the solver. The checker scored its answers without repairing them: **0/3 passed**, one room at three budgets. [Results][baseline]

**Next:** run both methods on the same rooms, wishes, budgets and catalogue, then tape-mark furniture footprints in five measured rooms and compare planned versus actual distances. The 60-request and three-request tests cannot establish a direct comparison.

### K2 — How often do we get a usable plan? · Partially met

K1 checks plans that were produced; K2 also counts requests that produced nothing. **Target:** ≥90% get a valid, affordable plan within three revisions, keeping required/owned pieces; otherwise explain the conflict. Report failed first proposals and successful recovery by rule/AI and round.

**Evidence:** the computer test above had **38 first-attempt successes and 22 after removing the optional wardrobe**. A [separate test with Gemini and real catalogue products][agent] succeeded on **7/8 normal furnishing requests (87.5%)**. It used different inputs and cannot be combined with the 60-request result.

**Next:** evaluate the current full app and retain every failure. The saved summary's three “agent resolutions” were three attempts on one request that still failed, not three rescued plans. Count successful recoveries from final outcomes.

### K3 — Does a chat edit do what was requested? · Not met

For “make the desk cheaper and keep my bed”, the final desk must cost less, the bed must stay, and the plan must still pass checks. **Target:** ≥85% of 40 commands, independently rated by two teammates: at least **34/40** successes under the agreed scoring rule.

**Evidence:** [50/50 repeated responses in one test room][edit-diagnostic] gave usable AI instructions identifying the item and a cheaper swap. This checked interpretation, not whether 40 different edits actually produced the intended room changes.

**Next:** obtain 40 commands, their starting plans and expected changes; execute them, save results/failures and collect both ratings.

### K4 — Does the room match the user's taste? · Not met

**Target:** average style and layout ratings ≥4/5; people prefer RoomCraft over AI-only selection without knowing which is which. RoomCraft must also score higher using **CLIP**, a separate model comparing furniture photos with the requested style text.

**Evidence:** [catalogue search tests][retrieval] put a matching product first in eight searches where a matching item existed. This measures finding individual furniture, not whether people like the furnished room. Room ratings and the required CLIP comparison are missing.

**Next:** generate selections for the same room, wish and budget. Display both as valid layouts, hide method names, and collect ratings/preference plus [CLIP scores][comparison]. Keep original AI-only failures recorded; arranging its unchanged selection for the display must not erase those failures.

### K5 — Is it easier than the user's usual method? · Not met

**Target:** ≥5 eligible users reach a plan they would buy faster than with their usual method; average **SUS ≥70/100**. SUS is a standard ten-question usability questionnaire.

**Evidence:** [blank forms and instructions][human] exist; no completed qualifying study was found.

**Next:** recruit students, trainees or early employees moving into a Munich room, or who moved within 12 months. Give both methods the same room, taste and budget; vary which is tried first. Record time, completion, failures, SUS and feedback. Each RoomCraft session includes two edits and can also collect K4 ratings.

### K6 — Is it fast enough, and what does the AI cost? · Partially met

**Target:** median ≤120 seconds to the first plan, ≤30 seconds per edit; API cost ≤€0.50/plan. Median means sorting the recorded times and taking the middle value.

**Evidence:** [13 earlier planning requests][agent] recorded median **5.65 seconds** and estimated median **€0.0078/request**. These included failed/refused requests and started after wishes were interpreted. They predate the latest app changes.

**Next:** measure the complete first-plan and edit processing, including wish interpretation, catalogue/style search, AI calls, retries and layout checks. Count generation and style-search API costs. Agree timer boundaries and record incomplete requests and unknown costs; the earlier planning-stage figures alone do not establish this target.

## Three additional proposal checks

| Check | Status and remaining work |
| --- | --- |
| **Explanation numbers: 100% correct** | **Not met:** [code/tests][explanations] exist, but the complete app assessment is missing. Save user explanations and check every amount/distance, unit and furniture reference against the verifier's result. |
| **Wish interpretation: ≥90% on 40 labelled wishes** | **Partially met:** [38/41 facts correct (93%) across 22 inputs][wish-result]. A fact is one extracted requirement, such as needing a desk; an input can check several facts. Still need 40 human wishes, agreed expected answers and scoring of actual app responses. |
| **Cheaper alternatives: ≥4/5 style on 20 products; all cheaper and fitting** | **Not met:** [tools][alternatives] exist; the rated study is missing. For 20 products, test up to three replacements and have people rate similarity to the original. Retain unavailable offers and failed searches. |

## Prepared data and the handoff

A synthetic room is a computer-generated floor plan. A real room needs actual tape measurements. Proposal minimum: **10 real +20 synthetic rooms ×3 budgets =90 requests**. Nam expanded this to **10 real +30 synthetic =120 requests**.

[30 synthetic rooms/90 requests are prepared][preparation]: their files exist, but **0 reviewed, 0 frozen, 0 evaluated**. “Frozen” means the agreed test files stay unchanged until final evaluation; development cases remain separate. The ten measured rooms are still required.

**Another data check remains:** [20 original dataset layouts][source] passed the dataset's rules. After conversion to RoomCraft's format, only nine could be checked and five passed; eleven could not be represented. Review rounding and different access rules before claiming this validation is complete.

1. **A with agents:** locate existing evidence, validate inputs and prepare existing [solver tests][engine-tool], [full-app tests][app-tool] and comparison/scoring tools. Record app, catalogue, model and prompt versions.
2. **B:** coordinate app request/edit formats, explanation outputs and the comparison display.
3. **Humans:** ten measured rooms, five physical checks, 40 human-written wishes, 40 supplied edits, two edit raters and five eligible users. Use the [forms][human].
4. **Together:** agree scoring, freeze reviewed inputs, authorize final runs with a spend cap, and report targets/results with sample counts, sources and limitations.

**GenAI acknowledgement:** Nam Tran used Codex (gpt-6-astra planning, gpt-6.1-sol drafting/revision). Human review is pending. This document supplies no new evaluation result or final-run authorization.

[snapshot]: https://github.com/SomethingGenAI/RoomCraft/tree/be94a2c432ca4ebee5dd3571037d90c191917593
[proposal]: proposal.md#6-key-deliverables--kpis
[engine]: https://github.com/SomethingGenAI/RoomCraft/blob/be94a2c432ca4ebee5dd3571037d90c191917593/evaluation/data/dev-core-recovery-2026-12-04/initial-20-reserve-5/summary.json
[baseline]: https://github.com/SomethingGenAI/RoomCraft/blob/be94a2c432ca4ebee5dd3571037d90c191917593/evaluation/evidence/baseline-dev-20261129T135139462870Z/summary.json
[agent]: https://github.com/SomethingGenAI/RoomCraft/blob/be94a2c432ca4ebee5dd3571037d90c191917593/eval/results/agent-dev-2026-12-03-v2-compare.json
[edit-diagnostic]: https://github.com/SomethingGenAI/RoomCraft/blob/be94a2c432ca4ebee5dd3571037d90c191917593/docs/ai-usage.md#L399
[retrieval]: https://github.com/SomethingGenAI/RoomCraft/blob/be94a2c432ca4ebee5dd3571037d90c191917593/eval/dev/furniture_retrieval_results.md
[human]: ../evaluation/human-evaluation.md
[explanations]: ../evaluation/explanations.md
[wish-result]: https://github.com/SomethingGenAI/RoomCraft/blob/be94a2c432ca4ebee5dd3571037d90c191917593/docs/ai-usage.md#L348
[alternatives]: ../evaluation/alternatives.md
[preparation]: https://github.com/SomethingGenAI/RoomCraft/blob/be94a2c432ca4ebee5dd3571037d90c191917593/evaluation/data/synthetic-preparation-progress-2026-12-03.json
[source]: https://github.com/SomethingGenAI/RoomCraft/blob/be94a2c432ca4ebee5dd3571037d90c191917593/evaluation/evidence/source-core-2026-12-04/summary.json
[engine-tool]: ../evaluation/final.md
[app-tool]: ../eval/agent_planning_dev.py
[comparison]: ../evaluation/final-comparison.md
[test-products]: https://github.com/SomethingGenAI/RoomCraft/blob/be94a2c432ca4ebee5dd3571037d90c191917593/evaluation/data/synthetic-engine-profile.json
