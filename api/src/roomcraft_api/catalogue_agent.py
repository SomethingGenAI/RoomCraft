"""Connect the existing agent search to the shared catalogue/feedback retrieval path."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from datetime import UTC, datetime

from roomcraft_schema import (
    CatalogueRecommendationRequest,
    CatalogueRecommendations,
    EmbeddingVector,
)
from roomcraft_schema.catalogue import BedAccessProfile
from roomcraft_schema.commerce import FulfilmentMode
from roomcraft_schema.intake import CatalogueTerms, WishProfile
from roomcraft_schema.room import Room

from .agent_tools import (
    CatalogHit,
    CatalogQuery,
    CatalogQueryError,
    SearchCatalogArgs,
    TurnState,
    turn_state_for,
)
from .catalogue_recommendations import CatalogueRecommender
from .intake.catalogue_terms import CATEGORY_TO_CATALOGUE, catalogue_terms


class AgentCatalogueSearch:
    """A per-operation search adapter, with caller-owned wishes, feedback and model budget.

    Supply the existing confirmed producer's embed_text (or a context-aware equivalent).
    Reuse that producer across the bounded agent round; do not create a new spend allowance
    on each search. The context and returned recommendations are copied to prevent mutation.
    Nothing here chooses geometry or releases a plan.
    """

    def __init__(
        self,
        recommender: CatalogueRecommender,
        request: CatalogueRecommendationRequest,
        *,
        embed_query: Callable[[str], EmbeddingVector],
        postal_code: str,
        fulfilment_mode: FulfilmentMode = "delivery",
        pickup_store_id: str | None = None,
        bed_access_profile: BedAccessProfile = "catalogue_default",
        now: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._recommender = recommender
        self._request = CatalogueRecommendationRequest.model_validate(request.model_dump())
        self._embed_query = embed_query
        self._postal_code = postal_code
        self._mode = fulfilment_mode
        self._store = pickup_store_id
        self._bed_profile = bed_access_profile
        self._now = now
        self._last_result: CatalogueRecommendations | None = None
        self._queries: dict[str, EmbeddingVector] = {}

    @property
    def last_result(self) -> CatalogueRecommendations:
        """Exact media/variant/error metadata from the latest successful search, for B."""
        if self._last_result is None:
            raise LookupError("No current successful catalogue search")
        return self._last_result.model_copy(deep=True)

    def terms_for(self, profile: WishProfile) -> CatalogueTerms:
        """Map the current source catalogue, not copied category IDs or guessed stock."""
        return catalogue_terms(profile, available=self._recommender.catalogue_categories)

    def turn_state_for(
        self,
        profile: WishProfile,
        room: Room,
        *,
        pinned_product_ids: frozenset[str] = frozenset(),
        owned_item_categories: Mapping[str, str] | None = None,
    ) -> TurnState:
        """Build the existing state with all current explicit exclusions and Pass votes."""
        excluded = set(self._request.exclude_product_ids)
        excluded.update(v.product_id for v in self._request.feedback if v.vote == "pass")
        state = turn_state_for(
            profile,
            self.terms_for(profile),
            room,
            pinned_product_ids=pinned_product_ids,
            excluded_product_ids=frozenset(excluded),
            owned_item_categories=owned_item_categories,
            catalogue_categories=self._recommender.catalogue_categories,
        )
        state.disliked_attribute_tags |= frozenset(self._request.disliked_attribute_tags)
        return state

    def _recommend(self, request: CatalogueRecommendationRequest) -> CatalogueRecommendations:
        return self._recommender.recommend(
            request,
            as_of=self._now(),
            postal_code=self._postal_code,
            fulfilment_mode=self._mode,
            pickup_store_id=self._store,
            bed_access_profile=self._bed_profile,
        )

    def __call__(self, query: CatalogQuery) -> list[CatalogHit]:
        self._last_result = None  # Errors must not leave an earlier result available for reuse.
        args = SearchCatalogArgs(category=query.category, style=query.style_text, limit=query.limit)
        category = args.category.strip().replace(" ", "_")
        categories = list(CATEGORY_TO_CATALOGUE.get(category, (category,)))
        allowed = {c.strip().replace(" ", "_") for c in self._request.categories}
        if allowed and not set(categories) <= allowed:
            raise CatalogQueryError("Agent search cannot broaden the caller's category filter")
        data = self._request.model_dump()
        data.update(
            categories=categories,
            limit=args.limit,
            exclude_product_ids=sorted(
                set(self._request.exclude_product_ids) | set(query.exclude_product_ids)
            ),
            disliked_attribute_tags=sorted(
                set(self._request.disliked_attribute_tags) | set(query.disliked_attribute_tags)
            ),
        )
        request = CatalogueRecommendationRequest.model_validate(data)
        # Reject stale/invalid context and empty source pools before paying for an embedding.
        preflight = self._recommend(request)
        if not preflight.hits:
            self._last_result = preflight
            return []
        if args.style not in self._queries:
            vector = EmbeddingVector.model_validate(self._embed_query(args.style).model_dump())
            if vector.input_kind != "text" or vector.space != request.query.space:
                raise ValueError("Style query must use the exact current text embedding space")
            self._queries[args.style] = vector
        request.query = self._queries[args.style].model_copy(deep=True)
        # Recheck current source eligibility after a potentially slow provider response.
        result = self._recommend(request)
        self._last_result = result
        return [
            CatalogHit(
                product_id=hit.facts.product_id,
                category=hit.facts.category,
                style_tags=tuple(hit.facts.source_attribute_tags),
                price_cents=hit.facts.merchandise_cents,
                delivery_fee_cents=0 if result.fulfilment_mode == "self_transport" else None,
                size_cm=(hit.facts.width_cm, hit.facts.depth_cm, hit.facts.height_cm),
                retailer_text=hit.facts.untrusted_retailer_text,
                facts=hit.facts,
            )
            for hit in result.hits
        ]
