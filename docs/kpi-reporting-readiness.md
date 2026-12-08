# KPI evidence and remaining evaluation work

**We can report development progress; the published evidence does not yet establish any
proposal KPI in full.** Implemented tools still need final runs, physical checks and human ratings.

Checked **8 December 2026**: GitHub main [`be94a2c`][snapshot], [proposal §§6/8][proposal].
“Missing” means no qualifying published result found; check private team records first.
Historical dev measurements predate the 5 December integration.

## K1–K6 at a glance

| KPI and target | What we can report now | What is required to report the KPI |
| --- | --- | --- |
| **K1 — Fit.** 100% of shown plans pass the independent checker on 30 rooms ×3 budgets; report LLM-only failures and physical deviations in five rooms. | [Engine summary][engine]: **60/60** released and repeat-checked, using 20 dev rooms and four synthetic products. [LLM-only summary][baseline]: **0/3** valid, one dev room. | Evaluate both methods on the same frozen rooms, wishes, budgets and catalogue. Save every outcome/checker report; tape-mark plans in **five real rooms** and measure deviations. |
| **K2 — Plan found.** ≥90% succeed within budget and three revisions, retaining must-haves/owned items; otherwise explain conflict. Report initial rejection and recovery by round/rule/agent. | Engine: **38 initial +22 rule-revised =60/60**. [Live-agent run][agent]: **7/8 ordinary cases (87.5%)**. These are separate experiments. | Run the current complete app on the agreed test set. Retain failed requests; calculate first-rejection and successful-recovery rates from actual outcomes. |
| **K3 — Edits.** ≥85% of **40 commands** executed as intended, rated by **two teammates**. | Edit paths/tests exist. [50/50 one-room interpretations][edit-diagnostic] do not establish execution success. | Obtain 40 commands, starting plans and expected changes. Execute, save outcomes and collect two independent ratings each. Agree scoring; ≥85% means **34/40** successes. |
| **K4 — Style/layout.** Mean style and layout ratings ≥4/5; blind preference over LLM-only; higher mean similarity from **CLIP**, a separate image/text model. | [Retrieval results][retrieval]: relevant item first in 8/8 queries with an eligible labelled match. Human ratings and paired CLIP superiority are missing. | Create matched selections; compute CLIP scores; show both as valid anonymous layouts in the same view. Collect style, layout and preference ratings. Preserve raw baseline failures and missing pairs. |
| **K5 — Usability.** ≥5 target users; **SUS usability score ≥70/100**; faster to a buyable plan than their usual approach. | [Protocol/forms][human] exist; user-study results are missing. | Compare both methods on the same room/brief with five eligible users. Balance order, record completion/time, collect ten SUS answers and feedback. |
| **K6 — Speed/cost.** Median first plan ≤120 s; edit ≤30 s; API cost ≤€0.50/plan. | [13-case agent run][agent]: median **5.65 s**, estimated median **€0.0078/request**. This mixes ordinary/refusal/safety cases and starts with a supplied wish profile. | Measure current first-plan and edit journeys separately. Include intake, embeddings, generation, retries/fallbacks and verification; report sample counts, failures and complete/estimated/unknown costs. |

## Three additional proposal checks

| Check | Current evidence → remaining work |
| --- | --- |
| **Explanation numbers: 100% match verification.** | [Renderer/auditor][explanations] exist → audit saved application outputs for correct number, unit and item identity, including conflict outputs. The final adapter covers successful-plan facts, not every model sentence. |
| **Wish extraction: ≥90% field accuracy on 40 labelled wishes.** | [Latest reported dev rerun][wish-result]: **38/41 fields (93%) across 22 cases**, not 41 wishes → supply/review 40 human wishes and labels, align scoring with the app, retain raw outputs. Keep tuning cases disjoint; agree the final scoring set before freezing. |
| **Similar for less: top-three style ≥4/5 on 20 products; all cheaper and fitting.** | [Search/audit tools][alternatives] exist → test 20 distinct products with eligible alternatives and collect actual similarity ratings. Retain fewer-than-three offers and failures. |

## Data and reporting cautions

Proposal minimum: **10 measured +20 synthetic rooms ×3 budgets =90 requests**.
Nam's expansion: **10 measured +30 synthetic =120 requests**. The
[preparation record][preparation] has **30 synthetic rooms /90 requests prepared;
0 reviewed, 0 frozen, 0 evaluated**. Staged inputs need shared custody, review and
application-request mapping. The ten measured rooms remain required.

- Repeating the release checker is consistency evidence, not a second independent experiment.
  The three baseline requests cannot be paired with the 60 engine requests.
- In the saved agent run, `resolved_by_agent: 3` counts **three failed revision attempts**
  for `dev-p07`; **zero** successfully released requests involved agent revision.
- The [source-layout comparison][source] passed its source audit on 20/20, but the product
  checker passed **5/9 representable layouts**, with **11/20 unrepresentable**. Reconcile
  rounding/access-rule differences or report this unmet validation commitment.

## Handoff: what happens next

Dependencies to coordinate:

1. **Locate evidence:** private room files, wishes/edits, ratings and sessions. Publish safe aggregates.
2. **A with agents:** validate data, correct success counting and rehearse existing
   [engine][engine-tool], [application][app-tool], [baseline/comparison][comparison]
   and scoring tools on dev inputs. Pin code/catalogue/model/prompt/settings.
   **B:** coordinate application request/edit contracts, explanation outputs and blind displays.
3. **Humans:** ten measured rooms, five physical checks, **40 human-written wishes +40 supplied edits**,
   two edit raters and five eligible UAT users. Users are students, trainees or early employees
   moving into a Munich room, or moved within 12 months. UAT includes two edits and K4 ratings.
   Use the [collection kit][human].
4. **Review → freeze → evaluate → report.** Agree denominators, failure handling and common
   baseline inputs before outcomes; keep dev/test separate. Final runs need a team go and
   API spend cap. Each result needs its target, outcome/count, version, evidence and limitations.

**GenAI acknowledgement:** Nam Tran used Codex (gpt-6-astra planning, gpt-6.1-sol publication)
for this brief. Human review is pending; no evaluation, participant contact or Linear update occurred.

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
