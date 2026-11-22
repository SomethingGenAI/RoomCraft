# Decisions and open choices

Record date, status, owner/source, choice and reason. “Recommended” is not “accepted,” and
“accepted” is not “implemented.” Linear owns task status; this file owns design rationale.

## Accepted context

| Date / source | Decision | Reason / consequence |
| --- | --- | --- |
| 2026-11-05, [approved proposal](proposal.md) | One-room MVP; LLM for taste/language, mandatory code placement/verification; React/TS, FastAPI, CP-SAT, PostgreSQL, in-memory similarity | Product and novelty baseline. Concrete runtime versions/model availability still need verification. |
| 2026-11-22, [team sync](https://app.notion.com/p/4204a6da2d2980d6ac81d11315a9c959) and supplied transcript | Two subgroups; Luis + Ishani are architects; Linear tasks, Notion docs; feature PRs to main; prototypes in separate repos | Shared ownership without duplicate task tracking. |
| 2026-11-22, user-authorized agent setup revision | Short AGENTS with linked references; shared skills remain in `.claude/skills`; repository AI log at `docs/ai-usage.md` | Portable instructions and explicit evidence with no application architecture invented. |
| 2026-11-22, source reconciliation | Use proposal KPI targets and rubric weights; canvas/SVG remains open | Correct unsupported template changes; preserve submitted proposal. |

## Architecture handoff

These replace the template's unfinished rules. Luis and Ishani coordinate decisions; the listed
groups supply/review details. Close the relevant row when implementing that component, with actual
paths and runnable commands. Work unrelated to an open row can continue.

| Decision | Recommendation to discuss | Needed before / owners |
| --- | --- | --- |
| Shared contract and numeric units | JSON Schema in `schema/`; generate TS/Pydantic consumers. Cm at the boundary, integer scaling for CP-SAT, integer cents for money; define origin, axes, rotation, rounding and versioning. | Parallel application/solver work; A+B |
| Rendering and frontend tooling | SVG is attractive for selectable rectangles and shared cm coordinates, but is a change from the proposal's canvas. Prefer a small React/TS app; choose router/state/styling only for an actual need. | Editor scaffold; Ishani + B, A reviews coordinate contract |
| Packaging and checks | Separate `web/` and Python packages; a Python `solver/` package callable by the API is a candidate, not a second service requirement. Consider npm + uv, pytest + Ruff; record versions and tested commands. | Bootstrap; both architects |
| Service boundary and persistence | Browser → API; API orchestrates solver and DB. Shared hosted PostgreSQL plus reproducible migrations/seed and isolated test data; do not run destructive tests against shared data. Select driver/migration/deployment tools. | Bootstrap/DB deployment; both architects |
| Models, embeddings and access | Gemini is the proposal baseline; confirm exact model IDs, image/text embedding compatibility, credits and pricing. Anthropic/OpenAI access was discussed, not approved as a replacement. | Provider integration; architects + Akshat |
| Retry, timeout and cost policy | Separate malformed-output retries from semantic revision rounds; choose exact limits, cancellation and per-session spend cap. Count all calls, including retries/fallback. Define what “three rounds” counts. | Agent loop; B with A |
| Settings and prompt storage | Choose one typed settings module and sanitized examples; suggest `api/prompts/` plus a prompt-change log. Model IDs and limits remain configuration. | First LLM feature; B |
| Catalogue lifecycle | Versioned records + importer; validate finite positive dimensions, clearance provenance, price freshness and delivery policy. Unknown delivery is not zero. Determine availability refresh and embedding invalidation. | Catalogue import; A |
| Verification/error contract | Typed statuses distinguish invalid input, infeasible, timeout, provider failure and verification error; only verified results can be published. Define geometry tolerances and clearance policy. | First end-to-end plan; A+B |
| Privacy and deletion | Decide consent lifecycle, deletion endpoint, session storage, redacted logs and participant-data handling; runtime enforce the chosen spend cap. | Persistence/UAT; B with report owners |
| Evaluation harness | Disjoint dev/held-out locations, freeze manifest, independent checker, isolated LLM-only baseline, exact commands and request-log schema. Decide how blind style comparison presents two valid layouts without disguising raw baseline failures. | Solver/prompt promotion and midterm freeze; A+B |
| Diagrams and reports | Keep diagram source with its report; export a readable architecture view and dated Linear Gantt snapshot with categories, owners and critical milestones. | Midterm/report drafting; architects and report authors |

## Coordination requiring source confirmation

Confirm team-chart/Gantt/UAT-plan owners and official presentation/submission dates before assigning
or publishing them. These are source conflicts, not architecture defaults; see
[project context](project-context.md). No remote tasks were created or reassigned in this revision.
