# Backend feedback handoff — updated 3 December 2026

Nam implemented the independently actionable backend/catalogue review work with AI assistance.
The frontend remains B-owned, following Nam’s explicit scope choice. The existing UI layout,
cards, interactions and navigation were not edited. No main merge or deployment was performed.

Dennis's published #14/#15 Photos/Furnish update (5ce64a5/897eb26) is now consumed through
A's prerequisite branches. The pre-existing empty wall-anchor permission default is retained;
no new UI source behavior was authored by A. Shared intake now accepts Ideas `shelf`/`lamp`
as request aliases, keeping canonical `shelving`/`lighting` output and protected requirements.
See the [request/response mapping](intake-catalogue-boundary.md). Changed-head review remains
with Nam (A), Dennis/Zishan (B); earlier #33 approval does not approve this new correction.

Approved #39 at 70153d5 is integrated into this #35 branch: one sequential EUR ledger
and the embedding hook reserve before each paid attempt; zero allowance sends no embedding
request. Zishan's published #36 integration is 251ba05; #38 is d84060a and his request-level
generation/retry/fallback ledger branch is 7699631. His #39 approval is for 70153d5.
B retains HTTP/session/UI wiring and cross-request concurrency. Nam's offline review of the
published B branch passed 193 focused tests and found three remaining evidence/error cases:
missing raw text counted raw-safe; nested generation retries absent from intake metrics; and
embedding spend exhaustion escaping plan_room instead of returning a spend-limit outcome.
See [round-6 evidence and B acceptance](pr-review-integration-round6-2026-12-03.md).

## One flow

The Ideas page sends wishes/style/must-haves to B’s existing POST /api/intake/messages.
That backend now reads categories from the configured real catalogue before calling the
model. A wardrobe remains unsupported in the current 80: a clothes rail is a reported
alternative, never an implicit replacement. Unsupported must-haves and unmeasured ownership
contradictions remain visible requirements instead of disappearing.

B supplies the current catalogue/media/vectors and a complete recommendation request with
the original query, full Like/Pass map, exact variants and preference revision. A’s
AgentCatalogueSearch connects the existing search_catalog callback to CatalogueRecommender.
It merges exclusions, applies feedback once, reuses text vectors within the operation and
rechecks eligibility after a slow embedding response. The same current feedback is used for
Picks replacements and Furnish. Invalid/stale input rejects; unavailable/empty data cannot
become invented products. B renders the result’s exact variant/media identity and rights status.

The existing agent proposes IDs and preferences. selection_from_agent inserts only current
eligible snapshots, preserves the original budget/owned references/must-have products/pins,
rechecks current Pass/attribute exclusions, maps product IDs to stable plan item IDs and
preserves the agent’s priority order (1 is most important). It clears old placements,
delivery and verification. B then builds the current verification context, resolves trusted
whole-order delivery, and calls the existing solve/check/recovery path. Only its exact current
passed result can be shown as verified; a retrieval/agent proposal is not acceptance.

The authored development example uses the existing scripted agent loop, six real products
and genuine stored query/image vectors. It independently verifies a 600 × 500 cm room with
250 cm ceiling and a EUR1,000 budget at **EUR304.94**, self-transport. NEIDEN includes its
mattress; KINNAHULT includes its bulb pack. The example is reproducible software evidence,
not a live model selection, browser integration, physical room measurement or UAT result.

## Using the backend

Use the same loaded catalogue for intake capabilities and planning. CATALOGUE_PATH defaults
to data/catalogue/expanded-beta-catalogue.json; the path is server configuration, never a
model/client tool argument. Intake loads structural source categories; current eligibility,
stock and delivery are checked separately for the real destination/fulfilment mode. A missing
or malformed catalogue returns HTTP503 before a paid language-model call. A DB-backed factory
may supply the same actual capabilities via the existing dependency boundary.

Construct CatalogueRecommender with operator-owned catalogue/media/compatible vectors and
Settings. Construct AgentCatalogueSearch with the current CatalogueRecommendationRequest,
destination/mode/store/bed profile and the existing confirmed producer’s embed_text callback.
The callback may include the current wish context; style text remains taste input only.
Use one bounded producer throughout the operation, so searches do not reset its spend/request
limits. A cached text vector does not bypass current product validation. Provider failures
propagate as unknown/error outcomes and clear the previous search result.

Use search.turn_state_for(profile, room, ...) to include current Pass and explicit exclusions
in the existing TurnState; measured ownership needs a caller-owned mapping to retained room
IDs. Pass/attribute exclusions are checked again at proposal/conversion, even for earlier hits.
See [owned-item and pin/Pass recovery](owned-pin-recovery.md) for that follow-up's contract.
ToolDispatcher(state, search=search) uses the existing four tools. search.last_result supplies
the full copied recommendation/media metadata for B’s cards; agent hits include exact variant,
configuration and trusted complete cost. Delivery-mode hit fees are None because order pricing
is resolved later. Explicit self-transport uses zero retailer delivery, with store stock unconfirmed.

