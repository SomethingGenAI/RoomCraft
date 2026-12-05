# Database catalogue integration

Implemented so far: immutable catalogue/media/vector import and read-only browsing/style
HTTP contracts. Picks uses those APIs, with exact colour IDs and Like/Pass replacement.
Furnish wiring, live style calls and product-profile embeddings are in progress.
Boundary owners: Nam (A), Zishan/Ishani (B); Dennis reviews the existing UI integration.

The source JSON remains reproducible import evidence. Runtime reads PostgreSQL, including
Neon; an empty/unavailable database has no fictional-product fallback. Image vectors are
cached by immutable bundle ID for the existing in-memory cosine ranking implementation.

## Import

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
  price-check dates and permitted image URLs. Unknown photo permission yields an explicit
  status and no display URL. The complete snapshot is retained in the database.
- POST `/api/catalogue/recommendations`: style text, budget, current snapshot/revision and
  exact feedback/variant IDs. Backend computes the query embedding; clients cannot supply
  embedding vectors, product facts or a verification claim. Returned candidates still
  require independent plan verification.
- Shared HTTP types live in `schema/roomcraft_schema/catalogue_api.py`; frontend consumers
  use the generated schema/ts types. No independent room or plan model is introduced.

Picks sends the submitted Ideas style/wishes and budget, or browses real products when no
style is requested. Like/Pass is transient for the current room. A colour change replaces
the exact SKU, image, price and Like; it does not recolour a picture. Request cancellation
and matching catalogue/preference revisions prevent stale results overwriting choices.
Missing permission or failed images have a fallback; provider failure keeps the catalogue
available for browsing, without inventing a recommendation. Furnish is not connected yet.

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
