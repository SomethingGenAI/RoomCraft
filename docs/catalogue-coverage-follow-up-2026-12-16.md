# Catalogue coverage follow-up

**Implementation in progress; Nam resumed with Sol on 16 December.** Keep the 300 published products
and add 90 usable products to meet the original category targets: **390 total**. Counts below
come from the [published catalogue](../data/catalogue/student-room-2026-12-16/README.md) and
the [original coverage table](catalogue-expansion-plan-2026-12-16.md).

**Working checkpoint:** the backend change is committed on `ROO-35/catalogue-coverage-390`
(`b53a0a8`), with 69 installation boundary tests passing. The local reviewed catalogue
now has **363 products**: the original 300, two HAUGA wardrobes, 31 shelves, 12 drawer
chests and 18 clothes/shoe-storage products. All 363 are eligible for self-transport
planning; this does not establish store stock. Twelve new chest, twelve KALLAX shelf
and seven new JYSK storage selections each passed an authored selection → solve →
independent-check flow without wall-confirmation fields. These are development checks,
not physical measurements.
**Neon still has 300; the new policy and additions are not deployed.** Remaining work is
source review for **18 wardrobes, four chests and five complete lamps**, compatible
embeddings, publication and handoff. The shelf and clothes/shoe-storage targets are met
locally. The latest full Python run passed **4,327 tests**, with 50 skipped; web build,
lint and 338 web tests passed earlier in this pass.

| Category | Current | Target | Add |
| --- | ---: | ---: | ---: |
| Wardrobes | 0 | 20 | 20 |
| Shelves and bookcases | 1 | 32 | 31 |
| Chests of drawers and cabinets | 16 | 32 | 16 |
| Complete floor lamps | 15 | 20 | 5 |
| Clothes rails, coat/shoe storage and stationary trolleys | 13 | 31 | 18 |
| **Total additions** | | | **90** |

Other category targets are already met. Preserve existing products; choose useful families,
sizes and prices within these gaps. Research candidates do not count as usable additions.
The number is a target, not a claim that all 90 already have sufficient source evidence.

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

## Work for Sol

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

## Completion and handoff

Keep the plan visible in current PR #93. Rewrite the PR description and handoff throughout
using plain language: what existed before, what changed, why it helps, what is live, what
is prepared but inactive, and what remains planned. Include one end-to-end user example
and links to evidence. Explain metrics rather than listing unexplained technical labels.
For embeddings, explicitly distinguish the live image-only catalogue (80 before, 300 now)
from the prepared 300 image-plus-text vectors; earlier enriched work already existed.
Do not claim the enriched recipe is live until it is actually activated.

Explain to B why their previous task is withdrawn: Nam assumes walls allow suitable fixing
and excludes small fixing costs, so a permission/suitability control is no longer requested.
The backend currently still requires the confirmation fields until this goal implements
the simplified policy. B must not silently fabricate confirmations. After deployment,
update this wording to the actual implemented state. No new UI messaging is requested.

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
