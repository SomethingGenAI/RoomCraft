# Picks photos and RAG backend handoff

**Historical PR26–29 handoff.** Its dated counts, checks and earlier ownership notes below
are preserved as implementation history. Use [the current database/API runbook](live-catalogue.md)
for the active flow. The unused proposed-theme runtime/schema/hints are now parked on
[PR28](https://github.com/SomethingGenAI/RoomCraft/pull/28); the
[historical gap analysis](../data/catalogue/picks-theme-coverage.md) remains available.
Real RAG continues to use source attributes and compatible image/text vectors, with no
theme-assignment filter or new agent tool. Nam (A) and Zishan/Ishani (B) own this boundary;
changed-head human review remains pending.

ROO-101/102 data/backend implementation, 1 December 2026. ROO-103 and Zishan's ROO-55
consume this work; their live application integration remains open.

The [2 December backend follow-up](pr-feedback-handoff.md) repairs setup/checkout issues and
connects the existing #31/#32 intake/agent to this retrieval path. Nam explicitly chose
backend/catalogue work only. B retains real card/variant rendering, complete navigation state
and Furnish wiring; ROO-101/102/103 remain open against their visible/live criteria.

## One flow

B maps the user's wishes and embeds the style query with the confirmed Gemini producer.
A retrieves current eligible products and exact-SKU media. The authored Scandinavian query
returns LISABO ash and PINNTORP pine as its initial chair candidates. B records Like/Pass
against the exact product/variant IDs. A recomputes recommendations from that current
feedback; changing colour changes the SKU, photo, price and eligibility. Picks replacements
and Furnish use the same preferences. B's agent proposes a selection; code resolves complete
purchases/delivery, solves and independently checks the room, budget and protected items.
Retrieval or a similarity score never authorises a verified plan.

The [real-vector headless example](../data/catalogue/picks-rag-flow-example.json) checks
six selections in an authored 600 × 500 cm room with a €1,000 budget: complete NEIDEN bed,
LAGKAPTEN/ADILS desk, LISABO chair, LACK side table, MULIG rail and KINNAHULT lamp with bulbs.
Independently checked total: **€304.94**, explicit self-transport. Stock remains unconfirmed;
travel/van costs are outside this mode. Selection is an authored first-ranked-per-category
proposal, not a live B agent/UI run, physical measurement or human style rating.

## Ready for integration

- **80 exact photo references** with source/hash/dimensions/alt text and assembly caveats.
  **21 source-linked variant groups** cover 46 records. Aesthetic family labels do not
  establish interchangeable sizes/categories.
- The [historical proposed coverage table](../data/catalogue/picks-theme-coverage.md)
  records the dated Scandinavian/minimal candidates and thinner areas. Its hint definitions
  and helper are archived in PR28, not active recommendation inputs. No products were added. MITTZON's cable-service
  space and other drawer/anchoring gaps remain unresolved.
- One retrieval library for Picks, replacements and Furnish: source-tag/unit-price filters,
  idempotent feedback, diversity and empty/error states. Real query/image vectors share the
  same Gemini model/revision/recipe; CLIP remains separate evaluation.
- Additive shared Pydantic/JSON/TypeScript contracts. The source catalogue, approvals and
  observation dates are unchanged; media and historical proposed aesthetics remain distinct.

Construct CatalogueRecommender from operator-owned catalogue/media/actual vectors and
Settings. Submit CatalogueRecommendationRequest with the current catalogue hash, query
vector, preference revision, exact feedback and optional category/price/tag filters. Pass
the current aware assessment time, destination, mode/store and bed-access profile.
build_rag_context returns compact retrieved facts for the existing agent. Reuse the same
confirmed embedding producer and cumulative spend budget throughout the operation.
Submit the original query vector; A applies the current feedback once, so B should not
pre-apply those same Likes/Passes before this call.

B rejects late responses using catalogue/media/request hashes and preference revision.
Returning between pages preserves B's full feedback map; a colour change replaces the
previous variant's vote. A Like is a soft style signal, never a purchase/must-have/pin.
Passed variants cannot recur; another family leads when available. Unsupported, expired,
empty or failed retrieval never produces invented furniture.

Use the result's current available_categories rather than PR #8's stand-in vocabulary.
“floor lamp” normalises to floor_lamp; broader table/nightstand roles need explicit B
mapping/clarification. Unknown hard attribute tags are rejected: vector negation and
incomplete source materials cannot prove a broad “no wood” exclusion. B wraps structured
retailer data in its existing versioned delimiter-aware prompts. The legacy per-product
delivery_fee_cents field cannot describe an order-priced basket; connect trusted order
resolution and never replace unknown delivery with zero.

## Still open

All current photo reuse rights are **unconfirmed**; none is labelled display-ready.
The official press-download page does not grant these product images for RoomCraft.
Humans resolve intended use, hosting/derivatives and attribution. Mutable image URLs also
do not authenticate newly downloaded bytes; permitted retrieval needs identity/hash/byte checks.

B connects Ideas PR #13, session feedback, real variant rendering, Furnish and the
agent/API endpoints. PR #15 still has its Ideas placeholder and fictional Picks/Furnish
fixtures. A's sole frontend edit is an empty wall_anchor_permissions default needed for
schema compatibility; it grants no permission and changes no design/workflow. Chrome
regression covers this existing draft flow, not real photos. ROO-101's visual criteria and
ROO-103's live-flow criteria therefore remain open.

Parallel photo-alignment PR #25 stays separate. This stack remains based on #15 and does
not replace #25's updated sample plan or projection work.

## Review and evidence

New review PRs are stacked on #15 with A #16–19 as prerequisites; they ultimately merge
sequentially into main. Teammate branches retain their ownership. PR #23 registers the
seven new catalogue artifacts as optional, complete integration stages.

| PR | Review base | Scope |
| --- | --- | --- |
| [#26](https://github.com/SomethingGenAI/RoomCraft/pull/26) | #15, with A #16–19 prerequisites | Dependency integration and the one empty wall-permission default. |
| [#27](https://github.com/SomethingGenAI/RoomCraft/pull/27) | #26 branch | Exact variant media/source/rights contracts. |
| [#28](https://github.com/SomethingGenAI/RoomCraft/pull/28) | #27 branch | Proposed themes and reproducible coverage. |
| [#29](https://github.com/SomethingGenAI/RoomCraft/pull/29) | #28 branch | Shared retrieval/feedback and RAG context. |

All four are draft review PRs. CI on the tested implementation head passed **1,903 Python
tests**, including 20 PostgreSQL cases; local web build/lint/91 tests and Chrome regressions
passed. ROO-101/102 remain In Progress with existing owners; ROO-103/55 retain their previous
owners/states, with backend handoff comments. No ticket's full visual/live acceptance is
claimed complete.

Current focused checks: `uv run pytest api/tests/test_catalogue_media.py api/tests/test_picks_media_artifact.py api/tests/test_catalogue_recommendations.py api/tests/test_catalogue_rag_flow.py`. The isolated theme tests remain archived with PR28.
Four actual authored Gemini query calls are retained in the [development receipt](../data/catalogue/picks-rag-dev-queries.json),
accounted at USD 0.0000248 using configured rates. The headless result is schema/source-bound
and independently rechecked. These are dev checks, not K4 human/CLIP quality results, K5 UAT
or a complete K6 median/cost result. No held-out evaluation, restamping, purchase or deployment
occurred. Final checks and separate human-review status are in the PR and [AI log](ai-usage.md).

| Owner | Remaining responsibility |
| --- | --- |
| A with agents; Nam's actual implementation credited | Maintain source/media/vectors, extend supported catalogue/rules with evidence, maintain checks and artifact registration. Proposed theme refinement stays separately on PR28. |
| A with humans; Akshat retains ROO-102 ownership | Resolve image permissions and missing use specifications; judge style/coherence; collect measured rooms, physical tests and real-user evaluation. |
| B: Zishan/Ishani, Dennis for UI | Reuse existing AI work, map categories, persist feedback/revisions, wire real variant rendering/Furnish and exact current verification. Dennis contact/review precedes later UI adaptation. |

Boundary reviewers: Nam/Luis (A), Ishani/Zishan (B); review remains pending. Assignments
do not replace Nam's implementation credit or establish individual grades.
