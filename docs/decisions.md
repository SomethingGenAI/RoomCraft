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

- Shared room/plan schema v1 (ROO-16) — see [below](#shared-roomplan-schema-v1-roo-16). Replaces the open "shared schema" choice (JSON Schema/consumer generation, origin/axes, versioning, money precision).
- Rotation 0°/90°/180°/270° (direction the front faces), axis-aligned, instead of the proposal's 0°/90° — see [Rotation and placement](#rotation-and-placement). Proposed by Luis on 25 Nov 2026; changes the solver/checker boundary, so it needs an owner from each subgroup. AGENTS and ROO-19 already describe it; revert both if it is rejected. Subgroup B's editor (ROO-44) depends on it, so Ishani's review is needed before the editor builds rotation.
- Keep-free zones (user-drawn "no-go" areas, ROO-48/ROO-82/ROO-83) — see [Keep-free zones](#keep-free-zones). Decided in a Subgroup B meeting; not in the proposal, so it needs Subgroup A's agreement as a product addition.
- Photo ↔ 2D plan alignment in Furnish — see [Photo alignment](#photo-alignment-2026-12-01). Requested by Luis (Subgroup A architect) on 1 Dec 2026 after agreement with Group A's architect; owners Luis (A) and Dennis (B). Supersedes the Furnish workspace and Studio notes that photo mapping and drops onto photos are backend work. Needs Dennis's review, including the changed sample plan.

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
| Scope: 3D view and photo editing — team, before the midterm | Subgroup B's meeting planned a 3D view and a photo/2D/3D toggle (ROO-57, ROO-58) and moving furniture in photos (ROO-50, ROO-88, ROO-89). The proposal and AGENTS list 3D/AR as out of scope this semester; the inspiration photo and drag and drop are in. Needs a team decision before those tickets start; the schema has no 3D or photo fields. |
| Evaluation — A+B | Disjoint dev/test paths, freeze manifest, commands, independent checker and isolated baseline; how K4 presents valid layouts while preserving raw baseline failures. |

Close rows with the chosen implementation and real commands. These choices do not block unrelated
work or authorize scope changes. Keep architecture/Gantt evidence with the relevant course report.

## Details

### Photo alignment (2026-12-01)

**Status:** proposed by Luis; owners Luis (A) and Dennis (B). Stacked on the Furnish workspace PR.

- **Ground truth.** The measured 2D plan stays the only source of positions. Each photo gets a
  pinhole camera in plan centimetres (focal length, rotation, position; principal point at the image
  centre). Every view reads and writes the same `placement`, so 2D and photos cannot disagree about
  where a piece stands.
- **How a camera is found.** From marks: a person clicks points they can find in both the photo and
  the plan (room, door, radiator and furniture corners) in *Align photo*. The bundled sample photos
  ship with marks from the reference clicks. Code solves the camera (robust least squares, many
  seeded starts, about 10 ms). No language model is involved, so the LLM/solver split is unchanged.
- **Plan and photo disagree.** When marks of one element cannot be explained together with the rest,
  that element is set aside for the camera and the user gets a hint ("the dresser looks about 50 cm
  closer to the top wall than in your plan"). Hints never change the plan; floor offsets under 10 cm
  are not reported.
- **Editing in photos.** New (mock) furniture is drawn as simple solid models and can be dragged in a
  photo; the drag goes through the same preview/commit and draft checks as 2D. Owned furniture is
  already in the photo and is only moved in 2D. What hides a new piece: with depth, only
  the photo's own depth, which knows the real shapes of planned and unplanned objects alike. Plan
  boxes are too coarse (the sample bed is stored 88 cm tall along its whole length because of its
  headboard and erased shelves behind it). Without depth, only furniture this photo confirms (marked
  here, no disagreement) hides new pieces, with a conservative shape: beds up to 50 cm, tables as top
  and legs, so a moved chair or a tall box never pastes photo pixels over new furniture. A new piece on a spot the draft checks would refuse is outlined in red while it is
  dragged, with a note floating over the photo; messages that appear during a drag never change the
  photo's size, because a resize moves the piece under the pointer and made the view jump. Furnish offers 2D, Photos and Side by side.
- **Depth for things not in the plan.** Depth Anything V2 Small (Apache 2.0; the ONNX Community
  quantized export, 27 MB, in `web/public/models/` with its licence and hash) runs once per photo in a
  Web Worker through ONNX Runtime Web (`onnxruntime-web` 1.31.1, single-threaded WASM, loaded only when
  a photo is shown). Its relative depth gets a scale from the visible floor, whose distance the solved
  camera knows; where the photo is clearly nearer than a new piece or its contact shadow (a chair, a
  plant, a person, a dresser), the photo's pixels are drawn over it. While a piece is dragged, its
  depth test runs at half resolution to stay smooth; on release it is redone in full. Isolated cells are ignored as noise. If depth fails or its fit
  does not hold, the view says so and only confirmed plan furniture hides new pieces.
- **Where a camera can stand (2 Dec, empty-room test).** When every mark lies on the far wall,
  marks cannot tell a wide lens close by from a narrow lens far away. The camera then drifted
  81 cm into the hallway or behind the window wall while still rating "good", and pieces in the
  near half of the room were drawn up to about 45 cm off. The solver now keeps the camera where a
  photographer can have stood: inside the room, or up to 30 cm outside a door opening, between
  20 cm and ceiling height (a soft penalty of 2 px per cm, so marks still decide wherever they can).
  When the marked points lie at nearly one distance from the camera (depth spread under 0.3; the
  sample photos spread 0.39–0.76), the photo says that positions near the photographer are
  uncertain and asks for a nearer mark. The rating itself stays the mark error.
- **Depth against the empty room (2 Dec).** The depth model, fitted on the floor, reads walls and
  the ceiling about 13 % nearer than they are, which erased the legs and shadow of a desk standing
  at a wall in an empty room. The fit now also records, per room surface (floor, four walls,
  ceiling), how the photo's depth compares with the empty room box on rays that meet no planned
  furniture. A new piece is hidden only where the photo is nearer than the piece and more than 12 %
  nearer than that calibrated room surface, so "only wall here" no longer counts as an object.
- **Privacy.** Photos, marks, depth and cameras stay in the browser tab's memory; nothing is uploaded
  or stored. The model and runtime are served by the app itself.
- **Sample plan.** The sketched 17 m² example did not match its photos (one camera would have stood
  2 m outside the room). It is replaced by a layout reconstructed from two rounds of reference clicks
  ([evaluation](../eval/photo-alignment/README.md)): 386 × 464 cm, ceiling 248 cm, furniture moved by
  up to 1.4 m. Window span, chair and window reserve remain estimates. Editor tests keep the old
  sketch as a test fixture (`fixtures.ts`); UI tests use the new numbers. The "17 m²" name is kept
  (listing size; the reconstruction gives 17.9 m²).
- **With the Furnish Studio (merged 2 Dec 2026).** The Studio's Photos and Side by side views show
  the aligned photo. A product dropped onto an aligned photo is placed at the floor point under the
  pointer through the same code-checked path as a drop in 2D; on a photo that is not aligned yet it
  is not placed and the user is asked to align it. The Studio's image zoom, pan and Fit apply to the
  aligned photo and never change room coordinates. Following the Studio simplification, the photo
  keeps only a compact line for alignment status, depth status and hints, plus *Align photo*.
- **Not in this change.** Automatic calibration without marks (goal G4), a follow-up. The dev-set
  results are in the evaluation README.

### Furnish workspace (2026-12-01, Dennis request)

UI PR 6 is stacked on Picks PR #14. Reuse the Design V2 Plan editor and its
panels, canvas, toolbar, furniture properties, history and confirmation dialog.
Furnish omits room/architecture editing and the owned-furniture palette, shows
liked Picks as style references and reserves the right panel for furniture and
the shopping cart (ROO-43/67/68/69/70). Invalid furniture edits are rejected with
a message above the workspace (ROO-44/72/73); these draft checks do not verify
the 60 cm walkway. Catalogue selection, pinning new products, chat, solver
verification and cart totals still require the application/backend integration.
No fictional Pick is promoted into catalogue data or solver input.

When room photos exist, show Photos beside 2D and the existing inactive 3D
control. Browse original uploads using Previous/Next or the left/right keys.
Dennis explicitly assigns photo/2D mapping and rendering newly furnished items
to the future backend: this PR performs no alignment, projection, photo editing
or overlays. Existing owned furniture is not rendered onto photos again.
The original-photo caption remains until actual furnished images are available.
Room and photos remain in memory; no upload or storage is added.

Dennis's follow-up adds the eight existing Plan presets as explicit mock
furnishings for interaction testing. Reuse the same palette and drawings;
mock selections have no prices, delivery fees or verified product identity.
Keep mock items and their pins in separate session state, combining them with
owned items only inside the Furnish preview and filtering them out before
updating the measured room. They survive step navigation and clear on room
replacement/reset. New mock items must also respect user-reserved areas;
owned furniture keeps the existing Plan draft policy. Keep in place blocks
mock movement, resizing and rotation until the user chooses Allow moving.
This is a local UI fixture, excluded from catalogue and solver input. Photo
mapping/rendering remains backend work, including mock furnishings.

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
- Generated files are committed. CI (`.github/workflows/schema.yml`) runs the tests with uv, regenerates both and fails if anything changed.
- `schema/` is a member of the repo's uv workspace (Python from `.python-version`, one `uv.lock`), so `uv run pytest` at the root includes its tests and the API and solver can depend on it.
- *Why:* the backend already validates LLM output with Pydantic, so one side can't drift from the other. JSON Schema in between is language-neutral, and the frontend doesn't depend on the FastAPI app existing yet.
- *Rejected:* hand-written JSON Schema as the source (codegen needed on both sides); generating TS from FastAPI's OpenAPI (needs a running backend, only covers types that appear in endpoints).

#### Units and precision
- All lengths are whole centimetres (`*_cm`). Floats are rejected, not rounded.
- *Why:* CP-SAT is an integer solver, the SVG editor already uses cm, and the 5 cm walkway grid divides cm evenly. 1 cm is finer than a tape-measured room.

#### Coordinates
- Origin is the top-left corner of the room's bounding box; x grows to the right, y grows downwards (SVG convention).
- The outline is a list of corners in clockwise order on screen; every wall is horizontal or vertical. Wall `i` runs from `outline[i]` to `outline[i+1]`.
- Doors and windows are placed by wall index plus `offset_cm` from the wall's start corner, not by absolute position.
- Obstacles and fixed owned items must lie inside the outline itself, not just its bounding box (`Room.contains_rect()`), so nothing can sit in the missing corner of an L-shaped room.
- *Why:* the editor needs no conversion. Fixed orientation means the inside of the room is always on the same side of each wall. Wall-anchored openings can't end up off the wall.

#### Rotation and placement
- `rotation` is the direction the item's front faces, in degrees clockwise on screen: 0 = down (+y), 90 = left, 180 = up, 270 = right.
- v1 accepts only 0, 90, 180 and 270 (axis-aligned). The field is plain degrees, so more angles can be allowed later without breaking stored data.
- `x_cm`, `y_cm` of a placement are the top-left corner of the footprint **after** rotation. At 90/270, width and depth swap (`footprint()`).
- *Why four angles and not two:* door/drawer clearances and the access side depend on which way the item faces.
- *Why not free rotation:* CP-SAT's no-overlap constraint and the independent checker (K1) stay simple only for axis-aligned rectangles. Diagonal placement rarely helps in small student rooms. Known gap: an armchair angled into a corner.
- Deviates from the proposal's "rotated 0° or 90°": footprints stay axis-aligned, but the four facing directions are distinct. **Proposed**, not yet accepted (see [Proposed](#proposed)).

#### Money
- Whole euro cents (`*_cents`), EUR only. *Why:* the budget check is exact; no float rounding.

#### Sloped ceilings
- Stored as a real slope along one whole wall: height at the wall (`low_height_cm`) and the distance at which the ceiling reaches full height (`full_height_at_cm`). The solver turns this into a no-go area per item height.
- *Why:* this is what users can measure, and it's exact rather than an approximation in steps.

#### Keep-free zones
- `Room.keep_free_zones`: rectangles the user draws (`id`, optional `label`, `x_cm`, `y_cm`, `w_cm`, `d_cm`), inside the outline. No furniture footprint may overlap one (violation `KEEP_FREE_BLOCKED`); door and drawer clearances and the walkway may pass through it.
- Separate from `obstacles`: an obstacle is a physical thing with a height that takes up space, a keep-free zone is the user's wish that space stays empty. Using `obstacles` with kind `other` would blur that and make zones invisible to the explanation text.
- Proposed with the rest of the schema; the solver (ROO-19/ROO-51) enforces it as a hard constraint.

#### Owned furniture
- The editor (room schema) owns size and position. `mode`: `fixed` (needs a placement, must not move), `place_anywhere` (solver places it), `replace` (not in the plan).
- Wish extraction may mention owned items but doesn't define their geometry.
- `mode` is set only by the user in the editor. No agent tool can change it; choosing `replace` in the editor counts as the confirmation AGENTS requires for removing owned furniture.

#### Plans
- A plan records `room_id` + `room_revision`. When the room changes, older plans are outdated and must be re-solved.
- Catalogue items carry a `snapshot` of everything the solver and checker need, as it was at planning time: size, height, `front_clearance_cm`, `price_cents`, `delivery_fee_cents` and `price_checked_at`. So a plan can be re-checked from the plan and room alone. The plan records `catalogue_snapshot` (format TBD with ROO-18; proposal: git commit of the catalogue files).
- Only front clearance in v1, the same as owned items. Side clearances are added with ROO-18 if the catalogue shows they are needed.
- `priority` is unique across a plan's catalogue items (gaps allowed). So the revision rule ("drop the optional item with the highest number") always picks the same item, and K2 can attribute each fix to the rule or the agent.
- Verification results are structured: a `code` plus numbers (`amount_cm`, `amount_cents`). User-facing explanations insert these numbers and never generate them.

#### Budget and delivery
- `Verification.total_cents` = price + delivery fee of every catalogue item; owned items cost nothing (`Plan.total_cents()`). The budget check compares this total with `budget_cents`. The schema rejects a verification whose total doesn't match the items.
- Delivery fees are added per item in v1. When several items come from one retailer order this overstates the total, which errs on the side of staying within budget. Per-order delivery is decided with ROO-18 ("delivery aggregation").

#### Verification must match its plan and inputs
- A plan may reference each owned item only once.
- A `passed` verification requires every plan item to be placed exactly once. A failed one may leave items unplaced (`UNPLACED_ITEM`).
- `checked_at` must include a time zone.
- `Verification.input_hash` is `compute_input_hash(plan, room)`: SHA-256 over the whole room plus the plan's room id/revision, catalogue snapshot, budget, items (incl. pins and product snapshots) and placements. Preferences are left out because they steer the solver but don't change whether a layout fits.
- Before showing a plan, the API calls `can_show_plan(plan, room)`: the plan matches the room (`check_plan_against_room()`), the hash matches and the check passed. One function, so a caller can't skip part of the gate. Any change to those inputs makes the old result outdated, without relying on every code path to clear `verification`.
- The LLM-only baseline outputs the same plan format, so the same checker measures it (K1).

#### What the schema does not check
- Fit (overlaps, clearances, walkway, ceiling height for placed items). That is the solver and the independent checker.

#### Right angles
- Right angles stay a hard rule in v1. The editor only lets users draw horizontal and vertical walls. Rooms with angled walls or bay windows are out of scope and listed as a limitation in the reports. Revisit only if a room collected for the dev or test set can't be drawn this way.

#### Open questions
- Catalogue snapshot format (with ROO-18).

UI refinement (2026-11-30, Dennis request): all four walls can resize independently. Left/top drags normalise domain coordinates to the new top-left origin; the preview camera compensates so existing contents stay visually stationary. Wall-bound elements stay attached to their wall. Offset inputs are removed; dragging sets wall position. Distance labels now cover every editable element kind and remain draft geometry, not solver verification.

Hybrid UI adaptation (2026-11-30, Dennis request): use the supplied hybrid/custom-update HTML as visual references within the existing React/canvas editor. This supersedes the Add/Update-only editing behaviour above: existing edits and palette additions apply immediately; a pointer gesture is one undoable edit. Conflicting drafts remain editable with a visible warning and are always unverified. Reset restores the existing 17 m² sample after confirmation. Removing owned furniture through history also requires confirmation. Pan, zoom, pinch and grid affect only the view. Custom rectangle/rounded/oval choices are editor-only `piece_shapes` metadata; checks still use the full rectangular footprint and the shared schema remains unchanged. Backend reconciliation and verification remain pending.

Hybrid UI follow-up (2026-11-30, Dennis feedback): copy the reference SVG icons and furniture art (desk without a computer), panel structure and selected-object label. Remove the visible element list, example notes and distance summary; selection and deletion remain available through the canvas/Properties panel and keyboard. Custom pieces are created directly in Properties with three shape buttons. Conflicts overlay the canvas without changing layout. Grid starts enabled and ordinary touchpad wheel gestures zoom as well as pinch gestures. The requested 3D button is an inactive visual placeholder, not a 3D implementation or scope commitment.

Editor refinements (2026-11-30, Dennis feedback): keep wall handles in spans clear of openings and allow clicks just outside the painted window edge. Clear floated fieldset headings before Wall inputs. Restore native number steppers, permit typed zoom percentages (40–300%), and support native gesture events alongside wheel/pointer zoom. Match palette defaults to the supplied hybrid reference; the original prototype's 17 m² room, six furniture measurements, openings and radiator already match and remain unchanged. Desk art now includes the reference's grey rectangle without a keyboard, positioned near its back edge. Add illustrative owned-item presets for a floor plant and side table; they are editable examples, not validated catalogue products.
Editor maintainability (2026-12-01, Dennis request): keep the existing components/interaction/model/drawing separation. Extract cohesive editor controls and interaction state, keep room-data changes in model functions, and share coordinate conversion and window-clearance updates. This is a behaviour-preserving refactor; the only intended visual change is a stable document scrollbar gutter so navigation does not shift between Plan and shorter steps.
Reserved areas (2026-12-01, Dennis request): explicit user-reserved areas exclude future suggested furniture, while furniture already owned may occupy them in the Plan editor. Keep the reservation geometry in the room data and blocked-area list. Physical obstacles, door swings, window height clearances, room boundaries and furniture-to-furniture conflicts remain enforced for owned items. The later suggestion/solver path is still scaffold-only; its placement enforcement remains to be implemented and tested.
Window keep-clear depth (2026-12-01, Dennis request): default new windows and the sample's demo clearance to 10 cm; retain explicitly edited depths. Furniture intersecting a window access strip now raises the standard draft conflict regardless of sill height. Exact edge contact is allowed. This supersedes the earlier below-sill exception; explicit user-reserved areas still allow owned furniture. Sill height remains measured metadata and is validated against ceiling height.
Door swing collision fix (2026-12-01, Dennis request): draft furniture collision checks and automatic starting positions now use the actual inward quarter-circle, matching the canvas drawing for all four walls and either hinge. Keep rectangular bounds only for broad-phase intersection and room-boundary checks; compare the nearest furniture point to the hinge against the door radius for the exact check. Tangent contact is allowed, as with other draft footprints. Outward doors block no room interior. This changes editor geometry only; backend solver verification remains pending.
Plan navigation gate (2026-12-01, Dennis request): disable Continue and all later-step navigation while the saved room has a draft validation error. Guard the shared step-change handler as well, so previously visited tabs cannot bypass the check. Correcting the room or Undo restores access immediately. This gate checks draft validity and does not claim solver verification.

### Design V2 merge with main (2026-12-01)

The editor imports the official generated schema from main unchanged. Its unverified draft UI currently checks the drawn quarter-circle door swing, whereas schema documentation describes a conservative square. At Dennis’s request, owned furniture may overlap explicit reserved areas in the manual draft. Future generated placements must still respect those reservations. These frontend policies require reconciliation with the backend before integration; proposed boundary reviewers: Luis (A) and Ishani (B). This merge does not change backend rules or claim a verified plan.

### Furnish Studio refinement (2026-12-01, Dennis request)

Use Dennis's supplied `roomcraft-furnish-studio.html` as the Furnish visual reference while retaining the existing application shell and shared Plan editor. The studio reuses Plan furniture art, snapping, measurement labels and draft collision checks. Rejected edits preserve the saved layout and highlight affected furniture. Furniture adjustment and owned-item removal confirmation are inline; Furnish opens no dialogs.

The product panel contains 16 explicit mock fixtures with copied reference images, store links, store/category filters and mock finish preferences. Only newly added mock furnishings appear in its In plan list. Fixtures have no prices or verified clearances, stay separate from the measured room and never enter production catalogue/solver input. Asset provenance and the whole-centimetre rounding of FELIA's mock height are documented beside the images.

The AI Assistant is scripted preview UI: sample prompts, product attachments and dummy replies. Let AI choose tries two fixed mock products through code-based draft placement checks; no model decides geometry or budget. Product drops into a photo record only the selected source file and product choice, with an explicit unavailable-rendering message. Photo mapping and furnished-image generation remain backend work. Side by side shows the original photo beside the editable room; 3D remains inactive.

Furnish simplification (2026-12-01, Dennis feedback): remove the Furniture adjustment form, name/dimension editing, resize handles, Adjust, Preview, Sample reply, Mock collection and the visible Unverified draft footer from this studio. These removals do not change its unverified draft status or enable Review verification. Keep fixed-width rotation controls, pinning and minus/removal actions with new products in In plan. Confirm every removal inline, including mock products; keyboard minus follows Delete. Retain the full toolbar in photo views and add image-only zoom/pan/fit. The clickable Furnish 3D tab opens a placeholder, not a 3D renderer. Room-to-chat pointer transfers attach the saved furniture without committing the movement; native canvas image dragging is suppressed so the pointer gesture continues. Errors overlay the room without shifting the rotation controls.