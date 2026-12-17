# Catalogue expansion plan

**Follow-up, 17 December:** [390 products are now published](catalogue-expansion-handoff-2026-12-16.md). The earlier wall-confirmation task below is superseded by Nam's ordinary-wall assumption. Its backend implementation is on the follow-up branch, awaiting deployment. Original planning observations below remain historical.

Implementation result, 16 December: **300 products published in shared Neon; 300 self-transport / 249 delivery eligible at 80331.** Original 80 renewed in English, plus 220 additions: 277 IKEA / 23 JYSK, 20 categories, 112 families, 55 variant groups. Both 300-vector recipes are generated; image-only is live and enriched v2 is staged until reader deployment/Thanh review. Recorded generation estimate EUR 0.0897035145; an additional EUR 2 is conservatively reserved for live smoke requests under the EUR 10 cap. Local PostgreSQL publication/rollback/wrong-head/readback and deployed catalogue/photos/Like-Pass checks passed. A constrained compact live plan verified; one unconstrained normal live plan was rejected. Both authored deterministic room plans and cheaper alternatives verified. [Final evidence and handoff](catalogue-expansion-handoff-2026-12-16.md).

**Coverage deviation:** wardrobes remain 0; shelves 1 / chests 16. Source gaps and Nam's initial HAUGA exclusion prevented the intended storage mix, so reviewed core alternatives filled the total. Neither 300 nor a passing source validator means the complete wardrobe flow is implemented. Human/physical/source-policy/rights review remains open.

The plan below records the original approach and target distribution; actual counts above supersede its forecast. **The later [follow-up goal](catalogue-coverage-follow-up-2026-12-16.md) supersedes the wall-confirmation work described below:** Nam assumes suitable fixing and excludes small wall-fixing costs, so B no longer needs to build that control. The backend policy change and 90 further products are planned, not implemented.

Prepared for Nam on 16 December 2026. Planning is complete. Nam resumed implementation with Sol on 16 December. All 80 existing products and all new products are included in English-text renewal. Inspected `main` at `9473bd36d25bec1f070015929c9758cf95920c22`, all 20 open PR file lists, relevant changes and discussions, catalogue Linear tickets, and the configured Neon database in a read-only transaction.

**The intended result is about 300 source-reviewed products in the database, with English text, correct variant photos and compatible embeddings.** The target adds 220 to the existing 80. Around 25 additions should come from a suitable second retailer, initially JYSK. The first priority is making wardrobes, shelves and drawer storage usable for testing. B will implement the wall-confirmation control. This goal prepares its backend/data contract and examples.

