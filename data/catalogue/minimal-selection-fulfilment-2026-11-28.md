# Minimal selection: dated stock and delivery evidence

**Measured on 28 November 2026:** all five exact articles below returned positive
home-delivery observations for **80331** through their ordinary German product pages.
The existing availability adapter accepted all five responses in memory. The records
remained unchanged during acquisition; at 22:58:49 UTC the captured stock evidence was
subsequently applied to the three source candidates and two separate components. Only
availability changed. No approval, tariff or solver input was added. This is research
evidence, not a confirmed whole-order fulfilment quote.

The [machine-readable evidence](minimal-selection-fulfilment-2026-11-28.json) contains
source URLs, decoded-response hashes, capture times, retained provider timestamps,
candidate hashes, exact service excerpts and calculations. Local raw source captures
are in the ignored `.roomcraft-cache/minimal-selection-fulfilment-2026-11-28/` directory.

## Exact-article observations

Each requested quantity is one. Product-page prices still matched the existing source
records. Amounts exclude delivery.

| Article | Dated price | Response timestamp, UTC | Captured, UTC | Home delivery at 80331 |
| --- | ---: | --- | --- | --- |
| TORALD 90493955 | €20.00 | 22:50:08.843 | 22:51:42 | Available |
| HAUGA 30576717 | €29.99 | 22:50:22.561 | 22:50:46 | Available |
| NEIDEN 40395245 | €70.00 | 22:50:51.721 | 22:51:04 | Available |
| LURÖY 90160211 | €25.00 | 22:51:05.415 | 22:51:17 | Available |
| ÅGOTNES 00480858 | €40.00 | 22:51:18.612 | 22:51:29 | Available |

The provider timestamp determines observation age. For example, TORALD retained its
22:50:08.843 response on the later page visit; its capture was already 93.157 seconds
later. Internal stock-update times are also retained. A later capture does not refresh
old stock data. These observations do not reserve quantity or establish delivery date,
service, fee or availability of the complete combined order.

Every response identified the exact ART article, RU/DE, postcode 80331,
`availableForHomeDelivery: true` and `homeDelivery.range.inRange: true`. The parcel hint
was true for TORALD, HAUGA, LURÖY and ÅGOTNES and false for NEIDEN; all five had
`limitedDeliveryMethods: false`. These hints are not selected services or quotations.

## Applied source revisions

The separate `applied_revisions` chain in the JSON records each source file’s exact
before/after byte hashes, a local copy of the original bytes, its capture receipt and
the actual application timestamp. The acquisition receipts and their original meaning
are retained. `enrich_ikea_availability` produced the stock evidence with the original
capture time and provider timestamp; application time did not replace either.

TORALD, HAUGA and NEIDEN remain unapproved research candidates. LURÖY and ÅGOTNES remain
separate unapproved component records. All five still have no delivery rule assigned.
Every non-availability field, including prices and their dates, image identity, product
dimensions and construction evidence, was preserved. HAUGA’s earlier positive observation
was replaced with the newer captured response; the other four changed from unknown to
the dated positive observation. This does not establish solver eligibility.

## What the public delivery sources establish

