# Catalogue expansion: result and handoff

**Ready: 300 source-reviewed products are in shared Neon.** The original 80 were renewed in English, and 220 were added across existing and additional categories. There are 277 IKEA and 23 JYSK products, 20 categories, 112 families and 55 exact variant groups. [Product list, counts and sources](../data/catalogue/student-room-2026-12-16/README.md).

“Source-reviewed” means AI-assisted checks of exact articles, measurements, parts and manuals. It does not mean a human approved the source or tested physical furniture. Nam approved expanding beyond the proposal's 80–120 range for development testing; no KPI claim is added.

| Result | Current state |
| --- | --- |
| Prepared and source-reviewed final selections | 300; incomplete research candidates do not count |
| Eligible for self-transport | 300 at the recorded date; selected-store stock unconfirmed |
| Eligible for delivery to 80331 | 249; unknown delivery or unavailable stock excludes the rest |
| Published catalogue, media and image vectors | 300 each, atomically imported and read back from Neon |
| Image-plus-text vectors | 300 generated and staged; compatible reader deployment and Thanh review pending |
| Storage | 16 chests and one shelf, requiring a confirmed suitable fixing wall |
| Wardrobes | 0; installation/movement/purchase evidence remains incomplete |

Both HAUGA wardrobes stay excluded at Nam's request: their pages and manuals disagree about supplied screws/plugs. KLEPPSTAD lacks bounded installed/operating geometry. ALEX and other moving furniture remain research-only where travel is unknown. Core alternatives filled the total; the original storage distribution was not achieved. [Support and limits](furniture-support.md).

## One flow

A user describes a light Scandinavian room. The existing Gemini query embedding retrieves real catalogue products; Like/Pass feedback changes the next suggestions. Every colour choice has its own product ID, source photo, price and geometry. Furnish sends the selection through the existing agent/solver flow. Code checks current source eligibility, placement, access and the complete budget before releasing a plan. A failed check returns no verified plan.

The deployed app reads the expanded image-only bundle. English names and exact photos are available through the existing classroom mode; photo rights remain unconfirmed. This pass changes no frontend source or design.

The enriched recipe embeds each image with sourced name, category, colour, configuration, attributes and available material/description text. Existing cosine search supports both recipes; they must not be mixed. The registered 18 provisional development queries favour image+text: precision@5 **64.71% → 68.24%**, category recall **92.86% → 100%**. The wardrobe query cannot be scored without products. These AI labels are not human style ratings. Suggested next step: Thanh reviews the evidence, then activate the enriched bundle after its reader deploys. He retains technical lead and may change or replace it.

## What B needs for anchored furniture

Suggested review/takeover: Ishani (ani-ib), Dennis (Dennis8644) and Zishan (zishanchen), according to your existing roles. This is a handoff suggestion, not a new assignment. Nam owns the backend/data change; B owns the confirmation control in the existing UI.

For an anchored chest or shelf, ask which wall can safely hold it and whether the user may fix it there. Send permission for that exact SKU in the existing room contract:

~~~json
{
  "wall_anchor_permissions": [{
    "id": "shelf_wall",
    "wall": 0,
    "offset_cm": 0,
    "width_cm": 300,
    "product_id": "ikea_40503546",
    "permission_confirmed": true,
    "suitability_confirmed": true
  }]
}
~~~

This example belongs to the authored 300 × 300 cm smoke room. Wall 0 runs from the first outline point to the second; offset and width describe the usable wall span. Values must come from the actual room and user confirmation. Do not set the booleans automatically. The product's existing planning_snapshot.wall_anchoring identifies its fixing requirement.

Without permission, the checker rejects the plan with ANCHOR_WALL_UNAVAILABLE. Where MISSING_ANCHOR_PERMISSION is reported, code explains: “Confirm a suitable fixing wall and permission for this item.” Changing a wall or permission requires a new check.

Suggested checks for B:

1. Browse an English product and switch a compatible colour. Confirm ID, photo and price change together; retain the existing unavailable-photo fallback.
2. Select the shelf in the authored smoke room without permission: no verified plan. Add the confirmed suitable wall: placement can verify.
3. Change/remove permission and recheck. Earlier verification must not remain current.

No eligible wardrobe is provided yet, so the control initially enables the 17 storage products. Humans judge wall suitability and supply physical measurements, source-policy agreement, image rights and user testing.

## Evidence and practical limits

- [Neon publication](../data/catalogue/student-room-2026-12-16/publication.json): both expected heads checked; 300 records/media/vectors read back. [Local PostgreSQL rehearsal](../data/catalogue/student-room-2026-12-16/local-postgres-rehearsal.json): both recipes, rollback and wrong-head rejection. Shared Neon was not used for rollback experiments.
- [Deployed catalogue/Like-Pass](../data/catalogue/student-room-2026-12-16/deployed-catalogue-smoke.json): 249 delivery / 300 self-transport options/photos; eight sampled photos loaded and the passed item was replaced.
- [Exact solver/checker smoke](../data/catalogue/student-room-2026-12-16/functional-smoke.json): bed/desk/chair plans in authored 500 × 400 and 300 × 330 cm rooms, verified cheaper substitutions and denied missing wall permission. Products were selected deterministically.
- [Live agent smoke](../data/catalogue/student-room-2026-12-16/deployed-planning-smoke.json): compact request verified in about 17 seconds. An earlier unconstrained normal request returned “Selection conflicts with trusted requirements” and no plan. Retained for B/agent investigation; one success is not reliability evidence.
- [Development comparison](../data/catalogue/student-room-2026-12-16/dev-summary.json): recipe-specific vectors, raw runs and provisional labels. No held-out evaluation or final K1–K6 result.

Observations expire under the existing 30-day policy or earlier explicit deadlines. Renew through the [collector/operator](catalogue-operator.md), review changed facts and publish against actual database heads. Successful downloads do not guarantee future access or permission. Credentials and raw cached images/PDFs remain outside Git.

Review requested from Thanh (SaiThanhma) and Luis (LuisL02). Nam (namtran3103) requested a read-through role too; GitHub cannot request author self-review. Human/team approval remains pending.
