# KPI status: what is done and what we still need

**Based on published evidence: K1–K6 have 0 met, 3 partially met, 3 not met.** We have working software and useful early tests, but the required final evaluation and human studies are incomplete.

Checked **8 December 2026** against GitHub main [be94a2c][snapshot] and [proposal §§6/8][proposal]. The results below come from published evidence; ask teammates for any newer private records before collecting again.

- **Met:** the full proposal target has been demonstrated with the required data.
- **Partially met:** relevant early measurements exist, but required coverage or checks are missing.
- **Not met:** the required assessment has not been completed. This status does not say the feature is broken.

## Quick overview

| KPI | Status | Main work still required |
| --- | --- | --- |
| **K1 — Furniture fits** | **Partially met** | Same-input RoomCraft/LLM-only evaluation and five physical room checks. |
| **K2 — A plan is found** | **Partially met** | Measure current app success on the full test set, including recovery rounds. |
| **K3 — Edits work correctly** | **Not met** | Execute 40 commands; two teammates rate every outcome. |
| **K4 — Style and layout match** | **Not met** | User ratings, blind comparison and independent CLIP scores. |
| **K5 — Easier to use** | **Not met** | Five eligible users, comparison with their usual method and SUS questionnaire. |
| **K6 — Fast and affordable** | **Partially met** | Complete first-plan/edit timings and API costs on the current app. |

## What each KPI means

### K1 — Does the furniture actually fit? · Partially met

This checks whether a displayed plan respects walls, door swings, furniture access and budget. **Target:** 100% pass the independent checker on 30 rooms ×3 budgets; compare LLM-only failures and physically check five rooms.

**What we have:** [60/60 engine plans][engine] passed verification and a repeat check on 20 development rooms with four synthetic products. Repeating the same checker confirms consistency; physical fit is still untested. A separate [LLM-only test][baseline] passed **0/3**, using one room. “LLM-only” means the same model proposes a layout without our solver.

**What remains:** test both methods on identical frozen rooms, wishes, budgets and products. In five measured rooms, mark furniture positions on the floor with tape and compare planned versus measured distances. The 60 and three requests are different samples; they cannot support a direct comparison.

### K2 — How often do we get a usable plan? · Partially met

K1 checks the correctness of displayed plans; K2 counts how often a request produces a plan at all. **Target:** ≥90% succeed within budget and three revision rounds, keeping required/owned items; otherwise explain the conflict. Report first rejections and recoveries by round, rule versus agent.

**What we have:** engine **60/60**, comprising 38 initial successes and 22 after a rule removed an optional item. The [real-agent development run][agent] succeeded on **7/8 ordinary requests (87.5%)**—below 90% in this small sample.

**What remains:** evaluate the current full app, keeping failed requests in the count. Correct a reporting ambiguity: its three “agent resolutions” are unsuccessful attempts on one failed request; **zero requests were successfully rescued by agent revision** in that run.

### K3 — Does a chat edit do what was requested? · Not met

For “make the desk cheaper and keep my bed”, check that the price falls, the bed stays, and the resulting plan passes verification. **Target:** ≥85% of 40 commands executed correctly, rated by two teammates; this means at least **34/40** successes under the agreed scoring rule.

**What we have:** edit implementation and tests. [50/50 one-room diagnostic responses][edit-diagnostic] interpreted a cheaper edit correctly; they did not measure the required 40 executed edits.

**What remains:** obtain the 40 supplied commands, starting plans and expected changes. Run each through the app, retain failures and have two people independently rate every result.

### K4 — Do people like the style and layout? · Not met

**Target:** average style and layout ratings ≥4/5, preference over LLM-only in a blind comparison, and a higher mean CLIP score. CLIP is a separate model measuring image/text similarity; human ratings judge the finished room.

**What we have:** [catalogue retrieval tests][retrieval], with a relevant product first in 8/8 queries where a labelled match existed. Required room ratings and paired CLIP results are missing.

