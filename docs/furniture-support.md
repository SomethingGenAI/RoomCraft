# Furniture support and future category coverage

Current as of **17 December 2026**. This guide covers furniture for bedrooms, study areas
and living/dining spaces within the existing **one-room** scope. The category ideas apply
to IKEA and other retailers; they are not approvals of particular products.

The engine checks rectangular floor envelopes, heights, directional use space, access,
supported wall anchoring and delivered cost. **Representable geometry is not the same as
a reviewed, usable catalogue product.** Unknown required dimensions or clearances block
eligibility. See the [detailed solver rules](../solver/README.md).

## What is available now

The [published catalogue](../data/catalogue/student-room-2026-12-17/README.md) contains
**390 source-reviewed products**, 21 categories and 139 named families. The 55 existing
variant groups are preserved. Source review is automated; human source/use and physical
validation remain pending. Self-transport has 390 eligible options with unconfirmed store
stock; delivery to 80331 has 300. These are dated catalogue counts, not proof of fit in a room.
The active UI defaults to delivery in 80331; this pass adds no frontend controls.

| Current category | Products |
| --- | ---: |
| Complete beds / desks / chairs | 24 / 27 / 70 |
| Coffee / side / open-storage tables | 29 / 32 / 2 |
| Sofas / armchairs / benches | 21 / 27 / 3 |
| Stools / poufs / footstools | 6 / 2 / 12 |
| Shoe racks / shoe-storage benches | 10 / 6 |
| Clothes rails / coat racks | 9 / 4 |
| Complete floor lamps / stationary trolleys | 20 / 2 |
| Chests / floor-standing shelves | 32 / 32 |
| Wardrobes | 20 |

The ordinary-wall backend policy is **implemented on this branch, not deployed yet**.
Nam assumes suitable fixing on supported walls and excludes small separately bought
screws/plugs from the budget. B no longer needs a permission/suitability confirmation
control; the older deployed planner may still ask until this policy merges/deploys.
Wall-relative placement, openings/obstacles, installed space, access/headroom and complete
product/required-part/delivery costs remain checked. [Implementation/handoff](catalogue-coverage-follow-up-2026-12-16.md).
The 20 wardrobes include 16 open PAX frame-and-rail configurations and four HAUGA/NORDKISA
units: three families/seven checked sizes. KLEPPSTAD and ALEX still have source/mechanical
gaps. Exact English names/photos, classroom photo policy and historical 80/300 snapshots
are preserved. No physical or human approval is claimed.

Required separately purchased bed components are included. A source-checked use configuration
can restrict a product to fixed, unstacked or otherwise explicitly bounded use; its
`configuration_note` records a material restriction or difference from the retailer image.
These recorded assertions are not human or physical validation, or a claim that every
variant in a category is supported. The 390-product expansion is published. Lamps include
full bulb packs and conservative complete envelopes; sockets, cable routes and light output remain outside
the model. Storage carts are stationary with brakes engaged. ALEX travel remains unresolved.

The [2 December source review](catalogue-source-gaps.md) records historical installed-gap,
door-sweep and fixing gaps. The later 390 snapshot resolves the reviewed configurations
listed here; other variants still need evidence. Temporary assembly space remains excluded
from permanent clearance. That historical review itself approved no new category.

Delivery mode uses a sourced tariff applicable to the selected basket and destination.
The expanded German tariff supports ordinary full-price products with reviewed reference
prices and complete package data; a Germany-wide tariff does not establish postcode stock.
Earlier exact-basket quotes cannot price an arbitrary combination. The temporary freshness
window is 30 days for price, destination stock and delivery evidence, preserving source
dates and any earlier explicit price expiry. Public rates remain indicative, not a booking.

Self-transport means shopping in-store and carrying the purchases yourself. Code checks
product prices and geometry with no retailer delivery fee; chosen-store stock remains
**unconfirmed**. Travel, vehicle hire and Click & Collect fees are outside that mode.
Changing the mode or store invalidates acceptance and requires rechecking.

