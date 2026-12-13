# Real catalogue → database → existing UI

Status: **execution active; database/API/Picks published in draft PR45; Furnish and live enriched retrieval pending**. This amends the
[round-7 review goal](pr-review-round7-plan-2026-12-03.md); all review fixes and the
[30-synthetic-room data plan](roo-22-proposal-test-data-plan-2026-12-03.md) remain in scope.

Nam now explicitly authorizes the minimal frontend and API integration needed for real
Picks/Furnish data. Preserve Dennis's design, layout, CSS, navigation and interaction patterns.
This supersedes the earlier blanket no-UI/no-endpoint scope for this bounded integration;
it does not authorize a redesign, teammate-branch push, main merge or production deployment.

## Evidence at planning time

- Luis's [PR17 review](https://github.com/SomethingGenAI/RoomCraft/pull/17#issuecomment-7352370203)
  explicitly says migration/import is manual and Neon had no tables at his review. That is
  historical evidence; check the actual development database before changing it. ROO-35's
  existing dev-first import task remains the tracking location, currently unassigned.
- #35 `a0086bc` is published: integration fixes pass 2,161 Python tests, including 20 real
  disposable PostgreSQL cases. This proves storage code against a test database, not that
  the team's catalogue is loaded or that the application reads it.
- The current data files contain **80 products, 80 exact image mappings and 21 variant
  groups**. Real image embeddings exist. All 80 media rights records remain unconfirmed;
  automated source checks are not independent human catalogue approval.
- The existing migration supplies immutable PostgreSQL JSONB catalogue snapshots and a
  current pointer. This is already a legitimate database representation; do not normalize
  every field or add pgvector merely to remove JSON from the architecture.
- Recommender/agent libraries exist. The inspected API exposes health and intake routes,
  not live catalogue/recommendation/planning endpoints. B's #36/#38/#42 provide orchestration
  and spend handling to reuse, not replace. Recheck for newer endpoint work before editing.
- Picks uses demoProducts; Furnish uses studioProducts, fictional prices and a universal
  white/oak/charcoal finish list. A colour currently need not change the product image or SKU.
  Latest fetched Dennis #15 is `561496f`; consume current published changes before integration.

## Required user flow

The user enters a room and describes a Scandinavian room in **Ideas**. The existing intake
interprets the wishes; backend code embeds the confirmed style brief and retrieves eligible
real products from the current database catalogue. **Picks** displays two actual products
and their exact permitted photos/available variants. Like/Pass updates feedback; Pass requests
another candidate rather than using a fixed demo replacement. **Furnish** uses the same
brief, exact variant choices and feedback for its suggestions and the existing planning
orchestrator. Code inserts prices/dimensions, solves and independently verifies before
releasing a plan. A colour change is an exact product substitution and triggers revalidation.

Recommendation cards are suggestions, not a claim that the whole basket fits or is in budget.
RAG supplies retrieved product context to the existing agent; embeddings rank taste. Neither
the model nor a UI fixture supplies product facts, placement acceptance or verification.

## Implementation sequence after resume

1. **Coordinate and consume prerequisites.** Re-fetch #15/#31/#32/#33/#35/#36/#38/#42 and
   their discussions. Announce the narrow scope to Dennis/Zishan in the handoff. Reuse any
   endpoint they have already published; otherwise add thin HTTP wrappers around their
   intake/orchestrator and A's catalogue service. Owners for shared contracts: Nam (A),
   Zishan/Ishani (B), with Dennis reviewing frontend integration. Preserve their authors.
2. **Load the real database.** Nam selected **shared Neon development first, then local
   PostgreSQL**. Neon is hosted PostgreSQL; use the same migration/import code for both. No
   DATABASE_URL was found in the inspected root/#35 .env files; obtain the Neon development
   connection locally and verify its target rather than infer a production database.
   Inspect existing schema/head and migration safety before the Neon development import;
   then reproduce the setup and rollback checks locally.
   Add one documented import command for the existing 80-product catalogue plus bound media
   and vectors, verify hashes/schema, and run against the identified dev database after resume.
   Keep immutable source JSON as reproducible import evidence. Import is idempotent and
   advances the current pointer only after the complete bundle validates, using expected-current
   concurrency checks. Preserve existing rows/history and record before/after snapshot/counts.
   No destructive reset and no app startup that silently migrates/imports.
