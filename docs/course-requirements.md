# Course requirements and evidence

Working reference, checked 2026-11-22 against
[important_grading_criteria.pdf](../resources/important_grading_criteria.pdf). Page references below
refer to its four printed pages. Confirm newer official announcements before submission.

## Weights and shared requirements

Course project: **85%** = midterm 10 + final 20 + documentation/novelty 55. The four reports total
**50 points** (10 + 20 + 10 + 10); novelty/value proposition is the remaining **5**, not a fifth
report. Individual scaling is **×0.5–×1.2**; the rubric explicitly asks for fair, objective peer
assessment and warns about overwhelmingly biased ratings. Record actual contributions. (pp. 1–2)

All reports are assessed for structure, completeness, quality, comprehension and page limits.
If GenAI helped create a document, include a section describing that use. The
[AI log](ai-usage.md) is supporting evidence, not a substitute for this section. (pp. 1–2)

Main-document page limits exclude title/contents etc. The PDF does not grant an unlimited appendix
exemption: keep required content inside the limit and clarify any appendix policy with staff.
Check the rendered artifact, not a Markdown estimate.

## Deliverable coverage

| Deliverable | Required content | Evidence to collect |
| --- | --- | --- |
| Midterm — 10 (p. 1) | Presentation and slide quality; team roles, vision, timeline, architecture, current progress | Readable slides, dated Gantt with owners, labelled architecture and implemented progress. Proposal §6 also commits to verified plans, first agent version and test-set freeze. |
| Final — 20 (p. 1) | Presentation/slide quality; team introduction, vision, timeline, system structure, progress, evaluation; **live MVP demo** | Rehearsed running user journey, actual evaluation results and limitations; optional monetization evidence slide |
| User Guide — 10, **≤5 pages** (p. 3) | End-user application/features; sections for features/roles as relevant; visually appealing, short, understandable without running app; screenshots and link if a landing page exists | Screenshots of implemented behavior, steps through room input → plan → edits → shopping list; explain measurement limits and failure states |
| PM Report — 20, **≤8 pages** (pp. 3–4) | Vision/scope; timeline; architecture; method incl. prompt engineering; team chart; progress/future plans; pitch video attachment | See detailed checklist below |
| UAT Report — 10, **≤3 pages** (p. 4) | Target-user case study and why chosen; survey design/tasks/evaluation; survey performed with **≥5 people**; execution, feedback and analysis, including whether feedback can be incorporated | Recruitment/eligibility, protocol, anonymized results, comparisons, SUS and feedback-driven changes; separate planned study from completed results |
| GenAI Safety & Reflection — 10, **≤3 pages** (p. 4) | Safety considerations and mitigations; lessons through deliverables/KPIs/evaluation; what worked, improvements, insights about GenAI | Actual risks, implemented mitigations and tests/observations, residual limitations, measured successes and misses |
| Novelty/value — 5 (p. 2) | No simple API wrappers or clones; new approach, workflow or combination against industry baseline | Explain and demonstrate custom geometry/clearance processing, mandatory verification and feedback; baseline comparisons, including failures |

### PM details that are easy to miss

- Gantt must stand alone, cluster categories, show key subtasks and clear crew/person
  responsibilities. Include proposal/planning, UAT, reports and presentations, not just code tickets.
  A Linear screenshot is sufficient only if these are legible; record its snapshot date.
- Architecture must show technical structure/components. Mark proposed versus implemented parts;
  show the orchestrator's mandatory verification path and the separate evaluation baseline.
- Prompt engineering should explain strategies and evidence of effectiveness. Save versions,
  models/settings, dev-set definitions, scores and why a version was promoted or rejected.
- Team chart needs specific roles and actual contributions; include documentation as well as code.
- **~60-second pitch video**, submitted as an attachment: state the problem and immediately show
  live software solving it; demonstrate the primary journey, explain GenAI/tool calls/content
  generation, use readable high-resolution capture and clear scripted voiceover. Static slides or
  code alone do not meet the brief. This attachment does not replace the final live MVP demo.

## Proposal evaluation commitments

Authoritative definitions and targets: [proposal §6 and §8](proposal.md#6-key-deliverables--kpis).
Do not silently replace them with harder targets from a template or easier targets from a demo.

- K1: independent fit checking on **30 test rooms ×3 budgets**, plus **5 physical real-room checks**
  with tape-marked positions and reported deviations. Real and synthetic evidence are different.
- K2: valid, in-budget plans within three revision rounds retain all must-haves/owned pieces;
  record first rejection and deterministic-rule versus agent recovery.
- K3: **40 scripted edits**, rated by **two team members**.
- K4: user style/layout ratings, blind style preference and independent CLIP comparison. Keep raw
  baseline geometry failures separate from the valid-layout presentation used in the style study.
- K5: ≥5 eligible target users, SUS ≥70 and less time than their usual approach.
- K6: medians ≤120 s first plan, ≤30 s per edit, ≤€0.50 API cost per plan.

The proposal also requires development checks for numerical explanations, wish extraction and
cheaper alternatives. Development work uses disjoint data; freeze the held-out set at midterm.
An automated dev run cannot establish participant-rated K4/K5 or physical K1.

## Submission and optional bonus

One member submits the user guide, PM report and UAT report; peer assessments are individual via
Google form. The safety report is a required deliverable, although the PDF's general submission
sentence omits its uploader: verify the current Moodle slot. Late penalty without an extension is
10% per working day. Exact final/submission dates are to be announced on Moodle. (p. 2)

Bonus (p. 2): live Buy Me a Coffee page with clear value/support options tied to roadmap features;
support from actual target stakeholders reached through relevant channels, not friends/family/
classmates; interpret willingness to pay and segment/revenue implications. Amount raised is not
graded. This is optional and should not displace the verified core or required evaluation.

Additional tutorial requirements: a complete frontend/backend system, everyone contributing to
both coding and documentation, structured constraints and a realistic scope
([tutorial](../resources/Tutorial01_Calendaridea_tutors_dislike.pdf), pp. 5–6, 20). Mockups, pilot
sessions and synthetic examples are useful when labelled; never present them as completed user
research, measured real rooms or demonstrated runtime behavior.
