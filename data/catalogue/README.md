# Catalogue evidence and eligibility

The catalogue schema and validation/quotation code are implemented. There is **one real
unapproved candidate**, not a production catalogue: [IKEA BILLY 002.638.50](candidates/ikea_00263850.json).
Its German product page was observed on 28 Nov 2026: 80 × 28 × 202 cm and EUR 49.99.
The file preserves selected JSON-LD facts, source URLs, exact variant and observation time.
It excludes retailer reviews and other unrelated personal data.

Missing for that candidate: reviewed clearance/access, usable-product/component confirmation,
style tags, destination-specific availability, delivery terms and approval. Generic InStock
and a country-level shipping destination do not establish Munich fulfilment. No assumption,
human review, delivery fee, image embedding or eligibility is invented by the importer.
The complete 80–120-product catalogue and second retailer remain outstanding. The embedding
pipeline is implemented below and a live image/text smoke check passed. The candidate now
records the hash of its actually downloaded image. It is not loaded automatically by the app.

## Schema and validation

Source of truth: [catalogue.py](../../schema/roomcraft_schema/catalogue.py) and
[commerce.py](../../schema/roomcraft_schema/commerce.py), with generated JSON Schema/TypeScript.
A CatalogueFile contains products, delivery rules and an explicit versioned CataloguePolicy.
There are no production freshness thresholds, assumed clearance ratios or style vocabulary
defaults. These require the team review described in [decisions](../../docs/decisions.md).

Catalogue validation:

- Preserves source decimal strings and mm/cm/m units. Uses exact rational conversion and
  rounds physical extents upward to whole cm. Prices must be exact whole EUR cents.
- Requires assembled dimensions, exact variant identity, image/link, agreed style tags,
  dated price/availability, complete product cost/components, operational clearance and
  required access sides. Packaging sizes, unknown fields and unsupported operating envelopes
  are ineligible. Non-front operational clearance is currently unsupported; the other three
  sides must be explicitly established as zero.
- Computes clearance from sourced travel, door-leaf width, evidenced no-motion construction,
  or an explicitly reviewed category heuristic. Equal-leaf division requires confirmed equal
  leaves/count; a depth ratio comes from policy. It retains method, source and assumption status.
- Requires content-bound approvals for product facts, policy and delivery terms. An approval
  records reviewer, timestamp and rationale; any subsequent content change invalidates it.
  These are assertions from a controlled review/import process, not cryptographic signatures.
  Agent tools and public clients must never submit approval or policy records.
- Rejects future, stale or unavailable observations and unconfirmed destinations. Returns
  reasons for each ineligible product, and no solver snapshot for it. Revalidate at request
  time; archived snapshots are historical evidence, not proof of current buyability.

Validate an assembled catalogue file without approving or importing it:

```bash
uv run python -m roomcraft_api.catalogue /path/to/catalogue.json --postal-code 80331
# Reproducible evidence run: add --at with an actual ISO timestamp including timezone.
```

The command prints typed assessments and a content-addressed snapshot ID. Nonzero exit means
at least one product is ineligible. The catalogue file and all approvals remain unchanged.
The current candidate alone is a CatalogueProduct, not an assembled/approved CatalogueFile.

## Offline source extraction

After acquiring a page by a permitted method, extract its exact German IKEA variant:

```bash
uv run python -m roomcraft_api.catalogue_sources /tmp/product.html --url https://www.ikea.com/de/de/p/billy-buecherregal-weiss-00263850/ --variant 00263850 --category shelf --observed-at ACTUAL_ISO_ACQUISITION_TIME
```

The parser reads Product JSON-LD without executing scripts. It rejects variant/offer URL
mismatches and ambiguous product records. Missing dimensions are not guessed from the title;
multiple offers are not reduced to a cheapest price. Output is always an unapproved candidate.
It does not crawl or authorize recurring scraping. Other retailer adapters, terms comparison
and scheduled acquisition remain work in ROO-35. Storage and offline refresh are described below.
Full HTML and generated
diagnostics belong outside source control; retain only the small evidence excerpts needed.

## Order delivery and integration

Eligible snapshots use delivery_mode=order. Their per-item fee field is zero because the fee
is represented by DeliveryContext, **not because shipping is free**. Omitting that context
blocks the solver/checker, and Plan.total_cents() refuses an unquoted order-priced selection.

Supported validated tariffs are a flat fee per fulfilment group or per item, with an optional
free-shipping subtotal threshold and explicit supported postcodes. Grouping is supplied by
trusted catalogue data. Weight tiers, membership discounts, mixed-service interactions and
other conditions are unsupported until explicitly modelled; do not flatten them into a fee.

The solver quotes each exact selection, including duplicate products and multiple groups,
and requotes after removals/substitutions. Losing a threshold can increase delivery cost.
The independent checker separately reconstructs groups, prices and charges from raw trusted
rules and compares the stored summary. Quote changes invalidate verification. Legacy schema
fixtures retain per-item mode; newly validated catalogue products cannot fall back to it.

