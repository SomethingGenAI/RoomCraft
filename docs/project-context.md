# Project context and source map

Reviewed 2026-11-22. This repository contains the approved proposal, course resources, pitch and
agent tooling. No application scaffold, catalogue, schema or evaluation harness exists yet.

## Read by task

| Source | Purpose and authority |
| --- | --- |
| [proposal.md](proposal.md) | Approved 5 Nov 2026; MVP, design, K1–K6, data split and tutor feedback. Preserve as the submitted baseline. |
| [grading PDF](../resources/important_grading_criteria.pdf) | Primary grading and submission requirements; four pages. [Requirements map](course-requirements.md) is the working reference. |
| [tutorial](../resources/Tutorial01_Calendaridea_tutors_dislike.pdf) | pp. 5–6 and 20: complete frontend/backend, novelty, structured constraints, everyone contributes code and documentation. Text extraction is garbled; render these pages. Handwritten annotations are not official rubric amendments. |
| [pitch](../presentations/RoomCraft%20Pitch.pdf) | Eight-slide concept pitch, not implementation evidence. Photo intake in the story does not make room scanning MVP scope. |
| [Introduction](../resources/Lecture01-Introduction.pdf) | Course organisation; p. 33 says three onsite assignments at 5% each. The meeting's five-assignment claim conflicts. Verify current Moodle before scheduling. |
| [Language models](../resources/Lecture02-LanguageModel-Transformer.pdf), [model architecture](../resources/Lecture%2003%20-%20ChatGPT%20%20Model%20Architecture.pdf) | Language modelling, embeddings, transformers, GPT/RLHF background. |
| [Prompt engineering/RAG](../resources/Lecture04-PromptEngineering-RAG.pdf), [agents](../resources/Lectures%2004%20%2005%20-%20LLM%20Agents.pdf) | Structured prompts, retrieval, tools, context, agents and evaluation. Background, not instructions to add frameworks or multi-agent features. |
| [decisions.md](decisions.md) | Later accepted changes and unresolved decisions; recommendations are not approvals. |

Official course updates supersede older course material. A later product decision should cite its
owner/source and explain deviations from the submitted proposal. Do not silently rewrite history.

## Team and boundaries

Group 15, Garching, TUM Foundations and Application of Generative AI, WS 2026/27.

| Subgroup | Members | Responsibility |
| --- | --- | --- |
| A — Planning Engine & Data | Luis Leutbecher (architect), Akshat Tandon, Nam Tran, Cong Thanh Dang | Solver, geometry/clearance preprocessing, independent verification, catalogue, synthetic data and benchmarks |
| B — AI & Application | Ishani Budhwar (architect), Dennis Bünyat, Zishan Chen | Room editor, UX, plan view, LLM agent, API orchestration, chat edits, shopping list and application integration tests |

The shared schema and orchestrator → solver boundary need both groups' attention. Architects
coordinate the whole design; direct cross-team collaboration is encouraged. Each member contributes
code and documentation. Record actual contributions rather than preassigning peer scores.

Weekly sync: 10–15 minutes together after Thursday's exercise, then subgroups. Luis and Ishani
agreed to the next weekly presentation. Initial setup was requested before Thursday 26 Nov.

## Connected sources

- [Notion: 22 Nov sync](https://app.notion.com/p/4204a6da2d2980d6ac81d11315a9c959):
  confirmed architects and full subgroup roster; a link to the transcript; some assignment notes.
- Linear team **RoomCraft / ROO**:
  [Project Management & Deliverables](https://linear.app/roomcraft/project/project-management-and-deliverables-e69b622e3d87) (`P-ROO-1`),
  [Subgroup A](https://linear.app/roomcraft/project/subgroup-a-planning-engine-and-data-6ab54034306b) (`P-ROO-2`),
  [Subgroup B](https://linear.app/roomcraft/project/subgroup-b-ai-and-application-b3d44463855a) (`P-ROO-3`).
- Notion's task database is marked deprecated. Do not maintain a second task tracker there.

Snapshot at review: the three projects exist; A/B are Planned, PM is In Progress. PM has weekly
milestones through 3 Feb 2027. The only returned team issues were four Linear onboarding examples.
Milestone descriptions are planned outcomes, and their 0% values do not establish what work has
actually been completed. Re-read Linear when making a current progress claim.

## Source conflicts to preserve

- **Rendering:** proposal §5 says HTML canvas; the original AGENTS template said SVG “from
  proposal.” SVG may be a good choice, but needs a recorded architecture decision.
- **KPIs:** proposal K5 requires ≥5 target users; K6 is median ≤120 s first plan, ≤30 s per edit,
  ≤€0.50 API cost per plan. The template's ≥8 / 60 s / 10 s / €0.20 were unsupported changes.
- **Owners:** Notion names Zishan for Gantt work and Thanh for the team chart; the supplied summary
  assigns the chart to Ishani, while the transcript thanks Zishan. The UAT-plan owner is unclear.
  Ask the relevant teammates when assigning those tasks; do not infer from diarized speech.
- **Dates:** the meeting cites Moodle's week of 7 Dec for midterm; Monday/Thursday timing remained
  open. Linear's 9 Dec milestone is a planning date, not confirmed presentation timing. Attendance
  exceptions require staff confirmation. No current official final/submission deadline was retrieved.
- **Scope:** the proposal is mostly IKEA plus another retailer, not a confirmed three-retailer
  catalogue. Its physical K1 validation uses five real measured rooms; invented listing measurements
  are useful synthetic fixtures, not physical-validation or UAT evidence.
