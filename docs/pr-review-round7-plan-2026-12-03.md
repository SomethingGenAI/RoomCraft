# Review sweep implementation plan — 3 December 2026

**Current status — 4 December:** implementation is paused at Nam's request. The
[round-8 amendment](pr-review-round8-plan-2026-12-04.md) governs the remaining work:
Luis's recovery/stability follow-ups, current source-expiry checks, reuse of teammate
fixes, the actual review dependency path and final GitHub/Linear synchronization.
PR48 `033f8b2` is published with green configured CI; the execution entries below
are retained as historical progress. Resume only when Nam explicitly asks.

Status: execution active after Nam's resume. The latest published integration slice is draft
PR45 at 5001f4c; remaining review, Furnish, enriched retrieval and evidence work is incomplete.

Latest execution evidence: draft PR46 at 4ffd081 publishes 80 actual profile vectors and
the two preregistered 20-query development comparisons. P@5 is equal at 45.56%; category
recall is 86.57% image-only versus 88.43% profile. Accounted total EUR0.0155208245 uses
the same private EUR5 journal. Labels remain provisional; the live image-only bundle is
unchanged. Configured Linux/Windows/schema checks passed on PR46. Source-grant/renewal
fixes and exact zero-model manual-check/Furnish wiring are implemented locally; combined
publication, real-database/browser acceptance and the full review disposition pass remain.

Source work is now published in draft PR47 at 0df1623: affirmative exact-photo grants,
review-bound price/stock renewal, actual current-date expiry and atomic unchanged-evidence
bundle rebinding. Independent agent review found stale configuration notes after structural
changes; rebinding now permits only product price, stock and approval changes. Full source
branch checks: 2,356 Python including PostgreSQL and 174 web; configured Linux/Windows/schema
CI passed. No source observation, photo grant or live bundle was renewed. Linear ROO-35/102
was updated and read back with current owners/status retained.

The parent-owned combined integration worktree is RoomCraft-furnish-live-review on
ROO-103/schema-furnish-live-review, current head 74b7de7 (not pushed). It contains backend
df48cbc, frontend 7d3ebca, profile 4ffd081 and source 0df1623 through ordinary merges. All
original parent contribution rows are retained. Combined checks: 2,493 Python including
PostgreSQL, 191 web, Node22 build/lint, regenerated schemas, Ruff/format/settings/whitespace
and a full tracked-file configured-secret scan passed. The ignored chmod-600 environment
is prepared for bounded real-provider/browser acceptance, which has not yet run. Keep the
same EUR5 allowance journal in RoomCraft-live-catalogue; do not create a fresh allowance.

## Latest scope amendment — real data in the existing UI

Execute the [catalogue/database/UI integration plan](catalogue-ui-integration-plan-2026-12-03.md)
alongside every review disposition and the test-data amendment below. Nam now authorizes
minimal Picks/Furnish wiring and required Ideas/state/API adapters, preserving Dennis's
design. This explicitly supersedes the older no-UI/no-endpoint implementation restriction
in this plan and the goal text for that bounded flow. Reuse B's existing orchestrator,
not a competing loop; no B-branch push, main merge, redesign or production deployment.
Actual dev database import, exact photos/variants and browser acceptance are deliverables,
not merely backend handoffs. Image-use evidence, shared database access and paid smoke
budget are explicit dependencies. The full previous review/test-data scope remains intact.
Nam subsequently added image-plus-sourced-text product-profile embeddings to the linked
integration plan. Implement versioned combined provenance and compare on development data
before promotion; retain original image-only vectors, hard code checks and the paid-run gate.
Nam then authorized €5 total for this pass's enriched embeddings/dev comparison/live UI
smoke. Final KPI/baseline runs remain excluded; enforce the shared total cap and record spend.
The initial planning pass read source and remote review state. Before the subsequent pause,
core commit `7d8e5ed` and intake commit `a56d591` were implemented and tested; verify their
remote publication on resume. The test-data amendment below is planning only.

### Resumed execution evidence

- Re-fetched origin, all 16 A PRs and relevant B prerequisite discussions/reviews/inline
  comments on 3 December. Confirmed core `7d8e5ed` and intake `a56d591` are published.
