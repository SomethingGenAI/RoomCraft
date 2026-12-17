# Catalogue handoff: what changed and what is live

**Neon now has 390 products, up from 300. All five missing category targets are met.**
The previous 300 are preserved. The deployed app reads the new English details and exact
photo URLs. Image-only retrieval is active; image-plus-text is stored but inactive.
**The simpler wall-policy code is on our branch and still needs to merge/deploy.**
No frontend source or design changed.

## Before and now

| Area | Before | Now, and why it helps |
| --- | --- | --- |
| Catalogue | Originally 80, then 300 with storage gaps | 390: 360 IKEA and 30 JYSK products. More sizes/prices give selection useful alternatives. |
| Storage | No usable wardrobe, one shelf, 16 chests | 20 wardrobes, 32 shelves and 32 chests. Real storage can now be selected and tested. |
| Lamps/other storage | 15 complete lamps and 13 clothes/coat/shoe/trolley items | 20 complete lamps and 31 other storage items. Required bulbs and other parts are costed. |
| English/photos | English text and exact photos for 300 | Same support for all 390; original German-market facts remain the source. Colour/size choices retain their own IDs and photos. |
| Wall policy | Planner required drilling permission and wall-suitability confirmation | New backend code assumes suitable fixing on ordinary supported walls. Wall placement and geometry remain checked. Deployment is pending. |
| Maintenance | Existing paced collection, renewal and import scripts | Reused those tools and cached sources. No new crawler framework, scheduler or provider. |

[Product list and sources](../data/catalogue/student-room-2026-12-17/README.md).
The wardrobes include 16 open PAX frame-and-rail configurations, two HAUGA sliding-door
wardrobes and two NORDKISA units. These are distinct products/configurations, not 20 families.
Three glass-top chest candidates were replaced because the clips' installed projection was
uncertain. Unknown required geometry was not set to zero.
The catalogue has 139 named families and 198 different complete sizes within categories,
as used by the checks with outward rounding. Colour-only variants count as products,
not new sizes. Wardrobes cover three families/seven checked sizes.

**Self-transport:** 390 eligible products; chosen-store stock is unconfirmed.
**Delivery to 80331:** 300 eligible; the other 90 have stock/delivery evidence gaps.
These are catalogue counts. Every room plan still needs fit, access and budget checks.
Source/manual review is automated; human and physical review remain pending.

## Embeddings: before, live now and inactive

An embedding is a numeric representation used to compare a user's request with products.
The request can be text even when a product's representation comes only from its photo.

- **Before:** live image-only search covered 80 products, then 300. A separate 300-product
  image-plus-text set was prepared but inactive.
- **Live now:** image-only search covers 390. This expands what can be retrieved; it does
  not change the live retrieval method.
- **Stored but inactive:** 390 vectors combine the photo with sourced English name,
  category, colour, configuration and available material/description. All 300 unchanged
  vectors were reused in each recipe; only the 90 additions were generated.

Why add text? A photo shows appearance; text makes clear whether something is a shelf, desk
or wardrobe and describes its material/configuration. Together they may better match “light
wooden storage.” Code still decides dimensions, placement and budget. We have not measured
retrieval quality on the expanded 390-product set.

The earlier [300-product comparison](../data/catalogue/student-room-2026-12-16/dev-summary.json)
used 18 provisional AI-authored queries. Relevant results among the top five increased from
64.71% to 68.24%; relevant-category coverage increased from 92.86% to 100%. Those numbers
describe that older development set, not these new products or human style ratings.
Thanh remains retrieval lead and decides promotion after the compatible reader deploys.
He may change or replace the approach. Recipes stay separate.

## One flow, and what we tested

A user supplies room measurements, a budget and “a light Scandinavian room with storage.”
The language model handles language/taste; retrieval supplies real catalogue products.
Likes/Passes influence suggestions through the existing flow. The agent proposes IDs;
code checks eligibility, places items and independently checks fit, access and full budget.
The app receives a verified plan only after checks pass for the exact inputs. Names/photos
come from Neon. This pass did not change B's design or agent tools.

An authored software example selected a bed, desk, PAX wardrobe with its rail, chest and
complete lamp in a 500 × 500 cm room. It verified at an exact product budget of €383.97;
reducing that budget by one cent was rejected. The local HTTP manual-check endpoint also
verified this plan using the actual Neon bundle, with model construction forbidden, and
rejected one cent less. This is software/API evidence, not a live model conversation or
physical room.
[Exact inputs/result](../data/catalogue/student-room-2026-12-17/mixed-room-smoke.json).
All 90 additions also passed individual selection → solve → independent-check cases.

## B handoff: why no wall-confirmation control is needed

