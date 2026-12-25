"""Planning service: real catalogue, media and vectors; scripted agent and fake embeddings.

No model or embedding provider is called. The live check is ``eval/agent_live.py``.
"""

from __future__ import annotations

import time
from collections.abc import Iterator
from contextlib import contextmanager
from decimal import Decimal

import pytest
from test_catalogue_rag_flow import load_real_inputs, make_real_candidate
from test_orchestrator import WISH, LedgerModel, proposal

from roomcraft_api import planning_service
from roomcraft_api.api_cost import PlanCostLedger
from roomcraft_api.catalogue import validate_catalogue
from roomcraft_api.config import Settings
from roomcraft_api.embedding_provider import EmbeddingFailure
from roomcraft_api.planning_service import (
    CatalogueRuntime,
    Destination,
    PlanRequestData,
    load_catalogue_runtime,
    run_planning,
    start_plan,
)
from roomcraft_schema import OwnedItem, ProductFeedback
from roomcraft_schema.embeddings import EmbeddingVector
from roomcraft_schema.intake import WishProfile

# End-to-end planning flow (real catalogue + solver); deselect with -m 'not slow'.
pytestmark = pytest.mark.slow

SETTINGS = Settings(_env_file=None, plan_time_limit_s=60, plan_max_candidates=20)
DESTINATION = Destination("80331", "self_transport", "ikea_de_066", "single_left")


class FakeProducer:
    """Embeds every style text as one authored dev query vector; records what it was sent."""

    def __init__(
        self,
        vectors: dict[str, EmbeddingVector],
        fail: str | None = None,
        fail_after: int = 0,
        delay_s: float = 0.0,
    ) -> None:
        self.vectors = vectors
        self.fail = fail
        self.fail_after = fail_after  # embeddings that succeed before ``fail`` applies
        self.delay_s = delay_s
        self.texts: list[str] = []

    def __enter__(self) -> FakeProducer:
        return self

    def __exit__(self, *args: object) -> None:
        return None

    def embed_text(self, text: str) -> EmbeddingVector:
        self.texts.append(text)
        time.sleep(self.delay_s)
        if self.fail and len(self.texts) > self.fail_after:
            raise EmbeddingFailure(self.fail)
        return self.vectors.get(text, self.vectors["scandinavian"])


def runtime() -> CatalogueRuntime:
    catalogue, media, recommender, _, _ = load_real_inputs()
    return CatalogueRuntime(catalogue, media, recommender)


def request(**changes: object) -> tuple[PlanRequestData, list[str]]:
    room, original, context = make_real_candidate()
    data = PlanRequestData(
        room=room,
        profile=WishProfile(must_haves=["bed", "desk"]),
        user_wish=WISH,
        style_text="scandinavian",
        budget_cents=100000,
        policy=context.policy,
        entrance_id=context.entrance_id,
        destination=DESTINATION,
        # Same Like as the orchestrator tests, so the scripted searches see the same products.
        feedback=[ProductFeedback(product_id="ikea_00457235", variant_id="00457235", vote="like")],
    )
    for key, value in changes.items():
        setattr(data, key, value)
    return data, [i.product_id for i in original.items]  # type: ignore[union-attr]


def run(
    data: PlanRequestData, model: LedgerModel, producer: FakeProducer, ledger: PlanCostLedger
) -> object:
    _, _, _, _, as_of = load_real_inputs()
    return run_planning(
        data,
        model,
        runtime=runtime(),
        settings=SETTINGS,
        ledger=ledger,
        producer_factory=lambda settings, used, deadline: producer,
        now=lambda: as_of,
    )


