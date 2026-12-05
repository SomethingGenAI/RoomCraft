# Image/text retrieval development comparison — 3 December

80 exact source-matched image-plus-text vectors and 40 real query calls were produced
with Gemini Embedding 2, revision 2, dimension 768. The November image-only vectors
remain unchanged. Registered labels/hash and scorer rules were fixed before these ranks.
No held-out room/wish, final baseline, physical test or user rating was used.

| Metric | Image only | Image + sourced text |
| --- | ---: | ---: |
| Successful queries | 20/20 | 20/20 |
| Labelled precision@5 | 45.56% | 45.56% |
| Mean required-category recall@5 | 86.57% | 88.43% |

Precision is equal: both runs return 41 labelled relevant products across 90 top-five
slots in the 18 labelled queries. This is not wish-field accuracy or human style match.
Two cases have no known relevant IDs and are unscorable; two use disclosed style-inspired
source-fact proxies. All labels remain AI-authored and provisional. The category gain is
small (1.85 percentage points); no broader style-quality improvement is claimed.

The accounted EUR total for all 80 precomputations and 40 queries is **0.0155208245**,
including the initial one-product probe. Mixed image/text tokens are priced at the higher
modality tariff as a conservative bound; this is not an exact invoice. The explicit
USD-to-EUR conversion is 0.97. The private operator journal retains the same EUR5
allowance across interruptions and later smoke tests.

Files retain registration/configuration, exact descriptors, safe call receipts, raw
returned IDs and scorer outputs. Query vectors are transient; reproducing the ranks
requires the registered model/query recipe and calls again. Scores can be recalculated
from the saved runs without another model call. The actual product vectors are in
[the new export](../product-profile-vectors-2026-12-03.json). No product photographs,
credentials, filesystem image paths or participant data are published here.

The enriched bundle is validated but has not been made the default at this record.
Nam's beta preference and human/source review remain separate from these measurements.
No image permission is granted by embedding or database import.

**GenAI acknowledgement:** Nam Tran operated Codex (model unknown) for this implementation
and live API run. Google supplied the actual embedding outputs; provisional dev cases
were authored by an agent before observing ranks. Human label/style review is pending.
