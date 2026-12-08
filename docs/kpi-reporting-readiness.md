# KPI status: what is done and what we still need

**K1–K6: 0 met, 3 partially met, 3 not met, based on published evidence.** Working features and early tests exist; the required final measurements and user studies are incomplete.

**Current evaluation target, confirmed by Nam on 8 December:** **30 synthetic +10 tape-measured rooms =40 rooms ×3 budgets =120 test requests**. This expands the original proposal's 90-request minimum; it is a target, not a completed result. [Decision][sample-decision]

Checked **8 December 2026** against GitHub main [be94a2c][snapshot]. Each section quotes the [proposal][proposal]. Check for private team results before collecting again.

**Track the remaining work in [ROO-128](https://linear.app/roomcraft/issue/ROO-128/kpi-evaluation-complete-remaining-tests-and-collect-evidence-k1-k6).** This one ticket contains the KPI checklist and evidence collection; Nam coordinates it.

- **Met:** the complete target is demonstrated with the required data.
- **Partially met:** early measurements support part of it; required tests remain.
- **Not met:** the required assessment is unfinished. It does not mean the feature is broken.

## Quick overview

| KPI | Status |
| --- | --- |
| **K1 — Furniture fits** | **Partially met** |
| **K2 — A plan is found** | **Partially met** |
| **K3 — Edits work correctly** | **Not met** |
| **K4 — Style and layout match** | **Not met** |
| **K5 — Easier to use** | **Not met** |
| **K6 — Fast and affordable** | **Partially met** |

## How a normal RoomCraft request works

1. **Gemini, the AI,** reads the user's wishes and chooses from our catalogue: real furniture with saved dimensions and prices.
2. **The solver** calculates exact furniture positions inside the room.
3. **The checker** separately checks those positions, door access, space around furniture and cost. Only a passing plan may be shown.

A **plan** is the furniture list plus its positions. In the **AI-only experiment** (“LLM-only” in the proposal), Gemini also chooses the positions. The solver does not arrange or repair them; the checker only grades the result. That experiment measures what happens when AI handles placement itself.

## K1 — Does the furniture fit? · Partially met

**Proposal — Fit validity:**

> 100 % of shown plans pass an independent geometry checker on 30 test rooms × 3 budget levels; the failure rate of the LLM-only variant is reported for comparison. In addition, plans for 5 real rooms are checked physically (positions marked on the floor with tape) and deviations are reported.

**Current scope:** apply this check to the expanded set of **40 rooms and 120 requests**. The quoted 30-room requirement is preserved as the original proposal wording. Both planning methods use the same 120 cases, each comprising one room and one budget.

**Computer test:** 20 generated rooms × budgets of €250, €500 and €900 = **60 requests**. The script supplied an **invented bed, desk, chair and optional wardrobe**, with fixed dimensions and prices in the [test-product file][test-products]. These were not IKEA products. Gemini was not called; code arranged the items and could remove the wardrobe. **60/60 requests produced passing plans.** [Results][engine]

**Second check:** the test called the same checking function again on each unchanged plan and room; all passed again. This checks software consistency, not physical fit.

**Physical testing is unfinished:** no published tape measurements check these layouts in actual rooms.

**AI-only test:** Gemini chose positions for the invented furniture in one room at three budgets. **0/3 passed the checker.** [Results][baseline] This smaller run cannot be directly compared with the 60 requests.

**Still needed:** run both methods on the same rooms, wishes, budgets and catalogue. In five real rooms, use tape to outline where each item would stand; measure the positions and empty space around them against the plan.

## K2 — How often do we get a usable plan? · Partially met

**Proposal — Plan found:**

> ≥ 90 % of requests produce a valid plan within budget and within 3 revision rounds that contains all must-haves and owned pieces; otherwise the user receives a conflict explanation. To show the benefit of the feedback loop, we report the share of first proposals rejected by verification and the share resolved in each revision round (deterministic rule vs. agent).

K2 also counts requests that produced no plan. A **revision** means code removes an optional item or AI chooses a replacement after failure, then the solver places the furniture and the checker tests the new plan.

**Evidence:** the computer test had **38 immediate successes +22 after wardrobe removal**. A [separate Gemini test with real catalogue products][agent] had eight normal requests, two requiring wardrobes/shelving unsupported in that test setup, and three attempts to trick the AI. **7/8 normal requests produced a verified plan (87.5%)**—below 90% in this small sample.

**Still needed:** run the current app, count every request and report successful retries. The saved “three agent resolutions” were three unsuccessful attempts on one failed request, not three rescued plans.

## K3 — Does a chat edit do what was requested? · Not met

**Proposal — Chat edits:**

> ≥ 85 % of 40 scripted edit commands executed as intended (rated by two team members).

For “make the desk cheaper and keep my bed”, success means a cheaper desk, an unchanged bed and a passing layout check.

**Evidence:** [50 responses in one test room][edit-diagnostic] correctly named the item and requested a cheaper swap. That checked the AI’s understanding, not whether 40 different edits produced the right room changes.

**Still needed:** execute 40 commands from recorded starting plans; save each result, including failures. Two teammates independently compare each result with its expected change. Agree how disagreements count. The target requires **34/40 successes**.

## K4 — Does the room match the user's taste? · Not met

**Proposal — Style match:**

> ≥ 4/5 average user rating, and preferred over the LLM-only product selection in a blind comparison (both shown as valid layouts in the same plan view). Automatic checks: higher mean CLIP-score (cosine similarity between style description and selected product images) than the LLM-only selection; CLIP is independent of our ranking model.
>
> **Layout:** ≥ 4/5 average UAT rating for “Would you arrange your room like this?”

People rate the finished room. **CLIP**, a separate model from Gemini, scores furniture photos against style text such as “warm wood and a cosy look”.

**Evidence:** of [ten searches][retrieval] such as “light-wood desk”, eight had matching catalogue items; a match ranked first in all eight. This tests individual-product search. **Room ratings and the required CLIP comparison are missing.**

**Still needed:** create both plans using the same room, wishes, budget and catalogue. Show both valid layouts as Plan A and Plan B without revealing their method. Collect style and layout ratings, ask which plan is preferred, and calculate [CLIP scores][comparison]. The same AI-selected furniture may be repositioned for display, but its original bad positions remain a K1 failure. If either furniture selection cannot be arranged safely, record that comparison as unavailable.

## K5 — Is it easier than the user's usual method? · Not met

**Proposal — Effort and usability:**

> UAT participants reach a plan they would buy in less time than with their usual approach; System Usability Scale (SUS) score ≥ 70 within a group of at least 5 target users.

**SUS** is a ten-question ease-of-use questionnaire, scored out of 100. Time both RoomCraft and the user’s usual browsing/planning tools until an acceptable purchasing plan is ready.

**Evidence:** [blank questionnaires and session instructions][human] exist. No completed qualifying user study is published.

**Still needed:** five students, trainees or early employees moving into a Munich room, or moved within 12 months, try both methods using the same room, taste and budget. Vary the order; record whether the task was completed, how long it took, failures, SUS answers and feedback. Include two edits and K4 ratings.

## K6 — Is it fast enough, and what does the AI cost? · Partially met

**Proposal — Speed and cost:**

> Median ≤ 120 s to the first plan, ≤ 30 s per edit, ≤ 0.50 € API cost per plan (logged).

**Median** is the middle recorded time when sorted. €0.50 is the **AI-service charge**, separate from furniture cost.

**Evidence:** [13 earlier requests][agent] recorded median **5.65 seconds** and estimated median **€0.0078/request**. Timing excluded wish interpretation and included refused and failed requests. This predates current app changes; complete first-plan and edit measurements remain missing.

**Still needed:** agree when timing starts and stops; include wish understanding, product and style search, AI calls, retries, another model after failure, and layout checks. Count all AI charges; retain failed requests and mark unknown costs as unknown.

## Three other checks promised in the proposal

**Explanation numbers — Not met.** The proposal says:

> Numbers in explanations match the solver output (100 %, automatic check).

[Code/tests][explanations] exist, but the complete app assessment is missing. Save messages shown to users and compare every price/distance, unit and named item with the calculation that produced it.

**Wish interpretation — Partially met.** The proposal says:

> Wish extraction: ≥ 90 % field accuracy on 40 hand-labelled free-text wishes.

The [reported score][wish-result] is **38 of 41 checked facts correct (93%), across 22 inputs**. One fact might be “needs a desk”; one written wish can contain several facts. Still needed: 40 human-written wishes, human-agreed expected answers and checking the AI’s actual answers against those expected facts.

**Cheaper alternatives — Not met.** The proposal says:

> “Find similar for less”: top-3 alternatives rated ≥ 4/5 for style similarity on 20 products, all cheaper and fitting (checked in code), for products where such alternatives exist in the catalogue.

[Tools][alternatives] exist; the 20-product rated study is missing. For each original item, check up to three cheaper replacements fit its room, then have people rate their resemblance. Keep failed searches and products with too few offers in the report.

## Prepared data: what is ready?

A **synthetic room** is a computer-generated floor plan. A **measured room** comes from tape measurements of an actual room. **Our current standard is 30 synthetic +10 measured rooms, each at three budgets: 120 requests.** The original proposal minimum was 20 synthetic +10 measured: 90 requests. One request means one room at one budget.

The [files for 30 synthetic rooms and 90 requests][preparation] are prepared: **0 reviewed, 0 frozen, 0 evaluated**. The ten measured rooms add the remaining **30 requests**. Humans must check and approve the inputs; freezing keeps approved files unchanged until final evaluation. These zeroes concern the new test set. The earlier 60 results used 20 different development rooms for building/debugging.

The **ten measured rooms** supply real room inputs. The **five physical layout checks** use five of those rooms; they do not require five additional rooms.

Another [data check][source] is unfinished: 20 original layouts passed the dataset’s rules. RoomCraft could check nine imported layouts; five passed, while eleven could not be represented. Rounding room and furniture measurements to whole centimetres can make items appear outside a wall; our walking-access rules also differ. This needs review.

## Handoff

- **Group A + coding assistants:** check inputs and prepare existing [room tests][engine-tool], [app tests][app-tool] and result calculations; record the app version, the furniture data used, and the AI model and instructions used.
- **Group B:** ensure tests use the app’s actual requests and edit operations; save responses and prepare the two-plan display without method labels.
- **Humans:** ten measured rooms, five physical checks, 40 human-written wishes, 40 supplied edits, two edit judges and five target users. Use the [forms][human]. Forty wishes and forty edit commands do not require forty participants.
- **Together:** agree how success is judged, approve the input files and keep them unchanged, authorize final runs with an agreed budget for AI charges, then publish counts, results, evidence and missed targets.

**GenAI acknowledgement:** Nam Tran used Codex (gpt-6-astra planning, gpt-6.1-sol drafting and revision). Human review is pending. This report adds no new evaluation result or permission to run frozen data.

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
[sample-decision]: decisions.md#8-december-2026--current-evaluation-sample-nam
