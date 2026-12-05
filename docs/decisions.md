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
| 25 Nov 2026, Luis | Branch naming `ROO-<n>/<description>`, enforced in CI; see [Branch naming](#branch-naming-whole-repo). |
| 25 Nov 2026, Luis (ROO-28) | Scaffold tooling: uv workspace (Python 3.13, one lockfile) with `api` and `solver` packages, the API importing the solver in-process; Vite for `web/`; psycopg 3 with a pool. Postgres via Docker Compose locally and Neon (project `snowy-tooth-66999814`, pooled URL for the app, unpooled for migrations) for the hosted demo. Gemini via an AI Studio API key; model IDs, timeouts, retries and spend cap in env settings. Migrations: Alembic with hand-written revisions (no ORM models), run over the unpooled URL; chosen over Prisma to keep schema work in Python. Python linting/formatting: Ruff. Type checker, CI and demo hosting remain open; Vercel is postponed and tracked in ROO-29. |
| 25 Nov 2026, Luis | Frontend: Tailwind CSS v4 for styling (no theme or design direction yet) and Vitest with Testing Library for tests. Canvas library, routing, data fetching/state and API type generation are Subgroup B's decision (schema-related parts with A via ROO-16). |
| 26 Nov 2026, Luis (ROO-29, trial) | Trial demo hosting on Vercel (Hobby plan) as one project with two public services from `vercel.json`: `web` (Vite) at `/` and `api` (FastAPI) at `/api/*`. The solver stays an in-process library of the API, so there are no internal services or bindings. API routes live under `/api` locally and on Vercel. Neon `production` URLs are set as Vercel env vars. Not yet a final hosting choice: revisit if the Vercel build cannot bundle the uv workspace or OR-Tools, or if solves exceed function limits. |
| 26 Nov 2026, Luis (ROO-29, previews) | Automatic Vercel preview deployments are off; production still deploys from `main`. A team member (owner, member or collaborator) triggers a preview by commenting `/preview` on a PR. The GitHub Action `preview-on-comment.yml` deploys it with the Vercel CLI and comments the URL. Fork PRs are refused because the job holds the Vercel token. This is the repo's first CI workflow; general CI (tests, lint) remains open. |
| 24 Nov 2026, user-requested repo overhaul | One canonical skill library and one Claude directory link. Keep scope, grading, decisions and AI evidence in docs; fold team/development context into README/AGENTS. Remove setup audits and unused authoring workflows. |

## Proposed

Awaiting review; move to Accepted when approved.

- 2 December, Luis's #16/#18 scope review: keep one verified room → selection → solve/check
  flow as the implementation priority. The active catalogue uses the normal German
  subtotal tariff; ordinary-price checks enforce its actual conditions. Exact-basket
  support remains for the dated illustrative snapshot and compatibility, not a second
  default shopping flow. Retain wall-anchor validation where products require it; missing
  evidence keeps those products out. No new acquisition framework, delivery settings,
  optional Feng Shui or evaluation framework in this review pass. Existing backend fields
  do not commit B to exposing every setting. Nam/Luis (A) and Zishan/Ishani (B) still need
  to agree the application-supported subset; do not silently change shared contracts.

- Shared room/plan schema v1 (ROO-16) — see [below](#shared-roomplan-schema-v1-roo-16). Replaces the open "shared schema" choice (JSON Schema/consumer generation, origin/axes, versioning, money precision).
- Rotation 0°/90°/180°/270° (direction the front faces), axis-aligned, instead of the proposal's 0°/90° — see [Rotation and placement](#rotation-and-placement). Proposed by Luis on 25 Nov 2026; changes the solver/checker boundary, so it needs an owner from each subgroup. AGENTS and ROO-19 already describe it; revert both if it is rejected. Subgroup B's editor (ROO-44) depends on it, so Ishani's review is needed before the editor builds rotation.
- Keep-free zones (user-drawn "no-go" areas, ROO-48/ROO-82/ROO-83) — see [Keep-free zones](#keep-free-zones). Decided in a Subgroup B meeting; not in the proposal, so it needs Subgroup A's agreement as a product addition.
- 2 December, Luis review #16 / Nam implementation: expose proven selection/fixed-placement conflicts through `SolveResult.conflicts` and recovery feedback. Numeric facts remain in code; unresolved searches and arbitrary rejected candidates cannot establish a measured global cause. Boundary reviewers: Nam/Luis (A), Zishan/Ishani (B); review of this extension is pending.

- 4 December, [Luis re-review #16](https://github.com/SomethingGenAI/RoomCraft/pull/16#pullrequestreview-6189440363) / Nam correction:
  retain an explicit diagnostic limit rather than assign a closest trial's shortfall to
  every layout. Measured conflicts cover fixed-placement collisions and simple proven
  selection bounds (budget, item envelope/ceiling and entrance width/headroom). They do
  not yet quantify generic packing/access failures for freely moving items. A 300 × 250 cm
  unpinned item in the synthetic 300 × 300 cm room can be proved infeasible without a
  measured global cause; code returns no invented centimetres. This leaves proposal §5 /
  K2's quantified conflict explanation only partially implemented. A trial diagnostic could
  be added separately with explicit trial identity and wording; it is not a proven repair
  or global cause. Nam/Luis (A), Ishani (B) must review this limitation before acceptance.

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
| First running flow — architects | Package/test/deployment tools; reproducible DB migrations/seed and isolated test data. An API importing a solver package is a candidate; no separate solver service is required. |
| Catalogue/verification — A+B | Clearance assumptions, freshness/availability, delivery aggregation, embedding invalidation, geometry tolerances and failure statuses. Timeout must remain distinct from infeasibility. |
| LLM integration — B with A; architects/Akshat for access | Exact model IDs, embedding compatibility/pricing, what three revision rounds count, separate malformed-output retries, timeouts/cancellation and session spend cap. Other providers are not approved replacements. |
| Persistence/UAT — B and report owners | Consent/deletion lifecycle and participant-data handling; confirm UAT owner and official dates. |
| Solver outcome — A, before the orchestrator | ROO-16 review item 5: how "no layout found" is represented. Today only `UNPLACED_ITEM` can express it. Proposal: `solver_status: solved \| infeasible \| timeout` next to the verification, and a structured hint for the agent on `infeasible` (e.g. the area/budget pre-check, or items that fail when solved one at a time). |
| Wish/intake schema — B with a reviewer from A | ROO-16 review item 6: a `Wish` model (budget, must-have categories, style text and presets). Code copies the budget into the plan and checks that the selection covers the wished must-haves, so the LLM no longer decides alone what is a must-have. Also the structured output for the wish-extraction accuracy target. |
| Revision tracking (K2) — A+B | ROO-16 review item 7: whether `parent_plan_id`, `revision_round` and `resolved_by` (rule/agent) live in the plan schema or only in the request log table. |
| Chat edits (K3) — B with A | ROO-16 review item 8: whether swap/pin/add/remove are `propose_selection` diffs with `pinned`, or a structured `EditOp` model. A new agent tool needs a team decision. |
| Movement stability (K3) — A with B | Luis's 4 December #16 suggestion, separate follow-up: pass an exact previously verified plan to a soft movement objective for retained unpinned items (Manhattan position distance plus rotation penalty), below explicit layout preferences. Define identity/edit semantics and weights with B, including the grid-trial fallback that currently clears the objective; test local edits, explicit preference precedence and hard-fit precedence. No previous-position objective or consumer integration is implemented in this correction. |
| Scope: 3D view and photo editing — team, before the midterm | Subgroup B's meeting planned a 3D view and a photo/2D/3D toggle (ROO-57, ROO-58) and moving furniture in photos (ROO-50, ROO-88, ROO-89). The proposal and AGENTS list 3D/AR as out of scope this semester; the inspiration photo and drag and drop are in. Needs a team decision before those tickets start; the schema has no 3D or photo fields. |
| Evaluation — A+B | Disjoint dev/test paths, freeze manifest, commands, independent checker and isolated baseline; how K4 presents valid layouts while preserving raw baseline failures. |

Close rows with the chosen implementation and real commands. These choices do not block unrelated
work or authorize scope changes. Keep architecture/Gantt evidence with the relevant course report.

## Details

## 3 December review correction: release context and bounded recovery

Nam authorised this correction for A implementation; A owners Nam/Luis and B owner
Ishani must review the changed contract. Verification.context_hash binds the full
trusted policy, products, access, delivery, required items and pins. Legacy records
remain readable but cannot pass can_show_plan without a new context-bound check.
The existing independent checker context serialization is moved into the shared
schema, retaining its byte identity; solver predicates remain independent.

Unresolved search is unknown feasibility. Recovery may remove an eligible optional
item and retry within at most three revisions, without inventing a geometric cause.
Without an adapter, code may remove up to three eligible optional items, one per
revision. Time and candidates remain one total request allowance. The initial
apportioning across rounds is superseded by Nam's 4 December correction following
Luis's re-review: every solve gets the full remaining allowance, including the first
attempt. Exhausted time/candidates stop before any removal or adapter call; only work
actually left over can fund a revision. Early unresolved results may request a
substitution with feedback explicitly labelled unknown feasibility. If the adapter
returns no proposal, recovery stops with the original timeout/search-limit outcome;
it does not claim a proven substitution need. Invalid input and errors still stop. These code
corrections do not establish human source validation, live integration or K2 results.

Review integration with main (2026-12-04): use the validated Ideas budget in Review instead of the earlier default-only App integration. Preserve main's normal document flow for laptop-height pages, which supersedes the earlier Review-specific fixed-height exclusion.

Review PDF page split (2026-12-04, Dennis request): supersede the earlier single-page
reference layout. Give the room its own first A4 page: concept, room measurements,
full-width 2D plan and supporting idea notes. Begin furniture selection, budget and
costs on page two, with larger product images and more table spacing. Long shopping
lists can continue onto further pages without truncation. Screen Review is unchanged.
This update is local for review; Dennis explicitly requested no direct push.

Review provenance labels (2026-12-05, Dennis request): label the fixed concept, style and
ideas copy (Demo) on screen and in the PDF, including the fixed Scandinavian room style.
Do not claim agent authorship until actual agent output supplies the content. For the
explicit unverified mock preview, show "Sample prices, not verified" beside screen totals,
above the PDF shopping list and in the PDF page footers. A verified Plan does not get the
sample-price note. This supersedes the earlier request to hide the preview-price warning.

3D room view prototype (2026-12-03, Ishani request, ROO-57; draft PR): the inactive 3D button now opens a read-only 3D view of the same `RoomDraft` the 2D plan draws, built in the browser with three.js (lazy-loaded) instead of Blender. Every wall piece, door leaf, window pane, radiator, keep-free area and furniture part is an axis-aligned box computed in code (`model/scene3d.ts`); furniture shapes reuse the photo overlay's part models from PR #25, so photo, 2D and 3D show the same objects. Illustration assumptions, not schema fields: 10 cm walls drawn outside the outline, 205 cm door height, window head at 220 cm or 15 cm below the ceiling. Sloped zones lower their knee wall and add the slope plane. Pieces can be selected and dragged across the floor in 3D (2026-12-03 follow-up); a drag uses the same `moveItem`/`snapToWalls` functions and the same undoable preview/commit as the 2D plan, so the same draft conflicts appear. Review follow-up (2026-12-03): pieces can also be dropped from the library into 3D, moved with the arrow keys and removed with Delete/Backspace (same confirmation as 2D); only the pointer that started a drag can move a piece, and a second finger cancels the drag. Conflicts from the 2D draft check are tinted red in 3D, separately from the selection outline. Doors show a frame and a handle (illustration only). Main merge (2026-12-05, after #15 and #30): the Furnish 3D placeholder now opens the same view; there, as in 2D Furnish, only furniture can be selected, locked pieces cannot be dragged, and product drops from the Furnish library work in 3D too. The view does not solve or verify anything. The scope row "3D view and photo editing" above stays open until the team decides; this PR is the evidence for that decision, not the decision itself.
