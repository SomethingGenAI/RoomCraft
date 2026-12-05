# Catalogue validation and local storage

The library validates source evidence, complete purchase recipes, directional clearances,
review assertions, freshness and destination-specific delivery. It stores immutable catalogue
snapshots in PostgreSQL and recompiles eligibility at request time. It adds no public
approval/import endpoint. Operator acquisition and offline refresh produce new unapproved
candidates for review. Image retrieval and verified cheaper alternatives are implemented.

The [80-selection catalogue](expanded-beta.md) is the current engineering snapshot. All 80
support self-transport planning with unconfirmed store stock; 78 passed automated validation
of dated home-delivery observations at 80331. [Portable real vectors](expanded-image-vectors-2026-11-30.json) bind the
actual Gemini/CLIP outputs to exact source images and model spaces. The [review](expanded-beta-review-2026-11-30.json) records source/use limitations.

The historical [minimal three-selection input](minimal-beta.md) is also included. Its original facts
and approvals are retained from engineering commit `4f4fa68`; this split performs no new
retailer review or approval. Other historical snapshots and research are indexed in
[ARTIFACTS.md](ARTIFACTS.md). The original detailed README is retained unchanged in
[HISTORY.md](HISTORY.md); older README section references refer to that historical document.

See [retrieval and vector validation](embeddings.md) and [supported furniture](../../docs/furniture-support.md).


The [Picks/RAG handoff](../../docs/picks-rag-handoff.md) explains the exact-variant
[media manifest](picks-media.json), [rights/source review](picks-media-review.md), proposed
[historical theme gap analysis](picks-theme-coverage.md) and real-vector headless checks.
Unused proposed theme types/hints/tooling are parked on PR28 rather than loaded by the
application. Current style retrieval uses source attributes and compatible actual vectors.
These records do not renew catalogue observations or approve image reuse. Full B integration remains open.

## Trust and eligibility

`roomcraft_api.catalogue.validate_catalogue` takes a `CatalogueFile`, explicit aware `as_of`,
postcode and optional reviewed bed-access/fulfilment choices. The caller is trusted backend
code. Missing required facts, stale observations, wrong destination, changed review hashes,
incomplete components, unknown mechanical travel or unsupported wall installation block
solver eligibility. Successful parsing/import does not approve a research record.

Assembled dimensions are distinct from packaging. Length conversion is exact and conservative;
prices become integer EUR cents. Human-use allowances stay marked assumed and category/policy
bound. Zero mechanical motion needs positive source support; a heuristic cannot replace
unknown moving geometry. Complete recipes retain required SKUs, quantities and source dates.

`roomcraft_api.catalogue_quotes.resolve_delivery` chooses a validated complete-basket option.
Changed selections need new resolution and engine verification. Delivery and explicit
self-transport remain separate modes; self-transport establishes neither store stock nor
personal transport cost. Models cannot supply approval assertions or raise the budget.

## PostgreSQL

For the current application, import the complete **80-product catalogue/media/vector
bundle** using the [application database runbook](../../docs/live-catalogue.md). A
catalogue-only import does not populate the application retrieval bundle.

The commands below are the historical three-product **isolated store smoke test**,
for an empty disposable development database. Use the existing application database
settings only after selecting that isolated target, then apply the catalogue migration:

```bash
(cd api && uv run alembic upgrade head)
uv run python -m roomcraft_api.catalogue_store current
uv run python -m roomcraft_api.catalogue_store import data/catalogue/minimal-beta-catalogue.json --expected-current none
uv run python -m roomcraft_api.catalogue_store assess --postal-code 80331
```

`none` is valid only for the initial import into that empty target. Never use it for the
populated shared Neon catalogue. Later imports require the actual current snapshot
ID, preventing a stale writer from replacing newer data. Historical snapshots cannot be
edited/deleted through the store. Assessment checks request-time eligibility and can reject
a correctly stored snapshot.

Store tests create/drop isolated schemas only in an explicitly selected loopback database
whose name ends in `_test`. They never inherit the application database URL. For local Docker:

```bash
docker compose exec db createdb -U roomcraft roomcraft_catalogue_test
ROOMCRAFT_TEST_DATABASE_URL=postgresql://roomcraft:roomcraft@127.0.0.1:5432/roomcraft_catalogue_test uv run pytest
```

Create that disposable database once. Tests skip explicitly without the variable; CI supplies
its own PostgreSQL service. No model key or retailer network access is needed. The committed
catalogue is tested at a fixed recorded review period and after expiry. These checks never
rewrite timestamps or substitute for fresh source validation.

## Source review workflow

[Bounded acquisition](refresh.md) supports explicit IKEA Germany/JYSK Germany product IDs and
retains original inputs, response bytes and receipts in a new local run directory. The offline
source adapters require exact product/offer identity, distinguish assembled from packaging
dimensions and preserve source units. IKEA package quantities/cards must reconcile; JYSK uses
its explicit mounted-size table rather than unreliable JSON-LD axes. Missing data remains missing.

Refresh clears approval, image identity and completeness/installation conclusions. Separate
[postcode availability refresh](availability.md) updates only stock evidence and clears approval.
Neither operation imports data or makes a product eligible. Policy freshness thresholds remain
in each catalogue's typed policy; acquisition limits are bounded configuration in the operator
tool. Source refresh has no provider-key or embedding dependency and adds no agent tool.

The [operator-reviewed renewal path](refresh.md#reviewed-pricestock-renewal) supports narrow
price or stock observations while retaining defensible structural evidence and original
dates. It requires new content-bound operator review; general refresh still invalidates
missing/changed assembly, installation and image evidence. No historical review was renewed.

## Current-date expiry

```sh
uv run python -m roomcraft_api.catalogue_expiry data/catalogue/expanded-beta-catalogue.json --postal-code 80331
```

This read-only operator command uses actual current UTC time by default, reports exact
source observation dates and freshness deadlines for product/component price and stock,
fulfilment price terms and delivery, and includes authoritative eligibility/rejection reasons.
The existing 30-day demo policy stays unchanged. Age-limit endpoints are inclusive; sourced
price valid_until endpoints are exclusive and can expire sooner. Freshness alone does not
prove eligibility, physical fit, stock reservation or human review. Exit 1 means at least one
product is blocked (or an input error); the report explains why. `--at ISO_TIMESTAMP` is only
for reproducible historical checks and labels the assessed time in output.

Committed artifact tests retain their historical dates for reproducibility. Their green
result is not a current stock/price statement; use this command for operational assessment.

## Source facts and limits

The catalogue preserves dated retailer facts, schema/provenance validation and immutable
snapshots. Eligibility is checked again before solver input and plan release.

| Fact | Evidence and limit |
| --- | --- |
| Assembled dimensions, price, door/drawer travel | Exact variant and dated source; missing required facts exclude the product |
| Human-use space and bed access | Explicit provisional category policy; physical validation pending |
| Availability and delivery | Separate destination evidence and order rules; neither implies the other |
| Freshness | Nam-approved 30-day beta tolerance; original dates and earlier explicit expiry still apply |

Luis owns maintenance operation under [ROO-35](https://linear.app/roomcraft/issue/ROO-35).
The full database bundle import is implemented; the active runbook above supersedes the
historical isolated three-product import. Source/use and physical review remain human
work. Original prerequisite notes remain in
[their immutable history](https://github.com/SomethingGenAI/RoomCraft/blob/ef4ba9bfc21f980eaf0f4e0cd1a366786cb705e8/data/catalogue/README.md).
