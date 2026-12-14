# Catalogue source gates and renewal integration

Implemented on an A-owned branch based on PR45. Boundary owners: Nam (A), Zishan/Ishani
(B), Dennis for rendering acceptance. These software checks do not establish human source
approval, image licences, user acceptance or proposal KPIs.

The existing source catalogue remains 80 products, with 78 eligible for 80331 at
2026-12-03T19:51:36Z. Products ikea_60506898 and ikea_40517906 remain excluded for unknown/
unavailable stock. The earliest retained commercial deadline is 2026-12-29T11:54:49Z.
No evidence date, approval or current live database pointer was changed by this pass.

A reviewed renewal now has one usable live publication path: prepare a source-bound price/
stock diff → a real operator supplies the exact content review → rebind unchanged archived
media/vectors → validate the new bundle → atomically publish both expected current pointers.
Current HTTP reads then expose the new source price rather than an inconsistent old bundle.
Structural/configuration, product-set, policy and delivery changes require new sidecars;
only product price, availability and approval may differ. Concurrent replacement and failed
publication are regression cases. Independent agent review reproduced an old-media-note
mismatch for a changed configuration, now rejected before publication.
Prior versions remain readable for rollback; original expired dates stay expired.
See [operator procedure](../data/catalogue/refresh.md#reviewed-pricestock-renewal).

Photo status requires an affirmative sourced licence/grant assertion bound to the exact SKU,
image URL/hash, audience and intended use. A permission enquiry, successful download or public
image URL cannot satisfy it. Code cannot adjudicate the truth or legality of an assertion.
Original display, rehosting and derivatives have separate scopes. All 80 actual records
remain unconfirmed; their old media and bundle identities remain unchanged. See
[photo gate](photo-permission-gate.md).

Full Python after the review refinement: 2,356 passed including disposable PostgreSQL. Focused renewal/bundle/media
checks before the five additional review cases: 110 passed; final bundle/rebinding cases: 22 passed. Node22 build/lint and 174 web tests, JSON/TypeScript regeneration,
Ruff/format/settings/whitespace passed. Actual source-date assessment is read-only.
No provider call, image download, photo rehosting, live source renewal or held-out evaluation.

A can operate acquisition, schema validation, review-bound renewal and atomic imports with
agents. Humans supply genuine source review and photo-use evidence; B consumes the gates and
Dennis reviews actual desktop/mobile image rendering. These remaining human/rendering tasks
are not marked complete by the tests above.
