# Subgroup A: full implementation plan, starting with the midterm beta

**Living plan, updated 30 November 2026.** The submitted proposal remains the final-project baseline. Linear owns
assignments and dates. This document separates implemented software, measured development
checks and the remaining product/KPI work; detailed historical evidence stays in Git and the AI log.

## Active Goal 2: expanded independent engineering flow

Nam requested this second goal on 30 November and subsequently raised the catalogue target
from 40 to 60, then **80 reviewed products total**. The additional 20 prioritise **storage
and floor lamps**. Necessary category-specific solver/schema/checker changes are explicitly
part of the goal; adding a category label alone does not establish support. Exact product
requirements determine the implementation, and missing evidence is retained as a gap.

Other accepted work: simple polygon rooms including diagonal walls, triangles, trapezoids,
T/U shapes and measured custom outlines; clear optional keep-free areas and continuous
walkways; holistic, source-bound optional Feng Shui; sourced order-level delivery; and
in-store shopping with self-transport. True circular walls are outside this goal.

Self-transport may show checked geometry/product budget with store stock explicitly
unconfirmed. Personal travel/van costs are outside that budget. Fixed coffee/side tables
need a reachable 60 cm approach on one declared side. Existing four facings, 60 cm walkway,
200 cm standing headroom, one-sided 80 cm single-bed access and 30-day demo freshness stay.

The engineering implementation includes diagonal geometry and whole-room Feng Shui v2,
country-scoped delivery rules and surcharges, self-transport, optional categories and
polygon/roof demo controls. The [reviewed catalogue](../data/catalogue/expanded-beta.md)
contains 80 products across 18 categories, including 10 complete floor lamps and two
stationary storage carts. All 80 pass self-transport planning; 78 pass delivery at 80331.
Every eligible product produced an independently verified plan in an authored spacious
room, with checked totals and readback. Portable Gemini/CLIP vectors cover all 80 images.
The full engine run passed 2,870 tests; the demo passed 175 API tests, 51 Node checks and
126 desktop/mobile Chrome assertions. ALEX motion remains source-unresolved and excluded;
the compound-clearance extension is tested with synthetic explicit bounds.
These software checks are not human UAT, physical measurements or final KPI evaluation.

Final deliverables include current support documentation, a concise PR description with
one end-to-end flow and explicit agent/human/B handoffs, Linear progress, published feature
branches and the separate local demo. Do not merge, deploy or contact teammates. Production
B integration and human evaluation are documented dependencies; work does not wait for B.

## Original independent-A goal (completed)

Nam requested completion of the whole approved Subgroup A task on 28 Nov,
through everything that can be implemented and verified automatically, up to the points that
require people. The beta is the first delivery milestone. Continue independent work when a
specific part awaits a human decision or fieldwork; finish with an explicit handover for each
remaining dependency. Software readiness and completion of human evaluation are separate states.

**Priority clarification from Nam, 28 Nov:** pursue everything A can finish independently;
do not expect B deliverables today. B API/agent/UI integration and application browser acceptance
are deferred dependencies, not prerequisites for completing this independent work phase. Keep
the real integration contract and isolated test fixtures. Nam subsequently authorized a separate
local engineering frontend, using the real engine and clearly labelled synthetic products, so
he can verify behaviour without B. It stays in a separate repository rather than the production
application. Nam also authorized sub-agents for suitable independent tasks.
Report independent-A readiness separately from full integrated-A completion. The earlier 62%
estimate referred to the full software scope, not a measured acceptance rate or a revised denominator.

**Original goal clarification from Nam, 29 Nov:** “for now 20 is fine for this goal.” Finish the
independent A software, reviewed 20-selection catalogue, refresh, benchmarks, baseline, evaluation
tooling and separate local demo through the human/team handover. Catalogue expansion to 80–120
and storage category coverage are later proposal work, not blockers for this goal. Production B
integration, real measurements/ratings and final held-out execution remain explicit dependencies.
This does not claim those final-project commitments have been delivered or waived by the team.

