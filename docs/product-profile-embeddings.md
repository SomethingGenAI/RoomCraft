# Sourced product embedding profiles

**17 December — backend support:** recipe v2 combines each exact product photo with sourced
English name, category, colour, configuration and available material/description. The existing
producer, cache and cosine search accept this recipe while keeping image-only and older
profiles separate. Code still checks dimensions, placement, availability and budget.

Shared Neon already contains 390 products and both 390-vector sets. Image-only is active;
image-plus-text is stored but inactive. This backend PR supplies the compatible reader,
not a recipe promotion. Thanh retains retrieval lead and decides activation. The companion
catalogue PR preserves the publication and comparison evidence. No 390-product retrieval
quality improvement or human style rating is claimed.

The following v1 protocol/results are historical and retained for reproducibility.

Implemented and generated for the 80-product development catalogue; **not promoted at this record**. Shared contract
owners: Nam (A), Zishan/Ishani (B); their human review remains pending. The current immutable
80-image bundle and all historical vectors/receipts retain their original identities.

`image-sourced-profile-retrieval-v1` embeds one bounded `sourced-product-v1` descriptor and
one actual image. `image-raw-text-retrieval-v1` remains the image-only rollback/comparison
mode. Both use the same configured Gemini model/revision/dimensions; recipe equality is
required for queries, feedback and catalogue vectors. A new product recipe requires an
explicit producer choice, never a silent reinterpretation of legacy vectors.

The descriptor retains exact identity/source URL, source-backed name and category,
optional exact media colour/configuration, catalogue literal attribute tags, and explicit
retained `jsonld_material`/`jsonld_description` source values when present. It does not
parse arbitrary source prose, infer subjective styles, turn an oak-effect finish into oak
material or include whole retailer pages. Missing optional fields are omitted. Existing
source attributes remain observations awaiting human review, not new approvals. Prices,
stock, measurements, clearances and acceptance remain structured code checks. Numbers
inside an original sourced title/configuration are untrusted text, never verification facts.

All text uses NFC/whitespace normalization, sorted canonical JSON and HTML escaping in
`<retailer_data>` delimiters. There are per-field/attribute limits and a 4,096-byte UTF-8
total limit. Oversize descriptors fail explicitly rather than silently truncating changed
source content. `ProductEmbeddingInput` preserves the actual embedded descriptor plus its
SHA-256 and the image SHA-256. The vector source hash is SHA-256 of canonical JSON containing
the image/descriptor hashes; the cache key additionally binds provider/model/revision,
dimensions and recipe. IDs, variant/source URL, retained text or image changes invalidate
reuse. Timestamp-only refresh, price or rights changes reuse unchanged embedding input
while the independent catalogue/media/eligibility/bundle checks still bind current facts.

The producer uses the existing sequential request/retry/deadline/cache/spend machinery and
shared `PlanCostLedger`. Gemini reports aggregate prompt tokens without a reliable modality
price split: this implementation applies the **higher text/image tariff to all aggregate
tokens**, both for reservations and reported-token charges. This conservative accounting
upper bound is not an exact invoice. Unknown usage and failed attempts retain reservations;
rebuilding a producer cannot reset the shared ledger. Cache hits cost nothing. Never
construct a new allowance for each product/query or retry.

The existing immutable `RetrievalBundle` store needs no database migration for profile
vectors. Import validates exact descriptor/image/media/catalogue/recipe identity before
advancing pointers atomically. Legacy vectors serialize without the new optional field,
so old bundle hashes stay readable. Roll back by importing the preserved old bundle with
expected-current catalogue/bundle IDs; no record deletion, relabelling or overwrite.
The recommender uses profiles for ranking and exact Like/Pass feedback through its same
filters. The checked-cheaper library now accepts either mode, requiring current profile/media
provenance and the same independent fit and complete-basket savings checks. The backend query producer must be
constructed with the selected bundle recipe; its default remains image-only.

## Development comparison registered before ranks

[product-profile-dev-queries-v1.json](../data/catalogue/product-profile-dev-queries-v1.json)
contains 20 AI-authored provisional cases from source facts: categories, colours, materials,
appearance/construction, ambiguity, missing attributes and two disclosed style-inspired
source-fact proxies. No actual ranks were observed while authoring cases or scorer rules.
These labels require human review and do not measure subjective aesthetics or proposal K4.
No held-out wishes/rooms or final baseline were accessed.
The scorer uses `ProfileDevSet.id`, the SHA-256 of canonical validated JSON, to bind the
actual labels; preserve it before ranks as well as the raw source-file hash. The registered
canonical dev-set ID is `sha256:63805ba0bead36584c80c334e0ee7b075dada478d01710959d98dcb66a6e9d68`.

The versioned `score_profile_dev_run` function consumes a hash-bound dev set, exact catalogue
snapshot, explicit bundle/space and one run record per query. It reports fixed-denominator
P@5, relevant-ID recall@5, required-category recall@5 using **relevant** returned IDs,
successful-query coverage, latency and accounted query cost. Missing/failed queries score
zero on declared-label metrics. Two unsupported cases have no known relevant IDs and are
explicitly unscorable; inspect them for fabricated attributes. Relevance IDs stay fixed
before each comparison; do not relabel after seeing ranks. Record product precomputation
cost separately from query cost and retain sanitized failures and all reservations.

Compare both modes on the same eligibility date/destination and raw cosine top-five pool;
add a separate recommender run to assess family diversity and category filters. Use the
same confirmed text query bytes/settings and exact feedback for both recipes. Query
vectors must carry their actual producer recipe; do not relabel vectors as a shortcut.
Predeclared promotion rule: after human label review, promote only if all input identity
checks pass, both modes cover the same eligible products, all 20 queries execute, the profile
mode has no decrease in aggregate labelled P@5 or required-category recall@5, and no new
unsupported-attribute assertion/failure is introduced. Equal scores show no improvement;
retain image-only unless the team explicitly records a justified equal-quality tradeoff.
If coverage differs, report missing products and defer promotion instead of hiding them.

