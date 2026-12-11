"""One catalogue retrieval path for Picks, replacements and grounded agent context.

Query embeddings come from B's confirmed producer. This module never calls a model,
chooses room coordinates or supplies an order quote.
"""

from __future__ import annotations

import json
from collections.abc import Collection, Mapping
from datetime import datetime

from roomcraft_schema import Plan, Room, VerificationContext
from roomcraft_schema.alternatives import AlternativeSearchLimits, AlternativeSearchResult
from roomcraft_schema.catalogue import BedAccessProfile, CatalogueFile
from roomcraft_schema.commerce import FulfilmentMode
from roomcraft_schema.embeddings import EmbeddingSpace, EmbeddingVector
from roomcraft_schema.media import CatalogueMedia
from roomcraft_schema.recommendations import (
    CatalogueRAGContext,
    CatalogueRecommendation,
    CatalogueRecommendationRequest,
    CatalogueRecommendations,
    GroundedCatalogueProduct,
    ProductFeedback,
)

from .alternatives import find_similar_for_less
from .catalogue import catalogue_snapshot_id, validate_catalogue
from .catalogue_media import CatalogueMediaIndex, photo_status
from .config import Settings
from .embedding_profiles import product_vector_issue
from .embeddings import CatalogueVectorIndex, blend_style, content_hash


