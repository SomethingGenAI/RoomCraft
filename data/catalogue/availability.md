# Postcode availability observations

**Current beta:** the [29 November reviewed selection](minimal-beta.md) has newer stock
observations and an indicative exact-basket cart quote. The dated research history below
retains its original scope; it does not describe current beta eligibility.

The offline IKEA adapter consumes a response captured from the ordinary product page's
public availability request. It requires an exact article ID, German postcode, RU/DE record
and explicit home-delivery result. Store inventory and country-wide InStock are insufficient.
It makes no network request, creates no cart and supplies no delivery fee or product approval.

After capturing the response body and its acquisition time, create a separate review candidate:

~~~bash
uv run python -m roomcraft_api.catalogue_availability candidate.json response.json --source-url 'https://api.salesitem.ingka.com/availabilities/ru/de?itemNos=12345678&zip=80331' --postal-code 80331 --observed-at ACTUAL_ISO_ACQUISITION_TIME --output new-candidate.json
~~~

The example article number is a placeholder, not a real observation. Individual articles
default to `ART`; a source-confirmed combination requires explicit `--item-type SPR`. The
response must match that exact type as well as the variant, country and postcode. Bundle
availability cannot supply stock for a separately purchased mattress/base or complete an
unfinished recipe. JYSK is not supported by this adapter. It installs no API credentials or
header replay. Use the website normally or an authorized source capture; a direct unauthenticated
browser fetch failed during this research, while the site's ordinary request succeeded.

A successful transformation replaces only availability evidence and clears product approval.
It preserves price, dimensions, construction, image hash and matching vectors. Unknown or
explicitly unavailable results replace older positive observations; missing, contradictory,
unrelated, duplicate, malformed or oversized responses fail without changing the original.
The output file must be new. It is never automatically imported into PostgreSQL or a plan.

The response's timestamp controls observation age. A later capture of cached bytes cannot
make stock fresh. Response times cannot postdate acquisition, internal stock updates cannot
postdate the response, and an older response cannot replace a newer availability observation.
Provider timestamps are source assertions, not authenticated stock reservations. Full decoded
body bytes and their SHA-256 belong in the ignored source cache; the candidate keeps a minimal
exact-identity excerpt. Request headers, cookies and unrelated store/customer data are omitted.

**Observed 28 November 2026:** HAUGA grey 305.767.17 returned home-delivery availability for
80331. The ordinary product page displayed a positive home-delivery indicator for that postcode.
Its response timestamp was 21:25:37 UTC and remained unchanged on reload around 21:30 UTC;
that older timestamp was preserved. [The evidence chain](postcode-availability-evidence-2026-11-28.json)
binds the previous chair candidate and the new availability-only revision. It remains unapproved.

The later [five-article capture and revision chain](minimal-selection-fulfilment-2026-11-28.md)
updates TORALD, HAUGA and NEIDEN plus the separate LURÖY and ÅGOTNES components from
ordinary product-page responses at 22:50–22:51 UTC. The adapter preserved those provider
timestamps and every non-availability fact; all five remain unapproved and have no delivery
rule. The earlier HAUGA chain above remains historical evidence.

This does not establish a quantity reservation, selected service, delivery charge, date or
complete-order fulfilment. Parcel/limited-method hints are retained as source facts but do
not select a tariff. Other postcode observations are not inferred. Freshness policy, exact
service applicability, order quotation and content-bound product/policy review remain required.
All 106 catalogue candidates still release zero eligible solver snapshots.

Checks use authored response fixtures, covering exact identity, store-only responses, strict
booleans, timestamps/replay, failure preservation, malformed input and exclusive output. The
real source capture is separate from those tests; neither is physical or user acceptance.
