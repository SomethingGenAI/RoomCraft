# Exact-photo permission gate — 3 December 2026

Implemented for the [PR27 permission-evidence review](https://github.com/SomethingGenAI/RoomCraft/pull/27#issuecomment-7382974065)
under the authorized round-7 catalogue/UI amendment. Owners: Nam (A), Zishan/Ishani (B),
Dennis for rendering review. Human/source review and actual photo-display acceptance remain open.

All 80 existing IKEA photo rights remain **unconfirmed**. Their source evidence includes
the absence of an observed RoomCraft grant; a permission enquiry, copyright credit,
successful download, public URL or team demo decision cannot establish a licence. The
existing source audit, exact image/SKU mappings, dates, vectors and immutable bundle ID
remain unchanged. No source was contacted, image downloaded, proxy added or right granted.

## Operator record and enforcement

ImageRights with status="permitted" now requires an ImagePermissionGrant, dated source
evidence and explicit permitted_uses. The grant record requires:

- An explicit licence or written rights-holder grant basis, named grantor, and an exact
  grant_quote present in the source excerpt. Quotes remain untrusted source data.
- A strict affirmative-grant assertion and a separate confirmation that the intended-use
  scope and all conditions were reviewed. Neither may be absent, false or a numeric flag.
- The intended RoomCraft product-recommendation/furnishing-plan purpose, explicit audiences
  (public_web and/or classroom_demo), conditions and a named operator with review date.
- The exact product ID, retailer ID, variant ID, original photo URL and source hash covered.
  A different colour, family member, URL or changed photo cannot inherit this assertion.

These are **operator assertions**, not a signature, legal opinion or automatic approval.
Code cannot establish whether a quoted statement grants rights, whether its grantor has
authority, whether its licence covers this image, or whether attribution/other conditions
have actually been met. The trusted operator intake process must resolve those questions;
retailer prose or a model must never supply an approval. A dishonest affirmative assertion
with a non-grant quotation still requires human rejection; there is no keyword classifier
pretending to adjudicate a licence. Test grants/operators are labelled fictional fixtures.

photo_status revalidates the whole record before returning ready, including instances
mutated without Pydantic validation. Future source observations/reviews stay unconfirmed.
Permission expiry is exclusive: the photo is expired at expires_at. Missing, invalid,
non-grant or out-of-scope evidence supplies no display-ready status.

## Display scopes for B

The existing callers use photo_status(record, as_of=...). This defaults to
display_use="external_display", audience="public_web", covering display of the exact
original URL in the RoomCraft product UI. A classroom-only assertion cannot enable that
public-web path. A bounded classroom consumer must explicitly request classroom_demo.

| Explicit use | Meaning at the display gate |
| --- | --- |
| external_display | Display the original externally hosted image without alteration. |
| rehost_display | Display an unaltered copy hosted elsewhere; separately asserted. |
| derivative_display | Display an altered/cropped/converted derivative; separately asserted. |
| download, redistribute, transform | Existing non-display uses; none alone enables any display method. |

The last two display scopes are assertions only. This change provides no asset hosting,
transformation or derivative identity pipeline. They never enable the current original-URL
path without its own external_display use. Any later asset pipeline must enforce the
download/hosting/transformation conditions and bind its actual output before display.
B must retain exact-SKU alt text/configuration notes, and keep the existing missing,
rights-unconfirmed, restricted and expired fallbacks. ready does not prove room fit.
Dynamic external bytes can change behind a URL; a static catalogue hash does not authenticate
the bytes returned later by a browser. The permitted delivery method remains a human/B concern.

## Compatibility and remaining work

The new grant field is omitted when absent; old nullable fields are preserved. The
unchanged 80-record media serialization retains
sha256:d592fbc666436bd45f58c854df0c362d7ad8cca36916e24679346834a7ea694f, and the legacy
retrieval bundle remains
sha256:6a7c0928c3ed88722f79958dded110901a36530bea596631d94cb41a44da1139.
Old unconfirmed manifests remain readable. Old permitted assertions without the new
affirmative grant are rejected rather than silently grandfathered. A grant-bearing media
record changes serialization and therefore its immutable media/bundle identity.

Human rights review must supply genuine exact-photo evidence and intended use/hosting/
derivative/attribution conditions through the controlled operator process. Nam/A then
validates the record; Zishan/Ishani consume the shared gate, and Dennis reviews the actual
desktop/mobile cards, variants and fallbacks. A team decision about demo use, actual licence
evidence and rendered acceptance are separate gates. ROO-101/102's real-photo criteria remain
open while all 80 records lack affirmative grants. No legal/human approval, public publication,
paid call, database mutation, browser acceptance or held-out evaluation is claimed here.

## Local verification

Four non-grant-evidence regressions failed on the original gate before implementation.
Final focused media/artifact checks: 62 passed. Full Python suite: 2,309 passed, 42 PostgreSQL
tests skipped under this task's no-database-mutation scope. Node 22.22.2 locked build/lint
and 174 web tests passed. JSON/TypeScript regeneration and JSON freshness, Ruff check/format,
settings JSON and whitespace checks passed. Existing 80-image source/status and legacy
serialization/bundle-hash assertions passed; fixtures establish no real licence.

The scoped LLM/code-boundary trace confirmed that existing product views omit the display URL
unless this code gate returns ready, recommendations call the same gate, and RAG excludes
rights/approval records from the model context. No new model authority, tool, placement,
budget, orchestration or independent-checker path was added. Database/browser/live-provider
and current-head remote CI acceptance were not exercised or published by this local task.
