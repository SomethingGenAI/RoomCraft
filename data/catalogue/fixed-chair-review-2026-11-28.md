# Fixed-chair source review — 28 November 2026

Eight exact IKEA Germany variants supplement the original 98 candidates: **106 candidates
(99 IKEA, 7 JYSK), 0 approved products**. This is AI source curation pending human review.
The earlier acquisition/construction manifests remain unchanged historical batches.

**Subsequent enrichment:** [the clearance revision](chair-clearance-enrichment-2026-11-28.json)
now gives these eight candidates a named, unapproved rear-use assumption of
max(ceil(assembled depth), 60 cm). Front and lateral zero values concern fixed mechanical
extension only. [Research](clearance-heuristics.md) records the human-space limitations.
All eight now also have actual Gemini and independent CLIP vectors; see the current
[catalogue overview](README.md). The observations below describe the original source-review
batch, when clearance and embeddings were still absent; they are retained as historical evidence.

The [batch manifest](fixed-chair-review-2026-11-28.json) retains each exact product URL,
retrieval time, page/image/manual hashes, parser hashes, candidate hash and inspected PDF pages.
All eight pages parsed successfully through the existing importer. Each supplies assembled
dimensions, an ordinary EUR offer, generic availability text, package measurements/weight and
an image. None establishes destination stock or approved delivery.

| Exact variant | Source width × depth × height (cm) | Observed price | Linked construction manual |
| --- | --- | --- | --- |
| [HAUGA grey, 305.767.17](https://www.ikea.com/de/de/p/hauga-stuhl-grau-30576717/) | 40 × 49 × 87 | €29.99 | AA-2407758-1, 12 pages |
| [HAUGA white, 105.767.18](https://www.ikea.com/de/de/p/hauga-stuhl-weiss-10576718/) | 40 × 49 × 87 | €29.99 | AA-2407758-1, 12 pages |
| [LISABO ash, 004.572.35](https://www.ikea.com/de/de/p/lisabo-stuhl-esche-00457235/) | 46 × 51 × 80 | €39.99 | AA-2174482-10, 8 pages |
| [LISABO black, 604.467.86](https://www.ikea.com/de/de/p/lisabo-stuhl-schwarz-60446786/) | 46 × 51 × 80 | €39.99 | AA-2174482-10, 8 pages |
| [PINNTORP light brown, 005.904.80](https://www.ikea.com/de/de/p/pinntorp-stuhl-hellbraun-lasiert-kiefer-00590480/) | 42 × 49 × 90 | €49.99 | AA-2423708-2, 12 pages |
| [PINNTORP black, 006.351.67](https://www.ikea.com/de/de/p/pinntorp-stuhl-schwarz-lasiert-kiefer-00635167/) | 42 × 49 × 90 | €34.99 | AA-2423708-2, 12 pages |
| [SANDSBERG black, 306.054.23](https://www.ikea.com/de/de/p/sandsberg-stuhl-schwarz-30605423/) | 39 × 47 × 77 | €12.00 | AA-2549283-1, 12 pages |
| [SANDSBERG white, 106.054.24](https://www.ikea.com/de/de/p/sandsberg-stuhl-weiss-10605424/) | 39 × 47 × 77 | €12.00 | AA-2549283-1, 12 pages |

Prices are dated public-page observations excluding delivery; the two PINNTORP prices differ
in their exact source offers and were not harmonised across variants. Width/depth axes are
retained from the source, not estimated from pictures. Seat dimensions remain distinguishable
from the overall envelope in the evidence excerpts.

## What the source review establishes

Codex visually inspected all 44 pages across the four unique manuals and the eight product
images. Both variants in each family link to separately retrieved, byte-identical manuals.
The diagrams show complete four-leg chairs with fixed seats and backrests. There is no
folding, swivel or recline mechanism in the assembly sequence. Records now classify the
bare assembled chair as complete and freestanding, with the open edge opposite the backrest
as its canonical front approach. These are explicitly labelled AI interpretations, not
retailer quotations or human approvals.

**The `clearance` field remains `null` for all eight.** A fixed chair frame still needs space
for sitting, standing and, when paired with a desk/table, pulling the whole chair back. The
manuals do not quantify those envelopes. A front approach classification does not settle
them, and neither chair depth nor a generic walkway width supplies the missing evidence.
The category use policy and real-room checks must address this before approval.

The configuration excludes cushions, tables/desks, assembly tools and optional floor pads.
HAUGA/PINNTORP source notes require a separate screwdriver; SANDSBERG's manual depicts
separate screwdriver, hammer and adjustable wrench. These assembly requirements remain
visible in the evidence. No claim is made that every household already owns the tools.

## Remaining gaps and validation

All eight lack reviewed clearances, agreed style tags, destination stock, a reviewed delivery
rule and product approval. Policy approval is also absent. Their eight images were acquired,
hashed and visually inspected; embeddings were **not** generated in this batch. The existing
98 image embeddings are unchanged. No model calls, physical measurements, ergonomic tests or
human reviews were performed.

Validation parsed all 106 candidates through the shared schema, checked manifest/source/image/
manual hashes, confirmed the exact manual links occur in each source page, checked positive
assembled dimensions/nonnegative prices and verified zero eligible products or released
snapshots using an explicitly unapproved diagnostic policy. All eight retained `clearance: null`
and `approval: null`; the eligibility checker reported missing clearance for each.

The catalogue, source parser, refresh and packaging regression suites passed: **141 tests**
(`.venv/bin/python -m pytest api/tests/test_catalogue.py api/tests/test_catalogue_sources.py
api/tests/test_catalogue_refresh.py api/tests/test_catalogue_packaging.py`). JSON settings
validation and the whitespace check also passed. The local diagnostic result is
`artifacts/catalogue-review/fixed-chair-assessment-2026-11-28.json`. No product code was changed.

Full pages, PDFs, rendered contact sheets, image files and retrieval receipts are ignored in
`.roomcraft-cache/catalogue-fixed-chairs-2026-11-28/`; the repository stores the concise
evidence/manifest rather than redistributing those assets.