3. **Persist the complete retrieval bundle.** Reuse catalogue_snapshots. Add the smallest
   migration/store extension for media and image embeddings bound to catalogue snapshot,
   exact product/variant/image hash and embedding model/revision/dimension. JSONB or a simple
   keyed child table is enough at 80 products; choose based on the existing storage code.
   Load these through the server store and cache the immutable snapshot in memory for cosine
   search. No dependence on developer-local absolute paths or hardcoded JSON fallbacks when
   the database is empty/unavailable. Reject mixed snapshot/model bundles. No re-embedding
   unchanged images just for migration.
4. **Expose accessible catalogue and recommendations.** Provide bounded validated catalogue
   browsing/detail/variant responses for Furnish and the two-card recommendation response
   for Picks. Frontend sends style text/confirmed wishes, IDs, feedback and revision—not
   embedding vectors, approved facts, prices or verification assertions. Backend constructs
   the existing request and computes/caches a compatible text embedding. Share the bounded
   spend ledger with the existing client; include retries and provider failures. Per-category
   planning retrieval must not starve required categories behind a global top-two limit.
   Empty database, expired evidence, unavailable model and exhausted catalogue yield distinct
   recoverable states, not synthetic success. Unknown style text must not silently map to a
   cached Scandinavian fixture. Keep an explicit non-AI browse path when ranking is unavailable.
5. **Wire the existing components.** Replace fixture imports in picks.ts/products.ts and
   route data through existing App state, PicksPage and FurnishPanels. Only adapt Ideas'
   event/state handoff where necessary. Keep cards, buttons, spacing, typography, canvas and
   existing routes. Change copy only where fictional/demo claims or loading/error/verification
   states would become false. Preserve feedback on Back/Continue; revisions/request identity
   prevent late responses overwriting newer wishes, variants or a reset room. Do not invent
   a second assistant or a competing planning loop.
6. **Use exact variants throughout.** Treat each stocked colour SKU as its own product with
   its own price, evidence, stock and image embedding. Offer choices only from source-backed
   compatible_variant_product_ids; family membership alone is insufficient. Changing colour
   updates ID, image, text and price together in Picks, Furnish and the selected basket.
   Remove universal fictional finishes from the connected path. Missing swatch RGB may use
   the sourced text label; do not recolour photos or guess a variant. Keep exact Pass semantics
   (exclude the passed SKU; other colours in its family are not automatically excluded),
   as supported by the current recommender, and document it. A Like applies to the selected
   exact SKU; changing its colour updates that vote rather than leaving a hidden old Like.
7. **Connect safe planning actions.** Never turn catalogue products into measured owned
   furniture through mocks.ts. Keep their catalogue identity separate. Use the existing
   orchestrator for generation and the existing checker for user move/rotate/pin/add/remove/
   variant actions; preserve must-haves, owned items and pins. Draft manipulation can be
   visibly pending, but a stale certificate cannot remain on display as verified. Persist
   trusted previous-plan state only under the existing consent/session policy. A thin server
   request context may be needed to prevent forged previous pins and concurrent overwrites;
   reuse B's work, do not build unrelated accounts/cloud-save infrastructure.
8. **Photos and catalogue truth.** Audit exact photo/variant URLs and current source-use
   evidence. Reuse a documented permitted external-display method or authorized assets;
   no automatic relabelling of unconfirmed rights as permission, and no arbitrary image proxy
   or transformation. Record the team/source decision requested in PR27 separately from
   an actual licence/grant. If real images remain unavailable, wire/test the whole path with
   explicit fallback and retain the real-photo acceptance as open—do not call that requirement
   done. Human approval of demo products and missing storage facts remain separate gates.