After a complete round, call selection_from_agent(state, original_plan, catalogue, current_validation).
Reconstruct products/access sides, required IDs, trusted pins and delivery for that exact selection;
then use solve_with_recovery/solve_layout and independent verification as documented in the
[engine](../solver/README.md). Keep the existing three-revision bound and current release check.
Do not send a model-supplied catalogue, price, dimension, delivery quote or verification context.

Reproduce the authored backend flow from this branch:

    uv sync --locked
    uv run pytest api/tests/test_agent_catalogue_flow.py api/tests/test_catalogue_agent.py api/tests/test_live_catalogue_terms.py

The general [backend setup](backend-setup.md) covers Linux/macOS/WSL2, Windows smoke scope,
native OR-Tools and byte-exact LF checkouts. Migration logging now preserves existing request
loggers when run in-process, so the combined database tests retain K2/K6 request metrics.

## Remaining work and owners

| Owner | Work remaining |
| --- | --- |
| A with agents; Nam’s implementation credited separately | Maintain reviewed source/media/vector identities, current category/attribute mappings and backend tests; promote further products only with complete evidence. |
| A with humans; existing assignments retained | Source/measure installed wall gaps, fixings and wardrobe door/handle sweep; obtain photo-use conditions; judge style and perform physical/UAT work. |
| B: Zishan/Ishani, Dennis for UI | Connect real Picks/replacements/colour variants and full Like/Pass state to the same backend; preserve navigation state, handle errors/fallbacks and wire Furnish/verification display. |

All 80 photos still have unconfirmed use rights. The [source follow-up](catalogue-source-gaps.md)
lists exact wardrobe/shelf gaps and official media pages checked on 2 December. Temporary
assembly space is excluded from permanent clearance. No source evidence justified approving
new storage or adding new solver geometry in this review. Proposed theme hints remain a
separate audit; the recommendation path does not consume those aesthetic assignments.

ROO-101/102/103 remain open against their photo/visible/live-flow requirements. B’s desktop/mobile
acceptance must demonstrate exact initial/replacement photos, variant identity and prices,
Like/Pass effects in Furnish, state retained on return, honest exhaustion/provider/photo errors,
and invalidation after room/budget/pin/catalogue changes. No browser acceptance is claimed here.
The separate engineering demo stays stopped and unchanged; it is not this application integration.

Boundary reviewers: Nam/Luis (A), Zishan/Ishani (B), Dennis for later UI wiring; human review is
pending. Implementation/test evidence and contributions support course documentation; synthetic
software checks do not establish K4 human ratings, K5 UAT or full K6 medians. No held-out set was run.

## Review stack and measured software checks

| PR | Base | Scope |
| --- | --- | --- |
| [#33](https://github.com/SomethingGenAI/RoomCraft/pull/33) | Zishan’s #32 | Shared intake contracts and requirement/exclusion/ownership guards. |
| [#34](https://github.com/SomethingGenAI/RoomCraft/pull/34) | A’s #29, incorporating #33/#31/#32 | Runtime prerequisites, combined schemas/settings and preserved request logging. |
| [#35](https://github.com/SomethingGenAI/RoomCraft/pull/35) | #34 | Catalogue search/selection adapter, live intake capabilities and this handoff. |

All three remain unmerged to main and ultimately land sequentially after prerequisites and review.
#35 additionally contains the approved #39 accounting contract; B request/session attachment
is separate. Current PR states and head-specific approvals remain authoritative.
The existing A #18–23 and #26–29 branches carry the setup/LF fixes; B’s branches were not pushed.
Historical first-feedback local combined checks passed: 2,105 Python tests including all 20 PostgreSQL cases,
web build/lint/98 tests under Node22.22.2, generated schema freshness, Ruff/format, settings
JSON and whitespace. The standalone boundary has 87 focused passing regressions. The A
historical registry/acquisition checks pass 320 cases. A disposable core.autocrlf=true
checkout retained exact Git bytes for 51 catalogue/source files. Windows CI additionally
loads OR-Tools, solves a real CP-SAT case and tests portable schema/acquisition; the reviewed
catalogue integrity step runs when that artifact slice is present. Current CI results remain
on each PR; human review is separate from green automation.

Windows integrity initially exposed locale-dependent CP1252 decoding, which reproduced the
exact incorrect catalogue hash. Catalogue/vector/media JSON readers now parse UTF-8 bytes;
source/prompt text and schema exports use explicit UTF-8. Existing catalogue facts/hashes
remain unchanged. All nine reviewed-catalogue integrity tests passed on actual Windows with
core.autocrlf=true; see [Windows run](https://github.com/SomethingGenAI/RoomCraft/actions/runs/46897474825/job/143517721155).
The completed first feedback publication at 2c362cb and its updated A/dependency PRs
had successful CI checks. Later follow-ups have their own validation and review evidence.
ROO-101/102 remain In Progress; ROO-103 is In Progress with Akshat retained and Nam’s
implementation credited. ROO-18/55 comments record remaining source/B work.
