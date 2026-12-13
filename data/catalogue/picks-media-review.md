# Picks photo mapping — reviewed data, 1 December 2026

[picks-media.json](picks-media.json) maps **80 exact IKEA Germany catalogue variants**
to their source photos, descriptive base-product alt text and dated evidence. It is
bound to the existing 80-product catalogue snapshot. No furniture facts, approvals,
source dates, image bytes or embeddings were changed. There are **45 aesthetic
families**, and **21 explicit colour/finish groups covering 46 products**.

This is ready as a data/backend handoff. **Image reuse rights remain unconfirmed for
all 80 photos**, so the media status is rights_unconfirmed rather than display-ready.
The map does not establish that the application can publish these pictures or that
B's current UI displays them. ROO-101's visual acceptance and ROO-102's permission
criterion remain open.

## Evidence and exact identity

The audit matched each current image URL to the exact Product mpn/sku and ImageObject
in an existing cached official product page, then matched the image SHA-256 to cached
bytes. All 80 acquired images are JPEG, **1400×1400 px**, 22,990–656,145 bytes. Some
source JSON-LD advertises 2000px; the manifest records the actual acquired dimensions.
Photo/source observation times come from URL/hash-matched acquisition receipts, not
this manifest's recorded_at time. Original November observations remain dated.

[picks-media-source-audit.json](picks-media-source-audit.json) retains the catalogue
hash, source/image hashes, cache/receipt paths and original observation dates. Paths
are relative to the engineering checkout and identify ignored cache files; raw pages,
images and receipts are not included here. A fresh clone can validate the typed map
and catalogue binding, but cannot replay every original source byte from this file.
No source text is executable, and hash matching is not proof of retailer truth.

Alt text names the exact retailer base product. Colour/finish labels use the exact
source product_variant value, or the literal product title when the retailer's value
is only “single variant” or “-”. No arbitrary swatches or imagined colour options
were introduced.

## Families and variants

A family groups a series name for aesthetic diversity only. For example, LACK coffee
and side tables belong to one aesthetic family, but are not interchangeable colours.
Each member always keeps its own product ID, variant ID, source photo, complete price,
availability and supported configuration.

Actual colour/finish groups require explicit official product-style-picker links
between the exact current SKUs. These 21 groups additionally share assembled dimensions,
installation, access sides, required component IDs and quantities. All groups matched
the compiler's enclosure, height, directional clearances and anchoring at the existing
30 November review instant. This software/source review is not physical validation.

LACK 90×55 and 118×78 coffee tables are separate groups. LACK 55×55 and 35×35 side
tables and LAGKAPTEN/ADILS 120×60 and 140×60 desks are not colour substitutions.
TJUSIG black/white pairs remain separate: the audited pages did not provide explicit
current-SKU colour-picker links, despite matching names/dimensions. No alias based only
on series names is accepted as variant evidence.

## Configuration caveats

All six beds use base-product photos; their planning recipes add exact mattresses
and sometimes slats/rails. The image does not prove the pictured accessories match
that recipe. NEIDEN's source picture shows a white-covered mattress, whereas its
charged recipe specifies ÅGOTNES light-blue. All ten lamps include charged bulb packs
and any spares; the fixture image does not establish those bulb models or a locked
height setting. These caveats are carried into each affected media record.

ÄLGANÄS has horizontal trays in the reviewed configuration and angled trays in its
source photo. Existing GLOSTAD standalone, OSKARSHAMN headrest, BRYTNING stationary
and RAGGBERG unstacked restrictions are preserved. A real SKU photograph never widens
what the solver can verify.

## Rights review and remaining owners

The [2 December source follow-up](../../docs/catalogue-source-gaps.md) rechecked the official
pages and records precise storage/permission requests. All current photo rights remain
unconfirmed. Nam selected backend/catalogue work only for this follow-up; B owns rendering
and the desktop/mobile card acceptance. The source mapping alone does not complete the tickets.

Official browser sources checked on 1 December:

- [IKEA Germany terms index](https://www.ikea.com/de/de/customer-service/terms-conditions/)
  and [Impressum](https://www.ikea.com/de/de/customer-service/impressum-pub8c45c280/)
  showed no observed general product-photo reuse grant. The footer credits Inter IKEA
  Systems B.V.
- [Press resources](https://www.ikea.com/de/de/newsroom/media-resources/) and
  [Pressebilder](https://www.ikea.com/de/de/newsroom/media-resources/pressebilder-pubc038b600/)
  describe press downloads and direct product-image enquiries to the press image team.
  They do not establish permission for these 80 product photos in RoomCraft.

No written permission, open licence, permitted-use list or derivative grant is asserted.
Public URLs, successful downloads, copyright attribution and a local classroom demo
are not recorded as permission. No legal determination or assertion of prohibition
is made, and no teammate/retailer was contacted.

- A with agents can maintain the source mapping, audit changed images and exact variants,
  validate catalogue binding and prepare fallbacks without inventing missing permission.
- A with humans must confirm image-use/hosting/derivative conditions and review source,
  configuration and style assumptions. Physical/UAT evidence remains separate.
- B integrates exact product/variant photo and fallback metadata into Picks/Furnish,
  preserving the same stable IDs and configuration notes. UI changes and live rendering
  tests were not part of this data task.

## Checks performed

The files parse as JSON; CatalogueMedia validates all 80 identities and group references;
CatalogueMediaIndex joins against the exact current CatalogueFile and image URL/hash.
All 21 groups pass compatible-configuration checks and a separate compiled geometry/use
comparison at the existing review instant. photo_status reports rights_unconfirmed for
all 80, with zero display-ready claims. These checks make no fresh stock, price, licence,
physical fit, human style, user-testing or browser-integration claim.

## 3 December permission-evidence gate follow-up

The [current shared gate](../../docs/photo-permission-gate.md) now requires an affirmative
operator licence/grant assertion with an exact source quotation, intended RoomCraft audience/use,
reviewed conditions and exact photo/SKU subject. A source documenting missing permission cannot
qualify by being attached to a bare permitted status. Original-URL, rehosted and derivative
display scopes remain distinct. Schema checks enforce the assertion, not the legal grant.

All 80 existing records and source/review evidence remain unchanged and unconfirmed; the legacy
media serialization and retrieval bundle identities are preserved. Actual grants/rights review
remain human work. Nam owns A's schema/gate, Zishan/Ishani B consumption, and Dennis rendering
review; desktop/mobile real-photo acceptance stays open. No new source contact, photo acquisition,
image hosting/derivative, database write or human/legal approval occurred in this fix.
