# Image retrieval and checked alternatives

**17 December — current:** shared Neon has 390 active image-only vectors and 390 stored,
inactive image-plus-sourced-English-text vectors. The previous 300 vectors in each recipe
were reused. Thanh decides enriched-recipe activation after compatible reader deployment
and review. [Current catalogue/evidence](student-room-2026-12-17/README.md).

The dated 300/80-product descriptions below are historical; original files stay unchanged.

**16 December:** shared Neon now serves the [300-product image-only bundle](student-room-2026-12-16/README.md). Matching image-plus-English-text vectors and comparison evidence are staged pending compatible reader deployment and Thanh review. The remaining 80-product description below is historical; original files stay unchanged.

An optional [sourced image/text profile recipe](../../docs/product-profile-embeddings.md)
is implemented and tested offline. Its 20-query source-bound development labels are
provisional, registered before ranks. No profile vectors or promotion are claimed here;
the existing image-only export remains unchanged and provides reproducible rollback.

The current 80-selection file includes actual Gemini image vectors and independent CLIP
vectors with source hashes/model identities. They were acquired before this review split;
no new inference or retailer observation is claimed. The two spaces are incompatible and
must not be mixed. CLIP is for independent evaluation; its evaluator follows separately.

`CatalogueVectorIndex` ranks only currently eligible products with a matching catalogue
snapshot, model space and image hash. A text/image query must use the same Gemini space.
`blend_style` combines validated vectors for taste; ranking and unit-price filters propose
candidates, not fit or delivered savings. B supplies the taste/query and selected product IDs.

`find_similar_for_less` checks candidates with the actual solver, independent checker
and complete order cost, retaining required/owned/pinned items and assemblies. An unquoted,
stale, unfitting or more expensive complete basket cannot become a checked cheaper result.
These functions are libraries; the production HTTP/agent/UI wiring is not included here.

The optional operator image command is `uv run python -m roomcraft_api.embedding_provider
--help`. Its model/revision, dimensions, timeouts, retries, byte/token/request and spend bounds
come from settings. It requires confirmed provider access and a source-bound local image.
Cache reuse requires the same content/model identity. Never put credentials in a catalogue
or vector export. Ordinary tests and reading the exported vectors require no model key.

The current artifact tests validate complete catalogue approval hashes, dated eligibility,
expiry, required bulb-pack arithmetic, Gemini vector schemas/image/model identity and the
store directory. Full CLIP schema validation belongs with its evaluation types. Original
raw acquisition images/manifests and price responses are partly in ignored local caches; a
fresh checkout cannot replay all those bytes. Hashes and source excerpts are not proof of
retailer truth, physical usability or human review.

Human review, wardrobe/shelf specifications, production Neon population and multiple-retailer
coverage remain open. See [the product list](expanded-beta.md) and [support guide](../../docs/furniture-support.md).
