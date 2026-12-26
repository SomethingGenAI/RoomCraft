"""Find similar for less by requoting, placing and verifying each exact substitution.

Backend service, not a new agent tool. The targeted catalogue item must be explicitly
chosen by the user. No other item is removed or substituted, and pins cannot be changed.
"""

from __future__ import annotations

import json
from collections.abc import Collection, Mapping
from datetime import datetime
from math import inf
from time import monotonic

from roomcraft_schema import CatalogueItem, Plan, Room, VerificationContext
from roomcraft_schema.alternatives import (
    AlternativeAttempt,
    AlternativeSearchLimits,
    AlternativeSearchResult,
    CheaperAlternative,
    SizeDifference,
)
from roomcraft_schema.catalogue import BedAccessProfile, CatalogueFile
from roomcraft_schema.embeddings import EmbeddingSpace, EmbeddingVector
from roomcraft_schema.media import ProductMedia
from roomcraft_solver.checker import verify_plan
from roomcraft_solver.costing import quote_delivery
from roomcraft_solver.placement import solve_layout

from .catalogue import validate_catalogue
from .catalogue_quotes import resolve_delivery
from .embedding_profiles import product_vector_issue
from .embeddings import CatalogueVectorIndex, content_hash


def find_similar_for_less(
    room: Room,
    source: Plan,
    context: VerificationContext,
    catalogue: CatalogueFile,
    vectors: Mapping[str, EmbeddingVector],
    space: EmbeddingSpace,
    limits: AlternativeSearchLimits,
    *,
    target_item_id: str,
    as_of: datetime,
    bed_access_profile: BedAccessProfile = "catalogue_default",
    media: Mapping[str, ProductMedia] | None = None,
    require_lower_item_price: bool = False,
    exclude_product_ids: Collection[str] = (),
) -> AlternativeSearchResult:
    """Return verified same-category alternatives with strictly lower delivered totals.

    One time/candidate budget covers the search; no recovery can manufacture savings by
    dropping another item. All placements may change except original pins/fixed owned items.
    The caller must recheck current room/catalogue/user state before accepting an option.
    """
    started = monotonic()
    room = Room.model_validate(room.model_dump())
    source = Plan.model_validate(source.model_dump())
    context = VerificationContext.model_validate(context.model_dump())
    catalogue = CatalogueFile.model_validate(catalogue.model_dump())
    limits = AlternativeSearchLimits.model_validate(limits.model_dump())
    attempts: list[AlternativeAttempt] = []
    options: list[CheaperAlternative] = []
    excluded: dict[str, str] = {}
    source_report = None

    def finish(status: str, reason: str) -> AlternativeSearchResult:
        return AlternativeSearchResult(
            status=status,
            reason=reason,
            source_report=source_report,
            alternatives=options if status in {"complete", "limited"} else [],
            attempts=attempts,
            excluded=excluded,
            elapsed_s=monotonic() - started,
        )

    target = next((item for item in source.items if item.id == target_item_id), None)
    if not isinstance(target, CatalogueItem):
        return finish("invalid_input", "Target must be an existing catalogue item.")
    if target.pinned or target.id in context.pinned_product_ids:
        return finish("invalid_input", "Unpin the target explicitly before replacing it.")
    if context.delivery is None:
        return finish("invalid_input", "Current catalogue delivery context is required.")
    validation = validate_catalogue(
        catalogue,
        postal_code=context.delivery.postal_code,
        as_of=as_of,
        bed_access_profile=bed_access_profile,
        fulfilment_mode=context.delivery.fulfilment_mode,
        pickup_store_id=context.delivery.pickup_store_id,
        include_catalogue_use_clearance=context.policy.include_catalogue_use_clearance,
    )
    if source.catalogue_snapshot != validation.snapshot_id or (
        context.catalogue_snapshot != validation.snapshot_id
    ):
        return finish("invalid_input", "Catalogue changed; refresh the original plan first.")
    products = {product.id: product for product in catalogue.products}
    product_categories = {key: product.category for key, product in products.items()}
    eligible = {item.product_id: item.snapshot for item in validation.assessments if item.eligible}
    assessed_access = {item.product_id: item.access_sides for item in validation.assessments}
    access = dict(context.access_sides)
    for item in source.items:
        if isinstance(item, CatalogueItem) and item.product_id in eligible:
            access[item.id] = list(assessed_access[item.product_id])
    # Always load current facts from catalogue validation, never from a ranked/model item.
    try:
        source_delivery = resolve_delivery(source, validation)
    except ValueError:
        return finish("invalid_input", "Source plan has no current supported delivery quotation.")
    context = VerificationContext.model_validate(
        {
            **context.model_dump(),
            "products": eligible,
            "delivery": source_delivery,
            "access_sides": access,
        }
    )
    source_report = verify_plan(room, source, context)
    if not source_report.passed:
        return finish("invalid_input", "Source plan no longer passes current verification.")
    original = products[target.product_id]
    vector = vectors.get(target.product_id)
    if vector is None:
        return finish("invalid_input", "The target has no image embedding.")
    vector = EmbeddingVector.model_validate(vector.model_dump())
    if product_vector_issue(original, vector, space, media.get(original.id) if media else None):
        return finish("invalid_input", "The target embedding has stale or incompatible provenance.")
    if require_lower_item_price and target.snapshot.price_cents == 0:
        return finish("complete", "The target is already free.")
    ranking = CatalogueVectorIndex(catalogue, validation, space, vectors, media=media).rank(
        vector,
        limit=len(catalogue.products),
        category=original.category,
        max_unit_price_cents=target.snapshot.price_cents - 1 if require_lower_item_price else None,
        exclude_product_ids=tuple(exclude_product_ids),
    )
    excluded.update(ranking.excluded)
    candidates = [hit for hit in ranking.hits if hit.product_id != original.id]
    used_solver_candidates = 0
    tried_products = 0
    incomplete_solve = False
    deadline = started + limits.solve.time_limit_s if limits.solve.time_limit_s is not None else inf
    for hit in candidates:
        candidate_budget = limits.solve.max_candidates - used_solver_candidates
        if monotonic() >= deadline or candidate_budget <= 0:
            return finish(
                "limited", "Search resource limit reached; remaining alternatives are unknown."
            )
        snapshot = eligible[hit.product_id]
        candidate_data = source.model_dump(exclude={"verification", "placements", "delivery"})
        candidate_data["id"] = (
            "alt_"
            + content_hash(
                json.dumps([source_report.input_hash, target.id, hit.product_id]).encode()
            )[-24:]
        )
        for item in candidate_data["items"]:
            if item["id"] == target.id:
                item.update(product_id=hit.product_id, snapshot=snapshot.model_dump())
        candidate = Plan.model_validate(candidate_data)
        candidate_context = context.model_copy(deep=True)
        candidate_context.access_sides[target.id] = list(assessed_access[hit.product_id])
        try:
            candidate_context.delivery = resolve_delivery(candidate, validation)
            candidate.delivery = quote_delivery(candidate, candidate_context)
        except ValueError:
            attempts.append(
                AlternativeAttempt(
                    product_id=hit.product_id,
                    outcome="invalid_input",
                    reason="Replacement has no supported delivery quotation.",
                )
            )
            continue
        if candidate.total_cents() >= source_report.total_cents:
            attempts.append(AlternativeAttempt(product_id=hit.product_id, outcome="not_cheaper"))
            continue
        if tried_products >= limits.max_products:
            return finish("limited", "Placement product limit reached; remaining fits are unknown.")
        remaining = deadline - monotonic()
        if remaining <= 0:
            return finish("limited", "Search deadline reached before placement.")
        solve_limits = limits.solve.model_copy(
            update={
                "time_limit_s": remaining if deadline != inf else None,
                "max_candidates": candidate_budget,
            }
        )
        tried_products += 1
        # A targeted price swap keeps the same room role. Prefer the spot and
        # facing of the checked original (e.g. chair at its desk) as a soft
        # movement cost. The new footprint still has to solve and pass checks.
        advisory = source.placements if require_lower_item_price else []
        result = solve_layout(
            room,
            candidate,
            candidate_context,
            solve_limits,
            previous_placements=advisory,
            product_categories=product_categories,
        )
        used_solver_candidates += result.attempts
        attempts.append(
            AlternativeAttempt(
                product_id=hit.product_id,
                outcome=result.status,
                reason=result.reason,
                report=result.report,
                solver_candidates=result.attempts,
                elapsed_s=result.elapsed_s,
            )
        )
        if monotonic() > deadline:
            return finish("limited", "Search deadline reached; late candidate was not released.")
        if result.status in {"error", "invalid_input"}:
            report = result.report
            if report is not None and (
                not report.complete
                or report.passed
                or report.input_issues
                or any(violation.code != "UNPLACED_ITEM" for violation in report.violations)
            ):
                return finish("error", "Trusted context or independent verification failed.")
            # Earlier options retain their own exact passed reports. An isolated failed
            # candidate supplies no fit claim and remains an unresolved search outcome.
            incomplete_solve = True
            continue
        if result.status in {"timeout", "search_limit"}:
            incomplete_solve = True
        if result.status != "verified":
            continue
        savings = source_report.total_cents - result.report.total_cents
        if savings <= 0:
            return finish("error", "Quoted and independently verified savings disagree.")
        options.append(
            CheaperAlternative(
                product_id=hit.product_id,
                cosine_similarity=hit.cosine_similarity,
                delivered_savings_cents=savings,
                unit_price_difference_cents=snapshot.price_cents - target.snapshot.price_cents,
                size_difference=SizeDifference(
                    w_cm=snapshot.w_cm - target.snapshot.w_cm,
                    d_cm=snapshot.d_cm - target.snapshot.d_cm,
                    height_cm=snapshot.height_cm - target.snapshot.height_cm,
                ),
                result=result,
                context=candidate_context,
            )
        )
        if len(options) >= limits.max_results:
            break
    return finish(
        "limited" if incomplete_solve else "complete",
        "Some candidate feasibility remains unknown." if incomplete_solve else "Search completed.",
    )