- Zishan's newer #33 approval requires merging #32 `b60159e` and retaining its preference
  reset instruction. Published #33 merge `c4c5dfc`: 274 Python tests, Ruff/format/settings/
  whitespace passed; all distinct parent contribution rows preserved. PR reply and ROO-103
  updated/read back. This approval is not blanket approval of later combined heads.
- Published #34 merge `e51a4d6`: 2,082 Python passed, 20 database tests skipped on this
  intermediate base. Final combined backend will run those with disposable PostgreSQL.
- #35 integration is published at `a0086bc`. Combined the shared unsupported-must-have preflight with
  the existing pin/Pass guard and retained the existing user_action_required result. Four
  regressions reproduced an adapter query-error mismatch and swallowed embedding failures;
  fixed typed query errors and preserved terminal embedding/spend errors for B's orchestrator.
  Focused checks: 77 passed; full suite: 2,161 passed including all 20 disposable PostgreSQL
  cases. Latest B/core integration is still pending; no live UI or KPI claim follows.
- Latest B heads at resume: #32 `b60159e`, #36 `6972fa3`, #38 `7a539cb`, #42 `635374c`;
  Dennis's #15 `561496f`. These are fetched, not all integrated or revalidated yet.

## Latest scope amendment — actual proposal test data

Nam explicitly added ROO-22 preparation to this goal. Execute the
[proposal test-data plan](roo-22-proposal-test-data-plan-2026-12-03.md) alongside the review
fixes. It supersedes metadata-only inventory/human-handoff treatment of ROO-22 below:
prepare 30 synthetic test rooms (extending the 20-source allocation), with common, varied
and boundary-case coverage and three-budget requests before freeze,
provide usable room/language collection packs, ingest supplied human data and validate the
complete inventory. Nam will coordinate measured rooms, language authors and two edit raters.
Someone else supplies the 40 edit instructions (name/date pending); our work prepares and
validates their test cases, without replacing the human-authored set.
Do not evaluate held-out cases, tune on them or open any existing sealed set.

Preserving advanced evaluation outside the product merge path does **not** make K4/CLIP,
human studies or any other approved proposal KPI optional. ROO-22 stays open until the full
proposal data is reviewed and frozen; independent preparation completion is reported separately.
No new paid calls, production/UI implementation or dataset acquisition in this planning turn.

## Scope and current evidence

Nam requested a goal addressing the reviews across all involved PRs. There are **16 open
Nam-authored PRs**: historical index #7, #16–23, #26–29 and #33–35. The new sweep was posted
under `namtran3103` at 15:20 UTC; it must not be missed by filtering out our own comments.
All 42 repository PRs were fetched, including complete discussion/review/thread connections.
All configured current-head checks on the 15 active A slices were successful at this audit.
Prior green CI does not cover the new reproduced-review scenarios.

Read the 122-issue Linear inventory and discussions/descriptions of the relevant core,
catalogue, evaluation and integration tickets. ROO-35/36/37/40 are now unassigned despite
older descriptions naming Luis; preserve this external change until ownership is confirmed.
Thanh retains ROO-106/108; Akshat retains ROO-102/103. Do not redistribute historical credit.

Current main is `3c590ed`; A heads match the completed main-integration audit. B #31/#32
have advanced to `7c33556`/`e0911c3`. Main ancestry is present in A #26/#29/#33/#35, but
core diagnostic fix `36bedae` and alternatives fix `0af9c2f` are **not** ancestors of those
heads. Main integration and cross-stack feature integration are different tasks.

Source inspection supports these review concerns: recovery stops on any non-infeasible
failure; solve explanations omit structured conflicts; the two-argument display helper
does not bind the trusted context; unsupported must-haves are rejected only after a
proposal; accepting a new selection leaves previous preferences intact. Dynamic regressions
still need reproduction. A low-level solver accepting a caller-supplied context is not itself
an external trust bypass: test and enforce trust at the production request boundary.

Nam explicitly chose: **preserve optional work, prioritise the verified flow**. Keep optional
Feng Shui, theme tooling and advanced evaluation off the critical merge path, preserving
their branches and evidence. Retain delivery/installation checks needed to avoid false
budget or fit claims. Do not replace sourced tariffs with an invented flat fee.

## Review ledger: every PR has a disposition

