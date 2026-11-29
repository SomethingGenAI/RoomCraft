# Furniture support and future category coverage

Current as of **29 November 2026**. This guide covers furniture for bedrooms, study areas
and living/dining spaces within the existing **one-room** scope. The category ideas apply
to IKEA and other retailers; they are not approvals of particular products.

The engine checks rectangular floor envelopes, heights, directional use space, access,
supported wall anchoring and delivered cost. **Representable geometry is not the same as
a reviewed, usable catalogue product.** Unknown required dimensions or clearances block
eligibility. See the [detailed solver rules](../solver/README.md#trusted-input-and-policy).

## What is available now

The [reviewed beta catalogue](../data/catalogue/alternatives-beta.md) contains **20 selections**:
six complete beds, six desks and eight chairs. Required bed components are included.
Its exact delivery quotes cover only certain baskets; a new item needs an applicable quote.
The temporary demo freshness window is 30 days for price, stock and delivery, preserving
actual source dates and any earlier explicit price expiry.

The separate [demo](https://github.com/namtran3103/roomcraft-engineering-demo#supported-furniture)
offers those three real categories and a synthetic wardrobe in its default test mode.
Its existing-furniture form accepts one measured freestanding piece; the richer core
wall-anchoring contract is not exposed there. No categories below were added to the
catalogue or demo by this documentation update.

## Floor-standing category candidates

All rows below are **future catalogue work**, with no reviewed real selection in the beta.
Existing geometry may cover a fixed configuration once its complete requirements are
sourced and reviewed. Category names alone cannot establish clearance or installation rules.

| Category | What existing geometry can represent | What A must establish before offering a product |
| --- | --- | --- |
| Bedside, side and coffee tables | Complete floor envelope, height and approach space | Access sides; drawer/door travel if present. Objects on top and nesting tables are separate unsupported relationships. |
| Bookcases, cube shelving and shelving units (**Regale**) | Floor-standing envelope; sourced wall attachment side/gaps and confirmed wall spans where required | Exact upright/horizontal configuration, mandatory anchoring, shelf access and any doors, drawers or inserts. An open shelf is not automatically freestanding. |
| Wardrobes (**Schränke**), dressers and cabinets | Body, directional opening space and supported floor-standing anchoring | Exact door/drawer travel, required access, installed gaps/headroom and mounting requirements. The proposed generic storage allowances are not accepted policy. |
| Clothes rails, coat stands and shoe racks | Reviewed complete floor envelope and required access | Space for intended hanging/stored contents, access and any fixing requirement; the bare frame may not describe the occupied envelope. |
| Fixed sofas, armchairs and benches | A conservative rectangular envelope, height and approach space | Source dimensions and reviewed sitting/access allowances. Reclining, unfolding and chair/table pairing are not implied. |
| Stools and fixed ottomans | Fixed footprint, height and approach | Access/pull-out use; any lid, storage or transformation requires its own evidence and supported model. |
| Fixed dining and work tables | One floor-standing table and independently checked chairs | Complete table dimensions and access. Leg/knee clearance and chair tuck-under compatibility are not checked by placing their rectangles. |
| Floor lamps | A conservative envelope containing the base, shade and overhang at full height | Exact configuration and adjustment envelope. Socket reach, cable routing, light output and electrical safety are not modelled; geometric fit cannot establish a usable lighting arrangement. |
| Freestanding mirrors | Full frame/base/leaning envelope and height | Actual installation classification, access and any required fixing. No mirror-specific stability or reflection check exists. |
| Plant stands and planters | A complete supplied envelope for a fixed floor object | Plant/foliage envelope where relevant, access and stability requirements. Growth, watering, sunlight and load capacity are not evaluated. |
| Laundry baskets, bins and small storage boxes | Complete floor envelope and access | Lid/removal space and where the item stays during use. Do not invent lid travel or put it under another item without a supported relationship. |
| Trolleys and freestanding room dividers | A fixed parked/unfolded configuration | Parked envelope, operating/access space and installation. Rolling routes, folding sequences and tip stability are not verified. |

Round or irregular pieces can only be treated conservatively using an evidenced enclosing
rectangle. The engine does not exploit curved outlines, undercuts or space beneath an
overhang. A category-specific use allowance needs a reviewed rule; the existing bed/chair
heuristics must not be copied to unrelated categories.

## Missing rules: future A handoff

**Deferred by Nam on 29 November; no implementation requested in this update.** These
cases need additional modelling or a narrower explicit claim before becoming supported
product flows. They are not enabled by adding a catalogue category string.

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
| Desk/dining chair pairing | Chair movement under a table, leg/knee space and occupied-use compatibility. Individually valid rectangles do not establish a usable pair. |

Missing safety or physical requirements cannot be solved by language-model judgment.
Any future geometry, state or budget decision stays in code and its independent checker.

## Suggested order for A

This is a handoff recommendation, not a new implementation milestone or a change to the
completed independent-A goal. The current accepted scope remains the reviewed 20 selections.

1. Review simple fixed bedside/side tables, then floor-standing shelving/storage with
   complete operating and anchoring evidence. These expand everyday room utility while
   reusing the existing geometry. Do not omit a fixing requirement to admit a product.
2. Extend the reviewed catalogue to fixed seating, tables and other floor objects, with
   category-appropriate access evidence and exact-basket delivery coverage.
3. Agree the desired lighting claim and supported furniture relationships before designing
   electrical, elevated, layered or transforming-item rules. Rugs and tabletop accessories
   need their own placement representation; they are not ordinary solid floor furniture.

| Owner | Follow-up |
| --- | --- |
| A with coding agents | Research exact variants/manuals, retain evidence gaps, prepare records and applicable quotes, propose narrowly scoped schema/rule changes, then add solver and independent-checker boundary cases when implementation is authorized. |
| A with humans | Review use/clearance assumptions and installation constraints; supply confirmations where required and physically validate representative arrangements. Approve the intended claim for special categories. |
| A + B | Nam/Luis (A) and Ishani (B) review changes to intake, schema and editing together. B must collect new inputs and display only results verified for the exact supported configuration. |

Related existing work: [ROO-18 catalogue/clearance policy](https://linear.app/roomcraft/issue/ROO-18)
and [ROO-34 catalogue expansion](https://linear.app/roomcraft/issue/ROO-34). Detailed product
requirements remain in [catalogue documentation](../data/catalogue/README.md).
