# Operator-run catalogue refresh

## Recommended maintenance route (proposed, ROO-35)

Luis owns operation and Neon import; Nam owns A's validation fixes. Keep the current
30-day demo tolerance. Review eligibility weekly and 24–48 hours before demo/UAT; start
renewal at least seven days before the earliest required fact expires. These intervals
are proposed for team confirmation, not an implemented scheduler or live-stock guarantee.

Use an approved API/feed or permitted capture of an exact product page, then the existing
offline parser. No crawler expansion is needed. For a saved UTF-8 page and its **actual**
capture timestamp, the command is:

~~~sh
uv run python -m roomcraft_api.catalogue_refresh \
  data/catalogue/minimal-beta-catalogue.json ikea_90493955 \
  .roomcraft-cache/captured-item.html \
  --observed-at "$ROOMCRAFT_CAPTURED_AT" \
  --output .roomcraft-cache/refreshed-candidate.json
~~~

This is an example input, not the eventual full demo catalogue. The output is unapproved.
A reviewer must resolve changed dimensions/components, use assumptions, installation facts,
stock/delivery evidence and image identity, then record content-bound review assertions in
the reviewed CatalogueFile. A page refresh cannot renew separate component, delivery or
destination-stock observations. Failed requests never advance dates; unknown facts stay out.

After review, use the existing current → import --expected-current → assess commands in
[the storage guide](README.md#postgresql). Reimporting unchanged content is idempotent;
changed facts produce a new immutable snapshot. Keep the old snapshot ID and reviewed file
for rollback: import the prior file against the actual current ID, then assess again.
Rollback does not make expired data current. Never use expected-current none on a populated
database. Luis rehearses migration/import on Neon dev before any authorised production step.

Refresh the actual demo basket first, then other active products. If renewal fails, plan
only with eligible products and report missing coverage. A fixed-date historical replay
must be labelled as old facts and remain outside the live current-date release path; do
not restamp observations or silently extend the tolerance. B displays prices-last-checked
and eligibility failures. Germany-wide delivery tariffs do not prove stock outside 80331;
self-transport remains an explicit choice with unconfirmed store stock.

Physical review, permitted source/image use, B display and Neon deployment remain human/B
work. The process above is a proposed runbook; no recurring operation or new source review
is claimed. Automated refresh/import/expiry regressions exercise authored data separately.

## Existing bounded acquisition command

The acquisition command fetches explicitly selected IKEA Germany or JYSK Germany product
pages and writes **new, unapproved review candidates**. It does not import a snapshot,
approve products, update the database, schedule requests or change the input files.

The [historical live receipt](acquisition-evidence/lisabo-20261128.md) records one successful
IKEA page fetch. It establishes that the command worked then, not current access or permission.
The 80-product expansion used separately captured source evidence; it was not produced by
this acquisition batch. Keep this operator workflow small; catalogue refresh/review/import
and Neon deployment are tracked with Luis in ROO-35.

Run from the repository root with the existing Python environment. Select exact IDs from
one or more candidate JSON files, or from a complete catalogue JSON file:

The acquisition command supports Linux, macOS and WSL2. Native Windows may import the
module or show its help, but acquisition exits with UNSUPPORTED_PLATFORM before any
output directory or request is created: it needs POSIX advisory locks and no-follow file
opens. Run the command from a checkout inside WSL2, following the [backend setup](../../docs/backend-setup.md).

```sh
uv run python -m roomcraft_api.catalogue_acquire \
  --input data/catalogue/candidates/ikea_00457235.json \
  --product ikea_00457235 \
  --output artifacts/catalogue-refresh/chair-review-001
```

Repeat `--input` and `--product` for a batch. The output must be a **new direct child** of
`artifacts/catalogue-refresh/` in this checkout. Existing directories and symlink output
roots are refused. Do not reuse a run name, delete failed runs, or replace originals with
the command's output. Exit status 0 means every selected page produced a review candidate
under unchanged code; it does not mean the catalogue is complete or solver eligible.
Exit status 1 means an input/run error, at least one failed/skipped product, or changed code.
An advisory operating-system lock prevents overlapping acquisition runs in the same checkout,
even with different run names; it releases automatically when the process ends. The lock
file stays in the ignored parent directory and is not a running-service indicator.

The default batch permits 10 products, 20 HTTP requests, one redirect per product, 10 MB per
body, 50 MB of retained bodies, 20 seconds per HTTP request and 180 seconds for acquiring
the batch. There is a minimum two-second pause after each completed request. The CLI can
change `--max-products` (hard maximum 20) and `--max-requests` (hard maximum 40); the typed
Python configuration enforces all other ceilings. Source inputs are regular files, at most
8 MB each and 32 MB combined. Transport may read one extra byte to detect an oversized body;
that byte is not retained. Parsing and local evidence writes occur outside an individual
HTTP timeout, with bounded inputs, and no further GET starts after the batch deadline.

Only direct public HTTPS GETs to exact input product paths are supported. IKEA paths must
identify the supplied article/combination number. JYSK paths must have category, subcategory
and product slugs; its exact SKU and offer URL are then validated by the source adapter.
Only adding/removing a trailing slash on the **same path** is an accepted redirect. Changed
slugs, variants, hosts, countries, queries, fragments and credentials require operator
investigation. The transport uses no cookies, authenticated browser, proxy, paid API or
JavaScript. A subprocess deadline bounds the entire GET, including DNS, TLS and slow headers
or bodies. There are no retries. Responses 401/403/407/429/451/503 stop the whole batch; the
receipt retains `Retry-After` when supplied. Respect it before any later operator run.
The transport does not wait for denial/challenge bodies: their empty retained body is marked
incomplete, with the actual response status preserved.

Each run retains:

- `started.json`: all selected IDs, exact input and code identities, configured limits and
  start time. If no final manifest exists, the run is interrupted/incomplete.
- `inputs/`: original input bytes, including their original whitespace, with hashes.
- `sources/`: exact acquired body bytes; bounded or interrupted response prefixes are
  explicitly marked incomplete and can never establish refreshed facts.
- `receipts/`: one immutable result per selected product, including skipped products;
  attempted URLs/statuses/times/headers/body hashes and any candidate identity.
- `candidates/`: successfully parsed fresh observations, requiring review.
- `manifest.json`: final counts across the entire selected batch, request totals, code-change
  check and receipt identities. Code changes during acquisition invalidate run reviewability.

Acquisition timestamps are captured by the command; the CLI cannot supply them. Invalid,
blocked, failed, oversized, incomplete or late responses cannot advance a product's facts.
Source failures are retained and isolated; a 404 or unsupported page does not erase other
products' results. After any interruption, inspect the retained evidence and explicitly
select remaining work in a new run; this command has no automatic resume or retry loop.
Run the CLI in a fresh process when code changes so imported parsers match recorded sources.

`refresh_product` replaces source-derived fields and clears approval, image identity,
assembly/completeness and installation conclusions. Unknown destination stock, delivery
fees and missing dimensions remain unknown. This command does **not** acquire images,
separate component pages, assembly manuals or postcode-specific stock/delivery evidence.
An existing image URL is not fresh image evidence; existing vectors cannot automatically
be reused. Retained access, clearance and style metadata still need review against the new
source. A reviewer must resolve the gaps and use the existing catalogue validation/import
workflow explicitly before any refreshed product can become solver eligible.

The isolated tests in `api/tests/test_catalogue_acquire.py` use authored source fragments
and injected local transport only. A public smoke result is source/acquisition evidence,
not a product approval, stock guarantee or permission for scheduled scraping.