The links below identify the new sweep; previous Luis/Dennis/Zishan threads remain part
of acceptance. Recheck edited bodies and new replies before implementation and completion.

| PR / review comment | Planned disposition |
| --- | --- |
| [#7](https://github.com/SomethingGenAI/RoomCraft/pull/7#issuecomment-7382979118) | Keep as source/index. Update the critical merge order, actual flow status and remaining human/B work; no direct merge of this historical monolith. |
| [#16](https://github.com/SomethingGenAI/RoomCraft/pull/16#issuecomment-7382966835) | Fix bounded recovery after unresolved searches, render proven conflicts, and bind release/display to the exact context. Address scope with the accepted preservation decision. Request renewed review, not self-approval. |
| [#17](https://github.com/SomethingGenAI/RoomCraft/pull/17#issuecomment-7382967775) | Reuse or provide one trusted catalogue-to-planning builder; reject forged/stale/ineligible data at external boundaries. Clearly label the three-item exact-basket file as illustrative; use the expanded catalogue for integration. Keep physical/policy/source gaps open. |
| [#18](https://github.com/SomethingGenAI/RoomCraft/pull/18#issuecomment-7382968534) | Add a small, explicit reviewed renewal path for supported price/stock-only observations; retain safe invalidation. Keep network acquisition/JYSK expansion out of the critical path pending the existing operating-method decision. Existing approval is not approval of future changes. |
| [#19](https://github.com/SomethingGenAI/RoomCraft/pull/19#issuecomment-7382969189) | Correct automated-versus-human review wording, add current-date expiry reporting, document online text-query requirements, and address sourceable storage gaps under ROO-104/105. Never promote unsupported dimensions, motion or fixing facts. |
| [#20](https://github.com/SomethingGenAI/RoomCraft/pull/20#issuecomment-7382969954) | Rerun dev benchmark after recovery fixes, preserve failures/denominators. Execute the linked ROO-22 amendment: actual pre-freeze synthetic data, three-budget requests, human collection/ingestion and contract-aligned labels. Nam coordinates rooms/authors/raters. Preserve full proposal requirements and report incomplete inventory honestly. |
| [#21](https://github.com/SomethingGenAI/RoomCraft/pull/21#issuecomment-7382970889) | Publish sanitized existing raw baseline evidence with hashes/manifests; keep baseline/report useful independently. Preserve later K4/human/physical tooling separately. A new 60-case paid baseline needs an explicit run budget before execution. |
| [#22](https://github.com/SomethingGenAI/RoomCraft/pull/22#issuecomment-7382971599) | Park optional mode outside the core merge path. Record the room-v2 no-loss regression and bounded mode-off fallback/paired-run acceptance before revival; do not expand Feng Shui in this goal. Avoid breaking shared consumers just to remove dormant fields. |
| [#23](https://github.com/SomethingGenAI/RoomCraft/pull/23#issuecomment-7382972444) | Restore the current minimal-beta documentation; simplify current handoff and retain the door/reserved-area boundary table. Keep historical data available by immutable source links instead of making the large evidence import a prerequisite. Preserve all contribution/evaluation records. |
| [#26](https://github.com/SomethingGenAI/RoomCraft/pull/26#issuecomment-7382973360) | Remove the stale integration bridge from the proposed critical path. Carry its necessary sample default and platform/line-ending fixes into the replacement A base without editing B. Close as superseded only after every dependent and unique change is safely accounted for. |
| [#27](https://github.com/SomethingGenAI/RoomCraft/pull/27#issuecomment-7382974065) | Strengthen permission evidence, preserve exact variant identity and fallback states, provide a minimal usable backend photo/recommendation handoff. No fake grant or automatic rights approval. Desktop/mobile acceptance stays with B. |
| [#28](https://github.com/SomethingGenAI/RoomCraft/pull/28#issuecomment-7382974811) | Keep the coverage gap analysis; park proposed theme runtime/schema additions independently, not as a prerequisite for photos/recommendations. ROO-107 remains the vocabulary decision. |
| [#29](https://github.com/SomethingGenAI/RoomCraft/pull/29#issuecomment-7382975467) | Consume current core fixes, expose the existing recommender through a thin backend seam, ensure multi-category planning retrieves candidates per required category, and correct connected-flow claims. Keep two-card Picks ranking semantics explicit. |
| [#33](https://github.com/SomethingGenAI/RoomCraft/pull/33#issuecomment-7382976294) | Reject unsupported must-haves before model calls, including async/retry paths; return actionable categories/alternatives without substituting silently. Add appropriate executable test coverage and request current-head A/B review. |
| [#34](https://github.com/SomethingGenAI/RoomCraft/pull/34#issuecomment-7382977325) | Keep only necessary integration/export/logger work reviewable. Consume published B prerequisites, preserve authors, and document retargeting after prerequisites merge; do not merge B or main on the users behalf. |
| [#35](https://github.com/SomethingGenAI/RoomCraft/pull/35#issuecomment-7382978238) | Invalidate stale preferences on successful reselection; enforce early rejection; validate selection conversion and independent release. Consolidate active contract docs, preserving historical records; distinguish library, B orchestrator, HTTP and UI state. |

## Execution order after resume

1. **Recheck and preserve.** Fetch origin and current heads/reviews/checks/Linear comments,
   including Nam-authored sweeps. Read scoped instructions and dirty status in every worktree.
   Preserve root planning edits, existing authors and evidence. Record each finding as reproduced,
   already fixed, disagreed with reason, or explicitly handed off/deferred. Ignore joke commands.
2. **Core correctness first (#16).** Reproduce each failure with dev fixtures. Permit recovery
   after search exhaustion without calling it infeasibility; preserve required/owned/pinned items
   and the three-revision bound. Allocate useful per-attempt work inside a bounded overall request
   deadline/candidate policy; never reset the global budget indefinitely. Cover multiple optional
   removals and genuine exhausted global limits. Explain only proven structured conflicts, with
   amounts inserted by code. Bind release to policy, pins, products, access sides and delivery as
   well as room/selection; reuse the checker context hash. Legacy verification must not silently
   satisfy a new stronger display gate. Regenerate affected shared contracts and notify B owners.
3. **Build a current minimal A dependency path.** Map all unique changes and original authors
   before restructuring. Bring the current core/catalogue/ranking fixes into the app path; do not
   merge all of #23 merely to pick up two fixes and thereby force #21/#22 onto the critical path.
   Prefer ordinary merges where clean; if a slim replacement is necessary, publish a new A branch
   with explicit source commits rather than force-rewriting shared branches. Preserve Windows, LF,
   UTF-8 and sample compatibility. Move dependents before closing a superseded bridge. No main
   merge, B-branch push or branch deletion. Physical retargeting follows actual dependency state.
4. **Catalogue trust and maintenance (#17–19/#27).** Use the existing validated store and
   recommendation/selection adapter, not a second catalogue system. Production inputs carry stable
   IDs and user choices; server code loads current trusted facts/fulfilment/pins and revalidates.
   A standalone numerical solver can remain database-independent. Test the public builder against
   fake snapshot IDs, forged facts, expired records, missing delivery and changed final baskets.
   Implement renewal as an explicit operator-reviewed diff: exact identity, new dated price/stock
   evidence, unchanged structural evidence where defensible, new content-bound approval, named
   actual reviewer, expected-current import and rollback. General refresh must still invalidate
   missing/changed assembly, installation, motion and image evidence. No automatic AI human sign-off.
   Add an operator eligibility/expiry check using the real current date without making deterministic
   historical tests time-dependent. Keep the accepted 30-day tolerance and real observation dates.
   Permission assertions need affirmative licence/grant basis and intended-use scope; a page noting
   missing permission cannot qualify. Code can enforce structured evidence, not adjudicate a licence.
5. **Agent/recommendation fixes (#29/#33/#35).** Known unsupported must-haves must produce zero
   provider calls, actionable recovery and no released plan; retain explicit user acceptance for
   alternatives. Clear old selection-dependent preferences only after a valid replacement selection
   is accepted; rejected proposals must not damage valid state. Use bounded per-category retrieval
   for planning instead of assuming a global top-N contains every required category. No silent
   category substitution. Provide one thin catalogue/recommendation read boundary using existing
   contracts, server-owned snapshots/media and the shared embedding ledger; add no model tools.
6. **Integrate with B, do not duplicate B.** Review published #36/#38/#42 against the corrected
   A head in a disposable combination. Re-test Zishans reported missing-raw-evidence, nested-retry
   metrics and embedding-spend fixes before marking those findings addressed. His `plan_room`
   already exists; the sweeps claim that the whole chain exists only in a test is too broad.
   The HTTP/session/UI gap is real. Supply a tested trusted-input/release contract to Zishans
   existing planning endpoint work; Dennis owns the current UI, Ishani the live acceptance.
   Do not add a competing `/api/plan` or session layer. If they explicitly hand over endpoint
   ownership, implement a thin wrapper of that orchestrator with fake-provider HTTP regressions.
   No UI authorship in this pass; record the exact remaining live-flow criteria and owner.
7. **Evidence, scope and documentation.** Rerun only dev benchmarks after algorithm changes,
   retaining old measurements and failures. Recover existing raw baseline outputs, scan for
   secrets/personal data and publish a small reproducible evidence bundle with honest provenance;
   if raw files are missing, state that instead of reconstructing them. Prepare capped baseline
   run commands, but request an explicit spend limit before a new paid 60-case experiment.
   Inventory held-out counts via existing manifests/metadata; do not inspect or run frozen inputs.
   A missing or partial freeze remains a shortfall. Document 6 Dec 18:00 deck and 10 Dec talk;
   seek room collectors and two real label reviewers through the existing tickets. Do not create
   purported human labels/measurements. Source the smallest useful storage additions under
   ROO-104/105 only where all facts are defensible; otherwise hand precise gaps to Thanh via
   ROO-106/108. No catalogue-size quota or new acquisition framework. Preserve optional work
   and evidence on existing branches/immutable commit links; keep runtime packaging independent
   of unused CLIP/heavy evaluation dependencies.
8. **Publish and close the loop.** Commit new work as `Nam Tran <namtran3103@outlook.com>`,
   preserving original authors for reused commits. Update only affected A PRs and existing Linear
   issues with implementation, check evidence and remaining owner; read back every external write.
   Request renewed review where the approved head or contract changed. Resolve technical threads
   only with linked evidence; do not close human/B acceptance by calling it tracked. Keep one
   short current contract/handoff and archival links rather than deleting historical evidence.

## Validation and completion

- Meaningful regression tests precede each confirmed defect fix. Recovery tests cover unknown
  versus infeasible, protected items, optional priority, multiple rounds, deadline and candidate
  caps, and unchanged fit/budget verification. Explanation tests cover measured conflicts and
  unsupported unknown-search explanations. Context tests change one trusted input at a time.
- Catalogue tests cover safe price/stock renewal, structural changes, absent source fields,
  future/stale observations, reviewer provenance, concurrent snapshot replacement and rollback.
  Photo tests reject non-grant evidence and mismatched variants; recommendation tests cover
  multi-category starvation, Pass exclusions, empty results and embedding space/cost failures.
- Full Python suite with actual PostgreSQL on materially changed combined backend; Ruff check
  and format, generated JSON/TS freshness, settings JSON and whitespace. Run Node 22 locked
  build/lint/tests for changed contracts or consumed UI combinations. Confirm latest configured
  Linux/Windows CI, not superseded historical failures. Do not sum overlapping test suites.
- Human code/source review, physical rooms and products, language-label review, image grants,
  shared-session/live HTTP/UI acceptance and final KPI runs remain distinct from these checks.
  Existing synthetic 58/60 results are development evidence, not achievement of K1–K6.
- Complete the goal when all independently actionable A defects are fixed/tested/published,
  each review item has an evidenced disposition, optional work is off the critical path, and
  PR/Linear handoffs accurately record remaining B/human decisions. No claim that all reviews
  are approved, all PRs are merged, or the live MVP/KPIs are complete.

No implementation before resume. No main merges/pushes, force pushes, teammate-branch edits,
branch deletion, deployment, demo restart, new paid calls or held-out evaluation. New human
approvals, retailer permissions and team decisions cannot be supplied by this agent.

The original planning artifacts were local with no external writes. The later ROO-22 planning
amendment is synchronized to its existing Linear ticket; implementation remains paused.
The original 6–10-hour estimate excluded the added actual test-data preparation. Re-estimate
after resuming against current heads and received human inputs; collection/review turnaround
and final evaluation cannot be predicted as agent implementation time.
