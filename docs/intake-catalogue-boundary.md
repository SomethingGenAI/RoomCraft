# Intake/catalogue boundary follow-up

**17 December — category support:** the shared vocabulary additionally accepts
chest_of_drawers, cabinet, side_table, coffee_table, armchair and clothes_rail. Each maps to
its exact catalogue category. A category is usable only when current eligible products
exist; a required unavailable category still needs a user decision. The companion data PR
records the expanded catalogue. Owners: Nam (A), Zishan/Ishani (B); review remains pending.

The examples below describe the earlier 80-product catalogue and boundary work.

This backend/schema slice builds on Zishan’s PR #32. Nam implemented the boundary fixes
with AI assistance; Zishan’s agent/intake work and authors remain in the ancestry. B owns
frontend wiring. No existing page, prompt or styling was edited.

IntakeRequest and IntakeResponse now live in schema/roomcraft_schema/intake.py and are
exported as generated JSON/TypeScript contracts. Existing API imports still refer to those
same classes. The Ideas labels and endpoint payload stay compatible; no budget or measured
geometry field was added to the model request. The private WishExtraction response remains
in the API. Boundary reviewers: Nam/Luis (A), Zishan/Ishani (B); human review is pending.

The current Ideas IDs `shelf` and `lamp` are accepted as request-only aliases for
`shelving` and `lighting`. Existing canonical IDs and display labels still work; unknown
IDs and more than seven selections fail before a model call. Generated request types
include both aliases, while responses and model extraction retain canonical IDs. B maps
response `shelving` back to Ideas `shelf`, and `lighting` to `lamp`, when updating controls;
all other IDs stay unchanged. This does not make unsupported shelving eligible or turn a
wardrobe into a rail. Dennis/Zishan (B) review this R1 boundary with Nam (A); UI wiring
remains separate.

An explicit wardrobe requirement maps only to wardrobe. A clothes rail can be offered in
catalogue.alternative_categories, but does not satisfy that requirement without a user choice.
Shelving maps to shelf; Lighting currently offers floor_lamp. Unsupported must-haves remain
in TurnState and reject a partial proposal with unsupported_must_have. Model-extracted
owned categories do not prove an owned piece exists. The caller may supply an explicit
owned_item_categories mapping only for measured retained item IDs; replaced/missing IDs fail.
The shared owned-item shape has no category field: the caller supplies user-confirmed
metadata, never an inferred label. The [recovery handoff](owned-pin-recovery.md) explains
structured stale-mapping errors and the user decision needed for pin/Pass conflicts.

Example: a desk and wardrobe request against the existing 80-product catalogue yields desk
candidates, unsupported wardrobe, and a clothes_rail alternative. The agent cannot finish
that plan by silently omitting the wardrobe. B can ask whether the user wants the alternative;
until the user changes the requirement, it remains unmet.

All observed dislike mappings currently refer to sourced tags. Cosy/Scandinavian style labels
remain query/ranking input. Incomplete component material data cannot certify a universal
material-free exclusion. The later adapter supplies the live catalogue capabilities, instead
of treating a copied list as current stock/eligibility. No new wardrobe/shelf is approved here.

The agent still proposes selections/preferences only. Code must resolve complete purchase
and delivery facts, solve and independently verify each exact candidate before showing it as
verified. ROO-101/102/103 photo/visible/live criteria remain open. B retains cards, complete
Like/Pass/variant state across navigation and Furnish wiring. See the later integration handoff
for the actual adapter; this slice alone does not connect the live application.

Independent review also found and fixed an upstream contradiction: if extraction reports
both a must-have and unmeasured ownership of that category, the must-have remains. A previous
search hit is rechecked against current Pass and sourced-attribute exclusions at proposal
acceptance. Invalid search context returns a structured rejection. These checks do not remove
a protected piece to resolve a conflict; the request stays unresolved.

## Historical 16 December category snapshot

The following dated note preceded the 390-product publication; it is not current stock.

**16 December:** the shared category vocabulary now additionally accepts chest_of_drawers, cabinet, side_table, coffee_table, armchair and clothes_rail, using existing exact category mappings. This does not add UI choices or make an empty category usable. Current data supplies no wardrobe/cabinet; required unavailable furniture remains a user-action result. Owners: Nam (A), Zishan/Ishani (B); no B sign-off is claimed.
