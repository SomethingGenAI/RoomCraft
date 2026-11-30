# Decisions

Record consequential changes with date, owner/source and reason. Accepted does not mean implemented.
The [proposal](proposal.md) is the submitted baseline; [README](../README.md) holds team/source links.

## Accepted

| Date / source | Decision |
| --- | --- |
| 30 Nov 2026, delegated catalogue/engineering review, corrected by independent source review | Add a compound front-clearance method: an explicitly reviewed mechanical extension upper bound plus an accepted fixed human-use allowance. The generic contract is implemented and tested. The preliminary ALEX 58 cm proposal is **withheld**: retained stops and runner screws do not establish moving-stage count or maximum travel. Narrow and wide ALEX variants remain research-only pending an exact source specification or validated physical measurement. A synthetic 58 + 60 = 118 cm test case demonstrates arithmetic/enforcement, not a verified ALEX stroke. Unknown movement remains excluded. |
| 30 Nov 2026, delegated source interpretation | Treat an unqualified manufacturer assembled width/depth/height as the complete selected assembly unless the source limits it to a component or contradicts it. Do not require separate “includes handle/casters” wording for every ordinary overall measurement. Base diameter, shade diameter, drawer-interior depth and packaging dimensions remain component measures. Adjustable hardware still needs an explicitly supported fixed configuration or a sourced maximum; no unknown wall gap, adjustment range or hinge sweep is made zero. Physical validation remains pending. |
| 30 Nov 2026, Nam Tran, Goal 2 expansion | Raise the active catalogue target to 80 reviewed products, prioritising storage and floor lamps for the additions beyond 60. Necessary category-specific schema/solver/independent-checker extensions and tests are part of this goal. Source gaps remain explicit; a category name alone does not establish support. Keep the existing PR structure and add implemented changes with separate A-with-agents, A-with-humans and B-integration handoffs. The original independent 20-product goal remains completed. |
| 30 Nov 2026, Nam Tran, room-shape and Feng Shui review | Support simple measured polygons, including diagonal walls, triangles, trapezoids, T/U shapes and custom outlines; true circular walls stay outside this goal. Furniture remains axis-aligned in four facings. Add holistic optional Feng Shui with explicit usable rules for applicable furniture; missing role/direction/reflection/light facts remain unassessed. This is a soft spatial preference, never a replacement for fit/access/budget checks or a causal health claim. |
| 30 Nov 2026, Nam Tran, fixed-table access and pickup | Fixed coffee/side tables need a reachable 60 cm approach on one declared side rather than a permanent full-front strip. Self-transport means in-store shopping and carrying purchases yourself, with no retailer delivery charge. Plans may show checked geometry and product budget while chosen-store stock is unconfirmed. Personal travel/van costs and Click & Collect fees are outside this mode. |
| 30 Nov 2026, delegated engineering/source review | The expanded standard room-delivery tariff will use sourced regular/reference purchase values and complete package weights. Explicitly restrict this tariff to ordinary full-price products: discounted/second-chance pricing and unsourced packing charges cannot inherit it. Add a default-off `regular_price_only` condition requiring equality between purchase and sourced regular price in both quotation and independent checking; preserve historical hashes when absent. Public rates are indicative, not a booking or final payable checkout quote. Actual ordinary baskets at €400/€1,000 returned €89/€99; preserve dated source evidence. |
| 29 Nov 2026, Nam Tran, temporary demo freshness | Use 30 days (720 hours) for price, destination-stock and delivery evidence across the reviewed beta catalogues, including required bed components. This supersedes the earlier 24 h / 6 h / 24 h windows for the local demo. Preserve actual observation dates, explicit earlier price expiry, reviews and exact-basket restrictions. It is a demo tolerance, not a new retailer check or a production freshness commitment; revisit before production use. See [the dated acceptance](../data/catalogue/beta-policy-acceptance.md#temporary-30-day-demo-freshness--29-november-2026). |
| 29 Nov 2026, Nam Tran, bed-use policy review | For explicitly single-person use, allow one long bed side against a wall and require 80 cm access on the other. Preserve both-side access for the existing default/two-person configuration. Left/right are local furniture sides and rotate with the bed. Occupancy is declared by the user, not inferred from width. Reduction applies only to newly review-bound fixed-bed human-use profiles; mechanical space and complete product/commerce facts remain unchanged. |
| 29 Nov 2026, Nam Tran, standing-headroom policy review | Require 200 cm headroom over the full walkway/entrance/approach envelope and standing-use rectangles on required access sides. Low-roof areas may contain furniture when its own body/operating geometry fits. Retain separate mechanical-height checks on non-access moving space; this is a geometric standing envelope, not a complete ergonomic or physical-use certification. Older absent-policy evidence is not retroactively standing-checked. |
| 29 Nov 2026, Nam Tran, solver policy review | Use a 60 cm minimum continuous walkway from the entrance to each required furniture access side for the compact-room beta. This is an explicit product assumption, not a physical-use or accessibility certification. The existing 5 cm grid remains conservative; the 60/59 cm development boundary cases already test this rule. |
| 29 Nov 2026, Nam Tran, final-layout scope correction | Temporary assembly/tool workspace is not a permanent reservation in the finished furniture plan and need not be quantified for catalogue eligibility. Preserve complete installed dimensions, operating/use clearances, mandatory wall fixing, evidenced wall gaps, permission/suitability and explicit manufacturer minimum ceiling requirements. An omitted additional installed-headroom constraint is distinct from a sourced zero; do not claim an assembly path or installation safety was verified. No additional products or generic mounting assumptions are approved. |
| 29 Nov 2026, Nam Tran, current goal scope | Nam explicitly accepted “for now 20 is fine for this goal.” Complete the independent-A implementation and local demonstration with the existing 20 reviewed selections, through review/publication and human/team handover. Expansion to 80–120 and storage category coverage remain future proposal work, not current-goal blockers. B integration and real human/physical/final-evaluation evidence remain separate dependencies; this is not a claim that the submitted proposal or team-wide requirements were fulfilled or waived. |
| 29 Nov 2026, Nam Tran, explicit session acceptance | Accept the minimal local beta catalogue policy: price freshness 24 h, destination-stock freshness 6 h, delivery freshness 24 h; the existing 24 literal source-attribute tokens; fixed-chair rear max(ceil(depth), 60 cm); and 80 cm on both long approach sides of complete fixed beds. These remain provisional, physically unvalidated use assumptions. Only the chair and bed rules are accepted; storage/drawer proposals and individual product/delivery review remain separate. The exact typed policy and content-bound assertion are in [the acceptance record](../data/catalogue/beta-policy-acceptance.md). |
| 29 Nov 2026, Nam Tran, session delegation | Nam answered both approval questions affirmatively and stated “for this session I authorise you for everything in AGENTS.md”. Codex may carry out the delegated subgroup A session work, including the separately requested anonymous-cart quotation investigation, without repeating these approvals. This is session authorization; it does not alter AGENTS.md or supply missing retailer facts, physical observations or blanket product approval. |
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

## Implemented boundary awaiting B review

### Selection-specific delivery options (schema, 29 November 2026)

One product or assembly part may reference several separately observed complete-basket
quotes through `delivery_rule_ids`, mutually exclusive with the original singular field.
The compiler retains individually current options without assigning a fee before selection.
The backend calls `resolve_delivery(selection, validation)` before costing, solving or
verification; it matches every retailer SKU, quantity and unit price after assembly expansion.
Every component must support that same quote. Unsupported baskets fail closed; no blanket
retailer tariff is inferred. Options currently support flat, unconditional exact quotes only.
Legacy contexts and hashes are preserved. Source and replacement alternatives each resolve
their own trusted delivery context before claiming savings or fit.

Boundary owners: Nam Tran (A), Ishani Budhwar (B; review pending). The solver and independent
budget checker remain unchanged and consume the resolved context. Current real input includes
20 reviewed selections and 19 dated quotes; automated source review is not physical/human
acceptance. Isolated baseline/K4 cases now capture the compiled quote authority and resolve
each selection separately; registered studies reproduce that authority from the captured
catalogue and observation time. Raw baseline geometry/failures stay unchanged. Dynamic K4
exports bind a separate context to each blinded arm; old static records retain their shape.
See [the expanded beta](../data/catalogue/alternatives-beta.md) and
[comparison contract](../evaluation/k4-pairing.md).

The stock importer also accepts explicitly requested IKEA `SPR` bundle observations.
Exact type, SKU, DE retail unit and destination must match; the default remains `ART`.
A bundle observation cannot fill the separate stock facts of a purchased base or mattress.
Existing freshness, immutable evidence and approval invalidation rules are unchanged.

### Exact basket delivery quote (schema, 29 November 2026)

The anonymous IKEA cart offers dated services for an exact selection at postcode 80331.
Its ordinary €59 option is retained as an indicative beta quote, not a final checkout
charge or a general retailer tariff. It cannot price another basket. The optional
DeliveryRule.exact_basket binds purchased SKU quantities and unit prices after assembly
expansion. Quotation and the independent checker enforce it separately; changed baskets
and splits across services for the same retailer require a fresh quote. Generic sourced
tariffs keep their existing behavior and historical hashes.

Boundary owners: Nam Tran (A), Ishani Budhwar (B; review pending). No new agent tool or
model authority is introduced. This implements the authorized quote investigation;
physical usability and final retailer fulfilment remain unverified.

## Proposed

### Separate final storage fit from temporary installation workspace

**29 Nov 2026, researched at Nam's request.** Nam subsequently accepted removal of mandatory
temporary-workspace reservation, recorded above. The earlier anchored-furniture gate required
sourced minimum/maximum rear gaps plus overhead and reserved that overhead permanently,
without proving an assembly/raising sequence. The narrow headroom correction is implemented;
the broader evidence/status recommendations below remain proposals.

For later storage support, separate complete final body/hardware geometry and normal-use space
from temporary assembly/tool requirements. Preserve mandatory wall restraint, suitable/permitted
wall confirmation, required hardware costs and every applicable manufacturer minimum. One
source-supported or documented measured mounting configuration can suffice; a full adjustment
range is unnecessary. Unknown final protrusions or incompatible fixings remain real gaps.
Unassessed setup is not numeric zero or a passed check; any conditional preview needs explicit
shared status/wording and cannot count as verified under today's contract.

Source example: the archived exact BILLY 80508641 page specifies 202 cm height and a 205 cm
minimum ceiling, plus a separate unquantified anchoring-access requirement. The 3 cm difference
is a valid calculation, not proof of sufficient tool/raising space. SKRUVBY's interior fixing
access similarly does not establish a zero rear gap. Never scale diagrams to invent dimensions.

Boundary owners: Nam/Luis (A), Ishani (B). The correction must keep schema, provenance, compiler,
independent checks and UI claims consistent. The accepted 20-selection catalogue is unchanged.
The preceding read-only audit rechecked cached sources and passed 80 focused existing installation
tests; that audit itself changed no policy or code. Physical installation remains unvalidated.

### Other pending decisions

Awaiting review; move to Accepted when approved.

- Extended catalogue use rules (29 Nov 2026): fixed/open-storage 60 cm approach and the
  stopped-drawer front formula remain proposals in the unchanged
  [extended draft](../data/catalogue/extended-use-policy-review.md). The minimal chair/bed
  policy is now accepted above. Neither policy acceptance nor the session delegation
  establishes physical validation, unknown movement/anchoring measurements, delivery fees,
  individual product approval or the separate room geometry policy.
- Shared room/plan schema v1 (ROO-16) — see [below](#shared-roomplan-schema-v1-roo-16). Replaces the open "shared schema" choice (JSON Schema/consumer generation, origin/axes, versioning, money precision).
- Rotation 0°/90°/180°/270° (direction the front faces), axis-aligned, instead of the proposal's 0°/90° — see [Rotation and placement](#rotation-and-placement). Proposed by Luis on 25 Nov 2026; changes the solver/checker boundary, so it needs an owner from each subgroup. AGENTS and ROO-19 already describe it; revert both if it is rejected. Subgroup B's editor (ROO-44) depends on it, so Ishani's review is needed before the editor builds rotation.
- Keep-free zones (user-drawn "no-go" areas, ROO-48/ROO-82/ROO-83) — see [Keep-free zones](#keep-free-zones). Decided in a Subgroup B meeting; not in the proposal, so it needs Subgroup A's agreement as a product addition.

## Settle with implementation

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

### Delivery resolution during bounded recovery

**29 Nov 2026, implemented under Nam's independent-A goal.** `solve_with_recovery` accepts an
optional trusted backend callback returning only `DeliveryContext` for a cloned candidate and
the remaining global time. Code invokes it before each attempt, including deterministic optional
removal and agent substitution. Geometry, budget, required/owned/pinned items and other context
fields stay fixed. An existing destination cannot change. Invalid/mutated/error/late results stop
safely; unknown delivery is neither free nor proof of infeasibility. The original behavior stays
available without a callback. No solver-to-API import, shared schema or new agent tool was added.

The backend supplies current catalogue validation plus the existing exact-basket resolver, then
reconstructs current final authority and independently checks before release. It cannot reuse
the initial basket's context. The synchronous callback must bound its own I/O; rejecting a late
result is not cancellation. Interface owners: Nam Tran (A), Ishani Budhwar (B; review pending).

### Gemini generation controls and historical evidence

**29 Nov 2026, implemented after Nam requested an official-documentation audit.**
The isolated evaluation provider uses the documented Gemini 3.8 profile: configurable
API `v1`/`v1beta`, `low`/`medium`/`high` thinking, no numeric thinking budget, no ignored
temperature and no unsupported candidate-count argument. The total output ceiling includes
thought tokens; spend reservations and reported cost include them. Each attempted generation
records its effective request controls. Other model profiles fail before execution until
their controls/prices are reviewed. SDK retries remain disabled and prompts are unchanged.

Archived numeric-budget/temperature settings and failed calls keep their original shape;
read-only replay cannot fill in current environment defaults or revise the original evidence.
New execution with legacy controls requires explicit migration. HTTP 402 now has a distinct
sanitized exhausted-credit code; this does not establish that any observed 503/504 was a
billing failure. Embedding code and existing vectors are unchanged. See the
[baseline configuration and official sources](../evaluation/baseline.md#provider-limits-and-costs).

### Fixed use allowances and proposed bed access (schema)

**29 Nov 2026, software implemented under Nam's clearance/independent-A request.** Policy
acceptance and human review were pending at implementation. Nam subsequently accepted the
minimal chair/bed policy [above](#accepted); physical validation and separate product review
remain outstanding. Catalogue heuristics can now express a constant
`fixed_allowance` with strict whole-centimetre `allowance_cm`, for the front or named sides.
This records assumed human-use space on source-reviewed mechanically fixed sides, not an
unknown mechanism bound or a fabricated measurement. Conflicting formula/mechanism fields
are rejected. Current product/policy reviews, source evidence, categories and complete sides
remain mandatory; changed constants invalidate approval and verification identity. Old
review/snapshot hashes omit the unused nullable field and remain stable. Trusted solver
snapshot geometry, hard constraints and agent tools are unchanged. Boundary reviewers:
Nam/Luis (A), Ishani (B); coordination/review remains outstanding.

A separate unapproved v2 policy proposes fixed60cm storage approach, fixed80cm bed-side
approach and the already researched stopped-drawer formula; v1 is unchanged. Six complete
fixed-bed candidates now use an explicit proposed both-long-side profile, preserving their
recipes and all dated commerce facts. Five gain source-reviewed freestanding/fixed metadata
after completing previously partial manual inspection. All six remain ineligible; this does
not establish physical usability, sitting/standing headroom or actual buyability. See the
[concrete proposal and limits](../data/catalogue/extended-use-policy-review.md).

### Saved ratings for registered final alternatives

**29 Nov 2026, implemented under Nam's independent-A goal; methodology review pending.**
The final alternative-rating adapter consumes the captured internal-check run and separately
provided ratings after the explicit final-evaluation gate. Frozen purpose, target registration,
configuration and source-engine inputs/results bind the saved offers. A coherently rewritten
output manifest cannot override contradictory archived frozen settings. The development reader
remains strict; only the pure offer/rater binding and score arithmetic are shared.

Failures, unknown target registrations and missing registered raters retain their denominators.
Coverage flags do not establish twenty distinct eligible products, real participation or KPI
completion. No solver replay, provider call or dataset read occurs in the scorer. Tests use
authored temporary seals and invented ratings; actual observations and independent frozen
evaluation remain outstanding. See the [rating contract](../evaluation/final-alternative-ratings.md).

### Reproducible captured evaluation reports

**29 Nov 2026, implemented under Nam's independent-A goal; human methodology review pending.**
An offline exporter supports the existing engine-development, paired feng shui and final-engine
artifact contracts. It regenerates summaries from registered rows, retains failures and undefined
rates, and writes immutable Markdown, standalone HTML and byte provenance. It does not run the
solver, checker, provider or network. Final mode requires the explicit final-evaluation request
and independently supplied freeze digest before reads, then binds captured sealed inputs and
results without opening original source paths. Recorded runtime changes suppress positive rates.

Root/AI peer review checked artifact consistency and desktop/mobile rendering with authored
temporary final evidence only. Hashes identify bytes, not authentic participants or physical
measurements; legacy development artifacts lack the final format's reconstructable input
bundles. Baseline, K4 and stress export formats remain unsupported. No real held-out evaluation,
full KPI or human review is claimed. See the [export contract](../evaluation/report.md).

### Gated final internal and saved-language evaluation

**29 Nov 2026, implemented under Nam's independent-A goal; methodology and B mapping review
remain pending.** Frozen room provenance can register explicit source/search limits and
alternative targets for the actual engine, numeric renderer and cheaper-alternative service.
The adapter preserves all room-budget/target slots, unavailable sources and numeric audit
failures. It shares the existing seal and engine expectation contract; it adds no production
tool or shared room/plan schema.

A separate saved-language scorer consumes the same gated freeze format and typed wish/edit
labels, reusing the dev grader without weakening its reader. Final case IDs/source groups
use the freeze contract, including its broader identifier forms. Missing/invalid/stale
outputs remain denominators; code/captured-input changes invalidate aggregate credit.
Provider metadata and label review remain assertions, and no generation or edit execution
is performed. Both adapters require the actual final-evaluation request before frozen
access and were tested only with authored temporary seals. No final KPI, physical result,
human review or B integration is established. See [internal checks](../evaluation/final-internal.md)
and [saved language](../evaluation/final-language.md).

### Retain incomplete delivery evidence in complete-bed research recipes

Implemented locally on 29 November 2026. AssemblyPart.delivery_rule_id now permits null
or omission in candidate data, matching the base product. This allows the sourced
NEIDEN/LURÖY/ÅGOTNES recipe to be retained without inventing a delivery service. Each
missing component tariff produces an explicit MISSING rejection; even a content-current
approval cannot override it. No trusted delivery type is relaxed and complete existing
recipe hashes remain unchanged.

The [integrated recipe](../data/catalogue/neiden-assembly-integration-2026-11-29.md) retains
the original observations and a labelled conservative envelope. Required human access,
delivery and tag/policy decisions remain unresolved; it is not approved solver input.
Schema boundary owners are Nam/Luis (A) and Ishani (B); review/integration pending. The
schema change needs a schema-labelled PR when publication is authorized.

### Independent development language labels and scoring

Implemented locally on 28 November 2026 to prepare evaluation without waiting for B. Twenty
AI-authored wishes and twenty edit cases have initial semantic context, expected interpretations
and explicit pending human label review. The offline WishAnswer/EditAnswer types are owned by
evaluation and reuse shared IDs/cents/soft preferences. They do not establish a production
schema, new agent tools or permission to execute an interpretation. Category/style tokens and
neutral preference weight3 are provisional conventions; Nam/Luis(A),Ishani(B) review is pending.

Explicit user budget changes and unpin requests are recognized as intent. Model/retailer
invented facts, budget increases and bypasses cannot supply authority. Owned/must-have removal
and pinned edits retain confirmation/intake requirements. Saved prediction scoring binds source
and case identities, retains all case/field denominators and reports missing/malformed/unsafe
answers, macro/micro accuracy and nonempty-field diagnostics. No fuzzy judge, model call or
held-out read is introduced. Metadata/timing/costs remain caller assertions or unknown.

[Workflow](../evaluation/language.md): labels need review and a future B output adapter before
actual extraction results. The coverage-only run has40 missing responses, not40 model failures.
The final40-wish check and K3's actual execution/two-rater assessment remain separate work.


### Repeatable operator catalogue acquisition

Implemented locally on 28 November 2026 as the lean local refresh path for ROO-35. The
existing offline source transformer remains responsible for exact-variant extraction and
review invalidation. A separate CLI performs bounded public HTTPS GETs for explicitly selected
candidate IDs, with no cookies/authentication, proxy, JavaScript, retries or hosted scheduler.
Default limits are ten products/twenty requests, two-second pacing, twenty seconds per request,
180 seconds per acquisition batch, 10 MB per body and 50 MB retained bodies. Access/rate-limit
responses stop the batch. Only same-path trailing-slash redirects are accepted.

A new ignored run directory retains original inputs, source bytes, timestamps, hashes, failed/
skipped results and all selected IDs. A per-checkout advisory lock prevents concurrent runs;
existing files, arbitrary output paths and symlink output roots are refused. Changed source
code during a run invalidates reviewability. No original candidate, database, approval or
embedding is automatically updated. Successful fresh candidates clear image identity and
installation/complete-assembly conclusions; missing new facts remain missing. Interrupted
runs retain their started manifest and completed evidence for explicit later continuation.

[Operator instructions](../data/catalogue/refresh.md) describe bounds and remaining image,
component/manual/postcode/delivery acquisition. A single live LISABO public request succeeded;
this is transport/source evidence, not approval or scheduled-crawling authorization. Review
owners Nam/Luis(A),Ishani(B); production hosting, acquisition policy and catalogue review remain.


### Mattress source dimensions and cylindrical transport bounds

Implemented locally on 28 November 2026 after exact ÅGOTNES source evidence exposed two
importer gaps. Only the explicit bed_mattress category maps assembled Stärke to overall
height; titles and arbitrary board thickness do not. Conflicting/invalid height evidence
fails, and original source labels/units remain attached. Cylindrical package cards require
length, diameter and mass; the derived D × L × D box is a conservative transport bound,
not a claim about carton shape or actual cylinder volume. Mixed shape labels are rejected.
No schema or delivery-quotation contract changed. The existing independent budget checker
uses the same trusted bounded package facts and separately reconstructs tariff conditions.

Official source/manual research identifies one NEIDEN403.952.45, LURÖY901.602.11 and
ÅGOTNES004.808.58 as a candidate structural recipe. Its €135 subtotal excludes delivery.
The 94 × 205 × 79 cm complete envelope uses a source-supported stacking upper bound;
79 cm is deliberately not described as measured assembled height. [Research and limits](../data/catalogue/neiden-assembly-research-2026-11-28.md)
remain review-pending, with no real assembly/product/policy approval. Review owners Nam/Luis(A)
and Ishani(B) still need to confirm the recipe and use policy; physical usability is untested.


### Exact-postcode availability intake

Implemented locally on 28 November 2026, boundary review pending Nam/Luis (A), Ishani (B).
The offline IKEA adapter accepts captured public product-page response bytes, an exact ART
article, German postcode and actual capture time. Only a unique matching RU/DE home-delivery
record can supply postcode availability; store stock cannot substitute. Positive availability
also requires consistent delivery-range evidence. False/unknown outcomes replace previous
positive observations; invalid, unrelated or contradictory data fails without mutation.
The source response timestamp governs freshness, so cached responses cannot gain a new age
merely by being captured later. Product approval resets; other facts and image vectors remain.

The HAUGA 305.767.17 source at postcode 80331 is the first unapproved observation. This is
not a stock reservation, quantity guarantee, service/date/fee quote or complete-order promise.
No endpoint credentials, header replay, public API integration, cart or purchase was added.
The ordinary site's browser request worked; a direct credential-free fetch failed and was
not retried through a bypass. [Workflow and limits](../data/catalogue/availability.md) and
[source chain](../data/catalogue/postcode-availability-evidence-2026-11-28.json) preserve scope.

### Directional use space and explicit chair assumptions (schema)

Implemented locally on 28 November 2026 following Nam's request for clearance heuristics.
Boundary reviewers remain Nam/Luis (A) and Ishani (B); review is pending. Product snapshots
and owned items add whole-cm left/back/right clearance alongside the existing front field.
The canonical front stays unchanged. Both independent geometry implementations rotate all
four straight-side rectangles through four facings and check walls, furniture, obstacle/
radiator margins, anchoring gaps and roof height over the complete operating rectangle.
They now also prevent use space intersecting inward-door reservations or applicable window
strips, a conservative tightening of the previous front-only policy. The window sill/body
height exemption still applies. Operation rectangles may overlap each other and keep-free
zones: this represents sequential use, not guaranteed simultaneous clearance. These are not
diagonal motion envelopes or guarantees of standing-person headroom.

Catalogue evidence names a sourced number or category depth heuristic for every side;
missing and conflicting sources fail eligibility. A depth heuristic computes
ceil(max(complete-product depth × ratio, explicit minimum)). The
[draft fixed-chair rule](../data/catalogue/draft-fixed-chair-heuristic.json) uses ratio 1/1
and minimum 60 cm behind the backrest. Eight source-reviewed fixed-chair candidates now
reference it, with chained evidence hashes. This is an engineering assumption, not a
manufacturer value or physical validation. No production policy, product or commerce
approval is created. [Research and scope limits](../data/catalogue/clearance-heuristics.md)
cover knee/shoulder space, chair/table pairing and category-specific future work.

Checker version independent-0.7.0 invalidates earlier reports. Absent optional fields
preserve historical catalogue/context hashes; nonzero values and policy changes alter
the exact input identity. Existing stored snapshots remain readable. Tests cover all
facings, violation and boundary cases, stale evidence, drag rejection and real PostgreSQL
roundtrip. The separate local frontend labels its synthetic chair use allowance and can
hide the overlay without changing enforcement. Human physical/policy review remains pending.

### Frozen engine runner and human observation workflow

**28 Nov 2026, implemented under Nam's independent-A goal; methodology review pending
Nam/Luis (A), Ishani (B) and the eventual study owners.** The final engine runner consumes
an exact-byte capture only after the existing team-request/digest gate. Each room's sealed
expectations carry three initial selections and trusted contexts. It retains malformed
inputs, failures, raw results, missing language coverage and code/limit identity; it never
repairs data or invents an agent callback. Only authored temporary fixtures have been run.

The human collection kit supplies blank room/physical/edit/blind/UAT forms. The separate
scorer reports two-rater edit success, standard SUS, ratings and paired times/preferences,
including missing/invalid/failed observations. Proposed K3 success requires both independent
raters; this conservative policy still needs review. Pilot users cannot inflate the eligible
UAT sample. Assertions/digests are not proof of real people, measurements, consent or fit.
No participant records were accessed, no actual held-out run occurred and no KPI is certified.
See [final runner](../evaluation/final.md) and [human workflow](../evaluation/human-evaluation.md).

### Independent A work and local test frontend

**28 Nov 2026, Nam's explicit task clarification.** Finish what A can implement and test
without waiting for B today. Real B agent/API/UI integration stays a deferred dependency;
independent readiness and full integrated completion are distinct. Nam explicitly allowed a
local mock frontend and parallel sub-agents. The frontend lives in the separate sibling
`RoomCraft-engineering-demo` repository, calls the real engine, and labels synthetic fixture
furniture/prices. It is not the production B application or approved retailer catalogue.
No deployment, external publication, human review or measured UAT is implied.

### Independent CLIP development evaluator

**28 Nov 2026, implemented under Nam's full-A goal; methodology review pending Nam/Luis
and Ishani.** Proposal K4 needs an evaluator independent of Gemini ranking. The optional
evaluation dependency group loads local LAION CLIP ViT-B/32 safetensors with pinned model,
tokenizer and preprocessing hashes. CPU float32 inference and image caches bind exact bytes,
runtime and recipe; text is English and never silently truncated. Per-item raw cosine means
and paired differences retain failures/counts, without fit or human-preference claims.
All 98 acquired images have actual independent vectors. An identical-selection smoke pair
ties as expected; no real B/baseline style comparison has run. See
[workflow and exact runs](../evaluation/style.md). The full suite passes 864 Python tests including 29 metric cases
and all 18 actual PostgreSQL tests. No product embedding schema/provider change, paid model
call, held-out access or prompt promotion occurred in this work.

### Nine fixed-desk construction reviews

**28 Nov 2026, AI source curation under Nam's catalogue task; human/policy approval pending.**
Official assembly documents support fixed bare-desk construction, front access, freestanding
installation and no normal-use horizontal operating projection for nine exact variants. Four
source width/depth pairs were normalized to the seated front edge, with raw values retained.
These are source interpretations, not measured chair clearance or ergonomic approval.
Prices, images, availability, packaging, delivery and approval were not advanced. All 98
candidates remain ineligible. [Chained evidence](../data/catalogue/construction-review-2026-11-28.json)
and catalogue review notes record the exact manuals and variants. 141 relevant tests and
the 98-record schema/hash/change-boundary audit passed.

### Requested optional feng shui layout mode

**28 Nov 2026, explicitly requested by Nam; research/implementation pending.** Investigate
spatial and compass-based traditions separately before translating principles into optional,
explainable solver preferences. A direction-dependent rule needs measured orientation; no
north direction is inferred from the drawing. Fit, roof, access, protected-item and budget
checks remain authoritative. The mode is an additional requested feature, not evidence that
the original graded MVP or K4 has been completed. Product semantics and any shared-schema
change will name A/B review owners without waiting for B to build an application.

**Implementation update, 28 Nov:** the proposal already lists this optional feature; Nam
has prioritized it now. [Research and exact policy](feng-shui.md) distinguish spatial rules
from compass methods. `spatial-bedroom-v1` is off by default and assesses three bed rules
only, using explicit source-bound bed/headboard confirmation in the shared verification
context. Reports are separate from hard acceptance, recomputed from verified final plans,
and expose missing semantics and grid fallback. Named A/B review owners remain Nam/Luis
and Ishani; no human sign-off is claimed. Compass, desk/occupant visibility, mirrors, beams
and LLM explanations are not implemented by this first profile. No new agent tool was added.

All 943 Python tests passed, including 59 new spatial and 20 comparison cases plus 18 real
PostgreSQL cases; schema generation/TS compilation and web build/lint/two tests passed.
The 60-pair dev comparison verified 58/60 in both modes, all released plans passed. Weighted
penalties improved in 16, tied in 38 and worsened in four grid-fallback cases; the full raw
results remain, with no general no-loss K1/K2 claim. The separate demo now exposes confirmed
headboard controls and actual rule results; 31 API tests, 29 Chrome assertions and desktop/
mobile review passed. Source-backed product orientation, human/physical testing and B
integration remain separate work.

**Nam's demo feedback, 29 Nov:** the three-rule baseline is not sufficiently sophisticated
or easy to understand. It remains provisional, with no human acceptance claim. Further
implementation is deferred at Nam's request; rule-depth, scope and usability refinement
are tracked in [ROO-100](https://linear.app/roomcraft/issue/ROO-100), assigned to Nam and
kept in Backlog. Existing software evidence describes the narrow implementation only.
No solver rule or UI behaviour changes as part of this tracking decision.

### Sloped-roof headroom for opening furniture

**28 Nov 2026, fixed during independent boundary review under Nam's authorized solver work.**
A tall cabinet could clear a sloped roof while its front operating rectangle reached below
the door's height. Both solver and independent checker now require the full assembled
height across that whole rotated operating rectangle. With no separately sourced operation
height, this is conservative and may exclude lower drawers that could physically open.
Extra anchoring/installation overhead still applies only to the body/anchoring envelope.
`CLEARANCE_BLOCKED` identifies the slope and rounded-up deficit. Checker `independent-0.6.0`
invalidates old reports. No geometry predicates are shared between the implementations.
Twenty new boundary/adversarial cases passed across all four facings, pinned solving and
nonmutating drag rejection. The 60-case dev regression remained 58/60 verified, 58/58
independently passed, with the same two radiator search limits; retained run
`artifacts/evaluation/dev-20261128T201800944015Z`. These are software/dev checks, not physical
clearance validation, roof walking-headroom guarantees or final KPIs.

### Isolated LLM-only development baseline (ROO-37)

**28 Nov 2026, implemented under Nam's full-A goal; A+B integration review pending Nam/Luis
and Ishani.** The offline baseline uses the configured Gemini model and the shared raw room,
selection and verification context. Model output supplies IDs and coordinates; code compiles
only trusted catalogue facts and runs the independent checker once. Raw outputs are saved
before grading. No solver/tool/repair/retry loop enters the model trial; separate engine
references are labelled engine-only. Invalid experiment inputs are rejected before model use.

Model metadata/token counting work; three generation attempts returned upstream unavailable/
504/503 errors, with no candidate layout or reported usage. All runs remain recorded, including
unattempted requests and conservative cost reservations. A 60-second configured timeout did
not resolve service unavailability. This is not model geometry-failure or superiority evidence.
Pricing/model revision, bounded calls, token/thinking cost accounting and offline replay are
implemented. The v1 prompt is provisional; no model-quality score/promotion is claimed.
See [contract, rates, exact runs and limits](../evaluation/baseline.md). The real B paired
adapter, approved catalogue/style alternatives, final frozen-test runner and successful live
comparison remain work. 815 Python tests pass, including 43 new baseline cases and all 18
actual PostgreSQL tests. No product/shared-schema dependency, held-out or browser acceptance.

### Original-layout evaluation and explicit quantization limits (ROO-36)

**28 Nov 2026, implemented under Nam's full-A goal.** Compare original development source
layouts using an independent offline implementation of the pinned source's geometry policy.
Keep source float tolerance, grid/exemptions and sampled swing rules out of product code.
Separately call the real independent checker on conservative whole-cm floor-object fixtures;
do not silently move, clamp or remove source furniture to obtain passing results. Fixed
test-owned inputs avoid invented catalogue prices; elevated exclusions and schema limitations
are explicit. Generic checker failures remain errors, not rounding limitations.

The measured source audit passes 20/20 dev rooms (122 objects, 30 windows); the rounded
diagnostic represents 9/20 and passes 5/9, with four rooms failing access and 11 layouts
unrepresentable. These are distinct denominators and are not held-out K1 evidence. The
proposal's zero-violation source commitment must be reported under the matching policy,
not presented as proof that every original source layout passes the product's stricter checker.
See [comparison, evidence and limits](../evaluation/README.md#original-layout-comparison).
772 Python tests pass, including 44 new comparison cases and all 18 local PostgreSQL cases.
Two initial boundary test fixtures were corrected for floating subtraction at exact decimal
thresholds; no source-policy tolerance was relaxed. Review remains with Nam/Luis (A) and
Ishani (B); no product interface/schema change, actual held-out use or browser acceptance.

### Offline evaluation inventory sealing (ROO-22)

**28 Nov 2026, implemented under Nam's full-A goal.** The freeze tool binds the original
source allocation, dev/held-out groups, input/expected/provenance files and all three budget
bands. It distinguishes partial inventories from the proposal's full minimum counts. Atomic
manifest publication and an independently retained digest detect later changes; resealing
refuses before case reads. Held-out integrity verification requires the team's actual
final-evaluation request, asserted by the caller before any file access. This is a workflow
guard, not permission granted by a command-line string or an OS access-control mechanism.

The actual held-out sources remain unread, unprepared and unfrozen. Human measurement/label
review and the final runner remain outstanding. Generic label/provenance JSON is checked for
format, not semantic truth. A+B review owners remain Nam/Luis and Ishani. See the
[workflow and limitations](../evaluation/freeze.md). Full suite: 728 Python tests passed,
including 50 new authored fixture cases and all 18 actual local PostgreSQL tests. No model
calls, real freeze, held-out run, physical or RoomCraft browser acceptance occurred.

### Complete furniture assemblies and component costing (ROO-18/19/34, schema)

**28 Nov 2026, implemented under Nam's complete-A goal; review pending Nam/Luis (A) and
Ishani (B).** Actual bed pages exclude required mattresses/slats. A frame's price and height
cannot establish a usable bed's complete cost/envelope. The catalogue now supports one curated
assembly configuration per base product, with embedded additional purchase facts and a
source-supported complete envelope. Embedding the parts keeps their facts, quantity and
compatibility inside the parent's content-bound review; it needs no component service or
recursive assembly abstraction. All declared required IDs must be present exactly once, with
explicit quantities. Neither the model nor recovery chooses which required parts to omit.

Each part has exact retailer/variant identity, assembled dimensions, current price/stock and
destination/delivery evidence. Source review establishes compatibility and the complete use
configuration; code checks necessary size bounds and all existing eligibility policies. No
sum of unrelated heights or assumed mattress-support height is accepted as an inferred fact.
Dimension-based clearance assumptions now use the whole assembly envelope. Complete-for-use,
access, installation and operational-clearance review apply to the configured assembly.

This recipe supports one retailer/service group; unsupported mixed-service component recipes
are ineligible. Separate furniture selections still support multiple retailers. Nested recipes
and user-owned subcomponents inside a purchased assembly are not modelled; owned furniture
remains a separate complete measured item. These are explicit input limits, not free/omitted
components. Products with unknown required facts remain excluded.

The trusted snapshot retains every purchased SKU, quantity, unit price, source date and raw
conditional delivery terms. It binds the exact full price and oldest source observation.
Quotation counts purchased units for per-item fees, reference values, surcharges and packages;
the checker reconstructs prices and quantities independently. Recovery removes only whole
eligible optional selections; similar-for-less compares complete totals. Original pinned
assembly SKU/quantity pairs are retained in `pinned_assemblies`, so a fresh catalogue cannot
silently replace components behind an unchanged base ID. Price-only refreshes remain subject
to fresh budget/fit checks. Missing original purchase identities block acceptance. B must
preserve originals rather than derive them from new facts. A base-page refresh
clears the recipe/completeness because it did not re-observe the parts. Old absent-field hashes
remain readable; checker `independent-0.5.0` requires fresh backend verification.

Evidence: 678 Python tests (52 new cases, 18 actual PostgreSQL cases total), generated schema/TS
and web checks passed. Fixed two new test assertions that initially used a nonexistent
RecoveryResult.plan accessor. Dev regression again released 58/60, all 58 independently passed;
same two search limits after the pin audit, `artifacts/evaluation/dev-20261128T191917456719Z`. No held-out run or
real assembled-bed/checkout/RoomCraft UI acceptance is claimed. The new actual LURÖY 901.602.11
source observation (EUR 25, 90×200×4 cm) is separate unapproved component research, not an
approved assembly or addition to the furniture/image-vector count. See the
[complete assembly contract](../data/catalogue/README.md#complete-furniture-assemblies).

### Floor-standing wall anchoring and installation envelope (ROO-18/19, schema)

**28 Nov 2026, implemented under Nam's complete-Subgroup-A goal; boundary review pending
Nam/Luis (A) and Ishani (B).** Anchoring is a hard catalogue/user requirement, separate from
the agent's soft wall preference. Explicit sourced minimum/maximum wall gaps, local attachment
side and additional overhead travel to both CP-SAT and the independent checker. No numeric
allowance is inferred from an unquantified warning. Minimums round up, maximums down; an
unrepresentable interval cannot enter solver input. Refresh clears anchoring conclusions.

The room's confirmed permitted/suitable wall spans bind to an exact product or owned item.
Missing confirmation is invalid input, not geometric infeasibility. Code requires the whole
attachment side to fit on one span, facing the wall within its permitted gap, without any
opening projection. It reserves the entire footprint-to-wall rectangle against other furniture,
obstacles, operating clearances, keep-free zones and walkway movement. Roof/ceiling checks use
assembled height plus additional overhead across this rectangle, including opposing slopes.
This intentionally conservative envelope avoids claiming knowledge of unsourced anchor points
or letting a path pass through the attachment gap. Four facings and concave walls are supported.

This verifies stated geometry; it does not certify wall/fastener strength, hidden services,
drilling permission or an assembly/tilting sequence. Suitability and permission remain explicit
user confirmations, which B must collect and invalidate when relevant intake changes. Elevated
wall-mounted objects/multiple attachment sides remain unsupported. Real BILLY gaps and numeric
overhead remain unknown; all real products stay unapproved. Required hardware/components still
need complete cost evidence. This is not a scope decision to omit shelves/wardrobes.

Absent optional fields preserve historical hashes. Actual requirement/permission edits change
verification identity; checker `independent-0.4.0` requires a fresh backend check. No agent tool
was added, and the independent implementation imports no solver preprocessing/predicates.
Evidence: 626 Python tests, including 17 actual PostgreSQL cases; generated schema/TypeScript
and web checks passed. The 60-case development benchmark again released 58 plans, all passing
the independent check, with the same two search limits. Run:
`artifacts/evaluation/dev-20261128T184809310593Z`. No held-out, physical or application-browser
acceptance is claimed. See [contract and limits](../solver/README.md#wall-anchoring-and-installation).


### Source packaging intake and count reconciliation (ROO-18/35)

**28 Nov 2026, implementation under Nam's full-A goal; review pending Nam/Luis (A) and
Ishani (B).** IKEA's observed packaging structure contains component multiplicities and
numbered cards. Treating cards as one parcel each undercounts combination products such as
LAGKAPTEN/ADILS (one top plus four legs).

The bounded offline parser now retains each component/card and source units, validates
ordinary SKU identity and reconciles the product-wide package total. Missing or ambiguous
cards/counts, unsupported rows, duplicate sections and malformed/oversized source fail rather
than dropping parcels. A missing section remains unknown. Packaging stays separate from
assembled furniture dimensions; source mass upper bounds retain their label and are used
conservatively. The catalogue package-completeness flag means source enumeration, not human
approval. The existing content-bound product review remains required.

All 91 IKEA candidates now have reconciled source package data, with chained enrichment
hashes. Partial JYSK unassembled dimensions/weight/count notes are retained without claiming
gross shipping weight or complete per-package evidence. No reference price, zero surcharge,
complete-bed cost, shipping option or mounting conclusion is inferred. Full refresh replaces
source packaging and clears missing terms; failures do not advance old evidence timestamps.
[Source details and remaining review](../data/catalogue/README.md#source-packaging-observations).


### Conditional delivery and independent budget reconstruction (ROO-18/35, schema boundary)

**28 Nov 2026, implementation under Nam's full-A goal; review pending Nam/Luis (A) and
Ishani (B).** Actual retailer terms motivated explicit price bands, reference/original-price
basis, sourced product surcharges and packed-goods limits. These are schema capabilities,
not an approved IKEA/JYSK tariff or a newly adopted acquisition policy.

- Price intervals use inclusive lower/exclusive upper whole-cent bounds. They must be ordered
  and disjoint; unknown gaps cannot fall back to a flat/zero fee. A flat fee/free threshold and
  a band schedule are mutually exclusive. The source's ambiguous exact €1,000 boundary has
  not been guessed into a production rule.
- Actual purchase subtotal remains the shopping cost. Separately sourced reference prices may
  determine delivery; they cannot be smaller than purchase prices. Required per-unit surcharges
  need evidence even for zero. A free base fee does not automatically waive them.
- Package facts distinguish packing from assembled furniture. All package quantities per sold
  unit must be confirmed. Exact source decimals/units normalize conservatively upward to cm
  and grams; volume is the product of rounded lengths. Inclusive package/order limits all apply;
  dimension bounds permit axis permutation. Orientation-restricted transport is unsupported.
- Catalogue policy freshness and content-bound review apply to delivery price evidence too.
  Missing conditional facts prevent eligibility. Refresh clears old fulfilment observations,
  and refuses to replace newer evidence with an older observation. No source adapter currently
  claims complete packaging/reference-price extraction.
- Quotation and the independent checker separately reconstruct fees and restrictions from the
  shared raw context. Known order-limit failures can trigger protected optional removal, while
  unknown coverage/data stops without a plan. Alternative search skips unsupported quotes and
  continues. Checker version independent-0.3.0 invalidates earlier reports; context identity
  includes all terms. Historical catalogue rows retain their hashes when new terms are absent.

Tests use labelled synthetic tariffs, packages and approvals, including exact boundary failures,
repeated quantities, discounted goods, old-snapshot reads on actual PostgreSQL, changed evidence,
recovery and alternatives. Real service selection/availability, complete package data, source
approval and checkout/split-delivery conditions remain required before a buyable-plan claim.


### Component/installation evidence and two-retailer refresh (ROO-18/35, schema boundary)

This records the earlier evidence-gate stage. The subsequent conditional-delivery and
[wall-anchoring implementation](#floor-standing-wall-anchoring-and-installation-envelope-roo-1819-schema)
extend the software coverage below; real source completion and approval remain pending.

**28 Nov 2026, implementation under Nam's full-A goal; review pending Nam/Luis (A) and
Ishani (B).** Exact source inspection found manufacturer-required anchoring/overhead space
(BILLY), additional bed components (NEIDEN) and combination-specific installation (BRIMNES).
Existing geometry checks describe the assembled furniture; they do not verify mounting.

Added required eligibility evidence and explicit installation classification. Only reviewed
freestanding products can pass today; unknown/anchored/wall-mounted/other requirements remain
ineligible until exact constraints and user confirmation can be represented and verified. This
is conservative enforcement of known unsupported requirements, not a scope change removing
wardrobes/shelves. No mounting gap, assembly envelope, wall material or drilling permission is
inferred. Retained source notes remain untrusted data; they cannot confer approval or authorize
an agent tool. Optional schema defaults permit loading old snapshots, while current eligibility
still rejects missing installation review. Missing additions preserve historical content hashes.

All 98 candidates now have source use notes and chained enrichment hashes. Notes were extracted
from specific IKEA component/safety sections and selected JYSK technical rows; no absence-based
installation/completeness classification occurs. Full assembly review is still outstanding.
Offline refresh now dispatches by the trusted retailer ID to both IKEA and JYSK; exact variant
checks, freshness ordering and immutable originals apply to both. It replaces source notes and
resets completeness/installation conclusions, approval and image hash. Missing new facts cannot
inherit positive conclusions. No recurring acquisition or automatic product approval is added.

[Source review and delivery-model gaps](../data/catalogue/review-notes.md). IKEA's actual public
fees require order-value bands and/or package limits beyond the current flat/free-threshold
model. No invented universal delivery tariff was installed. Mounting support, complete bed
bundles, destination availability, applicable delivery terms and catalogue policy review remain
full-goal work. Browser source checks do not establish RoomCraft UI acceptance or physical fit.

### Source coverage, assembled measurements and price validity (ROO-18/34/35, schema boundary)

**28 Nov 2026, implementing Nam's full-catalogue request.** Review owners: Nam/Luis (A) and
Ishani (B) for optional price-validity fields and source-axis/access interpretation. Review pending.

- One-time public-page research now provides 98 unapproved candidates from IKEA Germany and
  JYSK Germany. Preserve selected source facts, dates, exact variants, page/image hashes and
  extraction failures in the [acquisition manifest](../data/catalogue/acquisition-2026-11-28.json).
  All 98 have actual cached Gemini image embeddings; 97 have assembled dimensions. This is
  collection/precomputation, not approval of the promised 80–120 solver-eligible products.
- IKEA JSON-LD sometimes lacks overall height. Use only explicit assembled measurements and
  maximum overall height; never substitute seat/minimum/packaging heights. For a bare bed
  frame, both sourced end heights may define its box. Required mattress/slats remain uncosted
  until reviewed. Keep raw axes and require front/access review; table length is not automatically
  interchangeable with width when a functional side is involved.
- The actual JYSK ASTRUP desk demonstrates incorrect JSON-LD height. Prefer its labelled
  mounted-dimensions table, retain conflicting JSON-LD facts in evidence, and keep the product
  unapproved. Exact variant and Offer URL must agree. Chrome visual source inspection is not
  an acceptance test of RoomCraft or a human product review.
- Add optional aware `PriceEvidence.valid_from/valid_until`. Code enforces the start and exclusive
  end independently of observation age. Preserve explicit UTC/offset timestamps; interpret
  plain dates in the German market timezone and inclusive end dates as next-midnight exclusive.
  Reject timezone-free times of day; three JYSK extractions remain rejected for this reason.
  Do not select member/quantity/strikethrough or ambiguous prices as unconditional prices.
- Unspecified new price bounds do not change historical content/review hashes. Existing
  immutable snapshots without those fields still load; specified bounds change identity.
- No clearance/access policy, shipping/stock claim, human review, complete-bed price or style
  quality was invented. Production eligibility, scheduled acquisition and actual application
  integration remain outstanding. Paid precomputation estimates are separate from K6 plan cost.

### Catalogue persistence and offline refresh (ROO-18/35)

**28 Nov 2026, Nam allowed simplifying/reforming the database setup.** Keep the existing
PostgreSQL/Alembic/psycopg dependencies and use two catalogue tables: immutable JSONB snapshots
and a single current pointer. No ORM layer, separate catalogue service or vector database is
needed for 80–120 products. The shared catalogue object remains independent of storage.
Review owners: Nam/Luis (A), Ishani (B) for eventual application consumption; review pending.

- Import is an operator boundary, never an agent/public-client tool. It validates structure,
  preserves approval assertions without inventing them, and can archive ineligible candidates.
  Concurrent replacement requires the expected current ID; old snapshots remain reproducible.
- Read verifies schema/hash. Request-time assessment rechecks source age, destination and
  evidence. B's orchestrator still owns rejection of superseded responses before display.
- Offline IKEA refresh replaces observed fields, including missing data; retains manual
  metadata for review; invalidates approval and image identity. Same image URL is insufficient
  for vector reuse. Errors do not advance observation dates. New observations require review;
  changing the approval model for routine refresh would be a separate decision.
- Local integration uses PostgreSQL 17 in a disposable test database; no hosted database was
  written. Tests require an explicit local `*_test` target and use isolated schemas. Backend CI
  supplies the same major database version. Acquisition/scheduling, full catalogue curation,
  actual production import and real UI integration are not completed by this storage layer.

### Development data and bounded search refinement (ROO-22/36, schema boundary)

**28 Nov 2026, Nam's full-Subgroup-A implementation request.** Review owners: Nam/Luis (A)
and Ishani (B) for the new `SolveResult.grid_search_attempted` metadata. Review pending.
The same contract also records the first rejected candidate report and rejection counts,
without exposing rejected layouts, for per-request evaluation evidence.

- Pin Synthetic Bedroom Layouts at `25e84b957e096691dc93531856561cc0c351ee37`; retain
  CC BY 4.0/ABO attribution, archive hashes and explicit conversion changes. Allocate
  source-room groups before budget/geometry derivatives. The previously inspected room
  stays in dev. Import 20 dev rooms; do not read the separate 20 allocated held-out sources.
- Preserve raw half-extents and source yaw; X/Z map to x/y and positive source yaw maps
  to negative domain rotation. Floor room/ceiling sizes, round door position and expand
  window exclusion intervals with recorded quantization. Keep elevated source items as
  metadata. Do not claim converted empty rooms validate the original furniture layouts.
- The dataset contains door-swing checks despite the proposal's description. Its 50 cm,
  any-side access with class exemptions differs from our explicit required-side checks.
  Common-constraint original-layout evaluation remains work, not an assumed zero-failure result.
- Keep authored product/policy fixtures in offline evaluation only. The 60-case engine
  benchmark preserves every failed request and independently rechecks every released plan.
  Source/code hashes, raw failures and before/after numbers are recorded in the
  [evaluation README](../evaluation/README.md). No held-out, physical or user KPI is claimed.
- The first run exposed repeated unreachable nearby candidates. After a weighted
  candidate fails reachability, try grid-aligned movable poses without a preference
  objective. Keep all hard constraints and exact original pins, verify independently
  and share existing resource limits. Fall back to the unrestricted model if the
  grid model is infeasible; stricter-trial failure cannot establish full infeasibility.
  Record use of this search mode. This improves the observed dev success rate from
  51/60 to 58/60; layout preference quality still requires human evaluation.

Formal freeze, remaining data/evaluation tooling and real-room/user work are not complete.

### Verified cheaper-alternative search (ROO-34, schema boundary)

**28 Nov 2026, implementation of the proposal's “find similar for less”.** Review owners:
Nam/Luis (A) and Ishani (B); review remains pending. This adds a backend service and shared
result types, not a new agent tool or a production UI route.

- Revalidate current catalogue facts and source-plan geometry before searching same-category
  image neighbours. Replace only the explicitly targeted, unpinned catalogue item; keep its
  role and all other items/pins/owned furniture. Re-solve and independently check each option.
- Compare complete delivered totals, not just unit prices. Do not filter out a higher unit
  price if lower delivery produces a lower total. Never use optional removal to create savings.
- Share one time/candidate budget across the search; report limited/unknown outcomes honestly.
  Discard late offers and keep layouts out of attempt diagnostics. Backend-supplied context
  is not a client authorization token. Source edits still require fresh acceptance checks.

See [interface and limits](../data/catalogue/README.md#verified-cheaper-alternatives).

### Embedding foundation and provider configuration (ROO-34, schema boundary)

**28 Nov 2026, Nam's full-A implementation request and explicit credential/local-env
authorization.** Review owners: Nam/Luis (A), Ishani (B). Shared contract review remains
pending; no human review, model-quality result or production catalogue approval is implied.

- Use the proposal's Gemini Embedding 2 after confirming model metadata/version with the
  supplied account. Pin revision 2 and initially request 768 dimensions. Configuration
  lives in `.env` with non-secret names/defaults in committed `.env.example`; actual keys
  remain ignored. The initial retrieval text template is versioned, unpromoted and not
  quality-tuned. Follow the official Embedding 2 prefix recipe, not `task_type`.
- Preserve source-byte SHA-256, provider/model/revision/dimensions and preprocessing recipe
  on every vector. Reuse only exact matches. Cache image vectors atomically; do not persist
  user query/style vectors. Ranking checks eligibility and exact image provenance and
  cannot release placement/budget acceptance. Swipe arithmetic has explicit weights.
- Configure bounded input size, deadlines, retries, request count and USD precomputation
  spending. Disable hidden SDK retries. Reserve the documented 8192-token maximum per
  attempt and reconcile reported usage; retain reservations when charging is uncertain.
  Unknown charges are not zero. The whole-plan EUR accounting/conversion is still a B
  integration requirement, not fulfilled by this offline budget.
- Initial requests failed with depleted prepayment credits (text probe HTTP 402). Nam
  restored credits, then a live call through the adapter generated a BILLY image vector
  and two text vectors in the same space. The matching description scored higher in
  this one smoke case. Measured details are recorded below; it is not K4 evidence,
  a tuned retrieval recipe, or production product approval.

See [catalogue embedding commands and limits](../data/catalogue/README.md#image-embeddings-and-style-ranking).

### Catalogue evidence and order delivery implementation (ROO-18, schema boundary)

**28 Nov 2026, Nam's full-Subgroup-A request; shared contract review pending.** Owners for
review: Nam/Luis (A) and Ishani (B). Implemented code does not mean these reviewers approved
the policy, data or contract. No production numeric clearance/freshness default is selected.

- Shared catalogue models retain exact variants, source excerpts/URLs/dates, decimal source
  units, review assertions and a versioned policy. Validation releases no solver snapshot for
  missing, unreviewed, changed-after-review, stale, unavailable or unsupported data. Approval
  hashes bind content, not reviewer identity; only the controlled import/review path may supply
  them. No agent tool or public HTTP route accepts approvals or trusted context.
- Use exact rational unit conversion and round dimensions/operating extents upward to cm.
  Money must resolve to exact EUR cents. Preserve the original source values. Clearance can
  use measured extent, leaf width or evidenced zero; equal-leaf/depth-ratio heuristics require
  matching category policy, inputs and recorded validation evidence. Non-front operational
  envelopes remain unsupported and ineligible. Access sides are still explicit.
- New eligible products use explicit order delivery. Trusted fulfilment rules support flat
  order/item fees and optional subtotal thresholds for specified postcodes. The solver
  requotes after every selection change, including lost free shipping. The independent budget
  checker recomputes from raw prices/rules and compares the quote. Missing delivery context
  blocks acceptance rather than treating a zero per-item field as free shipping.
- Existing per-item snapshots retain their legacy semantics. Order summaries and pricing mode
  enter verification identity; legacy hashes remain stable when no order fields are used.
  Unsupported tariff conditions must remain unquoted/ineligible, not approximated silently.
- An offline IKEA Germany JSON-LD parser verifies exact variant/offer identity and extracts
  candidates without executing page code. A real BILLY candidate is recorded from 28 Nov;
  it is unapproved and lacks fulfilment/clearance/access evidence. Generic InStock is not
  destination-specific stock. No recurring acquisition policy or external write is implied.

[Catalogue interface, commands and limitations](../data/catalogue/README.md). The full catalogue,
production policy review, database persistence/refresh, second retailer and image embeddings
remain outstanding. A synthetic integration test reaches real CP-SAT and independent checking;
it is not evidence of a real buyable plan, browser acceptance or physical evaluation.

### Catalogue clearance policy draft (ROO-18)

**28 Nov 2026, Nam requested dimension-derived heuristics. Proposed for A+B review;
no production assumption or product is approved by this entry.** Reviewers: Nam/Luis
(catalogue and engineering) and Ishani (editor/API contract). ROO-18 explicitly requires
category-specific assumptions with rationale, eligibility checks and freshness rules.

Treat three different quantities separately: the closed furniture footprint, space for
operating the furniture, and a reachable approach of the configured walkway width. A
corridor can use empty operational-clearance or keep-free space, but no physical furniture.
Operational space does not by itself prove that the user can reach the item.

| Mechanism / category | Candidate derivation | Evidence required before use |
| --- | --- | --- |
| Hinged wardrobe/cabinet front | Largest outward door-leaf width, rounded up to whole cm; add any evidenced extra projection needed beyond the closed footprint | Exact variant's leaf sizes and hinge/opening direction. Total cabinet width divided by door count is allowed only when equal-width leaves are established; a single full-width leaf cannot be treated as two half-width leaves. |
| Drawers / pull-out storage | Maximum extension beyond the closed footprint, rounded up | Sourced travel is preferred. A depth-derived bound needs an explicitly reviewed category/mechanism policy and evidence that its ratio covers the actual runner; total cabinet depth alone is not a guarantee. |
| Sliding fronts | Zero outward motion only if established for that mechanism | Confirm handles, tracks and other moving parts remain inside the closed footprint; reachable access still applies. |
| Open shelves / fixed tables | Zero operational motion only for confirmed fixed construction | Confirm no doors, drawers, folding parts or required pull-out movement. Zero is an evidenced value, not the fallback for missing data. |
| Desk chair / bed access | Explicit use clearance plus required access side(s) | A chair may need pull-back room; a bed may need side access. Agree and validate these category assumptions using real-room checks. They cannot be inferred solely from width/depth or replaced by a generic front gap. |
| Folding, reclining or other moving furniture | Verified maximum operating envelope | If the envelope requires unsupported side/back clearance or cannot be represented conservatively by the current model, retain it as an ineligible candidate until support exists. |

For each derivation retain exact variant, raw measurement/unit, source URL and observation
date, mechanism, formula and inputs, rounding rule, policy/version, rationale and validation
status/reviewer. Price, geometry and mechanism changes invalidate the affected approval.
Keep an unknown value distinct from zero. Derived does not mean retailer-measured; the
catalogue and explanation must identify assumptions. Eligibility also requires assembled
dimensions, usable-product cost/components, delivery conditions, style/image/link metadata
and current availability evidence. A clearance calculation alone cannot approve a product.

Production walkway/window/radiator values, price and availability age thresholds, delivery
aggregation and assumption-validation criteria remain unapproved. Configure them explicitly
and version them with the catalogue rather than installing the synthetic test policy as a
default. The implementation entry above now covers shared evidence/eligibility models,
deterministic derivations and order quotation. Source-backed curation and policy review remain.

### CP-SAT placement and bounded recovery (ROO-19/30/31/33, schema boundary)

**28 Nov 2026, Nam's full-Subgroup-A implementation request; A+B review pending.**
Boundary reviewers remain Luis Leutbecher (A) and Ishani Budhwar (B), not claimed reviews.
The library adds shared solve limits/outcomes, revision attempts and structured recovery
feedback, with generated JSON Schema and TypeScript consumers.

- Code places furniture using the four facings selected by Nam. Independent CP-SAT
  geometry covers concave outlines, operational clearance, room exclusions and each
  item's height-dependent roof strip. It also requires a local access square; the
  independent verifier still checks complete door-to-item reachability for every candidate.
- A failed walkway assignment is excluded and re-solved. Time and candidate limits
  remain distinct from proven infeasibility. Geometry/checker disagreement stops as an
  error. Feasible, independently valid candidates need not be proven preference-optimal.
- Preference penalties use twice-centimetres: Manhattan centres for near/far, a forward
  90-degree cone for facing, and distance to finite wall segments for against-wall.
  Weights are 1–5. These implemented semantics still need layout-quality evaluation.
- Three revision rounds means the initial selection (round zero) plus up to three
  rule/agent revisions. Code tries one lowest-priority optional removal before requesting
  substitution. Required/must-have/owned/pinned items remain protected. All retries and
  revisions share one time and candidate budget; unknown feasibility does not trigger removal.
- Subgroup B supplies the real substitution adapter, network cancellation, model/spend
  configuration and persistent request/cost logs. Without that adapter the library returns
  an explicit substitution-needed result. Late responses are rejected. This adds no agent tool.

See [solver/README](../solver/README.md) for interfaces and limitations. The new tests are
synthetic development cases, not final KPI measurements or physical validation. Catalogue
eligibility, category coverage, delivery aggregation and browser integration remain separate
work; this implementation does not certify those upstream inputs.

### Source-bound numeric facts (Subgroup A support, no new shared schema)

**28 Nov 2026, Nam's complete independent-A goal; boundary review pending.** Nam Tran
owns A implementation; Luis Leutbecher (A) and Ishani Budhwar (B) are the review owners.
No review or B application integration is claimed.

- An A-private deterministic renderer consumes the existing shared room/plan/context/report,
  rechecks exact identities and recomputes independent verification. Report equality ignores
  only the timestamp. Missing, stale, forged, errored or incomplete reports supply no numbers.
- Complete passes show code-derived integer-cent totals; complete rejected candidates may
  show diagnostics bound to their exact violation. Separation metrics are not recommended
  movements; roof deficits are vertical; absent walkway measurements stay absent.
- Frozen output dataclasses are facts panels, never release authority, agent tools or a
  second room/plan model. Exposing them across the A/B API requires shared-schema review.
- The offline development auditor independently resolves fields and exact templates, retaining
  missing/altered packets. It does not audit arbitrary model prose. B still owns safe assembly
  of prose with backend-owned facts and the existing exact-current-plan display gate.
- Rechecking has a runtime cost. No cache/authenticity shortcut or performance claim is
  introduced. No provider, endpoint, held-out evaluation or human evidence is required by
  this component, and none is inferred from its synthetic tests.

See [explanation workflow and evidence](../evaluation/explanations.md).

### Independent verification implementation (ROO-19, schema boundary)

**28 Nov 2026, Nam's implementation request; A+B review pending.** Boundary reviewers:
Luis Leutbecher (A) and Ishani Budhwar (B); these are the existing architect roles, not
a claim that either has reviewed this change. Nam explicitly selected the schema PR's
four facing directions for the engine. The rest of PR #2 is still under review.

- Add shared `CheckPolicy`, `VerificationContext`, `InputIssue` and `CheckReport` models.
  The context is backend-owned: trusted budget/catalogue facts, required item IDs,
  original pins including product identity, required access sides and an entrance door.
  Candidate plans cannot grant themselves acceptance or rewrite those requirements.
- Every policy supplies walkway width, window strip depth, radiator margin and rotations
  explicitly. No synthetic test value is promoted to a production assumption.
- Use an independent scan-line geometry checker and width-aware 5 cm reachability.
  Each graph edge checks its complete swept footprint. A grid resource limit reports
  an incomplete check. Record conservative off-grid/path and square-door limitations.
- Calculate roof clearance at the lowest point above the whole item, applying every
  overlapping slope. The measured rise/run expresses pitch; no 3D UI is required.
- A drag preview verifies a copy and leaves the accepted plan unchanged; invalid edits
  cannot inherit its verification. Report identities include the full policy and
  trusted context as well as room/plan inputs and checker version.

Details and commands are in [solver/README](../solver/README.md). This entry records the
verification foundation; the subsequent placement/recovery entry above extends it.
Catalogue eligibility and the API acceptance gate are not yet wired. Delivery aggregation, clearance-heuristic validation
and the production policy still need the review already listed above.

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
- The following describes the original schema PR. New catalogue-backed plans use explicit
  order mode, described in the ROO-18 implementation entry above.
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
