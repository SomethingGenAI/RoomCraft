# Catalogue artifact index and validation scope

Start with the [80-product catalogue](expanded-beta-catalogue.json), its
[readable scope](expanded-beta.md), [dated review](expanded-beta-review-2026-11-30.json)
and [portable image vectors](expanded-image-vectors-2026-11-30.json). These are the
current engineering input and supporting records. None establishes physical fit, human
acceptance, current stock or a final checkout quote. The catalogue embeds its own policy.

The [machine-readable index](artifact-index.json) names every file and its validation
scope. The original inventory is **84 top-level files: 50 JSON and 34 Markdown**,
plus **150 candidate JSON records**, **seven component JSON records** and a component
README. The split adds this guide/index, the retrieval guide and an unchanged historical
README copy: **88 top-level files** in the combined tree. Source facts retain their original
paths and bytes; the old detailed README is preserved in [HISTORY.md](HISTORY.md).
The later `acquisition-evidence/` pair records the historical LISABO receipt and its
scope note. It is classified below, without changing source bytes or product approvals.

| Index group | Files | Role and checks |
| --- | ---: | --- |
| `current-catalogue` | 1 | Complete `CatalogueFile`; current 80 selections, content-bound approvals, fixed-time eligibility and purchase arithmetic. |
| `current-vectors` | 1 | Actual Gemini and independent CLIP values; exact catalogue, image and model binding. |
| `current-review` | 1 | Current byte hashes, recorded eligibility, category counts and purchase prices; selected contracts, not a full manifest schema. |
| `historical-catalogues` | 2 | The 3- and 20-selection snapshots remain usable historical inputs with their own policies and exact-basket delivery rules. |
| `historical-policy` | 1 | `beta-policy.json` belongs to the earlier beta. Its approval is checked against its own content. |
| `draft-policies` / `draft-heuristic` | 3 | Schema checks; both policies must remain unapproved. A valid heuristic is still a proposal. |
| `store-directory` | 1 | Dated source URL/time, unique IDs and valid links for 55 choices; no stock or service assertion. |
| `typed-history` | 7 | Selected nested values use real domain schemas; explicit paths and expected counts are listed in the index. |
| `historical-vector-receipts` | 3 | Cache/acquisition receipts, **not** portable vectors. JSON object checks only. |
| `historical-json` | 31 | Earlier acquisitions, observations and revision notes; JSON object checks only. |
| `historical-docs` | 31 | Earlier narrative, assumptions and policy decisions. Indexed, not semantically validated. |
| `operational-docs` | 5 | README, expanded scope, availability, refresh and component guidance. Indexed. |
| `index` | 2 | This guide and its explicit coverage registry. |
| `split-documentation` | 2 | Current retrieval guide and unchanged historical README; file coverage only. |
| `candidates/*.json` | 150 | `CatalogueProduct`, filename identity and null approval; the compiler must release zero solver snapshots. |
| `components/*.json` | 7 | Same unapproved lifecycle; these records are not standalone furnishings. |

## Reproducible checks

Run from the repository root, with the existing workspace dependencies:

```sh
uv run pytest api/tests/test_catalogue_artifacts.py evaluation/tests/test_catalogue_vector_artifacts.py
```

The checks need no credentials, PostgreSQL, model weights, retailer calls or ignored
`.roomcraft-cache` files. They do not read or run held-out evaluation data. The CLIP
test imports its existing evaluation schema and pinned model specification; it performs
no inference and requires no optional ML dependencies. Catalogue-only CI changes also
trigger the backend workflow.

New files must be classified; missing or duplicate index entries fail. Research family
additions require an explicit count update and automatically receive product-schema and
unapproved-lifecycle checks. Tests use the following **recorded instants**, not today's
clock, and separately prove that the same observations expire after the 720-hour policy:

