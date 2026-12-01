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

Hybrid UI adaptation (2026-11-30, Dennis request): use the supplied hybrid/custom-update HTML as visual references within the existing React/canvas editor. This supersedes the Add/Update-only editing behaviour above: existing edits and palette additions apply immediately; a pointer gesture is one undoable edit. Conflicting drafts remain editable with a visible warning and are always unverified. Reset restores the existing 17 m² sample after confirmation. Removing owned furniture through history also requires confirmation. Pan, zoom, pinch and grid affect only the view. Custom rectangle/rounded/oval choices are editor-only `piece_shapes` metadata; checks still use the full rectangular footprint and the shared schema remains unchanged. Backend reconciliation and verification remain pending.

Hybrid UI follow-up (2026-11-30, Dennis feedback): copy the reference SVG icons and furniture art (desk without a computer), panel structure and selected-object label. Remove the visible element list, example notes and distance summary; selection and deletion remain available through the canvas/Properties panel and keyboard. Custom pieces are created directly in Properties with three shape buttons. Conflicts overlay the canvas without changing layout. Grid starts enabled and ordinary touchpad wheel gestures zoom as well as pinch gestures. The requested 3D button is an inactive visual placeholder, not a 3D implementation or scope commitment.

Editor refinements (2026-11-30, Dennis feedback): keep wall handles in spans clear of openings and allow clicks just outside the painted window edge. Clear floated fieldset headings before Wall inputs. Restore native number steppers, permit typed zoom percentages (40–300%), and support native gesture events alongside wheel/pointer zoom. Match palette defaults to the supplied hybrid reference; the original prototype's 17 m² room, six furniture measurements, openings and radiator already match and remain unchanged. Desk art now includes the reference's grey rectangle without a keyboard, positioned near its back edge. Add illustrative owned-item presets for a floor plant and side table; they are editable examples, not validated catalogue products.
Editor maintainability (2026-12-01, Dennis request): keep the existing components/interaction/model/drawing separation. Extract cohesive editor controls and interaction state, keep room-data changes in model functions, and share coordinate conversion and window-clearance updates. This is a behaviour-preserving refactor; the only intended visual change is a stable document scrollbar gutter so navigation does not shift between Plan and shorter steps.
Reserved areas (2026-12-01, Dennis request): explicit user-reserved areas exclude future suggested furniture, while furniture already owned may occupy them in the Plan editor. Keep the reservation geometry in the room data and blocked-area list. Physical obstacles, door swings, window height clearances, room boundaries and furniture-to-furniture conflicts remain enforced for owned items. The later suggestion/solver path is still scaffold-only; its placement enforcement remains to be implemented and tested.
Window keep-clear depth (2026-12-01, Dennis request): default new windows and the sample's demo clearance to 10 cm; retain explicitly edited depths. Furniture intersecting a window access strip now raises the standard draft conflict regardless of sill height. Exact edge contact is allowed. This supersedes the earlier below-sill exception; explicit user-reserved areas still allow owned furniture. Sill height remains measured metadata and is validated against ceiling height.
Door swing collision fix (2026-12-01, Dennis request): draft furniture collision checks and automatic starting positions now use the actual inward quarter-circle, matching the canvas drawing for all four walls and either hinge. Keep rectangular bounds only for broad-phase intersection and room-boundary checks; compare the nearest furniture point to the hinge against the door radius for the exact check. Tangent contact is allowed, as with other draft footprints. Outward doors block no room interior. This changes editor geometry only; backend solver verification remains pending.
Plan navigation gate (2026-12-01, Dennis request): disable Continue and all later-step navigation while the saved room has a draft validation error. Guard the shared step-change handler as well, so previously visited tabs cannot bypass the check. Correcting the room or Undo restores access immediately. This gate checks draft validity and does not claim solver verification.