def test_service_builds_the_agent_from_real_parts_and_releases_a_verified_plan() -> None:
    data, products = request()
    _, _, _, queries, _ = load_real_inputs()
    model = LedgerModel(proposal(products), refuse_after=99)
    producer = FakeProducer(queries)
    ledger = PlanCostLedger(Decimal("1"))
    result = run(data, model, producer, ledger)
    outcome = result.outcome  # type: ignore[attr-defined]
    assert outcome.status == "verified" and outcome.released, outcome.reason
    assert outcome.plan.budget_cents == 100000  # the user's budget, unchanged
    assert {i.product_id for i in outcome.plan.items} == set(products)
    assert model.bound == [ledger]  # agent calls are charged to the request's ledger
    # The first embedding is the user's style; the agent's searches embed their style too.
    assert producer.texts[0] == "scandinavian" and len(producer.texts) > 1
    explanation = result.explanation  # type: ignore[attr-defined]
    assert explanation is not None and explanation.state == "verified"
    assert explanation.facts[0].value == outcome.plan.total_cents()


def test_production_service_forwards_the_shared_embedding_deadline_scope(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    data, products = request()
    _, _, _, queries, as_of = load_real_inputs()
    scoped = []

    class ScopedProducer(FakeProducer):
        @contextmanager
        def deadline_scope(self, deadline: float) -> Iterator[None]:
            scoped.append(deadline)
            yield

    producer = ScopedProducer(queries)
    ledger = PlanCostLedger(Decimal("1"))
    real_plan = planning_service.plan_room

    def factory(settings: Settings, used: PlanCostLedger, **kwargs: object) -> ScopedProducer:
        assert used is ledger and kwargs["deadline"] is not None
        return producer

    def plan(*args: object, **kwargs: object) -> object:
        inputs = args[2]
        assert inputs.substitution_deadline_scope is not None
        with inputs.substitution_deadline_scope(100.0):
            assert scoped == [100.0]
        return real_plan(*args, **kwargs)

    monkeypatch.setattr(planning_service, "GeminiEmbeddingProducer", ScopedProducer)
    monkeypatch.setattr(planning_service, "gemini_producer", factory)
    monkeypatch.setattr(planning_service, "plan_room", plan)
    result = run_planning(
        data,
        LedgerModel(proposal(products), refuse_after=99),
        runtime=runtime(),
        settings=SETTINGS,
        ledger=ledger,
        producer_factory=factory,
        now=lambda: as_of,
    )
    assert result.outcome.status == "verified" and scoped == [100.0]


@pytest.mark.parametrize(
    ("code", "status", "reason"),
    [
        ("PROVIDER_UNAVAILABLE", "agent_unavailable", "EmbeddingFailure:PROVIDER_UNAVAILABLE"),
        ("PLAN_API_SPEND_LIMIT", "spend_limit", "PLAN_API_SPEND_LIMIT"),
        ("SPEND_LIMIT", "spend_limit", "EMBEDDING_SPEND_LIMIT"),
        # The request's time budget ran out during the style embedding (K6).
        ("REQUEST_DEADLINE", "agent_incomplete", "time_limit"),
    ],
)
def test_style_embedding_failure_stops_before_any_model_call(
    code: str, status: str, reason: str
) -> None:
    data, products = request()
    _, _, _, queries, _ = load_real_inputs()
    model = LedgerModel(proposal(products), refuse_after=99)
    result = run(data, model, FakeProducer(queries, fail=code), PlanCostLedger(Decimal("1")))
    outcome = result.outcome  # type: ignore[attr-defined]
    assert (outcome.status, outcome.reason, outcome.plan) == (status, reason, None)
    assert model.histories == [] and result.explanation is None  # type: ignore[attr-defined]


def test_search_embedding_at_the_request_deadline_ends_as_time_limit() -> None:
    # The style embedding succeeds; the agent's first search runs into the time budget.
    data, products = request()
    _, _, _, queries, _ = load_real_inputs()
    model = LedgerModel(proposal(products), refuse_after=99)
    producer = FakeProducer(queries, fail="REQUEST_DEADLINE", fail_after=1)
    result = run(data, model, producer, PlanCostLedger(Decimal("1")))
    outcome = result.outcome  # type: ignore[attr-defined]
    assert (outcome.status, outcome.reason, outcome.plan) == (
        "agent_incomplete",
        "time_limit",
        None,
    )
    assert len(producer.texts) == 2 and model.histories


def test_one_deadline_covers_the_style_embedding_and_plan_room(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Post-merge review of #44: plan_room's time limit started only after the style
    # embedding, so a request could overrun PLAN_TIME_LIMIT_S by the embedding's timeout.
    from roomcraft_api import planning_service
    from roomcraft_api.orchestrator import PlanningOutcome

    given: dict[str, float] = {}

    def fake_plan_room(*args: object, time_limit_s: float, **kwargs: object) -> PlanningOutcome:
        given["plan_room"] = time_limit_s
        return PlanningOutcome("agent_incomplete", "time_limit")

    def factory(settings: Settings, ledger: PlanCostLedger, *, deadline: float | None) -> object:
        given["deadline"] = deadline  # type: ignore[assignment]
        return FakeProducer(queries, delay_s=0.3)

    monkeypatch.setattr(planning_service, "plan_room", fake_plan_room)
    data, _ = request()
    _, _, _, queries, as_of = load_real_inputs()
    before = time.monotonic()
    run_planning(
        data,
        LedgerModel([], refuse_after=99),
        runtime=runtime(),
        settings=SETTINGS,
        ledger=PlanCostLedger(Decimal("1")),
        producer_factory=factory,  # type: ignore[arg-type]
        now=lambda: as_of,
        time_limit_s=30,
    )
    after = time.monotonic()
    assert before + 30 <= given["deadline"] <= after + 30
    # plan_room gets what is left after the 0.3 s style embedding, not the full 30 s.
    assert given["plan_room"] <= 30 - 0.3 and given["plan_room"] > 25

    data, products = request(owned_item_categories={"not_in_room": "bed"})
    _, _, _, queries, _ = load_real_inputs()
    model = LedgerModel(proposal(products), refuse_after=99)
    result = run(data, model, FakeProducer(queries), PlanCostLedger(Decimal("1")))
    outcome = result.outcome  # type: ignore[attr-defined]
    assert outcome.status == "invalid_input" and outcome.reason == "owned_item_not_retained"
    assert model.histories == []


LIKE = ProductFeedback(product_id="ikea_00457235", variant_id="00457235", vote="like")
KEPT_BED = OwnedItem(
    id="own_bed", label="Bed", w_cm=90, d_cm=200, height_cm=40, mode="place_anywhere"
)


@pytest.mark.parametrize(
    ("changes", "reason", "ids"),
    [
        # Post-merge review of #44: a changed vote sent as two entries raised a 500 after the
        # style embedding had been paid for.
        (
            {"feedback": [LIKE, LIKE.model_copy(update={"vote": "pass"})]},
            "duplicate_feedback",
            ["ikea_00457235"],
        ),
        (
            {"feedback": [LIKE.model_copy(update={"product_id": "ikea_no_such_product"})]},
            "unknown_feedback_product",
            ["ikea_no_such_product"],
        ),
        (
            {"feedback": [LIKE.model_copy(update={"variant_id": "00000000"})]},
            "unknown_feedback_product",
            ["ikea_00457235"],
        ),
        ({"owned_access_sides": {}}, "owned_item_without_access_sides", ["own_bed"]),
        ({"owned_access_sides": {"own_bed": []}}, "owned_item_without_access_sides", ["own_bed"]),
    ],
)
def test_inconsistent_input_is_refused_before_any_paid_call(
    changes: dict[str, object], reason: str, ids: list[str]
) -> None:
    data, products = request(**changes)
    data.room.owned_items = [KEPT_BED]
    _, _, _, queries, _ = load_real_inputs()
    model = LedgerModel(proposal(products), refuse_after=99)
    producer = FakeProducer(queries)
    ledger = PlanCostLedger(Decimal("1"))
    result = run(data, model, producer, ledger)
    outcome = result.outcome  # type: ignore[attr-defined]
    assert (outcome.status, outcome.reason, outcome.plan) == ("invalid_input", reason, None)
    assert outcome.rejection == {"reason": reason, "ids": ids}
    # Neither the style embedding nor the agent ran, and nothing was charged.
    assert producer.texts == [] and model.histories == [] and ledger.accounted_eur == 0


def test_valid_feedback_and_owned_access_sides_pass_the_input_check() -> None:
    from roomcraft_api.planning_service import input_problem

    data, _ = request(
        feedback=[
            LIKE,
            ProductFeedback(product_id="ikea_90493955", variant_id="90493955", vote="pass"),
        ],
        owned_access_sides={"own_bed": ["left"]},
    )
    # Boundary: one vote per product with exact variants, sides for the retained item, and
    # none needed for an item the user replaces.
    data.room.owned_items = [
        KEPT_BED,
        KEPT_BED.model_copy(update={"id": "own_shelf", "mode": "replace"}),
    ]
    assert input_problem(data, runtime().catalogue) is None


def test_start_plan_holds_budget_and_retained_owned_items_only() -> None:
    data, _ = request(budget_cents=45000)
    keep = OwnedItem(
        id="own_bed", label="Bed", w_cm=90, d_cm=200, height_cm=40, mode="place_anywhere"
    )
    gone = keep.model_copy(update={"id": "own_shelf", "label": "Shelf", "mode": "replace"})
    data.room.owned_items = [keep, gone]
    _, _, _, _, as_of = load_real_inputs()
    checked = validate_catalogue(
        runtime().catalogue,
        postal_code="80331",
        as_of=as_of,
        fulfilment_mode="self_transport",
        pickup_store_id="ikea_de_066",
        bed_access_profile="single_left",
    )
    plan = start_plan(data, checked)
    assert plan.budget_cents == 45000 and plan.catalogue_snapshot == checked.snapshot_id
    assert [(i.id, i.source) for i in plan.items] == [("own_bed", "owned")]


def test_default_settings_load_the_shipped_catalogue_runtime() -> None:
    loaded = load_catalogue_runtime(Settings(_env_file=None))
    assert len(loaded.catalogue.products) == len(runtime().catalogue.products)
    assert loaded.media.catalogue_snapshot == runtime().media.catalogue_snapshot


def test_edit_offers_only_earlier_products_a_search_could_return_now() -> None:
    # check-llm-solver-split review: an ineligible or disliked earlier product passed the agent
    # tool, then failed selection_from_agent and ended the whole edit as selection_rejected.
    from roomcraft_api.agent_tools import TurnState
    from roomcraft_api.planning_service import PreviousPlan, offer_earlier_products
    from roomcraft_schema import CatalogueItem

    data, _ = request()
    room, original, _ = make_real_candidate()
    _, _, _, _, as_of = load_real_inputs()
    checked = validate_catalogue(
        runtime().catalogue,
        postal_code="80331",
        as_of=as_of,
        fulfilment_mode="self_transport",
        pickup_store_id="ikea_de_066",
        bed_access_profile="single_left",
    )
    items = [i for i in original.items if isinstance(i, CatalogueItem)]
    expired, disliked, kept = items[0], items[1], items[2]
    catalogue = runtime().catalogue
    tags = next(p.style_tags for p in catalogue.products if p.id == disliked.product_id)
    assert tags, "dev fixture: the disliked product needs a style tag"
    data.previous = PreviousPlan(original)
    validation = checked.model_copy(
        update={
            "assessments": [
                a.model_copy(update={"eligible": False})
                if a.product_id == expired.product_id
                else a
                for a in checked.assessments
            ]
        }
    )
    state = TurnState(disliked_attribute_tags=frozenset({tags[0]}))
    offered = offer_earlier_products(state, data, catalogue, validation)
    assert {o["product_id"] for o in offered} == {i.product_id for i in items[2:]}
    assert kept.product_id in state.seen_product_ids
    assert expired.product_id not in state.seen_product_ids
    assert disliked.product_id not in state.seen_product_ids
    assert state.product_style_tags[kept.product_id] is not None

    # A full redesign may select the same eligible items, but does not reward
    # restoring their old poses. A targeted edit still prefers stable positions.
    pinned = frozenset({kept.id})
    data.previous = PreviousPlan(original, pinned)
    assert data.movement_reference is None
    assert offer_earlier_products(TurnState(), data, catalogue, validation)
    data.previous = PreviousPlan(original, pinned, "Move the desk")
    assert data.movement_reference is original
    data.previous = PreviousPlan(original, pinned)
    data.retained_product_ids = (kept.product_id,)
    assert data.movement_reference is original