## Next operator procedure (parent executes live calls)

1. Freeze and record the descriptor/dev-set SHA-256, source catalogue/media hashes, pricing,
   provider revision and all byte/token/request/retry/time limits. Validate all descriptors
   before spending. Human/source/image-use reviews remain separate open gates.
2. Share one ledger for Nam's EUR5 **total** pass allowance, including generation/UI smoke,
   product embeddings, queries, retries and unknown usage. Configure the documented explicit
   USD-to-EUR conversion and configured producer USD/request bounds. The initial subtask
   made no paid calls; the subsequent live comparison is recorded below.
3. Use `GeminiEmbeddingProducer(settings, existing_cache, ledger=shared_ledger,
   recipe_id=PROFILE_RECIPE_ID)` and `embed_product(image_bytes, exact_product, exact_media)`.
   Resolve only locally acquired image files matching the already recorded hashes; no
   remote image fetch or automatic rights approval. Validate all identities before calls.
   Preserve failed call receipts even if the pass stops before export.
4. Write a **new** export using the existing `catalogue_snapshot_id`, `gemini_space`,
   `products[{product_id, gemini}]` format consumed by `read_bundle`. Each Gemini vector
   includes `product_input`; retain the complete actual descriptor and producer receipts.
   Never replace the November 30 image-only export. Import only after the entire export
   validates and any desired completeness requirement is satisfied. Parent owns database
   mutations/pointers and the paid allowance.
5. For each raw dev query, call `embed_text` with a producer carrying that mode's recipe and
   shared ledger, rank with that bundle's `CatalogueVectorIndex` and exact media mapping,
   and persist query-run latency/status/cost plus exact returned IDs. Use
   `score_profile_dev_run` on the predeclared hash. Retain both reports and compare against
   the promotion rule; publication and pointer promotion are parent/team actions.
6. Regenerate shared JSON/TypeScript after coordinating with the parent; run full Python,
   disposable PostgreSQL bundle/rollback tests and consumer build/lint. No app/demo restart
   or remote push is part of this subtask.

Official [Gemini Embedding 2 documentation](https://aistudio.google.com/docs/embeddings#embedding-aggregation)
was read through Chrome MCP on 3 December 2026. Direct text/image parts aggregate; separate
Content objects produce separate embeddings. Multimodal documents should omit a task
prefix; text search queries retain the documented search-result prefix. JPEG/PNG and the
shared 8,192-token bound are supported. The installed SDK's pure normalization is tested
to produce one Content with both parts. Capability evidence does not establish ranking gains.

## Operator command and actual development evidence

The bounded command uses the existing producer/index/scorer; it imports no database
data, changes no current pointer and never opens held-out inputs. Set reviewed model/pricing
and API_USD_TO_EUR in local configuration. Prepare a private JSON mapping of recorded
image hashes to already acquired local files. All 80 matching originals were found in
existing local caches for this run; no image was fetched or rehosted.

Run `uv run python -m roomcraft_api.profile_run --help` for the complete interface.
For this pass the registered dev-set hash is
`sha256:63805ba0bead36584c80c334e0ee7b075dada478d01710959d98dcb66a6e9d68`,
the image-path manifest is `.roomcraft-cache/product-profile-image-paths.json`,
cache `.roomcraft-cache/product-profile-vectors`, output
`.roomcraft-cache/product-profile-run-2026-12-03`, and the **shared EUR5 ledger** is
`.roomcraft-cache/nam-round7-api-allowance.json`.

Reuse the same ledger for later pass operations. Reservations are atomically journalled
before requests, so interrupted/unknown usage remains charged; changing the existing cap
or conversion is rejected. This private POSIX operator journal is separate from B's web
session design. It records no credentials, rooms or prompts. Source vectors and safe
development receipts are retained as evidence, not a goal-resume checkpoint.

On 3 December all 80 profile vectors and both 20-query runs completed. Aggregate labelled
precision@5 was equal at 45.56%; category recall was 86.57% image-only and 88.43% profile.
Accounted total EUR 0.0155208245 is a conservative estimate, not an invoice. Labels remain
provisional; this is not human style/K4 evidence. [Raw outputs, exact settings and limits](../data/catalogue/product-profile-dev-2026-12-03/README.md).

API query producers now use the selected bundle recipe and reject configured model/dimension
mismatches before constructing a provider. Profile publication/legacy rollback is tested
with PostgreSQL. Human review of labels, actual image permissions and beta-default choice
remain distinct from generating/importing these vectors.

## Historical 16 December expansion notes

The following dated result describes 300 products, before the 390-product publication.

**16 December update:** all [300 expanded products](../data/catalogue/student-room-2026-12-16/README.md) have both image-only and image-plus-text vectors. Recipe v2 uses the exact article's official IKEA Germany English material/description evidence when available; JYSK retains explicitly labelled English translation evidence. Names, categories, colours and configuration/source attributes are also included. Prices, dimensions, stock and fit remain structured code checks. The original 80 image vectors were reused unchanged.

The registered 18 provisional development queries favour image+text: precision@5 64.71%→68.24%, category recall92.86%→100%. The wardrobe query is unscorable because no wardrobe is eligible. These AI labels need human review; no K4/final KPI conclusion is made. Suggest promotion after a compatible reader deploys and Thanh reviews it. **Neon currently uses image-only 300**; the v2 bundle is staged. Existing cosine search and Like/Pass support either matching recipe; no database migration or second RAG service is needed.

