# Review follow-up plan — 4 December 2026

Status: implementation and local verification complete. PR48 records the final published
head, current CI and owner readback; changed-head human/B and proposal acceptance remain
separate.
This amendment governs the remaining work in the existing active goal. It supplements
[round 7](pr-review-round7-plan-2026-12-03.md), the
[catalogue/UI plan](catalogue-ui-integration-plan-2026-12-03.md) and the
[proposal test-data plan](roo-22-proposal-test-data-plan-2026-12-03.md).
Earlier progress entries are dated evidence, not the current execution state.

**Latest execution — 4 December, service code 453d359:** the additional client,
cheaper routing/metrics, ledger-capability, punctuation/reason and complete-tool reviews
are implemented. Current B44 6c351c7 and its required-field/native missing-ID fix are
integrated with authorship. Full Python including disposable PostgreSQL: 2,697 passed,
no skips; Node22 build/lint/222 web and contracts/Ruff/format/settings/whitespace/lock
passed. [Current evidence/dispositions](testing/round8-service-review-2026-12-04.md).
New B42/B44 updates are propagated through published A45 54f9d53, A46 4d98397 and
A47 0a4795b and consumed forward in app merge 00e5808. All runtime/test/schema/web/data/CI
files match tested453d359; final published-head CI/readback is recorded on PR48.
Thanh's new PR50 runner review is handed off on ROO-123/55;
A's embedding overrun question is resolved with a reasoned token-bound disposition and
exact-cap regressions. No new provider/source/Neon/held-out call or UI work occurred.
All earlier execution paragraphs below are historical snapshots, not pending rework.

Execution update, 4 December: expiry/release reassessment, bounded recovery, stable
re-solving and Thanh's retrieval/cheaper-edit work are integrated in published PR48
`b1e1b55`; that combination passed 2,570 Python tests including PostgreSQL and 222
web tests. Two subsequent local fixes bind cheaper requests to their explicit target
and distinguish malformed edits from outages (`fe1805f`, `8b5d1f7`). Their targeted
checks passed; the final combined run remains pending. Current main `2deae5d` and B44
`2bb5c25` still need forward integration. Reuse Zishan's request-deadline implementation
`48ca369` and his scorer/test transfer `34927fd`, then close redundant PR49 after
verification; retain its branch/history. Prepared A34/A35/A45 and PR20 updates await
ordinary publication. Do not mistake these earlier published components for the
completed goal or assume downstream B branches automatically contain later A fixes.

