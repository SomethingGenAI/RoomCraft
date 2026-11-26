"""Style-based product retrieval (RAG step of the agent's ``search_catalog``).

Proposal section 5/7: each product's embedding is computed once and stored; the user's style
lives in the same vector space; similarity search runs in memory with cosine similarity because
the catalogue is small (80-120 products). Plain Python is enough at that size.

Code decides eligibility; the embedding only ranks what code allowed:

1. Hard filters in code: eligible products only (all required fields verified), category,
   maximum price, maximum footprint (0 or 90 degree rotation) and height.
2. Dislikes are filtered by words in tags and text, not by vectors; a disliked material
   ("wood") also excludes its specific materials ("oak", "pine", ...), see MATERIAL_GROUPS.
   Measured on 26 Nov 2026: gemini-embedding-2 gives cosine 0.845 between "cosy, warm wood"
   and "not cosy, no warm wood" (word2vec practice: similar context, not similar meaning).
3. The rest is ranked by cosine similarity to the style vector; swipes shift that vector
   towards liked and away from disliked products.

Vectors are reused only while the product's style text, tags and the embedding model are
unchanged (add-catalog-product skill). ``StyleProduct`` is a v1 stand-in until the catalogue
(ROO-18) defines product records; v1 embeds style text because no product images exist yet.
Retailer text is embedded but never sent to a prompt from here; the agent sees it only as
``untrusted_retailer_text``.
"""

from __future__ import annotations

import hashlib
import math
import re
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field

from .agent_tools import CatalogHit, CatalogSearch, SearchCatalogArgs

Vector = list[float]
Embedder = Callable[[list[str]], list[Vector]]


class StyleIndexError(ValueError):
    """Bad embedding input or output, e.g. zero vectors or mismatched dimensions."""


@dataclass(frozen=True)
class StyleProduct:
    """Catalogue fields style search needs. Only validated catalogue data goes in here."""

    product_id: str
    category: str
    style_tags: tuple[str, ...]
    style_text: str  # name and retailer description: untrusted text, embedded only
    price_cents: int
    width_cm: int
    depth_cm: int
    height_cm: int
    eligible: bool  # every required field present and verified (AGENTS.md)
    delivery_fee_cents: int = field(kw_only=True)  # unknown is not free: required

    def embedding_input(self) -> str:
        """Style only. Category is filtered in code, and leaving it out sharpens style contrast
        within a category (26 Nov 2026, 8 synthetic products: top-1 5/6 -> 6/6, mean margin
        +0.063 -> +0.073). Provisional until measured on the dev set."""
        return f"Style: {', '.join(self.style_tags)}. {self.style_text}"


@dataclass(frozen=True)
class Ranked:
    product: StyleProduct
    score: float


def _normalise(vector: Sequence[float]) -> Vector:
    norm = math.sqrt(sum(x * x for x in vector))
    if not norm or not all(math.isfinite(x) for x in vector):
        raise StyleIndexError("embedding is zero or not finite")
    return [x / norm for x in vector]


def _dot(a: Sequence[float], b: Sequence[float]) -> float:
    if len(a) != len(b):
        raise StyleIndexError(f"dimension mismatch: {len(a)} vs {len(b)}")
    return sum(x * y for x, y in zip(a, b, strict=True))


def _mean(vectors: Sequence[Vector]) -> Vector:
    return [sum(column) / len(vectors) for column in zip(*vectors, strict=True)]


def content_hash(product: StyleProduct, model: str) -> str:
    text = f"{model}\n{product.embedding_input()}"
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


# A disliked material also excludes the specific materials under it: "nothing made of wood"
# must exclude an oak desk whose text never says "wood" (live check, 26 Nov 2026). Only an exact
# group name expands; a phrase such as "black metal" stays a phrase. Ambiguous words ("ash",
# as in ash grey) are left out. Provisional until the catalogue (ROO-18) has a materials field.
MATERIAL_GROUPS: dict[str, tuple[str, ...]] = {
    "wood": (
        "wood",
        "wooden",
        "oak",
        "pine",
        "walnut",
        "beech",
        "birch",
        "bamboo",
        "teak",
        "maple",
        "acacia",
        "plywood",
        "veneer",
        "timber",
    ),
    "metal": ("metal", "metallic", "steel", "iron", "aluminium", "aluminum", "chrome", "brass"),
    "plastic": ("plastic", "polypropylene", "acrylic", "pvc"),
    "glass": ("glass",),
}
MATERIAL_GROUPS["wooden"] = MATERIAL_GROUPS["wood"]
MATERIAL_GROUPS["metallic"] = MATERIAL_GROUPS["metal"]


def _expand_dislikes(words: Iterable[str]) -> set[str]:
    expanded: set[str] = set()
    for word in words:
        word = word.strip().lower()
        if word:
            expanded.update(MATERIAL_GROUPS.get(word, (word,)))
    return expanded


def _mentions(product: StyleProduct, words: Iterable[str]) -> bool:
    haystack = " ".join((*product.style_tags, product.style_text)).lower()
    return any(
        re.search(rf"(?<!\w){re.escape(word)}(?!\w)", haystack) for word in _expand_dislikes(words)
    )


