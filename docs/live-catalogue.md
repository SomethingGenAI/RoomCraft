# Database catalogue integration

**16 December 2026:** [300 reviewed products](../data/catalogue/student-room-2026-12-16/README.md) are published in shared Neon: the original 80 renewed in English plus 220 additions. There are 277 IKEA / 23 JYSK products, 20 categories, 112 families and 55 exact variant groups. All 300 are eligible for self-transport at the recorded date; 249 are eligible for delivery to 80331. Source review is automated, not human or physical approval. No wardrobe is eligible yet. The 17 anchored storage products require a suitable confirmed wall; B's confirmation control remains pending.

The deployed app reads the expanded image-only bundle and its photos. All 300 image-plus-English-text vectors are also prepared; recipe v2 remains staged until its compatible reader deploys and Thanh reviews it. Photo rights remain unconfirmed under the existing password-protected classroom mode. [Evidence and suggested handoff](catalogue-expansion-handoff-2026-12-16.md) distinguish implemented data from remaining B/human work.

Historical integration record, **4 December 2026**: immutable catalogue/media/vector import, browsing/style
HTTP contracts and the database → Picks → Furnish application flow are implemented. Picks
uses exact colour IDs and Like/Pass replacement; Furnish connects intake, agent selection,
solving, independent verification, manual checks and the shopping list.
Boundary owners: Nam (A), Zishan/Ishani (B); Dennis reviews the existing UI integration.

The [latest service review](testing/round8-service-review-2026-12-04.md) adds a lazy
app-owned Gemini client, preserving cooldown across requests and closing at shutdown.
Request ledgers/deadlines remain separate; changing client configuration requires an API
restart. One common final request log records real calls, failures, code alternatives and
elapsed time. The checked cheaper shortcut handles one swap; compound/general edits use
the existing agent loop. All paths retain the current-source and independent release checks.

The source JSON remains reproducible import evidence. Runtime reads PostgreSQL, including
Neon; an empty/unavailable database has no fictional-product fallback. Image vectors are
cached by immutable bundle ID for the existing in-memory cosine ranking implementation.

## Import

For repeatable source updates, use the [catalogue operator workflow](catalogue-operator.md).
It exports the actual current DB head, stages saved evidence, records supplied review and
previews before explicit atomic publication. New/changed structure needs matching media
and Thanh's vector handoff; no source observation is renewed by installing the tooling.

Set DATABASE_URL (pooled) and DATABASE_URL_UNPOOLED (direct) only in ignored local environment
files. Inspect the actual development database before applying migrations.

```sh
uv run alembic -c api/alembic.ini upgrade head
uv run python -m roomcraft_api.catalogue_bundle \
  data/catalogue/expanded-beta-catalogue.json \
  --media data/catalogue/picks-media.json \
  --vectors data/catalogue/expanded-image-vectors-2026-11-30.json \
  --expected-current none --expected-bundle none
```

Use `none` only for the initial empty pointers. Updates require the exact current catalogue
and bundle IDs; repeating the identical import is idempotent. To roll back, import the old
source files against the actual current pointers. Old snapshots/bundles remain immutable.
Rollback never renews expired product evidence.

## HTTP boundary

- GET `/api/catalogue`: current eligible product facts, colour labels, exact variant choices,
  price-check dates, a validated `planning_snapshot` for clearance preview and permitted image
  URLs. Unknown photo permission yields an explicit status and no display URL. The complete
  snapshot is retained in the database.
- POST `/api/catalogue/recommendations`: style text, budget, current snapshot/revision and
  exact feedback/variant IDs. Backend computes the query embedding; clients cannot supply
  embedding vectors, product facts or a verification claim. Returned candidates still
  require independent plan verification.
- POST `/api/intake/messages`: validated wishes become a typed profile for the planning flow.
- POST `/api/plans`: the agent proposes selections/preferences; code grounds catalogue facts,
  solves and independently checks exact fit/access/budget before releasing a plan.
- POST `/api/plans/check`: checks exact manual selections and positions against fresh source
  facts without a model dependency. A rejected edit releases no verified plan.
- Shared HTTP types live in `schema/roomcraft_schema/catalogue_api.py`; frontend consumers
  use the generated schema/ts types. No independent room or plan model is introduced.

Picks sends the submitted Ideas style/wishes and budget, or browses real products when no
style is requested. Like/Pass is transient for the current room. A colour change replaces
the exact SKU, image, price and Like; it does not recolour a picture. Request cancellation
and matching catalogue/preference revisions prevent stale results overwriting choices.
Missing permission or failed images have a fallback; provider failure keeps the catalogue
available for browsing, without inventing a recommendation. Furnish carries current choices
and feedback into planning; drags, rotations, colour changes and pins use the manual-check path.
Selected/dragging furniture shows four local use/operating clearance strips, with catalogue-policy
fallback labelled and missing data unavailable. The shade is a drawing aid; only backend
verification establishes fit. The UI defaults to delivery in 80331. Beds keep both sides
accessible unless the user explicitly requests an approved alternative. For example,
“Put the bed against the right wall. Bed access: either.” lets the solver choose which
long side stays accessible. `left` and `right` rotate with the bed. `both` restores the
default. An explicit API destination profile takes precedence over chat.
Optional Feng Shui remains outside the active app.

## Current observation and bounded live evidence — 4 December

The imported catalogue contains **80 products and 21 variant groups**. The current 80331
delivery assessment finds **78 eligible**; this is a dated observation, not ongoing availability.
All **80 photo grants remain unconfirmed**, so photo display URLs are withheld. Automated
extraction and recorded source assertions do not supply human approval: completed human
source/use and physical review remain **0**.

A bounded real Gemini/Neon generation returned a plan passing exact fit/access/budget checks
in an authored **500 × 400 cm** room. A subsequent cheaper edit preserved the pinned item
but **failed the cheaper intention**; B owns that separate follow-up. Verification covers
the exact room, catalogue, selection, pins, access policy and budget, not whether the edit
fulfilled the requested intention. These smoke results establish no physical/UAT or KPI success.
Changed-head browser evidence publication and human review are handled separately.

All **80 image+text vectors** and the [development comparison](../data/catalogue/product-profile-dev-2026-12-03/README.md)
are implemented but unpromoted. Precision@5 is equal at **45.56%**; category recall is
**86.57% image-only → 88.43% image+text**, with provisional AI-authored labels. The live
image-only bundle remains unchanged; those scores do not establish human style quality.

## Actual import — 3 December

Nam requested Neon development first, then local PostgreSQL. Neon was inspected empty,
migrated and imported, then read back. The same bundle was imported locally afterward.
80 products, 80 media records, 80 image vectors, 21 variant groups. Current-date assessment
for 80331 finds 78 eligible products; two remain excluded. All photo rights remain unconfirmed.

Catalogue: `sha256:5e35a050a10b56fe895a2e3f89e4f97fc12bfbd0b4c15d5199318173a3f6c1ca`

Bundle: `sha256:6a7c0928c3ed88722f79958dded110901a36530bea596631d94cb41a44da1139`

A real GET /api/catalogue over the running FastAPI application read 78 records from Neon.
Database/HTTP regression cases use independent temporary test namespaces and fake embeddings;
they are not live model/UAT/KPI evidence. No connection strings or secrets are recorded here.

Human source/use review and image permission remain open. Nam authorized €5 total for the
enriched-embedding/dev/live-smoke pass; final held-out/baseline evaluation is excluded.

**GenAI acknowledgement:** Nam Tran operated Codex gpt-6.1-sol for implementation and these
notes. Database/HTTP tests and actual imports are recorded separately from human review.
