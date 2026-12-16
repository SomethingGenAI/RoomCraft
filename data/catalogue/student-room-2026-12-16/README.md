# Reviewed room catalogue — 16 December 2026

**300 source-reviewed products: the original 80 renewed in English, plus 220 additions.** There are 277 IKEA and 23 JYSK products, 20 categories and 112 families. The catalogue includes 27 desks, 24 complete beds, 16 chests and one shelf. 55 reviewed variant groups provide exact SKU/photo choices.

An AI checked exact retailer articles, assembled measurements, complete purchases and relevant assembly/use manuals. Human source review and physical room/furniture checks remain pending. Catalogue eligibility does not mean that a product fits a particular room.

- Self-transport: 300 eligible at the recorded date. Listed product budget and geometry can be checked; chosen-store stock is unconfirmed. Personal travel/van costs are outside the furniture budget.
- Delivery to 80331: 249 eligible. The remaining products have missing delivery evidence or unavailable postcode stock. Standard IKEA room delivery uses the existing regular-price tariff; no cheapest-service or booking claim.
- This snapshot excludes wardrobes with installation/movement or fixing-purchase gaps, including the two HAUGA articles under Nam’s earlier decision. Three adjustable IKEA PS lamps and two-object sets were also excluded. The current backend requires wall confirmation for the 17 anchored storage products. The later [follow-up goal](../../../docs/catalogue-coverage-follow-up-2026-12-16.md) will assume suitable fixing and exclude small wall-fixing costs, so B no longer needs to build that control. The policy change and HAUGA reassessment are not yet implemented.

Files: [catalogue](catalogue.json), [English media and exact variants](media.json), [image vectors](image-vectors.json), [image-plus-text vectors](profile-vectors.json), [counts and dated assessment](review.json). Source URLs, dates, quotes and hashes are inside catalogue/media records. Captured PDFs/images remain in the operator’s ignored cache. [Regular-price receipts](native-price-receipts.json) and [delivery source](delivery-source.json) retain sanitized supporting evidence. Historical 80-product files remain unchanged for reproducibility.

The live-compatible bundle uses image-only vectors. Image plus sourced English name/category/colour/material/description is prepared in recipe v2; activate it after the compatible API reader deploys and Thanh reviews the handoff. Both recipes use Gemini Embedding 2, revision 2, 768 dimensions. The existing cosine ranking supports either recipe and rejects mixed inputs.

The [registered development comparison](dev-summary.json) uses 18 provisional AI-authored queries: precision@5 is 64.71% image-only and 68.24% image+text; category recall is 92.86% and 100%. The missing-wardrobe query is unscorable. These are source-label development results, not human style ratings or final KPIs. No held-out evaluation was run.

Import the compatible bundle using the existing operator after previewing the actual database heads:

~~~sh
uv run python -m roomcraft_api.catalogue_bundle data/catalogue/student-room-2026-12-16/catalogue.json --media data/catalogue/student-room-2026-12-16/media.json --vectors data/catalogue/student-room-2026-12-16/image-vectors.json --expected-current ACTUAL_CATALOGUE_ID --expected-bundle ACTUAL_BUNDLE_ID
~~~

Configure database credentials in ignored environment files. Keep the old bundle for rollback. Price, stock and tariff observations use the existing 30-day policy; earlier explicit expiry still applies. Renew facts through the [catalogue operator](../../../docs/catalogue-operator.md), then review and publish; installing a script does not renew evidence. Photo rights remain unconfirmed. The authorized classroom demo uses its existing shared-password mode; this is not a photo licence.

[Publication](publication.json), [local rehearsal](local-postgres-rehearsal.json), [deployed catalogue/feedback](deployed-catalogue-smoke.json), [solver/checker](functional-smoke.json) and [live-agent outcomes](deployed-planning-smoke.json) retain the final checks. The compact live plan verified; the unconstrained normal request did not. [Suggested handoff](../../../docs/catalogue-expansion-handoff-2026-12-16.md) explains the current state, planned wall-policy simplification and image-plus-text activation.
