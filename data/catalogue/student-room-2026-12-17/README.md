# Room catalogue — 17 December 2026

**390 products are published in Neon: the previous 300, unchanged, plus 90 additions.**
All 390 have English display text, exact product/colour photos and image-only embeddings.
There are 360 IKEA and 30 JYSK products.

| Category | Before | Now | Target |
| --- | ---: | ---: | ---: |
| Wardrobes | 0 | 20 | 20 |
| Shelves/bookcases | 1 | 32 | 32 |
| Drawer chests/cabinets | 16 | 32 | 32 |
| Complete floor lamps | 15 | 20 | 20 |
| Clothes/coat/shoe storage and stationary trolleys | 13 | 31 | 31 |

The wardrobes include 16 open PAX frame-and-rail configurations, two HAUGA sliding-door
wardrobes and two NORDKISA units. Sizes, colours and complete purchase prices differ.
Across the catalogue there are **139 named product families** and **198 different complete
sizes within categories**, as used by the checks with conservative outward rounding.
Colour-only variants are separate products but do not count as new sizes. The wardrobes
come from three families and cover seven checked sizes. [Breakdown](review.json).
The previous beds, desks, chairs and other products remain available. No blocked research
candidate is counted. Three provisional glass-top chests were replaced with standalone
chests because their mounting clips left the installed envelope uncertain.

## What works now

- **Self-transport:** 390 eligible products. Product cost and layout can be checked; stock
  at the chosen IKEA/JYSK store is unconfirmed. Travel/van costs remain outside the budget.
- **Delivery to 80331:**300 eligible products. The other 90 have stock/delivery evidence
  gaps. The existing IKEA regular-price delivery tariff remains enforced.
- The deployed catalogue endpoint reads the new snapshot and returns English product
  details and photo URLs. The classroom app's existing photo-access policy is unchanged.

**The wall-policy code is implemented on this branch and still needs to merge/deploy.**
It assumes suitable fixing on ordinary supported walls, so B does not need to add a wall
permission/suitability control. Small separately bought screws/plugs are outside the
budget. Wall placement, doors/windows, obstacles, installed dimensions, opening/access
space, headroom and budget remain checked. The older deployed planner may still request
confirmation until the backend change deploys. Do not fabricate confirmation in the UI.
No frontend files, controls or design were changed.

## Embeddings: before and now

Live retrieval compared user requests with **300 image-only vectors before; 390 now**.
A vector is the numeric representation used to find similar products. It does not decide fit.

A separate **390 image-plus-text set is also stored in Neon but inactive**. The earlier
prepared set had 300. Its text includes sourced English name, category, colour, configuration
and available material/description details. This can help a request such as “white storage”
match both the appearance and what the item is. We have not measured a new quality improvement
on these 390 products. Thanh decides promotion after the compatible reader deploys and review.
The two recipes remain separate; all 300 unchanged vectors were reused in each.

## Evidence and practical limits

[Publication/readback](publication.json), [local import/rollback](local-postgres-rehearsal.json),
[counts and eligibility](review.json), [source/manual review](source-review.json) and
[native regular-price receipts](native-price-receipts.json) retain the checks.
[Catalogue](catalogue.json), [English media](media.json), [image vectors](image-vectors.json)
and [prepared image-plus-text vectors](profile-vectors.json) are the reproducible inputs.

Ninety authored development cases tested each new real product through selection → solve
→ independent verification. The [five-piece room](mixed-room-smoke.json) also passed the
local HTTP manual-check endpoint using the actual Neon bundle, without model calls; one
cent less was rejected. These are software checks in a supplied room, not physical
measurements or final KPI results. Source/manual review is automated; human review remains
pending. Some lamp dimensions use explicitly documented conservative envelopes rather than
measured assembled dimensions. This may reject a layout that would fit physically.

Complete required purchases are included. For example, VIDJA needs six bulbs: three full
two-bulb packs at €2.99 cost €8.97, plus the €29.99 fixture, giving €38.96 before delivery.
The cumulative API ledger is €2.119690628 of the €10 allowance, including earlier charges
and reservations. Image-use rights remain unconfirmed under the existing classroom-demo
decision. No physical, human or held-out evaluation is claimed.

Use the existing [catalogue operator](../../../docs/catalogue-operator.md) for renewal and
atomic publication. The [previous 300-product snapshot](../student-room-2026-12-16/README.md)
and database bundles are retained for rollback.

Final full checks: **4,393 Python/PostgreSQL tests passed with no skips; 338 web tests passed**, plus build, lint, Ruff/format, settings JSON and whitespace. These checks do not establish human or physical validation.
