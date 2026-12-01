# Postcode availability observations

The offline IKEA adapter consumes a response captured from the ordinary product page's
public availability request. It requires an exact article ID, German postcode, RU/DE record
and explicit home-delivery result. Store inventory and country-wide InStock are insufficient.
It makes no network request, creates no cart and supplies no delivery fee or product approval.

After capturing the response body and its acquisition time, create a separate review candidate:

~~~bash
uv run python -m roomcraft_api.catalogue_availability candidate.json response.json --source-url 'https://api.salesitem.ingka.com/availabilities/ru/de?itemNos=12345678&zip=80331' --postal-code 80331 --observed-at ACTUAL_ISO_ACQUISITION_TIME --output new-candidate.json
~~~

The example paths and article number are placeholders, not a real observation. Individual
articles default to `ART`; a source-confirmed combination requires explicit `--item-type SPR`.
The response must match that exact type as well as the variant, country and postcode. Bundle
availability cannot supply stock for a separately purchased mattress/base or complete an
unfinished recipe. JYSK is not supported by this adapter. It installs no API credentials or
header replay. Use the website normally or an authorized source capture.

A successful transformation replaces only availability evidence and clears product approval.
It preserves price, dimensions, construction and image hash. Unknown or explicitly unavailable
results replace older positive observations; missing, contradictory, unrelated, duplicate,
malformed or oversized responses fail without changing the original. The output file must
be new. It is never automatically imported into PostgreSQL or a plan.

The response's timestamp controls observation age. A later capture of cached bytes cannot
make stock fresh. Response times cannot postdate acquisition, internal stock updates cannot
postdate the response, and an older response cannot replace a newer availability observation.
Provider timestamps are source assertions, not authenticated stock reservations. Full decoded
body bytes and their SHA-256 belong in the ignored source cache; the candidate keeps a minimal
exact-identity excerpt. Request headers, cookies and unrelated store/customer data are omitted.

This does not establish a quantity reservation, selected service, delivery charge, date or
complete-order fulfilment. Parcel/limited-method hints are retained as source facts but do
not select a tariff. Other postcode observations are not inferred. Freshness policy, exact
service applicability, order quotation and content-bound product/policy review remain required.

Checks use authored response fixtures, covering exact identity, store-only responses, strict
booleans, timestamps/replay, failure preservation, malformed input and exclusive output. This
slice acquires no new stock observations. Historical source records remain on engineering
`4f4fa68`; the [minimal input](minimal-beta.md) retains its original dates and expiry.
