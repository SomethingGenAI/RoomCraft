"""Predeclared offline retrieval scorer; authored labels remain provisional until reviewed."""

from __future__ import annotations

import hashlib
import json

from pydantic import Field, StrictFloat, StrictInt, model_validator

from roomcraft_schema.common import Id, StrictModel
from roomcraft_schema.embeddings import ContentHash, EmbeddingSpace


class DevQuery(StrictModel):
    id: Id
    text: str = Field(min_length=1, max_length=2000)
    coverage: list[str] = Field(min_length=1, max_length=10)
    relevant_product_ids: list[Id] = Field(max_length=500)
    required_categories: list[Id] = Field(default_factory=list, max_length=20)
    label_status: str = "ai_authored_provisional"
    rationale: str = Field(min_length=1, max_length=1000)


class ProfileDevSet(StrictModel):
    version: str
    catalogue_snapshot: ContentHash
    status: str
    scorer_version: str
    k: StrictInt = Field(ge=1, le=20)
    queries: list[DevQuery] = Field(min_length=1, max_length=100)

    @model_validator(mode="after")
    def _unique(self) -> ProfileDevSet:
        ids = [q.id for q in self.queries]
        if len(ids) != len(set(ids)):
            raise ValueError("development query IDs must be unique")
        for query in self.queries:
            if len(query.relevant_product_ids) != len(set(query.relevant_product_ids)):
                raise ValueError("relevance IDs must be unique")
        return self

    @property
    def id(self) -> str:
        """Canonical identity binds the actual declared labels, independent of indentation."""
        raw = json.dumps(self.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))
        return "sha256:" + hashlib.sha256(raw.encode("utf-8")).hexdigest()


class DevQueryRun(StrictModel):
    query_id: Id
    ranked_product_ids: list[Id] = Field(max_length=500)
    status: str
    elapsed_s: StrictFloat = Field(ge=0, allow_inf_nan=False)
    accounted_usd: StrictFloat = Field(ge=0, allow_inf_nan=False)


class ProfileDevRun(StrictModel):
    dev_set_hash: ContentHash
    catalogue_snapshot: ContentHash
    bundle_id: ContentHash
    space: EmbeddingSpace
    results: list[DevQueryRun] = Field(max_length=100)


def score_profile_dev_run(
    dev_set: ProfileDevSet,
    run: ProfileDevRun,
    *,
    dev_set_hash: str,
    product_categories: dict[str, str],
) -> dict:
    """Score declared relevance IDs, fixed denominator P@k and relevant-category recall.

    Missing or failed queries score zero on declared-label metrics. Empty-label queries
    remain unscorable; their unsupported/missing-attribute behavior needs human review.
    A returned irrelevant item never earns category recall merely by having that category.
    """
    dev_set = ProfileDevSet.model_validate(dev_set.model_dump())
    run = ProfileDevRun.model_validate(run.model_dump())
    if (
        run.dev_set_hash != dev_set_hash
        or dev_set.id != dev_set_hash
        or run.catalogue_snapshot != dev_set.catalogue_snapshot
        or dev_set.scorer_version != "source-relevance-v1"
    ):
        raise ValueError("comparison must use the predeclared set and exact catalogue")
    expected = {q.id: q for q in dev_set.queries}
    results = {r.query_id: r for r in run.results}
    if len(results) != len(run.results) or not results.keys() <= expected.keys():
        raise ValueError("run has duplicate or unknown query IDs")
    for query in expected.values():
        if not set(query.relevant_product_ids) <= product_categories.keys():
            raise ValueError("declared relevance references unknown catalogue IDs")
        available = {product_categories[p] for p in query.relevant_product_ids}
        if not set(query.required_categories) <= available:
            raise ValueError("required category lacks a predeclared relevant product")
    rows = []
    for query in dev_set.queries:
        result = results.get(query.id)
        ranked = result.ranked_product_ids if result and result.status == "ok" else []
        if len(set(ranked)) != len(ranked) or not set(ranked) <= product_categories.keys():
            raise ValueError("ranking must contain unique known exact product IDs")
        hits = set(ranked[: dev_set.k]) & set(query.relevant_product_ids)
        required = set(query.required_categories)
        hit_categories = {product_categories[p] for p in hits}
        rows.append(
            {
                "query_id": query.id,
                "status": result.status if result else "missing",
                "label_status": query.label_status,
                "precision_at_k": len(hits) / dev_set.k if query.relevant_product_ids else None,
                "relevant_id_recall_at_k": len(hits) / len(query.relevant_product_ids)
                if query.relevant_product_ids
                else None,
                "required_category_recall_at_k": len(hit_categories & required) / len(required)
                if required
                else None,
                "elapsed_s": result.elapsed_s if result else None,
                "accounted_usd": result.accounted_usd if result else None,
            }
        )

    def mean(key: str) -> float | None:
        values = [r[key] for r in rows if r[key] is not None]
        return sum(values) / len(values) if values else None

    return {
        "status": "provisional_dev_evidence_not_kpi",
        "scorer_version": dev_set.scorer_version,
        "dev_set_hash": dev_set_hash,
        "bundle_id": run.bundle_id,
        "space": run.space.model_dump(),
        "queries": rows,
        "total_queries": len(rows),
        "labelled_queries": sum(bool(q.relevant_product_ids) for q in dev_set.queries),
        "successful_query_coverage": sum(r["status"] == "ok" for r in rows) / len(rows),
        "mean_precision_at_k": mean("precision_at_k"),
        "mean_relevant_id_recall_at_k": mean("relevant_id_recall_at_k"),
        "mean_required_category_recall_at_k": mean("required_category_recall_at_k"),
        "total_accounted_query_usd": sum(r.accounted_usd for r in run.results),
        "mean_query_latency_s": mean("elapsed_s"),
    }