class CatalogueRecommender:
    """Caller supplies operator-owned catalogue/media/vectors, never agent approvals."""

    def __init__(
        self,
        catalogue: CatalogueFile,
        media: CatalogueMedia,
        space: EmbeddingSpace,
        vectors: Mapping[str, EmbeddingVector],
        *,
        settings: Settings,
    ) -> None:
        self._catalogue = CatalogueFile.model_validate(catalogue.model_dump())
        self._media = CatalogueMedia.model_validate(media.model_dump())
        self._space = EmbeddingSpace.model_validate(space.model_dump())
        self._vectors = {
            product_id: EmbeddingVector.model_validate(vector.model_dump())
            for product_id, vector in vectors.items()
        }
        self._media_index = CatalogueMediaIndex(self._catalogue, self._media)
        self._products = {product.id: product for product in self._catalogue.products}
        self._snapshot = catalogue_snapshot_id(self._catalogue)
        self._media_hash = content_hash(self._media.model_dump_json().encode())
        self._like_weight = settings.catalogue_like_weight
        self._pass_weight = settings.catalogue_pass_weight

    def cheaper_edit(
        self,
        room: Room,
        source: Plan,
        context: VerificationContext,
        limits: AlternativeSearchLimits,
        *,
        target_item_id: str,
        as_of: datetime,
        bed_access_profile: BedAccessProfile,
        exclude_product_ids: Collection[str],
    ) -> AlternativeSearchResult:
        """Use the current product vectors for an explicitly cheaper item swap."""
        return find_similar_for_less(
            room,
            source,
            context,
            self._catalogue,
            self._vectors,
            self._space,
            limits,
            target_item_id=target_item_id,
            as_of=as_of,
            bed_access_profile=bed_access_profile,
            media={record.product_id: record for record in self._media.products},
            require_lower_item_price=True,
            exclude_product_ids=exclude_product_ids,
        )

    def recommend(
        self,
        request: CatalogueRecommendationRequest,
        *,
        as_of: datetime,
        postal_code: str,
        fulfilment_mode: FulfilmentMode = "delivery",
        pickup_store_id: str | None = None,
        bed_access_profile: BedAccessProfile = "catalogue_default",
    ) -> CatalogueRecommendations:
        """Revalidate current facts, mix bounded feedback, filter, rank and join exact photos."""
        request = CatalogueRecommendationRequest.model_validate(request.model_dump())
        if request.catalogue_snapshot != self._snapshot:
            raise ValueError("request refers to another catalogue snapshot")
        if request.query.space != self._space:
            raise ValueError("query must use the exact catalogue embedding space")
        self.validate_feedback(request.feedback)
        if not set(request.exclude_product_ids) <= self._products.keys():
            raise ValueError("exclusions must reference known product IDs")
        known_tags = {tag for product in self._products.values() for tag in product.style_tags}
        if not set(request.disliked_attribute_tags) <= known_tags:
            raise ValueError("disliked attributes must reference sourced catalogue tags")
        validation = validate_catalogue(
            self._catalogue,
            as_of=as_of,
            postal_code=postal_code,
            fulfilment_mode=fulfilment_mode,
            pickup_store_id=pickup_store_id,
            bed_access_profile=bed_access_profile,
        )
        eligible = {a.product_id: a.snapshot for a in validation.assessments if a.eligible}
        self.validate_feedback(request.feedback, eligible_product_ids=set(eligible))
        index = CatalogueVectorIndex(
            self._catalogue,
            validation,
            self._space,
            self._vectors,
            media={record.product_id: record for record in self._media.products},
        )
        feedback_vectors: dict[str, list[EmbeddingVector]] = {"like": [], "pass": []}
        for feedback in request.feedback:
            if feedback.product_id not in eligible:
                continue
            vector = self._vectors[feedback.product_id]
            feedback_vectors[feedback.vote].append(vector)
        query = blend_style(
            request.query,
            liked=feedback_vectors["like"],
            disliked=feedback_vectors["pass"],
            like_weight=self._like_weight,
            dislike_weight=self._pass_weight,
            created_at=as_of,
        )
        passed = {feedback.product_id for feedback in request.feedback if feedback.vote == "pass"}
        exclusions = passed | set(request.exclude_product_ids)
        for product in self._products.values():
            if set(product.style_tags).intersection(request.disliked_attribute_tags):
                exclusions.add(product.id)
        # Retrieve the full small pool before functional category/diversity truncation.
        ranked = index.rank(
            query,
            limit=max(1, len(self._products)),
            max_unit_price_cents=request.max_unit_price_cents,
            exclude_product_ids=tuple(exclusions),
        )
        categories = {category.strip().replace(" ", "_") for category in request.categories}
        supported = {product.category for product in self._products.values()}
        unsupported = [
            category
            for category in request.categories
            if category.strip().replace(" ", "_") not in supported
        ]
        filtered = [
            hit
            for hit in ranked.hits
            if not categories or self._products[hit.product_id].category in categories
        ]
        omitted = dict(ranked.excluded)
        for hit in ranked.hits:
            if hit not in filtered:
                omitted[hit.product_id] = "CATEGORY_FILTER"
        passed_families = {
            record.family_id
            for product_id in passed
            if (record := self._media_index.get(product_id)) is not None
        }
        liked_families = {
            record.family_id
            for feedback in request.feedback
            if feedback.vote == "like"
            if (record := self._media_index.get(feedback.product_id)) is not None
        }
        deferred_families = passed_families - liked_families

        def family(product_id: str) -> str:
            record = self._media_index.get(product_id)
            return record.family_id if record else product_id

        # A pass is not a hard family ban; other families lead when available.
        filtered.sort(
            key=lambda hit: (
                family(hit.product_id) in deferred_families,
                -hit.cosine_similarity,
                hit.product_id,
            )
        )
        hits = []
        seen_family_categories = set()
        for hit in filtered:
            product = self._products[hit.product_id]
            family_id = family(product.id)
            family_category = (family_id, product.category)
            if family_category in seen_family_categories:
                omitted[hit.product_id] = "SAME_FAMILY_DIVERSITY"
                continue
            if len(hits) >= request.limit:
                omitted[hit.product_id] = "RESULT_LIMIT"
                continue
            seen_family_categories.add(family_category)
            snapshot = eligible[product.id]
            record = self._media_index.get(product.id)
            choices = [
                product_id
                for product_id in self._media_index.variant_ids(product.id)
                if product_id in eligible
                and product_id not in exclusions
                and (
                    request.max_unit_price_cents is None
                    or eligible[product_id].price_cents <= request.max_unit_price_cents
                )
            ]
            hits.append(
                CatalogueRecommendation(
                    facts=GroundedCatalogueProduct(
                        product_id=product.id,
                        variant_id=product.variant_id,
                        category=product.category,
                        merchandise_cents=snapshot.price_cents,
                        width_cm=snapshot.w_cm,
                        depth_cm=snapshot.d_cm,
                        height_cm=snapshot.height_cm,
                        product_url=product.product_url,
                        source_attribute_tags=product.style_tags,
                        untrusted_retailer_text=product.title,
                        configuration_note=record.configuration_note
                        if record
                        else product.configuration_note,
                    ),
                    cosine_similarity=hit.cosine_similarity,
                    media=record,
                    photo_status=photo_status(record, as_of=as_of) if record else "missing",
                    compatible_variant_product_ids=choices or [product.id],
                    related_to_passed_family=family_id in deferred_families,
                )
            )
        return CatalogueRecommendations(
            catalogue_snapshot=self._snapshot,
            media_snapshot=self._media_hash,
            request_hash=content_hash(
                json.dumps(
                    {
                        "request": request.model_dump(mode="json"),
                        "postal_code": postal_code,
                        "fulfilment_mode": fulfilment_mode,
                        "pickup_store_id": pickup_store_id,
                        "bed_access_profile": bed_access_profile,
                    },
                    sort_keys=True,
                ).encode()
            ),
            preference_revision=request.preference_revision,
            space=self._space,
            status="ready" if hits else "empty",
            hits=hits,
            excluded=omitted,
            unsupported_categories=unsupported,
            available_categories=sorted(
                {self._products[product_id].category for product_id in eligible}
            ),
            fulfilment_mode=fulfilment_mode,
            postal_code=postal_code,
            pickup_store_id=pickup_store_id,
            bed_access_profile=bed_access_profile,
            assessed_at=as_of,
        )

    @property
    def embedding_space(self) -> EmbeddingSpace:
        """Exact runtime model/recipe identity, copied so callers cannot alter it."""
        return self._space.model_copy(deep=True)

    def validate_feedback(
        self, feedback: list[ProductFeedback], *, eligible_product_ids: set[str] | None = None
    ) -> None:
        """Cheap identity/provenance checks shared with planning before any embedding call."""
        for vote in feedback:
            product = self._products.get(vote.product_id)
            if product is None or product.variant_id != vote.variant_id:
                raise ValueError("feedback must reference the exact known product and variant")
            if eligible_product_ids is None or vote.product_id not in eligible_product_ids:
                continue
            vector = self._vectors.get(vote.product_id)
            if (
                vector is None
                or product_vector_issue(
                    product, vector, self._space, self._media_index.get(product.id)
                )
                is not None
            ):
                raise ValueError("feedback image vector is unavailable or stale")

    @property
    def catalogue_categories(self) -> frozenset[str]:
        """Source categories; per-request eligible categories remain in the result."""
        return frozenset(product.category for product in self._products.values())


def build_rag_context(result: CatalogueRecommendations) -> CatalogueRAGContext:
    """Give B's existing agent only the retrieved facts, with retailer text marked untrusted.

    B wraps the structured context in its versioned delimiter-aware prompts. Media source
    evidence, image bytes, similarity scores and embeddings need not consume model context.
    """
    result = CatalogueRecommendations.model_validate(result.model_dump())
    return CatalogueRAGContext(
        catalogue_snapshot=result.catalogue_snapshot,
        request_hash=result.request_hash,
        preference_revision=result.preference_revision,
        products=[hit.facts for hit in result.hits],
        available_categories=result.available_categories,
        fulfilment_mode=result.fulfilment_mode,
        delivery_cost_status="self_transport_stock_unconfirmed"
        if result.fulfilment_mode == "self_transport"
        else "complete_order_quote_required",
    )