The [proposal](proposal.md#8-test-data-or-input-sources) specifies 80–120 products, mostly IKEA plus another retailer. Nam approved expansion beyond 200 additional products if useful. The 300 target is this plan’s recommendation, not a proposal requirement. Record the agreed expansion in decisions during implementation. The scope remains one student/shared-flat room. Catalogue size supports testing but does not establish any final KPI.

**What is actually available**

| Area | Checked state |
| --- | --- |
| Database | Neon contains 80 products, 80 media records and 80 vectors. Current validation permits 78 for delivery to 80331. Two armchairs lack available stock. This uses retained observations within the existing 30-day policy. |
| Coverage | 18 categories, including six beds, six desks and eight chairs. No eligible wardrobes, shelves or drawer cabinets. There are research candidates for storage. |
| English | Product titles and colour labels are predominantly German. IKEA Germany supplies English pages for the same article numbers. |
| Retrieval | Live vectors contain images only, using Gemini Embedding 2, revision 2, 768 dimensions. Query text is embedded into the same space. Like/Pass adjusts ranking, and retrieved product facts ground the planning agent. |
| Image plus text | The producer and 80 saved enriched vectors already exist. The earlier comparison tied on precision, with a small category-recall gain. They remain unpromoted. |
| Photos | All 80 rights records remain unconfirmed. Current code returns 0 image URLs in `licensed_only`, or 78 in password-protected `classroom_demo`. The old local app uses the default mode without a password. After authorized login, the deployed catalogue returned 78 image URLs and three sampled photos loaded in Chrome. This checks delivery of image data, not every card interaction. |
| Maintenance | Existing acquisition, parsing, review, refresh and atomic catalogue/media/vector publication are merged. There is no configured official IKEA partner API. Earliest retained commercial observations start expiring on 29 December. |

Sources include [catalogue operation](catalogue-operator.md), [database integration](live-catalogue.md), [furniture support](furniture-support.md), [storage gaps](catalogue-source-gaps.md), [embedding profiles](product-profile-embeddings.md), [Thanh’s retrieval results](../eval/dev/furniture_retrieval_results.md) and [the enriched-vector comparison](../data/catalogue/product-profile-dev-2026-12-03/README.md). Some status paragraphs in these documents predate merged changes and need updating in this goal.

**Sourcing smoke checks completed during planning**

- Two sequential batches of ten different IKEA products each all returned HTTP 200 and parsed. They covered current categories, five wardrobes and five shelves. The storage batch returned dimensions, prices, image references and complete package enumeration for all ten. Existing two-second pacing and stop-on-denial rules were retained.
- Separate TORALD, HAUGA and JYSK ASTRUP requests also succeeded. Fetching creates unapproved candidates and does not establish complete source review or room fit.
- TORALD’s official German and English pages agreed on article `90493955`, assembled dimensions and EUR price. Chrome also loaded its product image.
- A plain postcode-stock request returned HTTP 401. Inspecting the website’s ordinary request identified its public client header. With that header, both browser and direct HTTP requests returned 200, and the existing stock parser accepted the exact article and postcode 80331. No login, private credential or challenge bypass was used.

These are small successful samples, not a guarantee against later rate limiting. Preserve receipts under `artifacts/catalogue-refresh/planning-*-20261216` and supporting captures under `.roomcraft-cache/planning-audit` in this worktree. No Neon write, paid model call or product implementation occurred.

**Suggested coverage**

These are selection targets. Adjust them when current sources show better options, while keeping storage coverage and the total meaningful. Count exact purchasable variants and report distinct families and sizes separately so colour variants do not hide missing choice.

| Product group | Existing | Add | Target |
| --- | ---: | ---: | ---: |
| Wardrobes | 0 | 20 | 20 |
| Shelves and bookcases | 0 | 32 | 32 |
| Chests of drawers and cabinets | 0 | 32 | 32 |
| Bedside and side tables | 7 | 20 | 27 |
| Complete beds | 6 | 18 | 24 |
| Desks | 6 | 20 | 26 |
| Chairs | 8 | 18 | 26 |
| Compact sofas, armchairs, benches, stools, poufs and footstools | 20 | 20 | 40 |
| Complete floor lamps | 10 | 10 | 20 |
| Clothes rails, coat/shoe storage and stationary trolleys | 11 | 20 | 31 |
| Coffee and open-storage tables | 12 | 10 | 22 |
| **Total** | **80** | **220** | **300** |

Prefer compact footprints, low prices, useful size alternatives and varied light/dark wood, neutral/coloured and metal finishes. Support Scandinavian, minimal, industrial and cosy queries without claiming that retailer facts certify a subjective style. Include complete bed/component costs. Avoid adding rugs, wall/ceiling lights, objects placed on furniture or transforming furniture that would require a new placement model.

**Implementation order**

1. **Recheck concurrent work and prove storage first.** Start from fresh main and preserve all existing local changes. Source a small pilot containing a sliding-door wardrobe, a hinged wardrobe, an open shelf, drawer storage and a JYSK item. Review the installed envelope, opening motion, anchoring and complete purchase before collecting hundreds. Reuse supported geometry and explicit human-use assumptions. Temporary assembly space stays outside permanent room clearance. Missing source measurements remain gaps, and automated review must stay labelled as automated.
2. **Connect the existing collection steps.** Extend the current commands only where needed to accept exact URL/article/category manifests and retain English, stock, image and manual evidence. Keep small sequential batches, receipts, saved successes, resumable missing work, time/size limits and stop-on-denial handling. Honour Retry-After and investigate failures. Prefer direct product HTML/JSON-LD and ordinary website stock responses, with browser inspection for specific gaps. Reuse the existing parser and operator stages instead of introducing a crawling platform.
3. **Add English and broader products.** Match official `/de/en/` text to the exact `/de/de/` article. Keep German-market prices, stock, delivery facts and original evidence. Prefer existing title/media/evidence fields for English display and retained source text. Add a shared field only if needed, without a general localisation framework. Use a short reviewed terminology glossary only for missing official wording, and label translated text accordingly. Apply it to all 80 existing products as well as every new product. Keep exact colour/size IDs and correct photos. JYSK needs its own delivery/stock evidence, never IKEA’s tariff.
4. **Prepare usable backend categories.** Wardrobe and shelf already have intake mappings. Add only necessary shared category/mapping support for further storage types, with generated contracts for B. A chest must not silently satisfy a wardrobe request. Reuse the existing wall-anchoring contract and return a clear request for confirmation when needed. Exercise it with authored room permissions through the backend. No frontend source/design edits are in this goal.
5. **Complete and compare embeddings.** Recheck Thanh’s latest work first and preserve his technical lead. Reuse the current producer, immutable bundle, cache and in-memory cosine ranking. Compare image-only against image plus sourced English name/category/colour/material/short description on a small registered development set covering the new categories. Keep numeric price, size, clearance and fit filtering in code. Promote enriched vectors only with recorded evidence supporting the choice, otherwise keep image-only and document the result. Never mix recipes or relabel old vectors. Regenerate only changed inputs, and produce the selected compatible vectors for the new products.
6. **Publish and verify.** Rehearse the exact reviewed bundle and rollback on disposable local PostgreSQL. Refresh the relevant old observations too. Test compatibility with the deployed API before touching the shared Neon head. If a schema change is necessary, stage the data until its compatible reader has merged and deployed. Preview against the actual Neon head, then publish catalogue, media and vectors atomically with both expected IDs and retain the previous bundle. Read it back through the current API. Configure the local demo’s ignored environment for the existing password-protected classroom-photo mode without changing UI code. Test category availability, exact colours/photos, English text, Like/Pass, cheaper alternatives and verified plans for representative compact and normal development rooms. Anchored products use explicit test permissions until B connects the control. Do not access frozen evaluation data.

The **€10 total cap** covers this expansion’s embedding generation, comparison and bounded live model smoke calls together, including retries and interruptions. Nam authorised this updated total after goal creation on 16 December. It is the current cap for implementation, superseding the original goal allowance. The cap is cumulative across restarts. Use the existing durable operator ledger. Check current model availability and pricing before spending. Do not alter reasoning/model settings or switch providers as part of this catalogue task.

**Overlap and review findings that affect this goal**

- [PR 53](https://github.com/SomethingGenAI/RoomCraft/pull/53) supplies the maintenance workflow. Luis’s sourced-field override fix is on main. Extend this implementation.
- [PR 50](https://github.com/SomethingGenAI/RoomCraft/pull/50) is Thanh’s merged retrieval evaluation. Its runner still loses output on a later failed call. Use or minimally repair resumable evidence collection only if that runner is needed for this comparison.
- Dennis’s [PR 60](https://github.com/SomethingGenAI/RoomCraft/pull/60) and [PR 61](https://github.com/SomethingGenAI/RoomCraft/pull/61) contain useful source leads and local demo products. They do not supply a reviewed production catalogue, stock/clearance evidence or Neon import. Check reusable source facts without merging the fixture adapters.
- Thanh’s [PR 79](https://github.com/SomethingGenAI/RoomCraft/pull/79) and [PR 86](https://github.com/SomethingGenAI/RoomCraft/pull/86) change checking policy. They disable the global walkway in the app policy, and 86 can remove generic use allowances. This changes the proposal’s verification claim and is not needed for catalogue expansion. Keep current main’s checks unless an explicit team decision changes them.
- [PR 83](https://github.com/SomethingGenAI/RoomCraft/pull/83) keeps Gemini embeddings and proposes an unrun provider comparison. It supplies no replacement catalogue or promoted retrieval model. [PR 90](https://github.com/SomethingGenAI/RoomCraft/pull/90) belongs to B’s Picks design. [PR 68](https://github.com/SomethingGenAI/RoomCraft/pull/68) and [PR 78](https://github.com/SomethingGenAI/RoomCraft/pull/78) overlap edit/category and budget handling. Preserve their work and recheck contracts when they merge.

**Completion and handoff**

Report prepared, source-reviewed, currently eligible, database-published and embedded counts separately. Report remaining category gaps plainly. A research candidate or a blocked wardrobe does not count as a usable plan option. Check wrong-variant translations/images, changed content hashes, stale stock, required parts, opening/anchoring boundaries, rejected unconfirmed walls and concurrent publication. Run relevant unit/integration checks, schema generation when changed and required full CI before the implementation PR is ready. Save development timing/cost results and limitations for the course reports, without claiming K1–K6 completion.

When the PRs are ready, include Thanh @SaiThanhma, Luis @LuisL02 and Nam @namtran3103 in the review handoff. Request GitHub reviews where allowed; GitHub does not allow an author to review their own PR, so record Nam’s own review/read-through explicitly in the description when he is the author. These are suggested review takeovers, except Nam’s explicit request to be included. Do not tag Akshat.

Publish focused reviewable PRs from Nam’s branches with commits by Nam Tran `<namtran3103@outlook.com>`. Update the existing catalogue/support/operator/English/embedding documentation and append AI usage evidence. No teammate-branch push, merge, force rewrite, photo-rights relabelling or UI redesign.

After implementation, reconcile existing Linear tickets, especially ROO-18/34/35/104/105/106/107/55/101; leave ROO-102/103 untouched under Nam’s later instruction, against the actual delivered work. Preserve owners and history, avoid duplicate tickets and distinguish implementation from human review and B integration. Send one simple GitHub handoff to the verified accounts Ishani `ani-ib`, Dennis `Dennis8644` and Zishan `zishanchen`. Describe any proposed division as a suggestion. Keep Thanh `SaiThanhma` informed about vectors and retrieval through the relevant existing handoff.

The B message should explain the practical flow. The user chooses a wardrobe or shelf. The app asks which wall may safely hold its fixings and sends the confirmed wall span for that exact item. The backend then checks that placement. Include a small request example, the resulting missing-confirmation message, English/photo fields and three testing steps. State that B’s control remains pending until they deliver it. Human wall suitability, missing physical measurements, photo rights and real-user testing remain human work.