The product-linked delivery page redirected to
[IKEA Germany: delivery](https://www.ikea.com/de/de/customer-service/services/delivery/).
The capture at 22:51:57.347 UTC includes the expanded freight-cost and island-postcode
footnotes. [Online terms, section 4](https://www.ikea.com/de/de/customer-service/terms-conditions/agb-online-shop-pub8dc42571/)
were captured at 22:52:20.109 UTC. No cart, account or purchase flow was entered.

**Parcel.** The page lists ordinary prices of €4.99 for a package below 16 kg and €19.99
for a package labelled 16–30 kg, maximum dimensions 60 × 60 × 120 cm, a €15 minimum
order value, and item eligibility. Member prices are lower but are not assumed. Terms
4.2 expressly tie the parcel price to the weight and size of the package. Neither page
establishes how this multi-item selection is consolidated into shipping parcels or
charged when split. Therefore the desk/chair pair is not a confirmed €19.99 shipment
merely because its product cartons total 17.01 kg, nor are five separate €4.99 charges
justified.

**Standard kerbside.** The ordinary headline fee is €59; the member headline is €49.
All these limits apply simultaneously:

- Whole order: maximum 100 kg and 1.0 m³.
- Each article/package: maximum 31.5 kg, 0.3 m³ and 200 cm length.

The wording is “maximal/max.”; the calculations below treat those maxima as inclusive.
The service and price appear during ordering when the relevant requirements are met.
The goods are delivered to the kerbside or the nearest vehicle-accessible boundary;
moving them to the room is the recipient’s responsibility. Road access, parking and
receiving arrangements were not verified here.

**Standard room delivery.** Ordinary headline prices are €89 “bis 400€” goods value,
€99 “bis 1000€” and €159 “ab 1000€”. The published labels overlap at exactly €1000;
this report does not invent a half-open interval at that boundary. The option and price
appear during ordering when the order exceeds what fits in a parcel.

The service page says reduced and second-chance goods use original goods value plus a
packaging surcharge; the surcharge amount is not provided. Above 3000 kg, freight price
is by agreement. The published €220 island surcharge is per order; 80331 is absent from
the expanded affected-postcode list. This does not turn any other unknown surcharge into
zero. Candidate reference-price and surcharge fields remain unchanged.

The source also says orders can be split into separate deliveries, and terms 4.3 leave
the package/freight choice to the retailer. Available options, estimated dates and prices
are supplied during online payment or in-store booking; the page specifically directs
online shoppers to the postcode field in the cart.

## Bounded package calculations

The existing sourced package records were reused without alteration. Each product has
one package. ÅGOTNES is rolled: 30 × 104 × 30 cm is its conservative enclosing box,
not a claim that its package is a rectangular carton.

| Article | Package cm | Weight kg | Enclosing-box volume cm³ | Published kerbside package limits |
| --- | --- | ---: | ---: | --- |
| TORALD | 41 × 79 × 7 | 13.01 | 22,673 | Pass |
| HAUGA | 47 × 92 × 8 | 4.00 | 34,592 | Pass |
| NEIDEN | 22 × 200 × 8 | 12.00 | 35,200 | Pass; exactly 200 cm |
| LURÖY | 26 × 90 × 5 | 6.60 | 11,700 | Pass |
| ÅGOTNES | 30 × 104 × 30 | 5.20 | 93,600 | Pass |

| Selection | Goods subtotal | Packed mass | Conservative volume | All published kerbside ceilings |
| --- | ---: | ---: | ---: | --- |
| TORALD + HAUGA | €49.99 | 17.01 kg | 57,265 cm³ | Pass |
| NEIDEN + LURÖY + ÅGOTNES | €135.00 | 23.80 kg | 140,500 cm³ | Pass |
| All five articles | €184.99 | 40.81 kg | 197,765 cm³ | Pass |

These are checks of published numeric restrictions using dated source data. They do not
confirm that IKEA offers this service for the actual order or that €59 is the payable
charge. Delivery fee and delivered total remain null for every selection. The
[existing bed construction research](neiden-assembly-research-2026-11-28.md) remains the
source for assembly completeness and dimensions.

## Remaining integration boundary

The current `DeliveryLimits` shape can express the kerbside ceilings. Parcel prices
are confirmed to depend on shipping-package weight; adding order-weight bands alone
would not resolve the unknown parcel grouping or actual service eligibility. No schema
or tariff changes were made.

Before these records can enter a verified purchasing plan, an applicable delivery
service/grouping, charge and any surcharge conditions still need evidence or an
explicitly reviewed supported-domain policy. Product/assembly construction, access,
style and content-bound review requirements also remain in force. Source acquisition
does not approve a product or prove usability in a real room.

Acquisition validation: five real captures accepted by the existing availability adapter
in memory; all five UI prices matched; all five source records remained unchanged during
acquisition; three selection calculations passed the published kerbside ceilings. All 33
existing tests in `api/tests/test_catalogue_availability.py` passed. The original 19
byte/hash receipts, JSON parsing, new-file whitespace and `git diff --check` passed.
Application validation passed for all five stored records: shared-schema/adapter equality,
availability-only semantic changes, retained capture/source timestamps and absent
approvals/delivery rules. All 30 historical/current receipt checks passed, as did the
33 availability regression tests and whitespace checks across the seven owned files.
No production UI build or full runtime suite was run for this source-evidence change.
Human review is pending.