| Snapshot | Instant (UTC) | Products | Home delivery at 80331 | Self-transport |
| --- | --- | ---: | ---: | ---: |
| Minimal | 2026-11-29 15:40:56.973355 | 3 | 3 | 3 |
| Alternatives | 2026-11-29 15:40:56.973355 | 20 | 20 | 20 |
| Expanded | 2026-11-30 18:44:53.926427 | 80 | 78 | 80 |

Both excluded delivery products are EKENÄSET variants `60506898` and `40517906`, with
recorded unavailable destination stock. Self-transport uses the explicit store choice
`ikea_de_066`; this mode does not assert store stock. Eligibility of individual selections
does not establish that a combined basket has an applicable quote or fits a particular room.

Purchase checks bind source amounts and required integer component quantities to compiled
selection totals. ÖKENSAND purchases two whole two-bulb packs for three sockets; the spare
bulb remains charged. These checks establish arithmetic consistency, not component
compatibility or electrical safety. The actual vector export contains one Gemini and one
CLIP image vector for each of the 80 exact product/image identities; model spaces, finite
values, dimensions and CLIP normalization use their existing schemas.

## What remains outside schema validation

The seven partially typed history files contain 75 registered payloads: 16 approvals,
24 dimension observations, five assembly recipes, ten availability observations, three
complete research products and 17 clearance records. Nested schemas are validated as part
of those values. Their surrounding research text, manual interpretation, revision-chain
semantics and recorded test claims do **not** thereby become validated.

The other 34 historical JSON records have no registered full research-manifest schema.
Parsing them as JSON objects only catches syntax/envelope damage. Hash consistency detects
changed bytes; neither hashes nor approvals authenticate the retailer, reviewer or
correctness of an interpretation. Product approvals here are dated automated source-review
assertions under Nam's delegation; human/physical review remains pending.

Earlier review manifests retain hashes of earlier catalogue/candidate versions. Later
bed-access and freshness-policy revisions changed some present files. Those historical
hashes must not be silently replaced with current hashes or compared as though they
describe the current revision. Only the **current expanded** review and vector export are
required to match their present catalogue bytes.

Some original pages, images, price responses and lamp/fixed-product acquisition manifests
exist only in ignored caches. The portable tests cannot replay or authenticate those
bytes. The committed catalogue retains source URLs, dates and excerpts, but that is a
material reproducibility limitation; tests must not relabel it as full source validation.

## Review split

Keep the runtime PR focused on the canonical catalogue, current review, portable vectors,
needed store metadata and operational documentation. The minimal snapshot can support an
earlier end-to-end core PR; the 20-product exact-quote stage is historical. Preserve the
remaining revision receipts, source research, draft policies and all unapproved research
records in a separate evidence PR, with this index and the corresponding tests.

The current stack keeps runtime facts with retrieval and historical records in this separate
evidence slice. The index covers the combined tree; earlier slices have their own scoped
artifact checks. Full CLIP validation belongs
with the evaluation module that owns `ClipVector`; the API artifact tests intentionally
do not import evaluation code. No evidence can be dropped merely to make CI green.

## Picks media/RAG integration

The separate PR #15-based Picks stack introduces seven catalogue artifacts: three media
files, two proposed-theme files and two authored RAG development/evidence files. They are
registered as three optional integration stages. The historical 88-file top-level inventory
above describes this evidence branch before those stages land; the complete union has 95.
Each stage may be absent, but once any of its files is installed all its files are required.
Unknown files and duplicate classifications still fail.

The feature stack's tests validate exact media/SKU/image joins, proposed-theme bindings and
the real-vector/independent-fit flow. This index adds portable file/envelope coverage; it
does not grant image rights, approve aesthetic labels or establish physical/UAT results.

## Bedrock image embeddings

The optional `bedrock-image-vectors-390` stage groups
[`bedrock-titan.json`](bedrock-2027-01-01/bedrock-titan.json) and
[`bedrock-cohere.json`](bedrock-2027-01-01/bedrock-cohere.json). Both exports cover the
390 products in the December 17 catalogue. Gemini remains the default.