The previous backend required confirmation that drilling was allowed and the wall suited
the furniture. Nam simplified the scope: assume suitable fixing on ordinary supported walls,
and leave small separately bought screws/plugs outside the budget. **B therefore does not
need to build that confirmation control or auto-confirm fields.**

A has implemented matching solver, independent-checker and server-policy changes. They still
need to merge/deploy; the older deployed planner may ask for confirmation until then.
Doors/windows, obstacles, wall-relative placement, permanent installed space, opening/access,
headroom, furniture/required-part costs and delivery remain checked. Old verification cannot
be reused under the changed policy. No new UI wording, labels or controls are requested.

Optional suggested help, according to existing roles:

- **Nam / A with agents:** collect bounded source data, validate exact records, prepare
  compatible vectors and run software checks using the existing tools. Human source/photo
  review, physical spot-checks and human style/KPI ratings still need people; agents cannot
  supply that evidence.
- **Thanh (SaiThanhma):** review vectors and decide when/how to activate image-plus-text
  retrieval. This remains his area; prepared data does not constrain his approach.
- **Ishani (ani-ib), Dennis (Dennis8644), Zishan (zishanchen):** after backend deployment,
  checking storage in the existing Picks → Furnish flow, including names/photos/IDs, would
  be useful. This is a suggested check, not a new assignment or UI implementation request.
- **Luis (LuisL02) and Thanh:** requested reviewers. **Nam (namtran3103)** is included for
  read-through; GitHub cannot request an author's review of their own PR.

## Two PRs and the merge order

- [Backend/schema PR #96](https://github.com/SomethingGenAI/RoomCraft/pull/96): collection,
  English category/retrieval support and the ordinary-wall policy. Replaces #91, #92 and #94.
- [Catalogue/evidence PR #97](https://github.com/SomethingGenAI/RoomCraft/pull/97): both dated
  snapshots, saved vectors, product checks and this handoff. Replaces #93 and #95.

Merge #96 into main first. Then retarget the catalogue PR to main, update it with main and
rerun checks before merging it. Original #91–#95 and their branches retain their history;
#96/#97 are the current review path. No PR is merged by this task.

## Consolidation checks — 17 December

The backend PR passed independently: **4,354 Python/PostgreSQL tests**, no skips.
The combined catalogue branch passed **4,393 tests**, no skips. Both passed all **338 web
tests**, build/lint, Ruff/format, settings/whitespace and schema regeneration checks.
Final CI is linked on [#96](https://github.com/SomethingGenAI/RoomCraft/pull/96) and
[#97](https://github.com/SomethingGenAI/RoomCraft/pull/97).

A Git blob comparison against completed head 53511a82 confirmed that **499 code/test files
and 255 data artifacts are byte-identical**. Intentional changes are documentation, PR
organisation and placing data-dependent tests in the second PR. Original decisions, AI
usage rows and both catalogue snapshots are retained. There was no new scraping, paid call,
Neon publication, frontend change or recipe activation.

## Evidence and limits

[Neon publication/readback](../data/catalogue/student-room-2026-12-17/publication.json) includes
390 products/media records, active image vectors and inactive enriched vectors.
[Local PostgreSQL rehearsal](../data/catalogue/student-room-2026-12-17/local-postgres-rehearsal.json)
tested both recipes, rollback to 300 and rejection of stale publication heads.
[Chrome checks](../data/catalogue/student-room-2026-12-17/deployed-catalogue-smoke.json) read
390 self-transport / 300 delivery options and loaded eight exact storage/lamp photos.
[Individual checks](../data/catalogue/student-room-2026-12-17/functional-smoke.json) and
[source review](../data/catalogue/student-room-2026-12-17/source-review.json) retain evidence.

Some lamp envelopes are conservative source-derived bounds and may exclude physically
possible layouts. Required purchases are complete: VIDJA includes six bulbs via three full
two-bulb packs, €8.97 plus the €29.99 fixture, totalling €38.96 before delivery.
The cumulative API ledger is €2.119690628 of €10, including earlier charges/reservations.

The final full Python/PostgreSQL run passed **4,393 tests with no skips**. Web tests passed
**338/338**; build and lint passed. These are software checks, not human approval.

Facts expire after 30 days or an earlier deadline. The [operator](catalogue-operator.md)
refreshes, reviews and republishes; downloading alone does not update Neon. Previous
snapshots/bundles remain for rollback. Photo rights and human/physical review remain open.
No held-out evaluation or final KPI result is claimed. Earlier live-agent failures remain
in the [historical 300-product evidence](../data/catalogue/student-room-2026-12-16/deployed-planning-smoke.json).