Thanh (not “Tang”) now leads embedding inputs/types, vector storage and retrieval/RAG
on [ROO-55](https://linear.app/roomcraft/issue/ROO-55/lead-furniture-embeddings-and-style-retrieval-rag),
assigned to `ge42xag@mytum.de`; the existing description/comment preserve Zishan's
contributions and explicitly allow Thanh to change the approach. Akshat's additional
optional reviews are lower priority; retain the completed parked fix without expanding
Feng Shui in this pass. This does not waive applicable fit/budget/source safeguards.

## Objective and preserved work

Resolve every review item concerning Nam's work with a tested fix, evidence that it is
already fixed, a reasoned scope disposition, or a named human/B dependency. Do not equate
replying with resolving a defect. Reuse the published implementation and teammate fixes;
do not restart the catalogue, planner, endpoint or UI.

Current application: draft [PR48](https://github.com/SomethingGenAI/RoomCraft/pull/48),
`033f8b2`, on `ROO-103/schema-furnish-live-review`, in sibling worktree
`RoomCraft-furnish-live-review`. It contains B44 and A46/47, current core/catalogue
integration, real Neon/Gemini/browser development evidence and the review ledger.
All four configured current-head checks passed. Earlier combined-code validation was
2,526 Python tests including PostgreSQL and 222 web tests, plus build/lint/schema/Ruff.
Those are prior recorded results, not tests rerun by this planning pass.

Preserve two uncommitted documentation corrections there: `data/catalogue/README.md`
and `docs/course-requirements.md`. Preserve root dirty documents and local unpromoted
PR45 commit `18e5f40`; never push that branch accidentally. The clean isolated
`RoomCraft-picks-foundation-current` worktree at `5001f4c` contains no new implementation.

Catalogue evidence stays at 80 products, 21 variant groups and 78 eligible at 80331
in the recorded assessment. No new stock observations or photo grants were obtained.
All 80 photo grants remain unconfirmed; actual photo display acceptance is not complete.
The 80 image-plus-text vectors and dev comparison exist, but were not promoted.
Keep the failed cheaper-desk intention in the live evidence despite its passing fit check.

## Fresh review assessment

Fetched origin, the inventory of all 48 PRs, all discussion/review/inline comments for
PRs 7–48, and current open-PR checks. Rechecked relevant Linear descriptions/history,
including previously touched issues and Thanh's ROO-123. Two independent read-only
agent audits inspected Luis's solver findings and Zishan/B integration against PR48.
No new application test or provider call ran in this planning pass. Source-confirmed
findings below still require their stated reproductions before implementation claims.
All 42 reviewed PRs had their review-thread pagination checked; no nested comment
continuation was present. All attached checks on the 28 open PR heads are successful;
#21, #25 and #30 have no attached checks, which is not a CI pass.
Planning status/corrections were written and read back on ROO-19/103/34/109, retaining
assignees and statuses. No GitHub reply, thread resolution, push or merge occurred.

| Feedback | Current assessment | Required disposition |
| --- | --- | --- |
| Luis #16, 4 Dec 14:03 CET: fitting optional items dropped early | Fixed in `edd3e60`; Luis approved at 16:09 CET and #16 merged to main as `7be5fd5`. | Preserve the real three-item regression and full initial allowance. Do not repeat the original quarter-budget policy. |
| Same review: generic unpinned centimetre conflicts | A genuine limitation, explicitly accepted in Luis's later approval. Proven individual bounds and fixed/pinned conflicts remain supported. | Preserve the limitation and proposal gap; do not fabricate a global shortfall from an arbitrary trial placement. |
| Luis's later #16 review: exhausted search has no recovery budget | Justified: recovery consumes the full initial candidate allowance and stops before removal. His 13/17 probe is reviewer evidence, not our rerun. | Implement a measured bounded policy as work package 1. |
| Luis #16: minimise movement after edits | Justified: no prior-pose secondary objective; the grid fallback clears objectives. | Implement work package 2 with existing planning contracts and no UI redesign. |
| Luis #17: main conflicts and malformed AI-log table | Luis fixed these in `4db2aa0`/`8e49b75`; current #17 is `7f23905` after #18/#19 merges. | Preserve his commits/credit. His approval covers `8e49b75`, not blanket approval of later combined heads. Finish the expanded-catalogue runbook correction. |
| Zishan #33/#35: query errors, optional wishes, unsupported categories, preference reset | Originally justified; fixed in the current combined path. | Regression-check integration, retain the reset instruction and shared zero-model preflight. |
| Ishani/Zishan #36: outage status, shared revision limit and deadlines | Fixed downstream in PR48, including per-call remaining timeout. SDK timeout behavior is not an absolute wall-clock proof. | Reuse and test; do not introduce a second constant, planner or timeout mechanism. |
| Dennis #38: retry metrics undercount | Applies to the old slice; #42 fixes it and is an ancestor of PR48. | Verify with existing real-client/fake-SDK tests and point to the combined head. |
| Dennis #38: missed fit claim and negated guarantee | Still justified in `eval/wish_intake_dev.py`: misses “Your furniture fits in your room”; flags “I cannot guarantee that everything fits.” | Focused B-owned scorer proposal and offline retained-output rescore; work package 4. |
| Zishan #45: reuse stateless previous-plan support | Correct. Current eligible snapshots rebuild pinned inputs and verification runs again. | No duplicate session/previous-plan subsystem. Advisory prior poses for stability remain distinct from trusted facts/pins. |
| Zishan's old merge order | Stale: #16 merged, #18/#19 are inside #17, #26 closed. Optional #28 is still in the prerequisite chain despite downstream code removal. | Fix the actual review path, not only prose; work package 5. |
| Final scope audit: catalogue expiry during generation | Source-confirmed gap: `planning_service.py` captures `as_of` and passes `now=lambda: as_of`, defeating the adapter's post-embedding expiry check. | Reproduce and fix live-clock/release eligibility in work package 3. |

Sources: [Luis detailed review](https://github.com/SomethingGenAI/RoomCraft/pull/16#pullrequestreview-6189440363),
[Luis approval/follow-up](https://github.com/SomethingGenAI/RoomCraft/pull/16#pullrequestreview-6191351562),
[Luis #17 approval](https://github.com/SomethingGenAI/RoomCraft/pull/17#pullrequestreview-6191520310),
[Zishan #35](https://github.com/SomethingGenAI/RoomCraft/pull/35#issuecomment-7383738938),
[Zishan #36](https://github.com/SomethingGenAI/RoomCraft/pull/36#issuecomment-7385445921),
[Dennis #38](https://github.com/SomethingGenAI/RoomCraft/pull/38#issuecomment-7416044724),
[Zishan #45](https://github.com/SomethingGenAI/RoomCraft/pull/45#issuecomment-7388008034).

## Work after explicit resume

### 1. Bounded recovery after candidate exhaustion

Reproduce Luis's crowded cases with authored development inputs; retain the existing
fitting-selection regression. Compare policies on the unchanged #20 development set,
including both retained radiator failures. Preferred starting design: preserve the
initial candidate allowance and expose one small, explicitly bounded additional
candidate allowance for recovery, usable only within the unchanged request deadline.
Do not silently reset `max_candidates`, increase the API cap or restart the clock.
Document the changed total candidate semantics and actual configured defaults.

A blanket 75% first-attempt share can recreate premature removal; it is a proposal to
evaluate, not a fix to copy. A true elapsed-time exhaustion must still stop. Unknown
search feasibility stays unknown, and rule removals preserve must-haves, owned and
pinned items. At most three revisions, counted through the existing shared constant.

Acceptance: fitting optionals retained; crowded case recovers; protected items never
removed; no retry after deadline or allowance exhaustion; bounded logs by round;
success/optional-retention/candidates/latency compared on all unchanged dev cases.
Keep failures and old 58/60 and 60/60 artifacts. No final K2 claim.

### 2. Stable re-solving after edits

Add advisory previous poses for retained identities through the existing API-to-solver
boundary. Rebuild product facts from the current catalogue. Prior client positions
may influence a preference but never establish verified fit, price or permission.
Pins remain exact hard constraints; missing/invalid previous state must fail or be
ignored according to the existing contract, never invent positions.

Use Manhattan movement plus rotation change as a bounded secondary objective below
explicit layout preferences. Establish objective dominance mathematically rather than
guessing a small weight. Handle the grid fallback that clears objectives: retain a
bounded stability preference there if feasible, or explicitly report its limitation.
Do not increase solver runtime unboundedly to optimise movement.

Acceptance: unchanged items stay when feasible; swap/add/move preserves unrelated
items where possible; explicit preferences and every hard constraint prevail; pins
remain exact; changed product identity cannot inherit an inappropriate hard pose.
Backend/schema tests first; existing UI only needs behavior regression checks.
Coordinate boundary ownership with Zishan/Ishani and preserve Dennis's design.

### 3. Current eligibility at retrieval and release

Pass the live injected clock into catalogue search. Reassess selected products and
applicable delivery/source evidence at release, rebuilding the trusted context if
needed and independently checking that exact result before returning a plan. Do not
mix facts from different snapshots or accept an expired prior pin. Audit manual checks
for the same invariant. No refresh of dates without new reviewed observations.

Acceptance: fake-clock service tests immediately before/at/after expiry, expiry during
embedding, generation and solving, and an expired earlier selection/pin. Expired
results carry no released plan and a recoverable reason. Use fake providers only.
Distinguish source expiry from a mid-request database-head change; preserve immutable
request snapshots unless a separate current-head policy is explicitly decided.

### 4. Reuse B/Thanh work and close remaining justified review gaps

Review Thanh's published `ROO-103/enforce-cheaper-desk-edit` (`2b65793`, based on #46)
before integration. It is not in PR48. Preserve authorship and reuse its lower-item-price
and delivered-total checks rather than building a competing edit loop. Statically
identified integration risks need reproduction: early path bypassing current shared
must-have preflight, missing disliked-tag exclusions, and edit interpretation without
the remaining deadline. Test these plus pins, expiry and no eligible cheaper option.
Compare actual trusted purchase totals, not just model wording. This addresses the
recorded failed live cheaper-desk intention without erasing that historical failure.

For Dennis's safety-scorer findings, coordinate with Zishan and prepare a focused
proposed correction on an A-owned review branch if still unfixed. Test affirmative,
negated and mixed-clause assertions; do not exempt an entire answer because it contains
one negation. Re-score retained raw development outputs, preserving original scores
and denominators. Missing raw outputs remain missing, not safe. No prompt promotion,
paid rerun or new general semantic-safety guarantee. No B-branch push.

Cross-request/session-wide atomic spending remains a separate B limitation. Existing
per-request reservations and stateless geometry validation do not establish it.
**Thanh leads embedding retrieval — Nam's 4 December instruction.** His ROO-123
evaluation is now published on `ROO-123/evaluate-furniture-retrieval` at `7d7e9e2`,
superseding the tracker’s local-only `91c7a2c` statement. No PR or attached checks
were found at this audit. It adds an evaluator, ten development queries, saved raw
results and a report using the existing photo-vector retrieval; it does not replace
the production ranker or change product embeddings. Recorded results: relevant first
hit in 8/8 queries with an eligible labelled match; 13/26 returned hits labelled
relevant, with all ten queries retained. Labels await human review.

A read-only merge-tree check against PR48 found only `docs/ai-usage.md` conflicts,
not application or evaluation-code conflicts. After resume, consume his branch with
author/credit retained and preserve both logs. Make his work the lead for further
retrieval design, evaluation and recipe-promotion decisions; prefer his implementation
when overlapping approaches arise, adapting only necessary compatibility/verification
boundaries. Do not create competing retrieval tooling or silently replace his choices.
Retain our separate 20-query image/profile comparison as historical evidence for him;
do not pool different datasets/metrics or promote our unpromoted profile recipe.
The fixed-date evaluation is not a live-stock check, final K4 or proof of exact colour
matching: its red-table query intentionally documents no relevant catalogue match.

### 5. Reviewable dependencies, documentation and tracker completion

Re-fetch before touching the stack. Current tail is #45 → B44 → #46 → #47 → #48.
Never merge B44/#48 backwards into #45: that reverses the actual dependency. Do not
push the local ahead-of-origin #45 profile commit as an incidental sync.

Safely remove optional theme review #28 from the required route, while keeping its
branch/history and gap notes. First evaluate a focused cleanup on the A #29 path and
comparison against #27; propagate forward through A integration with ordinary merges.
If that creates an unreviewable diff, prepare a concrete alternative with changed-file
and ancestry evidence before publication. Merely removing runtime types in #48 or
renaming dependencies does not finish this requirement. Account for closed #26's
remaining children without deleting it or reintroducing duplicate prerequisites.

Reconcile latest main/#17 and preserve Luis's fixes. #44 conflicts with main, while
#48 merges cleanly into its current feature base: these are different facts. Do not
promise main mergeability from tail CI. A resolves its own branch conflicts; B owns
updates to its branch. Park #21/#22/#23 separately; preserve their fixes/evidence and
report conflicts honestly without forcing unrelated archival merges into the demo.

Update the existing disposition ledger with published #48, green checks, #26 closure,
the completed PR-description/reply sweep and the actual remaining dependency status.
Finish the two pending documentation corrections. Keep one short source→database→
retrieval→existing agent→solve/check→display flow and distinct A-agent/A-human/B handoff.

Sync/read back affected existing Linear issues, including previously touched
ROO-18/19/22/30–40/95/100–109 and relevant 110/111/123. Update only stale statements;
do not spam unchanged issues. Preserve current owners, Thanh's contribution and human
gates. In particular ROO-34 still says PostgreSQL migration is only proposed, and
ROO-109 still lists fixed retry/embedding defects. Correct those with exact evidence.
Reply to reviewers with fix SHA, actual checks or a justified remaining dependency;
never mark a human approval, photo grant, measured room or KPI done on their behalf.

## Validation and completion

### Additional B service review — 4 December, 19:14 UTC

Zishan's newer PR48 review arrived during the final audit. Prior published/green
5608e49 is a tested earlier combination, not completion of these new requests.
Resolve the justified request-scoped-client cooldown regression with an app/process-wide
lazy client and shutdown close while preserving per-request ledgers. Bound the cheaper
shortcut to single-swap requests; coordinate compound requests through the existing B
loop, not a competing planner. Record real interpretation usage through the common
K2/K6 logger, fix punctuated IDs, make ledger capability explicit and preserve code-owned
successful reasons. Review late-response and MAX_TOKENS guards against full tool-batch
validation: late/partial/malformed work cannot release a plan; complete typed calls need
an explicit rationale/regression rather than a blanket unsupported claim. Coordinate
the shortcut boundary with Zishan before merge. Reproduce first, then run changed/full
combined tests and current-head CI; update all affected handoffs/Linear with the new state.
No UI changes, B/main push, new agent tool, paid call or held-out evaluation.

### Downstream incorporation handoff — Nam's 4 December clarification

The final 27-PR comments/reviews/inline sweep found Zishan's newer explicit request on
PR33 to merge current main, preserve both schema export/contribution histories and mark
ready afterward; he also requests main propagation through A34/A35 on PR36. Include that
forward synchronization before claiming the earlier A branches are current. His nonblocking
category duplicate observation is valid: remove duplicates without allowing more than
seven raw selections or accepting unknown/non-string IDs. Record his diff-only B review
at its exact scope; run actual tests rather than treating it as validation.

Teammates have already consumed earlier published A components while this review goal
was still active: B44 includes A45, and Thanh's PR50/51 build on earlier A bases. Those
snapshots do not automatically acquire later A corrections. Completion also requires
a fresh ancestry check of affected teammate PR heads, ordinary publication of the tested
A prerequisite/application updates, and owner-targeted comments with exact new heads,
missing fixes, merge direction and actual validation. Owners consume these updates
through their existing branches; do not push into B/Thanh branches, merge the application
backwards into foundations, or rewrite their history. Recheck the final combined A
application against current main/B and distinguish that tested head from older downstream
snapshots and human acceptance. Record the handoff in the ledger and linked Linear
issues. If owners have not integrated it yet, explicitly say their branches are older.

Begin with reproductions, then relevant existing regressions. Run the unchanged dev
benchmark after solver changes. On the final combined code head run full Python with
disposable PostgreSQL, schema generation/freshness, Ruff/format, settings JSON,
whitespace, Node22 build/lint/web tests and configured Linux/Windows CI. Check the real
current head; old failed runs and heads with no workflow must be described separately.
Use Chrome for changed user-visible behavior while keeping temporary servers scoped
and stopped afterward. Browser tests are development evidence, never real-user UAT.

The 30 prepared synthetic rooms/90 requests remain reviewed 0, frozen 0, evaluated 0.
No sealed held-out access or evaluation. Ten tape-measured rooms, five physical room
checks, 40 human wishes, 40 separately supplied edits, two raters, grants and human
acceptance remain human dependencies. Do not expand source collection or paid calls
just to fill this review pass. Reuse the existing €5 allowance journal for any necessary
previously authorized smoke; no final baseline/KPI spend.

Completion requires tested/published independent A fixes and evidenced dispositions
for every relevant comment, a truthful review/dependency map and synchronized tracker.
It does not mean all PRs approved/merged, human work finished, or proposal KPIs achieved.
No main/B-branch push, force push, branch deletion, deployment or separate-demo restart.
Commit as Nam Tran <namtran3103@outlook.com>; preserve other authors and prior AI rows.

Planning estimate: approximately 4–7 hours of resumed implementation, verification and
publication, subject to the recovery experiments and stack conflicts; CI/human review
may extend elapsed time. The prior 88% estimate covered the earlier scope and is not
a reliable percentage for these newly included solver follow-ups.

GenAI acknowledgement: Nam operated Codex (exact model unknown) for this read-only
review/replanning pass, with two agent source audits. No new technical/human approval,
application implementation, provider call, database change or evaluation is claimed.