def _fits_footprint(p: StyleProduct, max_width_cm: int | None, max_depth_cm: int | None) -> bool:
    if max_width_cm is None and max_depth_cm is None:
        return True
    w = max_width_cm if max_width_cm is not None else math.inf
    d = max_depth_cm if max_depth_cm is not None else math.inf
    return (p.width_cm <= w and p.depth_cm <= d) or (p.depth_cm <= w and p.width_cm <= d)


class StyleIndex:
    """In-memory vectors for the catalogue, plus filtered cosine ranking."""

    def __init__(self, embedder: Embedder, model: str, *, batch_size: int = 50) -> None:
        self._embedder = embedder
        self.model = model
        self._batch_size = batch_size
        self._products: dict[str, StyleProduct] = {}
        self._vectors: dict[str, tuple[str, Vector]] = {}  # product_id -> (content hash, vector)

    def _embed(self, texts: list[str]) -> list[Vector]:
        vectors = self._embedder(texts)
        if len(vectors) != len(texts):
            raise StyleIndexError(f"expected {len(texts)} vectors, got {len(vectors)}")
        return [_normalise(v) for v in vectors]

    def build(self, products: Iterable[StyleProduct]) -> int:
        """Index the catalogue. Returns how many products had to be (re-)embedded."""
        self._products = {p.product_id: p for p in products}
        for stale in set(self._vectors) - set(self._products):
            del self._vectors[stale]
        todo = [
            p
            for p in self._products.values()
            if self._vectors.get(p.product_id, ("",))[0] != content_hash(p, self.model)
        ]
        for start in range(0, len(todo), self._batch_size):
            batch = todo[start : start + self._batch_size]
            for product, vector in zip(
                batch, self._embed([p.embedding_input() for p in batch]), strict=True
            ):
                self._vectors[product.product_id] = (content_hash(product, self.model), vector)
        return len(todo)

    def vector(self, product_id: str) -> Vector:
        return self._vectors[product_id][1]

    def style_vector(
        self,
        style_text: str,
        *,
        liked: Sequence[str] = (),
        disliked: Sequence[str] = (),
        like_weight: float = 0.5,
        dislike_weight: float = 0.25,
    ) -> Vector:
        """The user's style as a vector, shifted by swipes (Rocchio-style update)."""
        query = self._embed([style_text])[0]
        for ids, weight in ((liked, like_weight), (disliked, -dislike_weight)):
            known = [self.vector(pid) for pid in ids if pid in self._vectors]
            if known:
                query = [q + weight * m for q, m in zip(query, _mean(known), strict=True)]
        return _normalise(query)

    def search(
        self,
        style: Vector,
        *,
        category: str | None = None,
        dislikes: Sequence[str] = (),
        max_price_cents: int | None = None,
        max_width_cm: int | None = None,
        max_depth_cm: int | None = None,
        max_height_cm: int | None = None,
        exclude: Sequence[str] = (),
        limit: int = 10,
    ) -> list[Ranked]:
        """Filter in code, then rank by cosine similarity. Ties break by product ID."""
        ranked = []
        for p in self._products.values():
            if (
                not p.eligible
                or p.product_id in exclude
                or (category is not None and p.category != category)
                or (max_price_cents is not None and p.price_cents > max_price_cents)
                or (max_height_cm is not None and p.height_cm > max_height_cm)
                or not _fits_footprint(p, max_width_cm, max_depth_cm)
                or _mentions(p, dislikes)
            ):
                continue
            ranked.append(Ranked(p, _dot(style, self.vector(p.product_id))))
        ranked.sort(key=lambda r: (-r.score, r.product.product_id))
        return ranked[:limit]

    def similar_for_less(
        self, product_id: str, *, dislikes: Sequence[str] = (), limit: int = 3
    ) -> list[Ranked]:
        """Cheaper products of the same category that are not larger, most similar first."""
        original = self._products[product_id]
        return self.search(
            self.vector(product_id),
            category=original.category,
            dislikes=dislikes,
            max_price_cents=original.price_cents - 1,
            max_width_cm=original.width_cm,
            max_depth_cm=original.depth_cm,
            max_height_cm=original.height_cm,
            exclude=[product_id],
            limit=limit,
        )

    def catalog_search(self, dislikes: Sequence[str] = ()) -> CatalogSearch:
        """Backend for the agent's ``search_catalog`` tool (``ToolDispatcher(search=...)``)."""

        def search(args: SearchCatalogArgs) -> list[CatalogHit]:
            style = self.style_vector(args.style)
            hits = self.search(style, category=args.category, dislikes=dislikes, limit=args.limit)
            return [
                CatalogHit(
                    product_id=r.product.product_id,
                    category=r.product.category,
                    style_tags=r.product.style_tags,
                    price_cents=r.product.price_cents,
                    retailer_text=r.product.style_text,
                    delivery_fee_cents=r.product.delivery_fee_cents,
                )
                for r in hits
            ]

        return search
