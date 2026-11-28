# Course requirements and evidence

Working checklist, checked 24 Nov 2026 against the four-page
[grading PDF](../resources/important_grading_criteria.pdf). Current official announcements take
precedence. Product/KPI commitments come from the [approved proposal](proposal.md), especially
§6 and §8. This engineering branch has implemented libraries and measured development
checks; the [evaluation record](../evaluation/README.md) distinguishes them from final KPI
evidence. The integrated application, physical validation and real-user results remain pending.

## What earns credit

The project contributes **85%**: midterm **10**, final **20**, four reports **50**, novelty **5**.
Individual scaling is **×0.5–×1.2**; peer assessments must be fair and evidence-based. (pp. 1–2)
Build the verified workflow, collect evidence while developing, and schedule real-user/room work
early. Linear owns tasks/dates; link evidence from each report rather than creating another tracker.

| Deliverable | Required coverage and evidence |
| --- | --- |
| **Midterm — 10** (p. 1) | Clear, readable, well-timed presentation: team roles, vision, timeline, architecture and actual progress. Proposal §6 additionally commits to editor/catalogue/solver verified plans, first agent and test-set freeze. |
| **Final — 20** (p. 1) | Presentation/slide quality, team introduction, vision, timeline, system structure, progress, evaluation and **live MVP demo**. Rehearse the implemented user journey; show actual results and limitations. Bonus evidence slide optional. |
| **User Guide — 10; ≤5 pages** (p. 3) | Short, visually appealing end-user features/instructions, sections for features/roles as relevant; understandable without running the app. Implemented screenshots, measurement/failure states and landing-page link/screenshots if one exists. |
| **PM Report — 20; ≤8 pages** (pp. 3–4) | Vision/scope; standalone Gantt with categories, key subtasks, milestones and named responsibilities; technical architecture; methods and prompt engineering; team roles/contributions; progress/future plans; **~60 s pitch video attachment**. Details below. |
| **UAT Report — 10; ≤3 pages** (p. 4) | Target-user case study/background and why chosen; survey tasks/design/evaluation; survey performed with **≥5 people**; execution, feedback, analysis and whether feedback can be incorporated. Keep protocol, anonymized results and resulting changes. |
| **GenAI Safety & Reflection — 10; ≤3 pages** (p. 4) | Risks/mitigations and evidence of effectiveness; lessons against deliverables/KPIs, successes/misses, improvements and insights about GenAI. Separate implemented protections from proposals and residual risks. |
| **Novelty/value — 5** (p. 2) | A new approach/workflow/combination against an industry baseline, not a simple API wrapper or clone. Demonstrate custom geometry/clearance work, verification and feedback with code and comparisons. |

All reports are graded for structure, completeness, quality, comprehension and page limits.
Limits exclude title/contents etc.; do not presume a blanket appendix exemption. Render and inspect
artifacts to check page count/readability. Each assisted document needs its own **GenAI acknowledgement**;
[the AI log](ai-usage.md) supplies evidence but does not replace that section. Never invent results,
quotes, participants, contributions or review. Label planned, implemented and measured claims.

### PM and pitch details

- The Gantt must stand alone and include planning, UAT, reports and presentations as well as code.
  A dated Linear snapshot works only if categories, key subtasks and owners remain readable.
- Architecture shows components and mandatory verification, with proposed/implemented parts and
  the isolated evaluation baseline labelled. Team contributions cover coding and documentation.
- Show why prompt strategies helped: version, model/settings, disjoint dev data, scores/tradeoffs
  and promotion/rejection rationale. Record evidence while developing, not retrospectively.
- The pitch video states the problem and immediately demonstrates live software and the primary
  journey, explaining GenAI, tool calls and generated content. Use readable high-resolution capture
  and clear scripted voiceover. Static slides/code are insufficient; it does not replace the final demo.

## Proposal evaluation commitments

| KPI | Target and evidence |
| --- | --- |
| K1 — fit | **100%** of shown plans pass an independent checker on **30 test rooms ×3 budgets**; report LLM-only failure rate. Physically check **5 real measured rooms** with tape-marked positions and report deviations. |
| K2 — plan found | **≥90%** valid, in-budget requests within **3 revision rounds**, retaining must-haves/owned pieces; otherwise explain conflict. Log first rejection and recovery by round, deterministic rule versus agent. |
| K3 — edits | **≥85%** of **40 scripted edits** executed as intended, rated by **two team members**. |
| K4 — style/layout | Style and layout ratings **≥4/5**; blind preference over LLM-only product selection, both presented as valid layouts. Higher mean CLIP-score than LLM-only, using a model independent of ranking. Preserve raw baseline geometry failures separately. |
| K5 — usability | **≥5 eligible target users**, **SUS ≥70**, less time to a buyable plan than their usual approach. Recruit students/trainees/early employees moving into a Munich room or who moved in the last 12 months. |
| K6 — speed/cost | Logged medians **≤120 s** first plan, **≤30 s** per edit, **≤€0.50** API cost per plan. |

The proposal's data plan includes ≥10 measured real rooms and ≥20 synthetic rooms, three budgets,
40 wishes and 40 edits; disjoint development data includes ≥20 further rooms, 20 wishes and 20 edits.
Freeze held-out data at midterm; reserve it for team-requested final evaluation. Synthetic fixtures
and browser automation do not establish physical validation or real-user acceptance.

Also retain dev checks: **100%** explanation numbers match verification; **≥90%** wish-field accuracy
on the defined 40-wish evaluation; top-three cheaper alternatives rated **≥4/5** for style on 20
products with eligible alternatives, all cheaper and fitting in code. Use disjoint examples for tuning.
The UAT includes measured intake, two edits, usual-approach and blind style comparisons, layout/style
ratings and SUS; ask how participants furnished their current room (new/second-hand/taken over).

## Submission and optional bonus

One member submits the User Guide, PM and UAT reports; peer reviews are individual via Google form.
Safety is also required, though the PDF omits its uploader in the general submission sentence:
confirm the Moodle slot. Official dates come from Moodle; unextended late work loses **10% per
working day**. (p. 2)

Bonus: live Buy Me a Coffee page with a clear value proposition and support options tied to roadmap
features; actual target stakeholders reached through relevant channels, not friends/family/classmates;
interpret willingness to pay and segment/revenue implications. Amount raised is not graded. (p. 2)

[The tutorial](../resources/Tutorial01_Introduction.pdf), pp. 5–6, 20 additionally emphasises a
complete frontend/backend, structured constraints and each member coding and documenting. In the
session, tutors stressed two points that are not in the rubric but affect every graded part: most
teams lack test data, and the product must solve a real user problem (p. 10 shows the expected test
data: ground truth for benchmarking against existing apps). Lectures supply best practices, condensed
in [course practices](course-practices.md), not requirements to add frameworks or extra features.
