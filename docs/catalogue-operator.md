# Catalogue collection and maintenance

Use the operator command from the checkout. It connects the existing parser, renewal,
expiry and immutable bundle store. Offline commands require no model/API spend. The
configured database is read by current/publish and written only by publish --apply.

## Existing collection and source options

The 80 IKEA products came from exact product pages, separately captured manuals/photos/
package facts and website endpoints for regular prices and postcode stock. Collection
mixed Python HTTP scripts and Chrome/browser inspection. Local manifests are referenced
by the [dated review](../data/catalogue/expanded-beta-review-2026-11-30.json).
The committed bounded acquisition command did not collect all 80; its
[LISABO receipt](../data/catalogue/acquisition-evidence/lisabo-20261128.md) establishes one
historical successful fetch. There is no configured official IKEA partner integration.

| Route | Current state and next step |
| --- | --- |
| Official API/affiliate feed | No authorized integration/feed is configured. Luis/ROO-35 compares access, cost, field coverage and terms; access remains unconfirmed. |
| Permitted saved page | Existing IKEA/JYSK parsers accept exact HTML/DOM with URL, bytes/hash and actual capture time. A saved page supplies no scraping/photo-use grant. |
| Existing direct HTTPS acquisition | Bounded operator batches retain receipts and stop on denials. Keep existing limits; source-method decision remains open. See [the command](../data/catalogue/refresh.md#existing-bounded-acquisition-command). |
| Website stock response | Existing IKEA parser validates SKU/item type/postcode and keeps the provider timestamp. Current stock coverage is 80331; country delivery tariffs do not establish wider stock. |
| Second retailer | JYSK parser supplies 23 published self-transport products; delivery evidence remains incomplete; XXXLutz/mömax have no configured adapter/feed. Thanh/ROO-106 selects a permitted source and validates its fields. |

Luis owns ROO-35 operation/cadence/source-policy coordination; Nam maintains this operator
integration. Thanh leads embedding inputs/models/storage/retrieval and may replace the
recipe. The [source-method disagreement](decisions.md#retailer-access-review-2-december-2026)
remains open. The 16 December expansion used bounded live HTTP acquisition and saved exact-source review; no unattended scheduler or guaranteed access is claimed.

## Collect exact articles before review

The expansion adds a small helper to the existing acquisition workflow. A manifest lists exact articles. It retains German product/stock facts, obtains official same-article IKEA Germany English text where available, captures exact image bytes and relevant manuals, and prepares unapproved records. JYSK translations retain original evidence and a translation label.

~~~json
{"postal_code":"80331","items":[{"retailer":"ikea_de","variant":"90493955","category":"desk","url":"https://www.ikea.com/de/de/p/torald-schreibtisch-weiss-90493955/","item_type":"ART"}]}
~~~

~~~sh
uv run python -m roomcraft_api.catalogue_collect exact-articles.json .roomcraft-cache/collection/run-001
uv run python -m roomcraft_api.catalogue_collect exact-articles.json .roomcraft-cache/collection/run-001 --resume
~~~

A batch has at most 20 articles, fetched sequentially with existing pacing/limits. The optional private --stock-client-file supplies the website's normal public stock-client identifier; no credential belongs in a manifest. Saved successes are reused on resume. Denials, Retry-After, changed article redirects and incomplete captures stop acquisition for inspection. Chrome remains a fallback. Repeated batches worked during this expansion; this does not guarantee future access or establish source-use permission.

Complete source/manual/parts/use review before eligibility. The collector cannot approve or import. Changed structure requires matching media and vectors; price renewal cannot invent geometry. Continue through operator review/export/publication below. [390-product evidence and limits](catalogue-expansion-handoff-2026-12-16.md).

## Check new finishes in Studio

After exporting a staged catalogue, match each new article to its entry in the reviewed
`media.json`. Carry over the exact `product_id`, retailer, variant, URL and photo reference
from the collector result. Check `colour_label_en` against the source before setting
`colour_label`. Keep the full label, including both the frame and cover on a mixed piece.
Keep the captured `NNN-image.body` and receipt private. Only group finishes with a reviewed
interchangeable configuration. A product family alone is insufficient.

From the repository root, after the usual Python and web setup, run the following with
the staged files and a new output name. The final argument is the optional directory
from `catalogue_collect`.

~~~sh
npm --prefix web run catalogue:drawings -- \
  .roomcraft-cache/maintenance/catalogue.json .roomcraft-cache/maintenance/media.json \
  .roomcraft-cache/maintenance/drawings.html .roomcraft-cache/collection/run-001
~~~

The command checks the catalogue and media identities. With a collection, it also checks
the saved bytes, receipt and article for products present in both inputs. Check the
matched count against the additions you intended. The local sheet names the matching
files and renders Studio's actual drawings. It contains no photos and makes no network
requests. Compare the drawings with the exact source captures, including items without
warnings. Flags cover missing photo references, unknown colours, unrecognised categories
and identical drawings for different finishes within a compatible group. For a new category,
review the generic footprint, [map the category](../web/src/studio/finishes.ts) and
add a suitable shape in [Artwork](../web/src/studio/Artwork.tsx) if needed.
A difference alone cannot establish accuracy. A failed check does not update the database
or replace an earlier sheet.

Studio uses the exact variant's label or, when absent, its title. The shared SVGs ship
with the web app. No separate pictogram file is needed. When a finish is ambiguous,
expand **Reference hash and correction**. Copy its `plan_finish` field into that one
staged media record and adjust the two six-digit hex colours. For chairs these are
frame and seat, for desks they are legs and top, and for lamps they are support and shade.
Run the check again. A new photo or article requires a fresh review. Never copy a
correction across variants, edit a published snapshot or infer measurements from a photo.

Publish via the normal reviewed media and vector path below. Upgrade all bundle readers
before publishing a correction because old readers reject unknown fields. Existing bundles
need no migration. A colour correction alone does not change embedding inputs. Check the
result in Studio under **Furniture → Browse furniture**, compare finishes, confirm a swap
and check the drawing, exact item and cost after verification. Photo display still follows
the [photo gate](photo-permission-gate.md).

## One update, beginning to end

Create a local directory under the ignored .roomcraft-cache. Configure the intended
DEVELOPMENT database in ignored .env files before current/publish. No migration or database
selection is performed by this tool. These commands use macOS/Linux shell syntax.

1. Export the current database catalogue and keep the printed bundle ID:

   ~~~sh
   mkdir -p .roomcraft-cache/maintenance
   uv run python -m roomcraft_api.catalogue_operator current --output .roomcraft-cache/maintenance/base.json
   uv run python -m roomcraft_api.catalogue_operator check .roomcraft-cache/maintenance/base.json --postal-code 80331 --due-days 7
   ~~~

   Check reports individual product/component/stock/delivery deadlines and eligibility.
   A successful report exits 0 even if products are blocked: inspect eligible_count,
   products and due_observations. The 30-day beta tolerance and earlier expiry still apply.

2. Obtain permitted exact source bytes. Describe their ACTUAL capture time:

   ~~~sh
   uv run python -m roomcraft_api.catalogue_operator capture .roomcraft-cache/maintenance/item.html --source-url 'EXACT_PRODUCT_URL' --observed-at 'ACTUAL_TIME_WITH_TIMEZONE' --captured-by 'ACTUAL_OPERATOR' --method saved_html --complete
   ~~~

   Use browser_dom for DOM capture or saved_json for stock responses. This computes the
   hash and validates supplied metadata; it does not fetch or invent an HTTP success.
   Completeness and capture identity are operator assertions. Do not restamp cached bytes.

3. Create tasks.json. Replace the placeholders below, especially capture with the object
   printed above. This template is NOT a valid source record. Paths are relative to tasks.json.

   ~~~json
   {
     "tasks": [
       {
         "kind": "price",
         "product_id": "EXACT_CATALOGUE_ID",
         "source": "item.html",
         "capture": "REPLACE_WITH_CAPTURE_OBJECT"
       }
     ]
   }
   ~~~

   ~~~sh
   uv run python -m roomcraft_api.catalogue_operator stage .roomcraft-cache/maintenance/base.json .roomcraft-cache/maintenance/tasks.json --run .roomcraft-cache/maintenance/run-001 --postal-code 80331
   ~~~

   Up to 80 products, one action per product per batch. The run freezes base/tasks and
   retains source bytes, diffs, hashes and eligibility gaps. Output files are published
   atomically without replacing evidence. After interruption WITH started.json present,
   repeat with --resume: completed tasks reuse retained bytes, missing tasks continue.
   Failed tasks remain failed; select corrected captures in a new run. If initialization
   was interrupted before started.json, choose a new directory. Use one process per run.

4. Inspect a product hash with review RUN PRODUCT_ID. A real reviewer supplies Approval
   JSON containing content_hash, reviewed_by, reviewed_at and rationale, then runs:

   ~~~sh
   uv run python -m roomcraft_api.catalogue_operator review .roomcraft-cache/maintenance/run-001 EXACT_PRODUCT_ID --approval actual-review.json
   ~~~

   Full refresh/new products require missing source/configuration/use facts resolved in
   a SEPARATE unapproved product JSON. Use review ... --details completed-product.json
   without approval to inspect its hash/diff, then supply its matching actual review.
   ID/retailer/variant/product URL cannot change, nor can the sourced price, availability
   or dimensions; price/stock renewals accept no details file. Code checks content and chronology;
   it cannot establish human review, source truth or permission. Approval supplies no
   missing dimensions, mechanical travel, installation facts, stock or photo grant.

5. Preview the exact new catalogue/bundle and current eligibility:

   ~~~sh
   uv run python -m roomcraft_api.catalogue_operator publish .roomcraft-cache/maintenance/run-001 --expected-bundle 'CURRENT_BUNDLE_ID' --postal-code 80331
   ~~~

   Preview reads the selected DB and performs no writes. After inspecting the target
   and report, repeat with --apply. Both expected pointers must still match; concurrent
   changes refuse publication. Failed tasks/missing reviews block it. Unavailable/stale
   records may remain stored, but live plans exclude them.

Price/stock-only updates reuse unchanged media/vectors through existing rebind checks.
Structural/configuration/product-set/policy/delivery changes require reviewed --media and
--vectors sidecars. Use export RUN --output NEW_FILE to hand the reviewed catalogue to
Thanh and the source/media owner. [Check new and changed drawings](#check-new-finishes-in-studio)
on this export before publication. Old vectors are not relabelled or recalculated.
The app rechecks source facts before release; existing plans do not inherit verification.
Rollback uses the [existing bundle command](../data/catalogue/refresh.md#reviewed-pricestock-renewal)
with matching archived files and actual current IDs. Original expired dates stay expired.

## Other tasks and retained facts

| Kind | Extra input | Result |
| --- | --- | --- |
| price | Saved HTML/DOM capture, OR receipt path from completed acquisition | Narrow renewal requires unchanged parsed title/dimensions/image/construction/packages. |
| stock | Saved JSON capture, postal_code, optional exact item_type ART/SPR | Only stock changes; provider response time controls freshness. |
| refresh | Saved HTML/DOM capture | Approval, image hash, assembly/completeness and installation conclusions clear; full review required. |
| add | Saved HTML/DOM capture, retailer, exact variant, supported category | Unapproved research candidate with explicit gaps; full source/media/vector handoff. |

Renew price/stock in separate reviewed runs, exporting current DB between them, so the
second run cannot overwrite the first observations. Component prices/stock, ordinary-price/
surcharge evidence and delivery retain their own dates; base-page renewal cannot renew them.
Commercial changes need those separate sources checked as well. New colour/size means an
exact variant, not recolouring a photo or copying facts from another SKU.

## Acceptance and handoff

A with agents can stage, validate, report gaps and prepare exact reviewed publication.
Humans/source owners choose permitted capture/cadence, inspect genuine facts/use assumptions,
obtain motion/installation evidence and photo grants. Luis confirms the proposed weekly
review, 24–48-hour pre-demo/UAT check and renewal seven days before expiry.
Thanh decides new vector inputs, recipe and promotion from dev evidence. B consumes the
existing DB/contracts/source-date/failure states. This tooling changes no UI or planning loop.

Rehearsal uses authored pages, synthetic approvals and disposable PostgreSQL. Passing
software checks establishes no current retailer stock, human acceptance or proposal KPI.
