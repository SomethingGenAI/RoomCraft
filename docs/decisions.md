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
| 25 Nov 2026, Luis | Rotation is 0°/90°/180°/270° (direction the front faces), axis-aligned, instead of the proposal's 0°/90°; door/drawer clearances and access sides depend on facing. See [Rotation and placement](#rotation-and-placement). |
| 25 Nov 2026, Luis | Branch naming `ROO-<n>/<description>`, enforced in CI; see [Branch naming](#branch-naming-whole-repo). |
| 25 Nov 2026, Luis (ROO-28) | Scaffold tooling: uv workspace (Python 3.13, one lockfile) with `api` and `solver` packages, the API importing the solver in-process; Vite for `web/`; psycopg 3 with a pool. Postgres via Docker Compose locally and Neon (project `snowy-tooth-66999814`, pooled URL for the app, unpooled for migrations) for the hosted demo. Gemini via an AI Studio API key; model IDs, timeouts, retries and spend cap in env settings. Migrations: Alembic with hand-written revisions (no ORM models), run over the unpooled URL; chosen over Prisma to keep schema work in Python. Python linting/formatting: Ruff. Type checker, CI and demo hosting remain open; Vercel is postponed and tracked in ROO-29. |
| 25 Nov 2026, Luis | Frontend: Tailwind CSS v4 for styling (no theme or design direction yet) and Vitest with Testing Library for tests. Canvas library, routing, data fetching/state and API type generation are Subgroup B's decision (schema-related parts with A via ROO-16). |
| 24 Nov 2026, user-requested repo overhaul | One canonical skill library and one Claude directory link. Keep scope, grading, decisions and AI evidence in docs; fold team/development context into README/AGENTS. Remove setup audits and unused authoring workflows. |

## Proposed

Awaiting review; move to Accepted when approved.

- Shared room/plan schema v1 (ROO-16) — see [below](#shared-roomplan-schema-v1-roo-16). Replaces the open "shared schema" choice (JSON Schema/consumer generation, origin/axes, versioning, money precision).

## Settle with implementation

| When / owners | Open choice |
| --- | --- |
| First running flow — architects | Package/test/deployment tools; reproducible DB migrations/seed and isolated test data. An API importing a solver package is a candidate; no separate solver service is required. |
| Catalogue/verification — A+B | Clearance assumptions, freshness/availability, delivery aggregation, embedding invalidation, geometry tolerances and failure statuses. Timeout must remain distinct from infeasibility. |
| LLM integration — B with A; architects/Akshat for access | Exact model IDs, embedding compatibility/pricing, what three revision rounds count, separate malformed-output retries, timeouts/cancellation and session spend cap. Other providers are not approved replacements. |
| Persistence/UAT — B and report owners | Consent/deletion lifecycle and participant-data handling; confirm UAT owner and official dates. |
| Evaluation — A+B | Disjoint dev/test paths, freeze manifest, commands, independent checker and isolated baseline; how K4 presents valid layouts while preserving raw baseline failures. |

Close rows with the chosen implementation and real commands. These choices do not block unrelated
work or authorize scope changes. Keep architecture/Gantt evidence with the relevant course report.

## Details

### Branch naming (whole repo)

**Status:** decided by Luis, 25 Nov 2026.

- Every branch is named `ROO-<ticket number>/<short-description>`, e.g. `ROO-16/adding-room-schemas`.
- The description says what the branch does, in lowercase kebab-case (letters, digits, single hyphens). No personal names.
- Lowercase `roo-16/...` is also accepted, because Linear writes ticket IDs in lowercase.
- Linear's branch format is set to `identifier`: "Copy git branch name" gives `roo-16`, and you add `/<description>` by hand.
- CI (`.github/workflows/branch-name.yml`) fails PRs from branches that don't match. Dependabot branches are exempt.
- *Why:* the ticket ID links the PR to Linear automatically; the description shows what the branch is for without opening the ticket.
- To rename a branch: `git branch -m <new-name> && git push origin -u <new-name>`, then delete the old remote branch.

### Shared room/plan schema v1 (ROO-16)

**Status:** proposed by Luis, 25 Nov 2026. Needs review by Ishani and one owner from each subgroup.
**Code:** `schema/` (see `schema/README.md`)

#### Source of truth and type generation
- The Pydantic models in `schema/roomcraft_schema/` are the source of truth.
- `schema/scripts/export_json_schema.py` writes JSON Schema to `schema/json/`. `npm run gen:ts` (json-schema-to-typescript) writes `schema/ts/roomcraft.ts` from it.
- Generated files are committed. CI (`.github/workflows/schema.yml`) runs the tests, regenerates both and fails if anything changed.
- *Why:* the backend already validates LLM output with Pydantic, so one side can't drift from the other. JSON Schema in between is language-neutral, and the frontend doesn't depend on the FastAPI app existing yet.
- *Rejected:* hand-written JSON Schema as the source (codegen needed on both sides); generating TS from FastAPI's OpenAPI (needs a running backend, only covers types that appear in endpoints).

#### Units and precision
- All lengths are whole centimetres (`*_cm`). Floats are rejected, not rounded.
- *Why:* CP-SAT is an integer solver, the SVG editor already uses cm, and the 5 cm walkway grid divides cm evenly. 1 cm is finer than a tape-measured room.

#### Coordinates
- Origin is the top-left corner of the room's bounding box; x grows to the right, y grows downwards (SVG convention).
- The outline is a list of corners in clockwise order on screen; every wall is horizontal or vertical. Wall `i` runs from `outline[i]` to `outline[i+1]`.
- Doors and windows are placed by wall index plus `offset_cm` from the wall's start corner, not by absolute position.
- *Why:* the editor needs no conversion. Fixed orientation means the inside of the room is always on the same side of each wall. Wall-anchored openings can't end up off the wall.

#### Rotation and placement
- `rotation` is the direction the item's front faces, in degrees clockwise on screen: 0 = down (+y), 90 = left, 180 = up, 270 = right.
- v1 accepts only 0, 90, 180 and 270 (axis-aligned). The field is plain degrees, so more angles can be allowed later without breaking stored data.
- `x_cm`, `y_cm` of a placement are the top-left corner of the footprint **after** rotation. At 90/270, width and depth swap (`footprint()`).
- *Why four angles and not two:* door/drawer clearances and the access side depend on which way the item faces.
- *Why not free rotation:* CP-SAT's no-overlap constraint and the independent checker (K1) stay simple only for axis-aligned rectangles. Diagonal placement rarely helps in small student rooms. Known gap: an armchair angled into a corner.
- Deviates from the proposal's "rotated 0° or 90°": footprints stay axis-aligned, but the four facing directions are distinct. Accepted by Luis on 25 Nov 2026; AGENTS and ROO-19 match.

#### Money
- Whole euro cents (`*_cents`), EUR only. *Why:* the budget check is exact; no float rounding.

#### Sloped ceilings
- Stored as a real slope along one whole wall: height at the wall (`low_height_cm`) and the distance at which the ceiling reaches full height (`full_height_at_cm`). The solver turns this into a no-go area per item height.
- *Why:* this is what users can measure, and it's exact rather than an approximation in steps.

#### Owned furniture
- The editor (room schema) owns size and position. `mode`: `fixed` (needs a placement, must not move), `place_anywhere` (solver places it), `replace` (not in the plan).
- Wish extraction may mention owned items but doesn't define their geometry.
- `mode` is set only by the user in the editor. No agent tool can change it; choosing `replace` in the editor counts as the confirmation AGENTS requires for removing owned furniture.

#### Plans
- A plan records `room_id` + `room_revision`. When the room changes, older plans are outdated and must be re-solved.
- Catalogue items carry a `snapshot` of size and price at planning time, plus `price_checked_at`. The plan records `catalogue_snapshot` (format TBD with ROO-18; proposal: git commit of the catalogue files).
- Verification results are structured: a `code` plus numbers (`amount_cm`, `amount_cents`). User-facing explanations insert these numbers and never generate them.
- The LLM-only baseline outputs the same plan format, so the same checker measures it (K1).

#### What the schema does not check
- Fit (overlaps, clearances, walkway, ceiling height for placed items). That is the solver and the independent checker.

#### Right angles
- Right angles stay a hard rule in v1. The editor only lets users draw horizontal and vertical walls. Rooms with angled walls or bay windows are out of scope and listed as a limitation in the reports. Revisit only if a room collected for the dev or test set can't be drawn this way.

#### Open questions
- Catalogue snapshot format (with ROO-18).