Integration test: api/tests/test_catalogue.py exercises catalogue validation → real CP-SAT
placement → independent geometry/access/budget verification, including stale-data rejection.
It uses explicitly synthetic data and approvals in tests only. The API/UI must build trusted
context from these validated records and user state, enforce request-time freshness and render
only current accepted results. No production catalogue HTTP route, full agent integration,
browser acceptance or physical validation is claimed here.

## PostgreSQL snapshots and local refresh

The existing PostgreSQL/Alembic/psycopg stack stores a whole catalogue as one immutable JSONB
snapshot plus a singleton current-snapshot pointer. With 80–120 products, separate per-field
tables or a vector database are unnecessary. The solver still receives the same shared
`CatalogueFile`/validated context; it has no database dependency.

`roomcraft_api.catalogue_store.CatalogueStore` provides:

- Atomic, idempotent import with an expected-current ID. Competing different imports cannot
  silently overwrite each other; the losing transaction leaves no partial snapshot.
- Exact historical reads with Pydantic validation and a recomputed content hash. Database
  triggers reject snapshot updates/deletes. Administrative DDL privileges can override this;
  hashes/approval assertions are not cryptographic reviewer authentication.
- Request-time eligibility via `assess_current()`: time, destination, approvals and all existing
  catalogue rules are reevaluated. Importing an ineligible candidate does not approve it.
  Historical snapshots are for reproducibility, not evidence of current price or availability.

Apply migrations, then explicitly import a reviewed catalogue file into the configured database:

```bash
uv run alembic -c api/alembic.ini upgrade head
uv run python -m roomcraft_api.catalogue_store current
uv run python -m roomcraft_api.catalogue_store import /path/to/catalogue.json --expected-current none
uv run python -m roomcraft_api.catalogue_store assess --postal-code 80331
```

Use `none` only for initial import; for replacement use the current `sha256:...` ID.
Repeating the exact already-current content is harmless. `export SNAPSHOT_ID` prints archived
facts. These are trusted operator commands, not public client or agent tools. The eventual
orchestrator must bind the loaded snapshot to the request and reject a superseded response
before rendering, alongside room/budget/pin revision checks. No HTTP acceptance path exists yet.

Offline refresh consumes an explicitly acquired exact-variant IKEA page and writes a new file:

```bash
uv run python -m roomcraft_api.catalogue_refresh /path/to/catalogue.json ikea_00263850 /path/to/new-page.html --observed-at ACTUAL_ISO_ACQUISITION_TIME --output /path/to/review-candidate.json
```

It replaces observed title/dimensions/price/availability/image URL. Missing source fields remain
missing; generic stock does not establish delivery to a postcode. It retains manual access,
clearance and component evidence for review, clears product approval and clears image hash even
if the URL is unchanged. Acquire and hash fresh image bytes before reusing/generating embeddings;
old vectors remain valid only for their original content identity. Every refreshed observation
requires review under the current content-bound approval model, even if its price is unchanged.
Splitting routine freshness approvals from geometry review is a possible later policy decision.

Invalid/older/future observations fail without changing the original record or advancing its
dates. A failed acquisition/parse leaves the previous snapshot subject to its existing freshness
expiry; it is not marked freshly checked. Output cannot overwrite an existing file. There is
no scheduler or network fetch in this transformer. Recurring acquisition, second-retailer support
and automatic destination/delivery observations remain outstanding.

The PostgreSQL tests use an explicit loopback `ROOMCRAFT_TEST_DATABASE_URL` ending in `_test`
and temporary schemas. They exercise actual migrations, concurrent connections, rollback,
immutability, corrupted rows, stale/destination exclusion and SQL-like retailer text. Refresh
tests use labelled synthetic pages. These tests do not load an approved production catalogue.

## Image embeddings and style ranking

Implemented in [embeddings.py](../../api/src/roomcraft_api/embeddings.py) and
[embedding_provider.py](../../api/src/roomcraft_api/embedding_provider.py); shared vector/ranking
contracts live in [schema](../../schema/roomcraft_schema/embeddings.py). These are ranking
inputs, never evidence that an item fits or that a delivered selection stays in budget.

- The producer confirms the configured model and revision, accepts bounded local PNG/JPEG
  bytes with a matching recorded SHA-256, and rejects missing, truncated, zero, nonfinite,
  wrong-sized or late vectors. No generated-vector fallback exists. Format signatures are
  checked locally; Gemini must also accept the image. Input bytes are not decoded locally.
- The versioned text recipe uses the provider's retrieval prefix and escapes user text
  inside delimiters. Embedding 2's unsupported `task_type` field is never sent. Images use
  raw bytes without a text prefix. Model/revision/dimensions/recipe and content hash form
  the cache identity. Atomic local storage refuses conflicts and never persists text queries.
