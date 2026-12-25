"""Versioned sourced product documents; no inferred styles, materials or model instructions."""

from __future__ import annotations

import hashlib
import html
import json
import re
import unicodedata
from urllib.parse import urlsplit

from roomcraft_schema.catalogue import CatalogueProduct
from roomcraft_schema.embeddings import EmbeddingSpace, EmbeddingVector, ProductEmbeddingInput
from roomcraft_schema.media import ProductMedia

IMAGE_RECIPE_ID = "image-raw-text-retrieval-v1"
PROFILE_RECIPE_ID = "image-sourced-profile-retrieval-v1"
ENGLISH_PROFILE_RECIPE_ID = "image-sourced-profile-retrieval-v2"
DESCRIPTOR_VERSION = "sourced-product-v1"
MAX_DESCRIPTOR_BYTES = 4096


def _text(value: str, limit: int = 500) -> str:
    # Deterministic normalization; reject excess instead of silently discarding source changes.
    normalized = " ".join(unicodedata.normalize("NFC", value).split())
    if not normalized or len(normalized.encode("utf-8")) > limit:
        raise ValueError("empty or oversized sourced descriptor field")
    return normalized


def product_descriptor(
    product: CatalogueProduct,
    media: ProductMedia | None = None,
    *,
    recipe_id: str = PROFILE_RECIPE_ID,
) -> str:
    """Serialize existing source fields only, delimiting all retailer text as data.

    Material/description are accepted only from retained JSON-LD fields in existing
    source-attribute evidence, never from arbitrary prose or an appearance-as-material guess.
    Literal catalogue tags remain labelled attributes; they are not subjective style ratings.
    """
    if recipe_id not in {PROFILE_RECIPE_ID, ENGLISH_PROFILE_RECIPE_ID}:
        raise ValueError("unsupported product descriptor recipe")
    product = CatalogueProduct.model_validate(product.model_dump())
    if product.identity_evidence is None or product.category is None:
        raise ValueError("product descriptor needs sourced identity and category")
    if product.identity_evidence.url != product.product_url:
        raise ValueError("identity evidence must refer to the exact product source")
    if media is not None:
        media = ProductMedia.model_validate(media.model_dump())
        if (media.product_id, media.retailer_id, media.variant_id, media.product_url) != (
            product.id,
            product.retailer_id,
            product.variant_id,
            product.product_url,
        ):
            raise ValueError("descriptor media must match the exact product variant")
    attributes = sorted(set(product.style_tags))
    if len(attributes) > 32:
        raise ValueError("too many product descriptor attributes")
    fields: dict[str, object] = {
        "version": "sourced-product-v2"
        if recipe_id == ENGLISH_PROFILE_RECIPE_ID
        else DESCRIPTOR_VERSION,
        "product_id": product.id,
        "retailer_id": product.retailer_id,
        "variant_id": _text(product.variant_id, 160),
        "source_url": str(product.product_url),
        "name": _text(product.title, 960),
        "category": _text(product.category, 160),
    }
    if attributes:
        fields["source_attribute_tags"] = [_text(tag, 100) for tag in attributes]
    if media and media.colour_label:
        fields["colour_label"] = _text(media.colour_label, 640)
    configuration = media.configuration_note if media and media.configuration_note else None
    configuration = configuration or product.configuration_note
    if configuration:
        fields["configuration_note"] = _text(configuration, 1000)
    # The existing acquisition evidence retains these exact JSON-LD values when available.
    retained: dict[str, set[str]] = {"jsonld_material": set(), "jsonld_description": set()}
    english: dict[str, set[str]] = {key: set() for key in retained}
    for evidence in product.use_evidence:
        try:
            record = json.loads(evidence.excerpt)
        except ValueError:
            continue
        if not isinstance(record, dict) or not isinstance(record.get("retained_fields"), list):
            continue
        source = urlsplit(str(evidence.url))
        official_english = (
            recipe_id == ENGLISH_PROFILE_RECIPE_ID
            and product.retailer_id == "ikea_de"
            and source.scheme == "https"
            and source.netloc == "www.ikea.com"
            and not source.query
            and not source.fragment
            and re.fullmatch(
                r"/de/en/p/[a-z0-9-]+-s?" + re.escape(product.variant_id) + r"/?", source.path
            )
            and record.get("language") == "en"
            and record.get("method") == "official_ikea_germany"
            and record.get("article_number") == product.variant_id
        )
        if evidence.url != product.product_url and not official_english:
            continue
        for field in record["retained_fields"]:
            if (
                not isinstance(field, dict)
                or not isinstance(field.get("id"), str)
                or field["id"] not in retained
            ):
                continue
            value = field.get("value")
            if isinstance(value, str):
                target = english if official_english else retained
                target[field["id"]].add(_text(value, 1500 if official_english else 1000))
    for source_id, key in (
        ("jsonld_material", "source_material"),
        ("jsonld_description", "source_description"),
    ):
        values = english[source_id] or retained[source_id]
        if values:
            fields[key] = sorted(values)
    canonical = json.dumps(fields, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    descriptor = "<retailer_data>" + html.escape(canonical, quote=False) + "</retailer_data>"
    if len(descriptor.encode("utf-8")) > MAX_DESCRIPTOR_BYTES:
        raise ValueError("product descriptor exceeds its UTF-8 byte bound")
    return descriptor


def product_embedding_input(
    product: CatalogueProduct,
    media: ProductMedia | None = None,
    *,
    recipe_id: str = PROFILE_RECIPE_ID,
) -> ProductEmbeddingInput:
    """Bind the exact canonical descriptor to the recorded image content."""
    if product.image_sha256 is None:
        raise ValueError("product descriptor needs an image hash")
    if media and (media.photo is None or media.photo.source_hash != product.image_sha256):
        raise ValueError("product descriptor photo must match the current image hash")
    descriptor = product_descriptor(product, media, recipe_id=recipe_id)
    return ProductEmbeddingInput(
        image_hash=product.image_sha256,
        descriptor_hash="sha256:" + hashlib.sha256(descriptor.encode("utf-8")).hexdigest(),
        descriptor_text=descriptor,
    )


def product_vector_issue(
    product: CatalogueProduct,
    vector: EmbeddingVector,
    space: EmbeddingSpace,
    media: ProductMedia | None = None,
) -> str | None:
    """Check product provenance for both immutable modes; never relabel old vectors."""
    if vector.space != space:
        return "WRONG_SPACE"
    if space.recipe_id not in {PROFILE_RECIPE_ID, ENGLISH_PROFILE_RECIPE_ID}:
        # Other pre-existing recipes remain readable as image-only spaces.
        if vector.input_kind != "image":
            return "WRONG_INPUT_KIND"
        return None if vector.source_hash == product.image_sha256 else "STALE_IMAGE"
    if vector.input_kind != "image_text" or vector.product_input is None:
        return "WRONG_INPUT_KIND"
    if vector.product_input.image_hash != product.image_sha256:
        return "STALE_IMAGE"
    if vector.source_hash != vector.product_input.source_hash:
        return "STALE_DESCRIPTOR"
    try:
        expected = product_embedding_input(product, media, recipe_id=space.recipe_id)
    except ValueError:
        return "STALE_DESCRIPTOR"
    return None if vector.product_input == expected else "STALE_DESCRIPTOR"
