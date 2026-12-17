# Catalogue coverage follow-up

**Implementation complete; review/merge and backend deployment remain pending.** Nam added
90 products while preserving the previous 300: **390 are now published in Neon**. Counts
compare the [previous snapshot](../data/catalogue/student-room-2026-12-16/README.md) with the
[current catalogue](../data/catalogue/student-room-2026-12-17/README.md) and the original targets.

**17 December checkpoint:** all 90 additions are source-reviewed, published in Neon and
read back: **390 products**, with English media and both 390-vector recipes. Image-only
remains active; image-plus-text is stored but inactive. All category targets below are met.
The original 300 products and both sets of 300 unchanged vectors were preserved.
Delivery to 80331 has 300 eligible products; self-transport has 390.

The ordinary-wall policy is implemented on this branch and **not deployed**. B no longer
needs a wall-confirmation control under Nam's scope. All 90 individual product flows and
one five-piece 500 × 500 cm room passed software fit/access/budget checks without confirmation
fields; a one-cent budget reduction was rejected. This is development evidence, not
physical or human validation. Local PostgreSQL import/rollback, stale-head rejection and
current-main reader compatibility passed. Chrome read the 390-product self-transport
catalogue and loaded eight exact new photos. The local HTTP manual-check endpoint also
verified the five-piece plan using the actual Neon bundle with no model calls, and rejected
one cent less. Final local checks passed: 4,393 Python/PostgreSQL tests without skips,
338 web tests, build/lint and Ruff/format. [Backend PR #96](https://github.com/SomethingGenAI/RoomCraft/pull/96)
contains the consolidated backend/schema support; [PR #97](https://github.com/SomethingGenAI/RoomCraft/pull/97)
contains both catalogue snapshots and the evidence. The original #91–#95 stack is superseded by those two PRs. Existing Linear owners/history are preserved and updated;
the simple GitHub handoff is posted. Human review, sequential merges/backend deployment
and Thanh's enriched-recipe decision remain team follow-ups. CI is linked on both PRs.

| Category | Before (300) | Now / target | Added |
| --- | ---: | ---: | ---: |
| Wardrobes | 0 | 20 | 20 |
| Shelves and bookcases | 1 | 32 | 31 |
| Chests of drawers and cabinets | 16 | 32 | 16 |
| Complete floor lamps | 15 | 20 | 5 |
| Clothes rails, coat/shoe storage and stationary trolleys | 13 | 31 | 18 |
| **Total additions** | | | **90** |

All category targets are met in the published snapshot. Research-only candidates are excluded;
software/source review is separate from human or physical validation.

## Scope agreed with Nam

- Assume ordinary supported wall sections permit suitable fixing. Remove the separate
  permission/suitability prerequisite in the backend planning policy; do not fabricate
  user confirmations. Anchored furniture still needs the correct wall relationship,
  avoiding doors, windows and obstacles. Retain manufacturer requirements in source data.
- Reserve the full permanent installed envelope, including documented brackets and gaps.
  Preserve retailer body dimensions as source facts and avoid counting gaps twice.
  Retain opening/access/walkway/height checks. Unknown required geometry remains a gap;
  temporary assembly space is excluded.
- Exclude separately purchased small wall screws/plugs from the planning budget. Keep
  furniture, other required components and delivery in scope. Source disagreements about
  included small wall fixings alone no longer block eligibility. Reassess HAUGA under this
  policy; do not automatically approve other missing geometry.
- No frontend changes, new disclaimers, installation labels or confirmation controls.
  Record assumptions here and in decisions; this is not a new installation feature.

## Original implementation checklist (historical)

The checklist below records the original implementation plan; the results are above.

1. Fetch current main and inspect PRs #91–93 and relevant teammate changes. Preserve all
   worktrees and dirty files. Start a focused feature branch from the appropriate current
   base; do not push to teammate branches or merge PRs.
2. Apply the smallest consistent backend policy change in intake, planning and independent
   verification. Reuse existing contracts; checks must agree and old verification must not
   silently carry over to a changed policy. Prove a wardrobe/shelf/chest pilot before scaling.
3. Reuse saved exact-article research and the existing paced collector. Research alternatives
   where measurements are missing. Add the 90 products with English text, exact variant
   photos, source dates, German-market commercial facts and compatible embeddings. Preserve
   original German evidence. No new crawler framework, scheduler, provider or placement model.
4. Rehearse imports locally, then publish catalogue/media/vectors atomically to Neon using
   expected heads and a compatible deployed reader. Reuse unchanged embeddings; keep recipes
   separate. Thanh remains retrieval lead. Retain the cumulative EUR 10 cap and existing
   ledger charges/reservations; this goal does not reset the allowance.
5. Verify category counts and actual wardrobe/shelf/chest selection → solve → checked-plan
   flows through the existing API/UI, plus exact photos and budget totals. Test valid wall
   placement and rejected window/door/obstacle, clearance and budget violations. Run required
   regression/full checks and CI; use Chrome for integration checks without editing the UI.

## Current handoff

[The readable handoff](catalogue-expansion-handoff-2026-12-16.md) records the final 390 products,
active image-only retrieval, inactive image-plus-text vectors and pending backend deployment.
Nam requested two consolidated PRs: backend/schema support first, data/evidence second.
Merge the backend PR to main, then retarget/update/recheck the data PR before merging.
Original branches, source snapshots and historical results are retained.

B no longer needs the wall-confirmation control because Nam assumes suitable fixing on
ordinary supported walls and excludes small separately bought screws/plugs. Existing
geometry/access/cost checks remain. Thanh retains retrieval lead. Human/source/physical
review and backend deployment remain open; suggested teammate checks are optional.

<details><summary>Original completion/handoff instructions, retained as history</summary>

Keep the plan visible in current PR #93. Rewrite the PR description and handoff throughout
using plain language: what existed before, what changed, why it helps, what is live, what
is prepared but inactive, and what remains planned. Include one end-to-end user example
and links to evidence. Explain metrics rather than listing unexplained technical labels.
For embeddings, explicitly distinguish the live image-only catalogue (80 before, 300 now)
from the prepared 300 image-plus-text vectors; earlier enriched work already existed.
Do not claim the enriched recipe is live until it is actually activated.

Explain to B why their previous task is withdrawn: Nam assumes walls allow suitable fixing
and excludes small fixing costs, so a permission/suitability control is no longer requested.
The backend simplification is implemented on this branch. The older deployed planner may
still require confirmation until the change merges/deploys. B must not fabricate confirmations. No new UI messaging is requested.

Report prepared, reviewed, eligible, published and embedded counts separately, including
delivery versus self-transport and family/size diversity. Renew ageing facts; do not pad
counts with blocked products or claim physical/human/KPI validation.

Publish reviewable PRs as Nam Tran <namtran3103@outlook.com>. Update support/operator/handoff
documentation, decisions and AI usage; reconcile existing Linear tickets and the previous
GitHub handoff so B is no longer asked to build a wall-confirmation control for this policy.
Keep messages simple and any suggested takeover optional. Request reviews from Thanh
@SaiThanhma and Luis @LuisL02; include Nam @namtran3103 for read-through (GitHub disallows
author self-review). Inform B @ani-ib, @Dennis8644, @zishanchen of the changed contract and
Thanh of vectors. Preserve owners/history; do not tag Akshat. No extra features or held-out
evaluation. Disclose unresolved category/source/deployment gaps instead of declaring them done.

</details>