- Style feedback shifts a normalized direction by explicit weighted means of liked/disliked
  images. Cosine ranking includes eligible products with matching image vectors only. Category
  and unit-price filters do not establish cheaper delivered fit; substitutions must be requoted,
  solved and independently checked. The backend workflow below implements that check;
  connecting it to the real application remains integration work.
- Requests have configured deadlines, maximum attempts and a USD precomputation budget.
  SDK retries are disabled. Each attempt reserves the configured input-token ceiling at the
  configured paid rate. Successful reported usage releases unused reservation; missing usage
  or failures retain it. These are conservative **estimates**, not invoices or a claim that
  a failed request was billed. A 402 stops further calls on that producer.
- Reuse one producer for a whole batch/operation; its limits do not span separate processes.
  The full plan's EUR ledger must include query costs, other model calls and an explicit
  exchange rate in B's orchestrator. Offline precomputation is recorded separately.

Copy the safe defaults in [.env.example](../../.env.example) to the ignored local `.env`.
The selected initial space is Gemini Embedding 2, revision 2, 768 dimensions. This is an
implementation choice awaiting quality evaluation, not a claim that 768 is optimal.

After acquiring and hashing a catalogue image, generate/reuse its local vector:

```bash
uv run python -m roomcraft_api.embedding_provider /path/to/image.jpg --sha256 sha256:ACTUAL_HASH
```

The command prints sanitized status and per-call timing/usage/cost estimates. It writes image
vectors only to ignored `.roomcraft-cache/embeddings/`. It does not approve the product.
Consumers call `embed_text()` in memory and `CatalogueVectorIndex.rank()` with catalogue
validation freshly computed for the request. No product data, query or API key is printed.

**Observed 28 Nov 2026:** model discovery succeeded; initial embedding calls failed with
depleted prepayment credits (text response HTTP 402). After Nam restored credits, the
implemented adapter generated one actual BILLY image vector and two authored text vectors.
Cosine similarity was **0.678803** for a tall white open bookcase and **0.501290** for a red
upholstered armchair. Reported inputs: 258 image tokens, 25 and 21 text tokens; call durations
0.911/0.513/0.346 seconds. Estimated standard-price total: **USD 0.0001253**. Only the image
vector is cached; no text query/vector was persisted. These are connectivity observations,
**not K4 quality evidence or product approval**. The independent CLIP model and blind ratings
are still required. Sanitized local diagnostics retain both the failure and success in ignored
`artifacts/embedding-live-smoke.json` and `artifacts/embedding-live-smoke-success.json`.

Provider references checked that day:
[embedding input/recipe documentation](https://ai.google.dev/gemini-api/docs/embeddings),
[pricing](https://ai.google.dev/gemini-api/docs/pricing). Standard paid estimates configured:
USD 0.20 per million text tokens and USD 0.45 per million image tokens. Actual billing tier
and final charges are unknown. Unit tests use labelled synthetic vectors/SDK responses;
they test arithmetic, provenance and failures, not model quality. Embeddings currently use the
local image cache; catalogue-wide refresh/quality checks and independent CLIP remain outstanding.

## Verified cheaper alternatives

`roomcraft_api.alternatives.find_similar_for_less()` accepts an explicit target catalogue
item, current room/plan/trusted context, catalogue, image vectors and backend-owned limits.
It is a backend service, not an additional agent tool. Boundary review owners are Nam/Luis
(A) and Ishani (B). Shared models are in `roomcraft_schema.alternatives`.

The service revalidates catalogue freshness/eligibility and the source layout, then ranks
same-category images in the exact embedding space. Each candidate replaces only the target
item: must-have role, every other selection and original pins/owned items remain intact.
A pinned target must first be explicitly unpinned. The source plan is not mutated.

Each candidate gets a new order quote, real CP-SAT placement and independent verification.
Only a strictly lower **delivered total** counts as cheaper: losing free shipping can defeat
a lower unit price; lower shipping can make a higher unit price worthwhile. The response
reports measured savings, signed unit-price/size differences and cosine similarity. It does
not equate similarity with proven style preference. Code never removes another item to
create a saving, and uses no recovery/model calls in this search.

All candidates share time and solver-attempt limits, with a separate number-of-products cap.
Limited search reports unknown remaining feasibility. Late/errored results cannot appear
as offers; attempt diagnostics contain reports/reasons but no layouts. Each offer includes
its backend verification context for the exact substituted access requirements. The API
must reconstruct current trusted state before user acceptance; client-returned context is
never authority. No HTTP/UI acceptance path is claimed by this library implementation.

`api/tests/test_alternatives.py` exercises the actual solver/checker using explicitly synthetic
catalogue records and vectors. It covers delivery thresholds, non-fitting
substitutions, pinned-item preservation, stale inputs/vectors, candidate limits and late results.
