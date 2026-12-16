# Catalogue expansion: what changed and what happens next

**300 products are published in shared Neon, the app's database: the original 80 plus
220 additions.** The running app already reads the compatible data. The implementation
PRs [#91](https://github.com/SomethingGenAI/RoomCraft/pull/91),
[#92](https://github.com/SomethingGenAI/RoomCraft/pull/92) and
[#93](https://github.com/SomethingGenAI/RoomCraft/pull/93) are still open.

**Not live yet:** image-plus-text retrieval, the simpler wall-fixing policy and 90 further
products. Those are described below; they are not completed features of this PR.

## Before and now

| Area | Before | Delivered now and why it helps |
| --- | --- | --- |
| Furniture | 80 products, 18 categories | 300 products, 20 categories: 277 IKEA and 23 JYSK. More sizes/prices give the planner more alternatives when furniture does not fit. |
| English | Mostly German names and colours | English display text for all 300, including the original 80. Exact IKEA Germany English articles are used where available; German-market prices and original evidence are preserved. |
| Photos/variants | Existing photo flow for the smaller catalogue | Exact product/photo references for all 300 and 55 variant groups. A colour choice stays linked to its own photo, price and measurements. No UI redesign. |
| Maintenance | Collection and import scripts already existed | Extended exact-article/English parsing and repeatable imports. Future updates reuse those scripts; this is not a scheduled automatic refresh. |
| Storage | No eligible shelves or chests | 16 chests and one shelf, but no usable wardrobe. Current backend confirmation requirements still prevent normal UI use of those 17 storage products. |

[Product list and sources](../data/catalogue/student-room-2026-12-16/README.md).
There are 112 families; product counts include exact colour/size/configuration variants.
Source review was AI-assisted, not physical or human approval.

At the recorded date, **249 products were eligible for delivery to postcode 80331**.
All 300 were eligible for self-transport planning, with selected-store stock unconfirmed.
The other delivery exclusions concern stock or delivery evidence. Each proposed room plan
still needs its own fit, access and budget checks.

## Embeddings: before, live now and prepared

An embedding is a numeric representation used to compare a user's request with products.
The query can be text even when the product representation comes only from its photo.

- **Before:** live search used image-only embeddings for 80 products. Earlier image-plus-text
  code and an 80-product experiment existed, but were not active in the app.
- **Live now:** image-only search covers all **300 products**. The deployed improvement is
  broader catalogue coverage; the retrieval method has not switched yet.
- **Prepared:** another **300 embeddings combine image plus sourced English text**: name,
  category, colour, configuration, attributes and available material/description information.

Why add text? The photo shows appearance; text makes product type, material and configuration
more explicit. Both can help with a request such as “a light wooden desk.” Code still checks
actual dimensions and price; similarity does not decide whether furniture fits.

On 18 registered development queries, relevant products among the top five results increased
from **64.71% to 68.24%** on average. Coverage of requested categories within those relevant
results increased from **92.86% to 100%**. The wardrobe query was unscorable because no usable
wardrobe exists. The labels were provisional and AI-authored: this suggests an improvement,
but is not a human style rating or final KPI. [Results](../data/catalogue/student-room-2026-12-16/dev-summary.json).

**Next:** deploy #92's compatible reader, then Thanh reviews whether to activate image-plus-text.
Existing similarity search supports either recipe, with compatible product/query representations.
Thanh keeps retrieval lead and may change or replace the approach.

## One user flow

A user enters room measurements, budget and “a light Scandinavian room.” Retrieval suggests
real products; Like/Pass changes subsequent suggestions. Furnish passes product IDs through
the existing agent/solver flow. Code checks source eligibility, placement, opening/access
space and budget before releasing a verified plan. English names and exact photos come from
the expanded database. This pass did not replace that flow or change frontend source/design.

## Next goal: 90 more products, reaching 390

The 300 total was achieved, but storage coverage fell short. Keep the existing products and
fill the original category targets:

| Category | Now | Target | Add |
| --- | ---: | ---: | ---: |
| Wardrobes | 0 | 20 | 20 |
| Shelves/bookcases | 1 | 32 | 31 |
| Chests/cabinets | 16 | 32 | 16 |
| Complete floor lamps | 15 | 20 | 5 |
| Clothes rails, coat/shoe storage and stationary trolleys | 13 | 31 | 18 |

Other category targets are met. These are **planned additions**, not published products.
[Sol's paused goal](catalogue-coverage-follow-up-2026-12-16.md) covers source review, English,
photos, embeddings, tests and Neon publication. HAUGA can be reconsidered under the new
fixing-cost rule; KLEPPSTAD/ALEX still have geometry gaps. Missing opening distances or
installed dimensions need evidence or an alternative product. Wardrobe requests remain
unfulfillable from the current usable catalogue.

## B handoff: the wall control is no longer requested

**Why the earlier request changed:** the backend currently expects confirmation that drilling
is permitted and the wall suits the exact item. The UI has no control for supplying it.
Nam now assumes suitable fixing is possible on ordinary supported wall sections and excludes
small separately purchased wall screws/plugs from the budget. **B therefore no longer needs
to collect that confirmation, build a replacement prompt or auto-confirm fields.**

**The backend change is still planned.** Until it ships, the existing confirmation requirement
remains. Nam/A will update planning and verification together. Furniture must still stand
against a valid wall section, avoid doors/windows/obstacles and reserve its installed and
opening space. Furniture, other required components and delivery remain in the budget.
No new UI wording or controls are requested.

Suggested help according to existing roles, not new assignments:

- **Nam / A:** implement the backend simplification, add/publish the furniture and keep
  documentation and Linear current.
- **Thanh (SaiThanhma):** lead retrieval and review image-plus-text activation.
- **Ishani (ani-ib), Dennis (Dennis8644), Zishan (zishanchen) / B:** after backend deployment,
  help check storage in the existing Picks → Furnish flow and that names/photos/colours match
  the product IDs. No wall-control implementation is requested.
- **Luis (LuisL02) and Thanh:** review the stack; **Nam (namtran3103)** is included for read-through.
  GitHub cannot request an author's review of their own PR.

Merge #91 into main, then retarget/recheck #92 against main; after #92 merges, do the same
for #93. This does not claim that any of these PRs or the follow-up has already merged.

## Checks and limits

- [Database checks](../data/catalogue/student-room-2026-12-16/local-postgres-rehearsal.json):
  local imports, rollback and rejection of outdated expected versions.
  [Neon receipt](../data/catalogue/student-room-2026-12-16/publication.json): all 300 products,
  photo records and compatible vectors were published and read back together.
- [Browser/API checks](../data/catalogue/student-room-2026-12-16/deployed-catalogue-smoke.json):
  expected catalogue counts, eight sampled photos loaded and Pass replaced a suggestion.
- [Authored room checks](../data/catalogue/student-room-2026-12-16/functional-smoke.json):
  compact/normal bed–desk–chair plans and cheaper replacements verified. Missing wall permission
  was rejected under the current policy; that result does not test the planned simplification.
- [Live agent checks](../data/catalogue/student-room-2026-12-16/deployed-planning-smoke.json):
  a compact request verified in about 17 seconds. A normal-room request was rejected with
  “Selection conflicts with trusted requirements”; that agent-flow investigation remains open.
- Recorded full checks: **4,309 Python tests passed, 50 environment-dependent skips; 338 web
  tests passed**, plus build/lint/schema checks. These documentation edits are not a new software run.

Facts expire after 30 days or an earlier recorded deadline. Use the [operator workflow](catalogue-operator.md)
to refresh, review and republish; downloading alone does not update Neon. Photos use the existing
password-protected classroom mode; rights and source-policy agreement remain open. Human/physical
validation is pending. No final KPI result is claimed.