**What remains:** compare selections from the same brief/catalogue. Show both as valid layouts without revealing which method made them; collect style, layout and preference answers and [calculate CLIP comparisons][comparison]. Preserve original baseline failures even if its unchanged furniture selection is separately arranged for display; record unavailable pairs.

### K5 — Is RoomCraft easier than the usual approach? · Not met

**Target:** at least five eligible users reach a plan they would buy faster than with their usual method, and average SUS ≥70/100. SUS is a standard ten-question usability questionnaire.

**What we have:** [instructions and blank forms][human]; no completed qualifying study was found.

**What remains:** recruit students, trainees or early employees moving into a Munich room, or who moved within 12 months. Give both methods the same room, taste and budget; vary which is tried first. Record time, completion, failures, SUS answers and feedback. Each RoomCraft session includes two edits and can also collect K4 ratings.

### K6 — Is it fast enough, and what does the AI cost? · Partially met

**Target:** median ≤120 seconds to the first plan, ≤30 seconds per edit, and API cost ≤€0.50/plan. Median is the middle result across repeated requests.

**What we have:** the [13-case agent run][agent] recorded median **5.65 seconds** and estimated median **€0.0078/request**. It included refusals/safety cases and started with wishes already interpreted. It predates the latest integration.

**What remains:** time the current complete first-plan and edit flows. Include wish interpretation, embeddings, generation, retries/fallbacks and verification. Record all attempts; distinguish known, estimated and unknown costs. The old planning-stage median cannot establish the full first-plan/edit target.

## Three additional proposal checks

| Check | Status and remaining work |
| --- | --- |
| **Explanation numbers: 100% correct** | **Not met:** [renderer/auditor][explanations] exist, but the required application accuracy result is missing. Check saved totals/distances, units and item identities against verification, including conflicts. |
| **Wish extraction: ≥90% on 40 labelled wishes** | **Partially met:** [latest reported dev score][wish-result] is **38/41 fields (93%) across 22 cases**. Fields are extracted facts, not whole wishes. Still need 40 human-written wishes, reviewed expected answers and actual app-output scoring. |
| **Cheaper alternatives: ≥4/5 style on 20 products, all cheaper and fitting** | **Not met:** [search/audit tools][alternatives] exist; the 20-product rated study is missing. Collect ratings and retain failed searches or fewer-than-three offers. |

## What data is already prepared?

Proposal minimum: **10 measured +20 synthetic rooms ×3 budgets =90 requests**. Nam's expanded plan: **10 measured +30 synthetic =120 requests**. [Thirty synthetic rooms/90 requests are prepared][preparation], but **0 reviewed, 0 frozen, 0 evaluated**. “Frozen” means the agreed test data is kept unchanged until final evaluation. Keep development/tuning cases separate.

The ten measured rooms remain required. Also resolve or report the [source-layout validation gap][source]: 20/20 passed the source's rules; our checker passed 5/9 converted layouts, and 11/20 could not be represented. Conversion and access-rule differences need review.

## Small handoff

1. **A with agents:** locate existing evidence, validate inputs, correct success counting and rehearse existing [engine][engine-tool], [application][app-tool] and comparison/scoring tools on development data. Record the exact app, catalogue, model and prompt versions used.
2. **B:** coordinate the actual app request/edit formats, explanation outputs and blind comparison display.
3. **Humans:** supply ten measured rooms, five physical checks, 40 human-written wishes, 40 supplied edits, two edit raters and at least five eligible users. Use the [collection forms][human]; these observations cannot be invented by agents.
4. **Together:** agree scoring and failure handling, review/freeze the test set, then authorize final runs with an API spend cap. Report each KPI's target, result, number tested, evidence and limitations.

**GenAI acknowledgement:** Nam Tran used Codex (gpt-6-astra planning, gpt-6.1-sol drafting/revision). Human review is pending. This document adds no evaluation result or authorization to run frozen data.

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