The separate [demo](https://github.com/namtran3103/roomcraft-engineering-demo#supported-furniture)
uses the real engine and also retains an explicitly synthetic test mode. Its existing-furniture
form accepts one measured freestanding piece; the richer core wall-anchoring contract is
not exposed there. It is separate from B's production application.

## Implemented room and use rules

Measured rooms may be simple clockwise polygons, including triangles, trapezoids, T/U
shapes and concave diagonal outlines. Furniture remains rectangular in four facings.
Door/window offsets follow the physical wall length. Slopes and floor-standing anchors
on horizontal/vertical walls work inside mixed rooms; diagonal-wall slopes and anchors,
curved walls, holes and arbitrary furniture angles remain unsupported.

The beta requires a continuous 60 cm route and 200 cm standing headroom over required
walking/access envelopes. These are provisional application assumptions, not accessibility
or ergonomic certification. Fixed coffee/side tables may use one declared reachable side;
this does not impose a permanent full-front strip. Local clearances and access sides rotate
with the item and remain mandatory after solving or dragging.

Furnish now shows selected/dragging furniture's sourced directional clearance strips.
The shared `planning_snapshot` supplies initial catalogue geometry; a matching released plan
supplies its snapshot, with catalogue-policy fallback labelled and missing data unavailable.
The shade is use/operating space, not a fit or desk/chair ergonomic certificate. A bounded real
Gemini/Neon generation passed fit/access/budget in an authored 500 × 400 cm room; the subsequent
pinned cheaper edit preserved the pin but failed cheaper intent. See the [current live-flow
status](live-catalogue.md).

Optional Feng Shui remains outside the active app. The engine's separate
optional scoring library does not imply a production control or human style validation.

Optional `spatial-room-v2` adds confirmed furniture roles and explicit functional pairings
to the soft objective: bed/sofa wall support, desk/chair or table/seating proximity, and a
clear entrance preference. Missing or stale semantics remain unassessed. Entrance direction
is a 2D proxy, not actual visibility; lighting, mirror reflections and storage contents are
unassessed. These scores never replace fit, roof, access or budget verification.

### Reviewed motion plus human use

`motion_with_allowance` is implemented in catalogue intake. It adds an explicitly reviewed
mechanical extension upper bound to a category-matched fixed human-use allowance, using
exact unit conversion and outward whole-centimetre rounding. The result enters the existing
directional solver/checker contract; no model infers travel from a product name or image.

The preliminary ALEX 58 cm motion proposal is withheld after independent source review:
retention screws/stops do not establish runner stage count or maximum travel. Narrow and
wide ALEX records remain research-only until an exact specification or validated physical
measurement resolves that gap. The synthetic 58 + 60 = 118 cm case tests the generic
contract's arithmetic and enforcement; it is not verified ALEX source data.
Internally retained sliding panels may have explicitly reviewed zero *external* extension
when the complete closed envelope contains their motion. Missing or unknown motion never
becomes zero. Human allowance remains labelled assumed and requires its own policy review.

All other product, directional, installation, source, price and fulfilment gates still
apply. Four-facing wall/obstacle boundaries, operating and standing roof limits, a 60/59 cm
corridor boundary and changed-input rejection are exercised by synthetic regression tests.
Authored tests check anchored storage against valid ordinary wall sections, quantified
gaps and opening/obstacle exclusions without requiring permission fields. Physical use
remains unvalidated. The [five-piece API check](../data/catalogue/student-room-2026-12-17/mixed-room-smoke.json)
used the actual Neon bundle and no model calls; one cent less was rejected.

## Floor-standing category candidates

The rows describe source requirements for extending the current selections. Several simple
fixed categories above already have reviewed variants; that does not approve other variants.
The current catalogue includes stationary storage carts and complete floor lamps; further
configurations still require review. Category names alone cannot
establish clearance or installation rules.

| Category | What existing geometry can represent | What A must establish before offering a product |
| --- | --- | --- |
| Bedside, side and coffee tables | Complete floor envelope, height and approach space | Access sides; drawer/door travel if present. Objects on top and nesting tables are separate unsupported relationships. |
| Bookcases, cube shelving and shelving units (**Regale**) | Floor-standing envelope; sourced wall attachment side/gaps and valid ordinary wall spans where required | Exact upright/horizontal configuration, mandatory anchoring, shelf access and any doors, drawers or inserts. An open shelf is not automatically freestanding. |
| Wardrobes (**Schränke**), dressers and cabinets | Body, directional opening space and supported floor-standing anchoring; reviewed motion bounds plus a distinct human allowance | Bound the actual mechanism for the exact configuration; retain access, installed gaps/headroom and mounting requirements. ALEX travel remains unresolved; retained stops alone do not establish a hinge sweep or drawer limit. |
| Clothes rails, coat stands and shoe racks | Reviewed complete floor envelope and required access | Space for intended hanging/stored contents, access and any fixing requirement; the bare frame may not describe the occupied envelope. |
| Fixed sofas, armchairs and benches | A conservative rectangular envelope, height and approach space | Source dimensions and reviewed sitting/access allowances. Reclining, unfolding and chair/table pairing are not implied. |
| Stools and fixed ottomans | Fixed footprint, height and approach | Access/pull-out use; any lid, storage or transformation requires its own evidence and supported model. |
| Fixed dining and work tables | One floor-standing table and independently checked chairs | Complete table dimensions and access. Leg/knee clearance and chair tuck-under compatibility are not checked by placing their rectangles. |
| Floor lamps | A conservative floor envelope containing the complete base, shade and overhang at supported height; required purchased parts in an assembly | Exact configuration/adjustment bounds and required bulbs/components. Base or shade diameter alone is not the full envelope. Socket reach, cable routing, light output and electrical safety are not modelled; geometric fit cannot establish a usable lighting arrangement. |
| Freestanding mirrors | Full frame/base/leaning envelope and height | Actual installation classification, access and any required fixing. No mirror-specific stability or reflection check exists. |
| Plant stands and planters | A complete supplied envelope for a fixed floor object | Plant/foliage envelope where relevant, access and stability requirements. Growth, watering, sunlight and load capacity are not evaluated. |
| Laundry baskets, bins and small storage boxes | Complete floor envelope and access | Lid/removal space and where the item stays during use. Do not invent lid travel or put it under another item without a supported relationship. |
| Trolleys and freestanding room dividers | A fixed parked/unfolded configuration | Parked envelope, operating/access space and installation. Rolling routes, folding sequences and tip stability are not verified. |

Round or irregular pieces can only be treated conservatively using an evidenced enclosing
rectangle. The engine does not exploit curved outlines, undercuts or space beneath an
overhang. A category-specific use allowance needs a reviewed rule; the existing bed/chair
heuristics must not be copied to unrelated categories.

## Missing rules: future A handoff

The following possible future flows are **outside the 390-product goal** and have
**not** been implemented. They need a concrete intended use, evidence and additional
modelling or a narrower explicit claim. Adding a catalogue category string does not enable them.

| Category or relationship | Missing representation or checks |
| --- | --- |
| Desk/bedside lamps and other objects on furniture | Supporting surface, height above the floor, containment, shared occupancy and stability/load requirements. Current items occupy floor envelopes; ordinary footprint overlap is rejected. |
| Wall shelves (**Wandregale**), wall cabinets and wall mirrors | Elevated mounting, wall-plane occupation, attachment/support requirements and clearance above/below. Current anchoring covers floor-standing objects only. |
| Ceiling/pendant and wall lights | Mounting position, suspended volume, head clearance and applicable installation requirements. |
| Rugs | Floor coverings that may overlap furniture, distinct from solid obstacles or keep-free zones; door movement and any user-selected edge/access rules. |
| Curtains and blinds | Window attachment, projection/drop and operating envelope, with window/radiator conflicts. |
| Sofa beds, recliners, folding/extendable furniture | Explicit configurations, movement envelopes and verification of every required use state. A checked closed/parked state is not proof that an item can open or transform. |
| Loft/bunk beds, nested or stacked furniture | Vertical layers, shared footprints, support relationships and applicable ladder/occupant headroom. The present bed envelope blocks the floor underneath it. |
| Plug-in lighting and powered furniture | Socket locations, usable cable length and routed cable paths. Existing walkway checks concern furniture/obstacles, not trailing cables. |
| Desk/dining chair pairing | V2 can softly prefer an explicitly paired chair at its desk. It does not model chair movement under a table, leg/knee space or occupied-use compatibility; independently valid floor rectangles remain disjoint. |

Missing safety or physical requirements cannot be solved by language-model judgment.
Any future geometry, state or budget decision stays in code and its independent checker.

## Suggested order for A

The earlier independent 20-selection goal remains completed. The 390-product catalogue is
published; the existing database → Picks → Furnish flow consumes its compatible image-only
bundle. Ordinary-wall backend deployment remains pending. Human source/use and physical review,
edit-intent corrections and final evaluation remain open. Expanded room shapes, additional
fulfilment choices and optional spatial scoring exist in the engine/separate demo; they do
not imply corresponding controls in the active UI.

1. Maintain the integrated sources and investigate further storage configurations, using
   the motion contract only when actual maximum travel is established.
   Do not omit mandatory fixing or invent an adjustable maximum to admit a product.
2. Revalidate both fulfilment modes, source/price freshness, image vectors and exact
   released-plan identities. Expand independent boundary cases when a new hard rule is needed.
3. Agree the desired lighting claim and supported furniture relationships before designing
   electrical, elevated, layered or transforming-item rules. Rugs and tabletop accessories
   need their own placement representation; they are not ordinary solid floor furniture.

| Owner | Follow-up |
| --- | --- |
| A with coding agents | Maintain catalogue integration, exact calculations, historical-hash compatibility, schema exports, solver/checker tests and the separate local demo. Keep incomplete products withheld and document missing representations. This work proceeds independently of B. |
| A with humans | Supply measured real rooms and human source/use review; review provisional access assumptions, physically validate representative arrangements and run real-user evaluation. Wall-suitability confirmation is outside the agreed planning scope. Agents cannot manufacture human evidence. |
| B application, with A boundary review | Maintain the connected application intake/agent/UI and mandatory re-solve/recheck after edits; correct the failed cheaper-edit intention despite pin preservation. The active UI fixes delivery at 80331 with catalogue-default bed access; other mode/store and role/relationship controls need a separate decision. Nam/Luis (A) and Ishani (B) review the shared boundary; no B sign-off is claimed. |

Related existing work: [ROO-18 catalogue/clearance policy](https://linear.app/roomcraft/issue/ROO-18)
and [ROO-34 catalogue expansion](https://linear.app/roomcraft/issue/ROO-34). Detailed product
requirements remain in [catalogue documentation](../data/catalogue/README.md).