Optional ROO-39 remains conditional on completing the MVP and the team selecting
an optional feature; photo manipulation and 3D are not added by this goal.
Nam additionally prioritized the proposal's optional feng shui mode on 28 Nov. Ten-source
research, a three-rule spatial bedroom profile, on/off development evaluation and local UI
are now implemented. Confirmed headboard support/window/door relations need no north bearing.
Compass traditions, occupant/desk visibility and LLM chat/explanations remain outside this first
profile. This does not complete the original A scope or replace physical/human evidence.
Nam's 29 November demo feedback identifies insufficient rule depth and confusing UX.
The feng shui baseline remains provisional; refinement is explicitly deferred in
[ROO-100](https://linear.app/roomcraft/issue/ROO-100), assigned to Nam and kept in Backlog.

Nam prefers a local engineering demo initially, reports that Akshat and Thanh have not started
their implementation, and does not yet have a source for measured real rooms. The official
midterm date and format remain unconfirmed. Public hosting can be handled independently; the
final course presentation still requires a live MVP. Nam also wants useful tests without a
mock application or disposable prototype accumulating in the repository.

## What exists and what is assigned

**Independent-A implementation and local acceptance are complete for Nam's current
20-selection scope**, including the later bed-access and standing-headroom decisions. Final
publication/checks are recorded on the draft PR. This does not complete B integration, the
full proposal catalogue or human evaluation; their handover is below. Earlier percentages
were approximate engineering estimates, not measured acceptance or course-completion rates.

- Engineering branch: ROO-19/verified-engine; [draft PR #7](https://github.com/LuisL02/RoomCraft/pull/7).
  The expanded real beta resolves delivery per selected basket. The branch includes
  shared schema, CP-SAT placement/preferences, independent geometry/walkway/budget checking,
  bounded protected recovery, alternatives, source refresh, catalogue persistence, embeddings,
  explanation facts and the optional researched spatial-bedroom feng shui profile.
- Local integration: **2486 Python tests passed in 73.47 s**, including 20 actual PostgreSQL
  tests, after the accepted use-policy integration. Whole-repository Ruff/format
  (193 files), settings JSON and whitespace passed. Generated schema/TS and web build/lint/two
  tests passed for the shared-schema changes. The production HTTP application and web frontend
  remain scaffolds. Hosted CI passed all 2370 tests on published recovery commit 1d375d7;
  the PR checks track the final use-policy publication.
- Catalogue: **106 research candidates; 20 reviewed furniture selections**: six desks, eight
  chairs and six complete beds. Nineteen observed delivery quotes cover 18 of 288 possible
  three-item combinations plus one residual basket; 270 unquoted combinations are rejected.
  The original baseline remains indicative €243.99 for 80331, with SANDSBERG substitutions at
  €226.00. All supported baskets solved and independently passed in an authored room at their
  exact delivered budget; one cent less failed. Source audit and isolated PostgreSQL roundtrip
  passed. Original research archives retain their dates. See the [expanded beta](../data/catalogue/alternatives-beta.md).
- Nam accepted temporary local-demo 30-day price / stock / delivery freshness, literal attributes, chair rear
  max(depth, 60 cm), bed 80 cm on both sides or the explicitly selected single-person side,
  and session workflow actions. These use
  allowances remain physically unvalidated. Product/delivery approvals identify automated
  Codex review under his delegation, not human inspection. Exact quote scope blocks changed
  products/quantities/prices; the earliest required evidence deadline is now 29 Dec 11:54:49 UTC.
  Observation dates are unchanged, and earlier explicit price expiry still applies. This
  supersedes the initial 24 h / 6 h / 24 h policy for the demo, not for production use.
- The separate [engineering demo](https://github.com/namtran3103/roomcraft-engineering-demo),
  branch feature/local-engineering-demo, commit df357c3, supports real catalogue mode
  through ROOMCRAFT_CATALOGUE_FILE and keeps synthetic fixtures isolated. The expanded product
  choices preserve server-owned pins/requirements and resolve each exact basket before solve.
  **107 API tests, 21 Node checks and 85 live Chrome assertions passed**. Desktop
  1440 px and mobile 390 px visuals passed, as did profile changes, trusted keyboard furniture
  movement and rejected overlap dragging. Ordinary network/console checks were clean; the expected unquoted-basket
  HTTP 409 remained explicit. The private demo repo is published and all six other team members
  were invited. Its README and sh run.sh prepare a local Python environment using uv;
  optional evaluation packages already installed are preserved. The later feng shui
  activation-status change passed 11 additional Chrome assertions and repeated desktop/mobile
  inspection; it does not settle the deferred rule-depth/usability feedback.
  No physical or B acceptance is claimed.
- Development evidence before standing-height policy: standard 58/60 released, all 58 independent
  passes; spatial feng shui enabled 60/60 released, all independently passing. With standing200,
  standard releases 49/60 and feng shui 51/60, all independently valid; nine newly blocked cases
  have intrinsically low entrances. The two standard-mode search limits resolve in enabled mode.
  Of 49 comparable pairs, enabled penalty improved in 19, tied in 28 and worsened in two.
  This is a local dev observation, not universal improvement. 106 actual Gemini and independent CLIP
  vectors were acquired previously. These are dev measurements, not final KPI results.
- Gemini 3.8 generation now works. After Nam reported changing billing, the requested single
  retry returned OK in 2.25 s at 13:48 UTC. The documented v1/LOW configuration remains selected.
  Three live baseline responses for one development room at three budgets completed in
  2.89–3.62 s; all raw layouts failed independent fit/access checks, while three engine references
  passed. Estimated reported-token cost was US$0.00961050 total. Raw failures and offline replay
  remain; no held-out KPI, general quality or same-model B comparison is claimed.
- Evaluation software covers dev benchmarks, isolated raw baseline, independent CLIP/K4,
  freeze guards, final adapters, physical/human/language scoring and evidence reports.
  Baseline/K4 now resolves each selected basket from captured catalogue authority and preserves
  raw geometry failures; 232 focused regressions passed. Actual measured rooms, held-out
  preparation/freeze/run, physical checks and UAT are incomplete.

Selection-specific quotes are now supported by a delivery-only trusted backend callback in
bounded recovery. The independent review passed 29 additional adversarial probes and an actual
quoted residual-basket smoke: only the optional desk was removed, reducing EUR243.99 to
EUR223.99; fresh final-context verification passed and the original basket context was rejected.
All hard constraints, time limits and original protections stay fixed. The backend must reconstruct
current final delivery authority before release. No human or physical claim follows from this smoke.

Independent review of the final use rules found no confirmed defect. Current-time real-catalogue
acceptance checked 19 quoted baskets across three bed-use profiles: **57/57 solves and independent
checks passed**, with all 57 one-cent-lower budgets rejected. Source observations and quote records
were unchanged. The standing-height dev regression at `artifacts/evaluation/dev-20261129T142620227051Z`
retained 49/60 plans with all 49 independent passes; median/p95 engine times 0.0472/1.3931 s.
The nine new failures have independently proved low doorway envelopes; recorded outcomes and
all 60 requests remain intact. There were no model calls.
No further catalogue acquisition is required for this goal. ROO-18 storage category coverage and the final
80–120 validated-product target remain incomplete later work. Nam's requested storage review
found the current installation envelope over-conservative for a final-layout-only claim.
[The review](decisions.md#separate-final-storage-fit-from-temporary-installation-workspace)
separates temporary setup from final geometry while preserving mandatory anchoring and sourced
manufacturer limits. Nam accepted this correction, 60 cm walkways, single-person bed access
on one long side with 80 cm clearance, and 200 cm standing route/access headroom. All are
implemented and tested. These remain declared planning assumptions, not physical-use certification.

### Independent-A handover

The [furniture support guide](furniture-support.md) now records further categories, including
Regale, bedside tables, seating and lighting. Nam requested documentation and A handoff only:
elevated/support-surface placement, rugs, electrical access and transforming/stacked furniture
rules remain deferred. This does not expand the completed 20-selection independent-A goal.

- **Nam/Ishani:** review the shared schema and backend integration examples in
  [the engine contract](../solver/README.md). B still supplies the production agent, API and UI;
  the separate demo is an engineering test application. New selection/substitution flows must
  resolve the final basket and independently verify current room/catalogue authority before release.
- **Nam/catalogue owner:** refresh the dated 20-product stock, prices and quotes before later
  demos using [the operator workflow](../data/catalogue/refresh.md). Expiry blocks eligibility;
  saved successful results do not renew sources. Wardrobe/shelf policies and 80–120 products are later work.
- **Team evaluation owners:** supply measured rooms, physical observations and real participant
  ratings using [the collection kit](../evaluation/human-evaluation.md); review provisional language
  labels, prepare/freeze the actual held-out set and explicitly request its final run. No automated
  result replaces these observations. B's real model selections are still needed for paired K4.
- **Review evidence:** 2,486 passing Python tests; all 19 supported real baskets checked in three
  profiles; separate demo at commit 41d4e6a with 107 API/21 Node tests and 85 Chrome assertions, desktop/mobile
  captures and network/console inspection. A read-only completion audit checked all 11 saved
  browser-manifest hashes. Automated review is separate from human sign-off and physical validation.

| Who can take the next step | Work remaining beyond this independent goal |
| --- | --- |
| A with coding agents | Maintain tests and source refresh; research/validate additional products, add supported configurations, import snapshots/embeddings and run authorized development/evaluation tooling. Missing source facts stay explicit; agents cannot manufacture them. |
| A with humans | Review assumptions/implementation and contributions; supply measured rooms and wall permissions; perform five physical checks and real participant studies/ratings; review labels, curate/freeze the real test set and authorize its final run. |
| A+B integration | B connects room/taste intake, approved catalogue search and model proposals to A's solve/recovery/check APIs, then renders only current accepted results and rechecks edits. Nam/Luis and Ishani review the shared boundary together. |

The detailed earlier progress snapshots are preserved in Git and docs/ai-usage.md. Linear
was synchronized on 29 November at Nam's request; see the [project update](https://linear.app/roomcraft/project/subgroup-a-planning-engine-and-data-6ab54034306b/activity#project-update-bfb59cc2).
Nam now owns the implementation/follow-up tickets below. Akshat's prior ROO-19/30–33
assignments are retained in handover comments; previously unassigned evaluation tickets
are identified as such. This records Nam's AI-assisted implementation and follow-up ownership,
not another member's contribution or human approval. The project is In Progress, with
schedule risk from missing measured-room/freeze inputs and pending integration/review.

| Work | Recorded Linear owner/status | Existing target | Implication |
| --- | --- | --- | --- |
| [ROO-16](https://linear.app/roomcraft/issue/ROO-16): schema | Luis; In Review | 28 Nov | Finish the shared contract first; coordinate with Ishani. |
| [ROO-18](https://linear.app/roomcraft/issue/ROO-18): catalogue and clearance policy | Nam; In Progress | 2 Dec | 20-selection beta exists; original wardrobe/shelf coverage remains open. |
| [ROO-19](https://linear.app/roomcraft/issue/ROO-19): solver and independent verification | Nam; In Review | Placement 2 Dec; verification 7 Dec | Implemented and tested; human review pending. |
| [ROO-30](https://linear.app/roomcraft/issue/ROO-30), [ROO-31](https://linear.app/roomcraft/issue/ROO-31): preferences and structured failures | Nam; In Review | 5 Dec | Implemented; A+B boundary review and production integration pending. |
| [ROO-22](https://linear.app/roomcraft/issue/ROO-22): dev data and test freeze | Nam; In Progress | Dev 2 Dec; freeze 8 Dec | Dev data/tooling exists; measured rooms, reviewed labels and actual freeze remain open. |
| [ROO-32](https://linear.app/roomcraft/issue/ROO-32), [ROO-33](https://linear.app/roomcraft/issue/ROO-33): walkway and deterministic recovery | Nam; In Review | 16 Dec | Implemented and tested; review/integration pending. |
| [ROO-34](https://linear.app/roomcraft/issue/ROO-34), [ROO-35](https://linear.app/roomcraft/issue/ROO-35): full catalogue/embeddings and refresh | Nam; In Progress | 23 Dec | Broader catalogue and production refresh requirements remain open. |
| [ROO-38](https://linear.app/roomcraft/issue/ROO-38): five physical room checks | Nam; Todo | 13 Jan | Recruit and measure rooms early; physical work cannot be automated here. |

Solver benchmarks (ROO-36), LLM-only baseline (ROO-37) and final evaluation (ROO-40) are
In Progress and assigned to Nam: tooling/dev evidence exists, with final/human acceptance
still pending. ROO-16 retains Luis for shared-schema coordination with Ishani. ROO-39 retains
Akshat for the other optional ideas; its feng shui refinement child ROO-100 is Nam's backlog
item. B issue assignments were not changed. Notion's deprecated task tracker was not revived.

## Resolve the contract without creating another schema

Build on ROO-16. Before dependent code is merged, Luis (A) and Ishani (B) should settle these
specific contract points and record accepted choices in `docs/decisions.md`:

- Main requires 0/90-degree rotation; the PR proposes four facing directions, needed to rotate
  directional access/clearance correctly. Four directions remain proposed in its decision text.
  Main also says screen coordinates stay in the UI; the PR proposes top-left/y-down domain
  coordinates. Clarify the domain convention in centimetres and keep pixel conversion in the UI.
- Whole-centimetre inputs and whole euro cents are proposed. Retailer decimals need an explicit
  conservative normalization policy, original source values and tests; never silently round a
  product smaller or a room larger.
- Complete the catalogue record/snapshot contract: exact variant, provenance, evidence status,
  directional access/clearance, freshness and delivery conditions. The PR's `ProductSnapshot`
  has only front clearance and a per-item delivery fee; it is not a full catalogue schema.
- Resolve order-level delivery. Per-item fee summation is only a defensible upper bound if the
  retailer's actual conditions establish that; unknown shipping is not zero. Budget includes
  the chosen fulfilment cost. Keep a dated quote/policy and its identity with the plan inputs.
- Represent feasible, proven infeasible, timeout/search limit and internal failure distinctly.
  A candidate with timed-out optimization can still pass verification; a timeout with no
  candidate is not proof that nothing fits. A boolean `passed` alone cannot describe all outcomes.
- Define trusted user requirements and original pin positions. Code checks must-have coverage
  against intake, not against roles the agent assigns to its own selection. Resolve every product
  ID from trusted catalogue data; ignore/reject model-supplied dimensions, prices and verification.
- Specify walkway width, item access sides, window exclusion depth, radiator clearance and
  boundary-touching semantics. The UI's 60 cm message is not evidence that this value is agreed.
  The PR proposes square door-swing reservations; document their conservative approximation.
- Specify what a revision round counts and a separate bounded placement retry for failed walkways.
  Record checker/constraint-policy versions so changed rules invalidate old acceptance.

The PR's hash and `can_show_plan()` are useful structure, but the API must create verification
itself after all required checks. A user/model-supplied `passed=true` plus a matching hash is
not evidence. Preferences may be omitted from a fit hash, but a new preference edit still needs
a new solve before the API returns it as an updated result.

## Implementation sequence and acceptance gates

These are ordered work packages, not promises of completion on unconfirmed dates. Keep each PR
reviewable around working behaviour; avoid splitting changes merely to inflate PR counts.

1. **Shared contract and test foundations — ROO-16/18/19/22.** Finish the schema review and
   minimally extend the missing catalogue/outcome inputs with A+B reviewers. Create small labelled
   development fixtures: one easy room, a rotated-clearance case, an impossible room, an L-shaped
   room and a pinned/owned-item case. Define expected outcomes independently of solver output.
   Gate: API and solver import the same models; generation and structural tests pass.
2. **Catalogue v1 — ROO-18.** First validate a handful of exact products, then expand to roughly
   15–25 across beds, desks, chairs, wardrobes and shelves, with size/price alternatives. This is
   a proposed working target, not a replacement for the final 80–120 commitment. Implement
   candidate intake, eligibility with explicit exclusion reasons, immutable content-addressed
   snapshots, an idempotent Postgres import and local seed using existing Alembic/psycopg tooling.
   Gate: incomplete records are excluded, import can be repeated, provenance and price dates are
   inspectable, and an exact snapshot can be loaded without a live retailer request.
3. **First real solve-and-check path — ROO-19.** Implement integer CP-SAT placement with
   axis-aligned footprints and the agreed rotations, containment, non-overlap, fixed items and
   budget validation. Preserve all must-haves. Add a separate verifier and run it on every
   candidate. A small fixture runner calls this actual library and emits a plan/result. Gate:
   known-valid input passes and deliberately corrupted output fails. At this intermediate stage,
   incomplete verification is reported as incomplete and cannot produce a verified product plan.
4. **Complete hard constraints and access — ROO-19/31/32.** Add orthogonal room containment,
   door reservations, obstacles, operational clearances, windows, ceilings/slopes and agreed
   keep-free zones. Add 5 cm walkway reachability from the entrance to each required access side.
   Use conservative occupancy/width handling and test off-grid positions and corner cutting.
   Exclude rejected placements and re-solve within a configured bound. Gate: each hard constraint
   has both a violating case and a valid boundary case; all checks must pass before verified output.
5. **Preferences, recovery and failures — ROO-30/31/33.** Add agreed weighted preferences while
   keeping hard requirements mandatory. Drop the lowest-priority eligible optional item first;
   retain must-have, owned and pinned items; then return feedback for an agent substitute if
   needed. Return measured violations and honest infeasibility hints, without invented overlap
   distances when no placement exists. Gate: preferences change a suitable fixture's layout;
   recovery preserves protected items, terminates and records resolver/round/outcome.
6. **Application integration — ROO-25/51, joint A+B.** FastAPI loads trusted inputs, runs
   solve/check/recovery and returns a typed result to the real agent/UI. The orchestrator owns
   the loop and acceptance, not an agent-callable verification tool. Test stale room edits,
   catalogue changes, altered budgets/pins, malformed tool input and late responses. Gate:
   one real catalogue room reaches the actual 2D app view, one failed request explains the
   conflict, and one edit invalidates and recomputes verification.
7. **Beta rehearsal and evidence — ROO-22 plus report owners.** Run the development suite,
   save actual timings/rejections and capture the implemented flow. Independently freeze held-out
   inputs with a manifest. Rehearse the local app with the pinned catalogue so retailer outages
   do not affect it. Gate: reproducible setup, honest limitations, a working local beta and
   dated evidence. An engineering-only runner is a milestone toward the promised app/agent demo.

## Completion beyond the beta

| Work package | Software completion criteria | Human or external dependency |
| --- | --- | --- |
| ROO-16/18/19/30–33: verified engine and contract | All hard constraints, preferences, independent checks, protected-item recovery and structured outcomes integrated through the shared contract; dev regressions pass; API cannot release incomplete or stale acceptance. | A+B accept boundary decisions and review the implementation. |
| ROO-22: development data and freeze | Reproducible dataset adapter, attribution, source-room split before augmentation, labelled dev cases, separate held-out inputs, validation and checksum manifest. | Team supplies measured real rooms and B's labelled language sets; a manifest cannot turn missing data into a completed freeze. |
| ROO-34: full catalogue and embeddings | 80–120 validated exact variants with category, style, size and budget coverage; reproducible import; authorized image embeddings keyed by source hash and model/version; unavailable/incomplete records excluded. | Validated clearance assumptions, acquisition conditions, delivery evidence and model access. Candidate collection can proceed before eligibility is approved. |
| ROO-35: refresh | Repeatable refresh of price, availability and dates; stale/unavailable eligibility rules; snapshot preservation and embedding invalidation; tests on changed/missing retailer fields. | Team accepts acquisition/freshness policy; recurring hosted jobs need a chosen operating environment. Local refresh remains testable. |
| ROO-36: performance and realism | Dev rooms × three budgets; timing median/p95, validity, timeout and success rates; measured awkward-layout patterns; deterministic run manifest and comparison reports. | Human layout ratings remain separate from automated heuristics. Fix heuristics through preferences, never by weakening hard constraints. |
| ROO-37: isolated LLM-only baseline | Versioned prompt, same model/room/wishes, raw outputs preserved, independent violation counts including malformed outputs; exercised on dev data. Separate derived layouts for K4 presentation retain links to untouched K1 failures. | Confirm model access/spend configuration; team must request the final frozen-test run. |
| ROO-38: physical validation support | Measurement worksheet, placement/clearance instructions and anonymized result format; validation and comparison of supplied measurements; distinguish input error from solver/checker error. | People tape out five real rooms and supply observations. No generated result substitutes for a physical check. |
| ROO-40: final evaluation tooling | K1/K2/K4 metrics, per-constraint failures, rule/agent recovery attribution, independent CLIP evaluation, explanation-number and cheaper-alternative checks, reproducible tables/charts and provenance. Dev runs validate the harness. | Frozen-test execution requires the team's final-evaluation request; actual human ratings/physical results must be supplied. Coordinate K4 and application checks with B. |

Preserve denominators: K1 describes shown plans, while K2 reports outcomes over all requests.
Timeouts, missing outputs, malformed baseline responses and rejected plans must not disappear
from the report. CLIP evaluation uses a confirmed model independent of the catalogue-ranking
model. Do not label a metric measured merely because its calculation code exists.

ROO-36 currently calls 60 seconds including the agent the K6 target, but the approved proposal
and course checklist specify a median of 120 seconds to the first plan. Report 120 seconds as
the proposal target; a stricter internal target needs to be labelled separately. The ticket
text is not a silent amendment to the proposal.

The final handover records, per work package: implemented behaviour, exact checks/results,
remaining limitation, human action required and responsible role. Do not stop all progress
because one package needs a decision. Never mark physical/UAT or frozen-test work complete
before the required observations or authorization exist.

## Clean implementation and testing without the other team's app

Keep the solver an in-process Python library, with typed functions and plain data. Its core
accepts a validated room, trusted selection/snapshot, requirements/pins, preferences and solve
limits. It must not fetch websites, access an LLM, query Postgres or depend on FastAPI. Put IO
at the catalogue/API boundary. Start with concrete modules; add no generic plugin framework,
new service or vector database.

Keep solver constraint construction and verification separate. The K1 checker uses raw inputs
and schema types only: no solver preprocessing, geometry predicates or shared geometry helpers
from the schema as its proof of correctness. Test its calculations on hand-derived boundary
cases and corrupted plans. Human review should inspect the checker independently of the solver.
Shared authorship does not make an implementation independent by itself.

For concave orthogonal rooms, test the actual outline rather than its bounding box. Compute
slope feasibility from the minimum ceiling height over the complete footprint. Treat access
space and the space to open doors/drawers as distinct concepts. Any approximation that can
reject a usable layout must be documented and measured; it must not admit an invalid one.

Commit small, purposeful fixtures and regression tests plus a thin runner for the real library.
A fixed selection fixture is explicit test input, not a simulated agent. An optional diagnostic
canvas renders real placements, obstacles, clearances and failed checks from the same result;
it has no duplicate placement logic and is not a second frontend. Generated pictures, local
HTML/results and ad hoc input files stay ignored. Disposable experiments live outside this
repository. Test doubles, when necessary for isolated API tests, stay under tests and cannot
be enabled as a production fallback. Nothing may silently fall back to a fixture catalogue or
return a canned successful plan.

The first local runner should require neither model access nor a database: it reads the same
validated snapshot that the production catalogue layer supplies. Database import and API
integration have their own checks. Later, the same scenario also runs through FastAPI and the
real app. A demo using a fixed selection is labelled as an engineering demo; it is not evidence
of agent functionality.

Use the repository's pytest and Ruff checks for Python, schema generation checks once merged,
and web build/lint/tests when touching the consumer. Add solver/checker regression coverage for
every hard constraint, all rotations, exact budget boundaries, required-item preservation,
stale verification and bounded retries. Benchmark a fixed dev corpus with recorded versions and
solver settings. Do not run the held-out set after its freeze without the team's final-evaluation
request.

## Prototype observations and browser acceptance

Nam supplied `Recording 2026-11-26 at 01.28.20.mp4` from Downloads. Nine frames were extracted
locally at 0:01, 0:20, 0:38, 0:55, 1:13, 1:31, 1:50, 2:10 and 2:30 from its approximately
153-second duration, and inspected as a contact sheet plus selected full frames. Temporary
frames and extraction helpers are under `/tmp`, not in this repository. This is visual
prototype evidence, not proof that the production solver, catalogue or verification exists.

The recording shows a measured-plan editor, owned-item dimensions and rotation, photo matching,
style likes/dislikes, chat edit shortcuts, a 2D/photo switch, a shopping list, budget remainder
and a `Fit checked` badge. The displayed 345 × 500 cm sample is usable as a clearly labelled
synthetic regression scenario; it is not a tape-measured room supplied for K1. Prototype prices,
clearances, photos and fitted positions must not become trusted catalogue/evaluation data.

| Observed interaction | Required real-engine/browser check |
| --- | --- |
| 0:20: edit owned desk dimensions, position, Turn 90°, Remove | Domain dimensions and rotated access/clearance match the actual response. Invalid input is explained; fixed items remain fixed. Removing an owned item uses the agreed user-confirmation flow. |
| 0:38 and 1:13: photos alongside plan, `Fit checked` | The authoritative state is the measured room plus verified placements. A photo overlay cannot establish fit. Badge corresponds to the exact latest inputs and all completed checks. |
| 0:55: catalogue style choices | Cards use exact validated variants. Taste changes influence selection/preferences without altering prices or hard constraints. Missing product data has an explicit state. |
| 1:13: Smaller desk, Add an armchair, Keep my bed | Real API re-solves/rechecks; protected furniture survives; rejected selections produce structured feedback. Fixture-supplied selections are labelled until B's actual agent is connected. |
| 2:10–2:30: totals, remaining budget, open-floor area and desk-to-window distance | Every number is code-derived from the current result/snapshot with a documented metric definition. Costs include the chosen delivery policy. View switches and save/export cannot revive old verification. |

For each implemented behaviour, follow a bounded acceptance cycle:

1. Define expected invariants and failing/boundary cases, then implement the real code and
   run focused Python/schema/API tests. Do not start by making a screenshot look plausible.
2. When the real local consumer is available, use Chrome DevTools to inspect its DOM and
   accessible controls, exercise the relevant interaction, and inspect the resulting network
   request/response. Check browser console errors and failed requests. Until then, use the real
   engine runner; do not build a mock B application to manufacture browser coverage.
3. Inspect screenshots at desktop and a narrow viewport for clipping, unreadable errors,
   scale/rotation mistakes and stale success badges. Canvas pixels are supplemental evidence;
   assert the geometric/budget invariants against the structured result. Test keyboard access
   and explicit loading, failure and timeout states in the integrated app.
4. Fix confirmed defects, add a regression where it protects real behaviour, and repeat affected
   checks. Finish the feature when its acceptance cases and relevant repository checks pass
   with no unresolved blocking finding. Record limitations instead of entering an endless
   visual-polishing cycle. Do not repeat broad checks without a change or unresolved concern.
5. Keep useful regression automation/fixtures in source control and generated browser captures
   ignored. Preserve selected dated release/demo evidence separately when it supports reports.
   Never represent browser automation as real-user UAT.

Cross-cutting browser scenarios include: shrink a room after a valid solve; change the budget;
rotate near a doorway; block an access route; alter a pinned item; change the catalogue snapshot;
receive a late response for an older edit; encounter API timeout/error. Each must show the correct
pending/failed state and must not release an unverified new plan.

On 28 Nov Chrome DevTools opened the recording and returned duration/resolution, but subsequent
contact-sheet and screenshot calls were rejected with `MCP tool call requires approval, but
approval policy is never`. Local AVFoundation frame extraction succeeded after allowing the
decoder outside the sandbox. No live prototype interactions were tested. Future browser
acceptance remains pending until tools and the actual application are available.

## Product acquisition: evidence before scale

An access spike on 28 Nov fetched the official
[IKEA Germany BILLY page](https://www.ikea.com/de/de/p/billy-buecherregal-weiss-00263850/)
successfully. Its Product JSON-LD identified variant `002.638.50`, assembled depth 28 cm,
height 202 cm, a title containing 80×28×202 cm, EUR 49.99 and image URLs. This is a dated
observation, not a validated catalogue entry. Delivery price and usable clearance evidence were
absent from that structured record; generic `InStock` does not establish Munich delivery.

Recommended path: establish any available authorized API/feed; otherwise curate exact German
product URLs and extract structured page data into reviewable candidates. Use Chrome DevTools
when a needed field is rendered dynamically or for a visual cross-check. Cache source evidence,
throttle refreshes and test parsers on saved minimal fixtures. Scraping is an acquisition method,
not validation. Do not make the solve path depend on live browsing. No public IKEA API access
or recurring-scrape permission has been established in this task.

Every eligible record needs sourced dimensions, exact variant, dated price/image/link, delivery
conditions, style tags and validated directional clearances/access. Preserve units and original
values. Categorize clearance as sourced, a reviewed assumption under a team policy, or unknown;
unknown is ineligible. Zero needs evidence. Include required components in a usable product's
cost, e.g. mattress/slats when a bed frame does not include them, and record installation
requirements such as wall anchoring. Agree a small style vocabulary with B.

Propose manual source refresh before the beta and a documented freshness threshold; implement
scheduled refresh in ROO-35. Do not invent stock, free shipping or embeddings. Full image
embeddings wait for an available, confirmed model/pipeline and source-content versioning.

## Online room data and the real-room evidence gap

The [approved synthetic dataset](https://huggingface.co/datasets/Spatial1ntelligence/synthetic-bedroom-layouts)
was publicly accessible without gating on 28 Nov, at revision
`25e84b957e096691dc93531856561cc0c351ee37`. Its card describes 4,000 rectangular layouts,
CC BY 4.0, and downloadable `boxes.npz`/`shell.npz` files. Pin the revision and retain attribution.

Write an adapter for axes, units, half-extents and rotations before importing rooms. The card
already describes doors, window data and door-swing checks, whereas the proposal says to add
door swings because they are absent. Inspect actual arrays and semantics before deciding which
annotations to add. Radiators, slopes and L-shaped/edge-case rooms still need explicit authored
fixtures. Keep original dataset-layout checker tests separate from tests using our IKEA products.
Upstream claims of zero violations are not measurements of our checker.

Split by source room before augmentation or budget variants so derivatives never cross dev and
test. Preserve raw provenance and transformations. Build at least 20 development rooms, then
separate held-out rooms and the three budget levels; B supplies the language sets. Document
unsupported features instead of silently flattening them.

Online floor plans can support development if their dimensions and provenance are usable. They
do not fulfil the proposal's 10 tape-measured real rooms or five physical checks. Ask team
members to supply measurements early, using anonymous room IDs and a consistent worksheet.
If recruitment falls short, report the gap and seek a recorded team/course scope resolution.
No participant-identifying records or unredacted room photos go into Git.

## Conflicts and decisions for the next team sync

- **Schedule:** ROO-32/33 currently follow the planned midterm. Pull their minimum versions into
  the first verified flow. Missing walkway verification blocks the verified label.
- **Scope:** ROO-57 and related photo/3D tickets conflict with the approved 3D exclusion. Sloped
  ceiling checks can work in a 2D planner. The schema PR already flags this unresolved decision.
- **Acquisition:** Nam explicitly authorized bounded public-source work and the separate anonymous
  five-article quote in this session. The older AI-generated ticket restriction does not override
  that authorization. Recurring hosted acquisition still needs an operating environment and
  source-specific conditions; no account, checkout or purchase is part of this work.
- **Hosting:** ROO-29 is Done, but Nam's supplied 27 Nov messages question Vercel collaboration
  and propose trying Coolify. Treat hosting as unsettled. Local engineering tests can proceed;
  self-hosted Coolify still needs an actual server and an operator.
- **Ownership/date:** confirm the official midterm slot (ROO-6), assign dev data/checker review,
  and name someone responsible for measured-room collection. Linear targets are not official
  course deadlines.

Codex can implement the software, tests, adapters and technical documentation across these work
packages. Human owners still review and explain their contributions, accept assumptions, collect
real measurements and perform physical/UAT evaluations. Evidence per PR should include the
triggering requirement, checks actually run and their results, limitations, and an AI-usage entry
with separate human-review status. Preserve genuine contributions rather than manufacturing
commit authorship or inflated PR counts.

Planning sources: live Linear A/B/deliverables issues and dependencies; schema PR #2;
[26 Nov raw team notes](https://app.notion.com/p/4244a6da2d29805ea2d5ccf56e6db325);
Nam's supplied WhatsApp excerpts and clarifications; [course requirements](course-requirements.md),
[proposal](proposal.md), [decisions](decisions.md) and [course practices](course-practices.md).
