# Independent style evaluation

Implemented for development inputs; no K4 superiority or human-rating result is claimed.
The product ranks with Gemini Embedding 2. This isolated evaluator uses
[LAION CLIP ViT-B/32](https://huggingface.co/laion/CLIP-ViT-B-32-laion2B-s34B-b79K)
at revision `1a25a446712ba5ee05982a381eed697ef9b435cf`, 512 dimensions, under the model
card's MIT licence. Its research/English-language limitations apply. It is not imported by
the product API, does not approve catalogue records, and cannot release a plan.

The optional `evaluation` dependency group supplies Torch, Transformers and Pillow. Exact
versions are in `uv.lock` and every vector space alongside Python/platform. The 605 MB
safetensors weights, configuration, tokenizer, preprocessing and model card all have pinned
SHA-256 hashes in [clip-model.json](data/clip-model.json). No pickle weights or remote model
code are loaded. Downloads are explicit; inference uses local files only.

```sh
uv sync --group evaluation
uv run --group evaluation python -m evaluation.style download-model
uv run --group evaluation python -m evaluation.style cache-candidates
uv run --group evaluation python -m evaluation.style score-dev --input path/to/dev-pairs.json
```

Caches and runs stay under ignored `.roomcraft-cache/` and `artifacts/evaluation/`.
`cache-candidates` reads previously acquired images and retains each candidate hash; it does
not fetch retailer pages or change review status. Style text vectors are not stored in the
image cache. Explicit comparison artifacts retain their input text and vectors; use authored,
nonpersonal development inputs. This CLI is not the frozen final-test runner.

## Measurement contract

`score-dev` accepts a JSON array of `StylePair` objects defined in [style.py](style.py). Each
pair supplies one exact English `style_text`, one `catalogue_snapshot`, Gemini `ranking_space`,
product/image hashes, per-slot allowed products and required slots. The `roomcraft`/`llm_only`
maps contain slot/product IDs, with retained source-evidence hashes. The caller must supply
actual comparable selections to use `provided_selections`; this metric checks pool/slot
consistency, not authenticity of model-selection evidence. Fixtures use `authored_smoke` and
cannot share a run with provided selections. Identical selections are useful smoke inputs.

- Images are EXIF-transposed, converted to RGB and processed with the pinned 224 px bicubic
  resize/centre crop/normalization. Inference is CPU float32, eager attention, eval mode, one
  thread and deterministic algorithms. Image bytes, model files, recipe and runtime bind caches.
- Text is the exact brief, without a prompt template or translation. Blank or over-77-token
  text is rejected without truncation. English is declared, not automatically detected.
  A reviewed English brief is needed before comparing non-English wishes.
- The score is **raw cosine** of unit vectors, including negative values. It is not the
  learned scaled logit, softmax or the separately named rescaled CLIPScore.
- Each selected item contributes once; repeated products count per slot. Each paired case
  contributes equally. Item counts/scores and deltas are retained. Optional omissions and
  image backgrounds can influence the metric and must be considered when interpreting it.
- Missing/stale selected images, mismatched provenance and invalid vectors fail the pair.
  Products are never silently dropped. Failed pairs stay in the denominator and make
  `higher_mean_all_requested` undefined. Setup failures abort before an aggregate is claimed.
  Inputs, vectors and model/runtime/code/lock hashes allow arithmetic to be inspected offline.

This metric does not inspect geometry. The K4 blind comparison still needs both selections
shown as independently verified layouts in the same viewer, with raw baseline geometry
failures retained separately. Human style/layout and blind-preference ratings remain separate.
Cosine is not a percentage, human rating, or proof of coherent room style.

## Actual observations, 28 November 2026

- **98/98** acquired furniture images produced valid independent CLIP vectors, zero failures.
  Run: `artifacts/evaluation/clip-images-20261128T201720974288Z`. Zero approved catalogue
  products remains the status; inference does not change it.
- BILLY scored **0.3423729626** for “A white bookcase with open shelves.” and **−0.0787793395**
  for “A red sports car on a highway.” This was one-image connectivity, not a style dev set.
  A 102-token input was rejected before model execution.
- `artifacts/evaluation/style-dev-20261128T201754938183Z` compares the same BILLY selection
  on both arms with zero delta. Neither arm came from the B agent or baseline generation.
  No superiority is established.
- **29 authored tests** cover negative cosine, repeated selections, invalid common pools,
  language/partition/brief mismatch, missing/stale/wrong-model vectors, invalid numerical
  output, cache conflicts, source-byte changes, model integrity and failure denominators.

The [registered development pairing](k4-pairing.md) and [gated final comparison adapter](final-comparison.md)
now derive these style inputs from common registered selections and captured evidence,
with raw baseline failures separate from verified presentation layouts. Their tests use
authored sources/vectors; no actual paired superiority result follows. Real paired
selections and blind-rating collection remain work.
This evaluation choice awaits methodology review by Nam/Luis and Ishani; it is not a new
product model or prompt promotion.
