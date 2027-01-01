"""Database-backed browsing and style retrieval for the existing Picks/Furnish UI."""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from functools import lru_cache
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query

from roomcraft_schema import (
    CatalogueFile,
    CatalogueRecommendationRequest,
    EmbeddingVector,
    GroundedCatalogueProduct,
)
from roomcraft_schema.catalogue import CatalogueValidation
from roomcraft_schema.catalogue_api import (
    CatalogueProductView,
    CatalogueView,
    StyleRecommendationsRequest,
    StyleRecommendationsResponse,
)
from roomcraft_schema.commerce import FulfilmentMode
from roomcraft_schema.common import Id

from .api_cost import PlanCostLedger
from .catalogue import validate_catalogue
from .catalogue_bundle import CatalogueBundleStore, RetrievalBundle
from .catalogue_media import CatalogueMediaIndex, photo_status
from .catalogue_recommendations import CatalogueRecommender
from .catalogue_store import CatalogueStoreError
from .config import REPO_ROOT, Settings, get_settings
from .db import get_pool
from .embedding_provider import EmbeddingFailure, make_embedding_producer, matches_profile
from .embeddings import ImageEmbeddingCache
from .llm_client import plan_cost_ledger
from .planning_policy import check_policy

router = APIRouter(prefix="/catalogue", tags=["catalogue"])
PhotoDisplayMode = Literal["licensed_only", "classroom_demo"]
EmbedStyle = Callable[[str, PlanCostLedger], EmbeddingVector]
CatalogueData = tuple[CatalogueFile, RetrievalBundle]


@lru_cache(maxsize=4)
def _immutable_catalogue(bundle_id: str) -> CatalogueData:
    with get_pool().connection(timeout=5) as connection:
        return CatalogueBundleStore(connection).load(bundle_id)


def get_current_catalogue() -> CatalogueData:
    """Trusted facts come only from the selected database, with no fixture fallback."""
    try:
        with get_pool().connection(timeout=5) as connection:
            row = connection.execute(
                "SELECT snapshot_id, bundle_id FROM catalogue_head WHERE singleton=TRUE"
            ).fetchone()
        if row is None or row[0] is None or row[1] is None:
            raise CatalogueStoreError("EMPTY_CATALOGUE")
        catalogue, bundle = _immutable_catalogue(row[1])
        if bundle.catalogue_snapshot != row[0]:
            raise CatalogueStoreError("CURRENT_BUNDLE_MISMATCH")
        settings = get_settings()
        if bundle.space.provider != "google":
            raise CatalogueStoreError("UNEXPECTED_CATALOGUE_HEAD")
        if settings.embedding_profile != "gemini":
            selected_id = settings.embedding_bundle_id
            if selected_id is None:
                raise CatalogueStoreError("MISSING_RETRIEVAL_BUNDLE")
            _, selected = _immutable_catalogue(selected_id)
            selected.require_alternative(catalogue, bundle, settings.bedrock_embedding_space())
            bundle = selected
        # Cache only immutable catalogue evidence, never user taste or feedback. Each
        # caller receives its own copy; freshness is reassessed by the request handler.
        return catalogue.model_copy(deep=True), bundle.model_copy(deep=True)
    except Exception:
        # SQL/client exceptions may contain connection details. Do not return their text.
        raise HTTPException(
            503, "The furniture catalogue is unavailable. Try again later."
        ) from None


def get_style_embedder(
    settings: Annotated[Settings, Depends(get_settings)],
    data: Annotated[CatalogueData, Depends(get_current_catalogue)],
) -> EmbedStyle:
    _, bundle = data
    if not matches_profile(settings, bundle.space):
        raise HTTPException(503, "The style model configuration does not match the catalogue.")

    def embed(text: str, ledger: PlanCostLedger) -> EmbeddingVector:
        cache = ImageEmbeddingCache(REPO_ROOT / ".roomcraft-cache/image-embeddings")
        with make_embedding_producer(
            settings, cache, ledger=ledger, space=bundle.space
        ) as producer:
            return producer.embed_text(text)

    return embed


def product_views(
    catalogue: CatalogueFile,
    bundle: RetrievalBundle,
    validation: CatalogueValidation,
    *,
    as_of: datetime,
    photo_display: PhotoDisplayMode = "licensed_only",
) -> list[CatalogueProductView]:
    """Display exact variants and code-derived facts for currently eligible products.

    ``classroom_demo`` also returns the original URL of a photo whose rights are only
    unconfirmed; ``photo_status`` still says so. Restricted or expired photos stay hidden.
    """
    shown_statuses = (
        {"ready", "rights_unconfirmed"} if photo_display == "classroom_demo" else {"ready"}
    )
    media = CatalogueMediaIndex(catalogue, bundle.media)
    eligible = {a.product_id: a.snapshot for a in validation.assessments if a.eligible}
    views = []
    for product in catalogue.products:
        snapshot = eligible.get(product.id)
        if snapshot is None:
            continue
        record = media.get(product.id)
        status = photo_status(record, as_of=as_of) if record else "missing"
        price_observations = [product.price.evidence.observed_at]
        if product.assembly:
            price_observations.extend(
                part.price.evidence.observed_at for part in product.assembly.parts
            )
        views.append(
            CatalogueProductView(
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
                title=product.title,
                retailer_id=product.retailer_id,
                colour_label=record.colour_label if record else None,
                plan_finish=record.plan_finish.colours if record and record.plan_finish else None,
                image_url=record.photo.original_url
                if record and status in shown_statuses
                else None,
                image_alt=record.alt_text if record else product.title,
                photo_status=status,
                compatible_variant_product_ids=[
                    key for key in media.variant_ids(product.id) if key in eligible
                ],
                price_checked_at=min(price_observations),
                planning_snapshot=snapshot,
            )
        )
    return views


