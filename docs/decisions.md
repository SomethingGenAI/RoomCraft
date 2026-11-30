# Decisions

Record consequential changes with date, owner/source and reason. Accepted does not mean implemented.
The [proposal](proposal.md) is the submitted baseline; [README](../README.md) holds team/source links.

## Accepted

| Date / source | Decision |
| --- | --- |
| 5 Nov 2026, approved proposal | One-room MVP and mandatory code verification; React/TS + canvas, FastAPI, CP-SAT, PostgreSQL, in-memory similarity. Concrete versions and model access still need verification. |
| 22 Nov 2026, team sync | Two subgroups with Luis/Ishani as architects; Linear tasks, Notion docs; feature PRs to main; prototypes in separate repos. |
| 22 Nov 2026, source reconciliation | Proposal KPI targets prevail over the old template. SVG was a suggestion, not an approved replacement for canvas. |
| 25 Nov 2026, Luis (PR #1 review) | Lecture/tutorial best practices are condensed in [course practices](course-practices.md) with page citations and read per task, not at startup. AGENTS adds prompt delimiters and adversarial dev cases for safety mitigations. Project skills get "use when" descriptions, sections and `evals/cases.md`; the AI log is condensed per milestone. The clean tutorial PDF replaces the annotated copy; tutors' emphasis on test data and a real user problem is recorded in course practices. |
| 25 Nov 2026, Luis (ROO-28) | Scaffold tooling: uv workspace (Python 3.13, one lockfile) with `api` and `solver` packages, the API importing the solver in-process; Vite for `web/`; psycopg 3 with a pool. Postgres via Docker Compose locally and Neon (project `snowy-tooth-66999814`, pooled URL for the app, unpooled for migrations) for the hosted demo. Gemini via an AI Studio API key; model IDs, timeouts, retries and spend cap in env settings. Migrations: Alembic with hand-written revisions (no ORM models), run over the unpooled URL; chosen over Prisma to keep schema work in Python. Python linting/formatting: Ruff. Type checker, CI and demo hosting remain open; Vercel is postponed and tracked in ROO-29. |
| 25 Nov 2026, Luis | Frontend: Tailwind CSS v4 for styling (no theme or design direction yet) and Vitest with Testing Library for tests. Canvas library, routing, data fetching/state and API type generation are Subgroup B's decision (schema-related parts with A via ROO-16). |
| 26 Nov 2026, Luis (ROO-29, trial) | Trial demo hosting on Vercel (Hobby plan) as one project with two public services from `vercel.json`: `web` (Vite) at `/` and `api` (FastAPI) at `/api/*`. The solver stays an in-process library of the API, so there are no internal services or bindings. API routes live under `/api` locally and on Vercel. Neon `production` URLs are set as Vercel env vars. Not yet a final hosting choice: revisit if the Vercel build cannot bundle the uv workspace or OR-Tools, or if solves exceed function limits. |
| 26 Nov 2026, Luis (ROO-29, previews) | Automatic Vercel preview deployments are off; production still deploys from `main`. A team member (owner, member or collaborator) triggers a preview by commenting `/preview` on a PR. The GitHub Action `preview-on-comment.yml` deploys it with the Vercel CLI and comments the URL. Fork PRs are refused because the job holds the Vercel token. This is the repo's first CI workflow; general CI (tests, lint) remains open. |
| 24 Nov 2026, user-requested repo overhaul | One canonical skill library and one Claude directory link. Keep scope, grading, decisions and AI evidence in docs; fold team/development context into README/AGENTS. Remove setup audits and unused authoring workflows. |

## Settle with implementation

PR 2 editor draft (30 Nov 2026, Dennis's requested UI migration): reuse the room types
from ROO-16 `fbd6b805aee8361ee5f5e76f2cf4576f37097c2a`, with unchanged shapes;
unused declarations and generated comments are omitted.
Lengths are whole centimetres; origin is the bounding box's top-left, x right/y down,
and wall offsets follow the clockwise outline. Canvas pixels are view coordinates only.
The editor currently creates rectangular rooms and does not edit money
(the shared contract uses integer euro cents). Schema/API integration review
contacts remain Luis (A) and Ishani (B); no approval of the unmerged contract is claimed.
Sample geometry comes from prototype `1b3010d`. Its 250 cm ceiling, 60 cm radiator
height and 30 cm window reserve are labelled demo assumptions, not measured facts or clearance policy.
Backend validation and solver enforcement remain pending; this UI never marks a plan verified.
At Dennis's request, pointer moves, furniture resizing and wall resizing now preview locally;
Only Add saves a new element; Update saves an existing edit. Cancelling or changing selection
discards that preview. Furniture and room elements support native drag-and-drop; clicks remain
available for keyboard users. Dennis requested quarter-turn rotation in both directions:
the editor stores facing angles 0/90/180/270 from the existing TS contract, while footprint
checks still use the two orthogonal orientations. Backend reconciliation remains pending.
The measurement toggle shows code-computed gaps to walls, furniture and radiators, not verified walkways.
The preview camera stays fixed during wall resizing, so the other furniture does not shift.
Radiators snap to the nearest wall. Room resizing preserves measured opening positions and
keeps radiators attached to their walls. Window-access strips block furniture above the sill;
pieces at or below sill height are allowed underneath. Radiator footprints and explicit
reserved zones remain clear. These are frontend draft rules awaiting backend reconciliation.

| When / owners | Open choice |
| --- | --- |
| Shared schema — A+B, Luis/Ishani coordinate | JSON Schema/consumer generation, origin/axes, rounding/versioning and money precision. Cm and 0°/90° are fixed; integer CP-SAT scaling and cents remain recommendations. |
| First running flow — architects | Package/test/deployment tools; reproducible DB migrations/seed and isolated test data. An API importing a solver package is a candidate; no separate solver service is required. |
| Catalogue/verification — A+B | Clearance assumptions, freshness/availability, delivery aggregation, embedding invalidation, geometry tolerances and failure statuses. Timeout must remain distinct from infeasibility. |
| LLM integration — B with A; architects/Akshat for access | Exact model IDs, embedding compatibility/pricing, what three revision rounds count, separate malformed-output retries, timeouts/cancellation and session spend cap. Other providers are not approved replacements. |
| Persistence/UAT — B and report owners | Consent/deletion lifecycle and participant-data handling; confirm UAT owner and official dates. |
| Evaluation — A+B | Disjoint dev/test paths, freeze manifest, commands, independent checker and isolated baseline; how K4 presents valid layouts while preserving raw baseline failures. |

Close rows with the chosen implementation and real commands. These choices do not block unrelated
work or authorize scope changes. Keep architecture/Gantt evidence with the relevant course report.

UI refinement (2026-11-30, Dennis request): all four walls can resize independently. Left/top drags normalise domain coordinates to the new top-left origin; the preview camera compensates so existing contents stay visually stationary. Wall-bound elements stay attached to their wall. Offset inputs are removed; dragging sets wall position. Distance labels now cover every editable element kind and remain draft geometry, not solver verification.
