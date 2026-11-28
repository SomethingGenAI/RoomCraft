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
The complete 80–120-product catalogue, second retailer and confirmed embedding pipeline remain
outstanding. This candidate is not loaded automatically by the application or tests.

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
It does not crawl or authorize recurring scraping. Other retailer adapters, terms comparison,
database persistence and scheduled refresh remain work in ROO-35. Full HTML and generated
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
only current accepted results. No production catalogue HTTP route, database import, real model
adapter, browser acceptance or physical validation is claimed here.