@router.get("", response_model=CatalogueView)
def browse_catalogue(
    data: Annotated[CatalogueData, Depends(get_current_catalogue)],
    settings: Annotated[Settings, Depends(get_settings)],
    postal_code: Annotated[str, Query(pattern=r"^[0-9]{5}$")] = "80331",
    fulfilment_mode: FulfilmentMode = "delivery",
    pickup_store_id: Id | None = None,
) -> CatalogueView:
    catalogue, bundle = data
    now = datetime.now(UTC)
    validation = validate_catalogue(
        catalogue,
        postal_code=postal_code,
        as_of=now,
        fulfilment_mode=fulfilment_mode,
        pickup_store_id=pickup_store_id,
        include_catalogue_use_clearance=check_policy().include_catalogue_use_clearance,
    )
    products = product_views(
        catalogue, bundle, validation, as_of=now, photo_display=settings.photo_display_mode
    )
    return CatalogueView(
        catalogue_snapshot=bundle.catalogue_snapshot,
        bundle_id=bundle.id,
        products=products,
        available_categories=sorted({p.facts.category for p in products}),
        excluded={
            a.product_id: [i.code for i in a.issues]
            for a in validation.assessments
            if not a.eligible
        },
        assessed_at=now,
    )


@router.post("/recommendations", response_model=StyleRecommendationsResponse)
def style_recommendations(
    request: StyleRecommendationsRequest,
    data: Annotated[CatalogueData, Depends(get_current_catalogue)],
    embed: Annotated[EmbedStyle, Depends(get_style_embedder)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> StyleRecommendationsResponse:
    catalogue, bundle = data
    if request.catalogue_snapshot != bundle.catalogue_snapshot:
        raise HTTPException(409, "The catalogue changed. Reload furniture suggestions.")
    if not request.style_text.strip():
        raise HTTPException(422, "Describe the style you want.")
    products_by_id = {p.id: p for p in catalogue.products}
    known_tags = {tag for p in catalogue.products for tag in p.style_tags}
    if (
        any(
            f.product_id not in products_by_id
            or products_by_id[f.product_id].variant_id != f.variant_id
            for f in request.feedback
        )
        or len({f.product_id for f in request.feedback}) != len(request.feedback)
        or not set(request.exclude_product_ids) <= products_by_id.keys()
        or not set(request.disliked_attribute_tags) <= known_tags
        or any(
            len(values) != len(set(values))
            for values in (
                request.categories,
                request.exclude_product_ids,
                request.disliked_attribute_tags,
            )
        )
    ):
        raise HTTPException(422, "The furniture preferences are invalid. Reload and try again.")
    try:
        vector = embed(request.style_text, plan_cost_ledger(settings))
        query = CatalogueRecommendationRequest(
            catalogue_snapshot=bundle.catalogue_snapshot,
            preference_revision=request.preference_revision,
            query=vector,
            categories=request.categories,
            limit=request.limit,
            feedback=request.feedback,
            exclude_product_ids=request.exclude_product_ids,
            disliked_attribute_tags=request.disliked_attribute_tags,
            max_unit_price_cents=request.budget_cents,
        )
        now = datetime.now(UTC)
        ranking = CatalogueRecommender(
            catalogue, bundle.media, bundle.space, bundle.vectors, settings=settings
        ).recommend(
            query,
            as_of=now,
            postal_code=request.postal_code,
            fulfilment_mode=request.fulfilment_mode,
            pickup_store_id=request.pickup_store_id,
        )
        validation = validate_catalogue(
            catalogue,
            as_of=now,
            postal_code=request.postal_code,
            fulfilment_mode=request.fulfilment_mode,
            pickup_store_id=request.pickup_store_id,
            include_catalogue_use_clearance=check_policy().include_catalogue_use_clearance,
        )
        wanted = {key for hit in ranking.hits for key in hit.compatible_variant_product_ids}
        products = [
            p
            for p in product_views(
                catalogue,
                bundle,
                validation,
                as_of=now,
                photo_display=settings.photo_display_mode,
            )
            if p.facts.product_id in wanted
        ]
        return StyleRecommendationsResponse(ranking=ranking, products=products)
    except EmbeddingFailure as exc:
        status = 429 if exc.code in {"SPEND_LIMIT", "PLAN_API_SPEND_LIMIT"} else 503
        raise HTTPException(
            status, "Style recommendations are unavailable. You can browse furniture."
        ) from None
    except (ValueError, CatalogueStoreError):
        raise HTTPException(
            422, "The furniture preferences are no longer valid. Reload and try again."
        ) from None