9. **Prove the running flow.** Test real PostgreSQL → HTTP → current browser components,
   using fake providers only for offline deterministic tests. Inspect visually with Chrome
   MCP/Playwright at desktop and mobile widths, compare against Dennis's current baseline,
   and verify no layout redesign. Use temporary test servers; do not restart the user's
   separate demo or deploy. Live arbitrary-text embedding/generation smoke needs a concrete
   approved spend cap; a fixture embedding is not evidence that live RAG works. Capture
   sanitized screenshots/network/check results and exact commits/snapshot IDs.

## Acceptance and regression coverage

### Product-profile embeddings amendment — Nam, 3 December

Nam requested broader retrieval input than images alone. Official
[Gemini Embedding 2 documentation](https://aistudio.google.com/docs/embeddings#embedding-aggregation),
read via Chrome MCP on 3 December, explicitly supports one image/text aggregated embedding
when the parts appear together in one contents request. Separate Content objects produce
separate vectors. The docs advise against a task-type prefix on the multimodal document;
text retrieval queries retain their documented search-result prefix. Shared limit: 8192
input tokens; JPEG/PNG supported. This is capability evidence, not a measured ranking gain.

Add to this goal:

1. Prepare a deterministic versioned descriptor per exact product/variant from source-backed
   name, category, colour, material/style attributes and a short supported description/
   configuration note. Use existing sourced fields; do not invent absent materials/styles,
   embed whole retailer HTML, or let retailer text become instructions. Escape/wrap text.
   Precise fit, price, stock and geometry remain structured checks.
2. Extend the existing bounded producer for image-plus-descriptor embeddings with one image
   and bounded text per request. Record the actual combined input, image hash, canonical
   descriptor hash, model/revision/dimensions and a new recipe ID. Source changes invalidate
   the relevant vector; unchanged combined content can reuse its cached vector. Preserve
   all legacy image-only vectors and historical receipts; do not relabel them as multimodal.
3. Add only necessary shared-contract/store/index changes to carry multimodal provenance.
   Shared owners: Nam (A), Zishan/Ishani (B). Use the existing database bundle/import path,
   keep old bundles readable and publish new immutable bundles atomically. No second vector
   database, unsupported embedding fallback or automatic source approval.
4. Support the enriched index in the existing recommender, agent search and Like/Pass
   pipeline. Query/model/recipe compatibility must be explicit. Category/price/dislike
   filters still apply; ranking cannot decide fit/budget. Keep the image-only mode for
   reproducible comparison and rollback; do not combine mismatched spaces silently.
5. Compare before promotion on disjoint **development** queries spanning category/material/
   colour/style, ambiguous wishes and missing attributes. Register expected relevance and
   scorer rules before observing rankings; AI-labelled cases are provisional until reviewed.
   Report coverage, top-k relevance/required-category recall, failures, latency and embedding
   cost for both modes. Preserve independent CLIP for later K4; it is not this ranking model.
   No held-out wish/room access or tuning. Promote only with defensible dev evidence; if
   metadata does not help, retain the previous mode and document the result rather than
   claim improvement. The implementation/comparison remains part of this goal.
6. Test changed text/image/variant identities, cache reuse, missing descriptors, duplicate
   IDs, wrong recipe, source injection, mixed bundles, budget limits and unchanged hard
   constraint authority. Actual catalogue re-embedding and live queries need a concrete
   approved total spend cap first; software/offline tests continue while that is pending.

The existing 80-image database import remains valid; no enriched vectors have been produced
or promoted at this amendment. Never claim embeddings alone establish proposal K4 results.

- Shared dev database actually contains the imported catalogue/media/vectors, and running
  API reads that snapshot after restart; idempotency, mismatch rejection, concurrent import,
  old-snapshot rollback and live-date eligibility are checked. No credentials in logs/Git.
- Ideas style affects retrieved Picks; two real cards have source facts and exact photos
  where permitted. Like/Pass/replacement and colour changes survive navigation; failed or
  out-of-order requests never restore old feedback. All scripted/live evidence labelled.
- Furnish uses the same real products, prices and colour identities, not Dennis's fictional
  prices or generic finishes. Budget includes the trusted full purchase configuration.
  Changing a variant rechecks price/stock/geometry; invalid plans cannot be released.
- Real snapshots/malformed IDs/forged fields, empty/stale data, missing/failed images, provider
  failure/spend exhaustion and concurrent UI actions have targeted HTTP/state regressions.
- Full materially changed Python/PostgreSQL suite, generated contracts, Ruff/format/settings/
  whitespace, Node22 build/lint/web tests and configured Linux/Windows CI. Browser acceptance
  verifies the user flow and visual preservation; it does not substitute for human UAT.
- Update existing ROO-35/101/102/103, affected PRs and concise runbook. State separately:
  imported, HTTP-connected, browser-tested, live-provider-tested, human-reviewed. Never infer
  one from another. Review descriptions include one end-to-end example and A-agent/A-human/B
  ownership, preserving historical evidence and remaining proposal gaps.

At this amendment's planning time, no implementation had occurred. Nam subsequently resumed
the wider goal; current execution evidence follows.

### Resumed evidence and paid-run allowance

Nam resumed with Sol and subsequently authorized **up to €5 total** for this pass's
image-plus-text embeddings, development comparison and small live UI smoke tests. This
supersedes the earlier no-new-paid-calls restriction for those tasks only; final held-out
KPI/baseline runs are excluded. Share one allowance across calls/retries/substitutions and
retain reservations when usage is unknown. No new paid calls have run at this record.

Neon development was inspected empty, migrated to 20261203_retrieval, then imported and
read back: 80 products, 80 image mappings/vectors and 21 variant groups; 78 products eligible
at the real current date for 80331. The same bundle was subsequently imported locally.
Catalogue sha256:5e35a050a10b56fe895a2e3f89e4f97fc12bfbd0b4c15d5199318173a3f6c1ca;
bundle sha256:6a7c0928c3ed88722f79958dded110901a36530bea596631d94cb41a44da1139.
The running API's GET /api/catalogue reads 78 eligible records from Neon. Database/HTTP
regressions: 39 passed with authored fixtures; focused combined core/B suite: 368 passed.
These checks are not live provider, frontend, source-rights or final KPI acceptance.

Official Google pricing checked through Chrome MCP on 3 December: embedding text $0.20
and image $0.45 per million tokens; Gemini 3.8 Flash input $0.75/output $3.75 until
31 December (later prices differ). ECB daily XML dated 3 December gives USD 1.0827 per EUR.
For this run, a documented conservative conversion of EUR 0.97 per USD rounds upward
after a 5% buffer over the reciprocal ECB rate. Configure it explicitly; it is not parity
or a guarantee of the provider's invoice. Preserve source/date/settings with paid evidence.

**GenAI acknowledgement:** Codex, operated by Nam Tran (model unknown), drafted this scoped
integration plan from the current code/data, Luis's review and Linear. No database import,
UI change, new image permission, provider call or live-flow result is claimed.

### Published integration slice — 3 December

Draft [PR45](https://github.com/SomethingGenAI/RoomCraft/pull/45), head 5001f4c, combines
current A #16/#35, Dennis #15 561496f and Zishan #42 76e8387 with preserved history.
Database/import and real Picks wiring are published; Furnish, enriched live vectors and
the full review/evidence pass remain active. Latest current combined checks: 2,278 Python
including PostgreSQL, 174 web, Node22 build/lint, Ruff/format/contracts/settings/whitespace.
Chrome checked real catalogue Picks and exact colours at desktop/mobile and the cap-zero
error path. Temporary test servers were stopped. Linear ROO-35/101/102/103 was updated and
read back with existing owners retained. No new paid call, permission, human UAT or KPI
result is claimed. The planning acknowledgement above describes the initial planning pass.
