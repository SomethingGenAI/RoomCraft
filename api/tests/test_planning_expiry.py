"""Catalogue evidence must remain eligible throughout a request, including release."""

from datetime import timedelta
from decimal import Decimal

import pytest
from test_catalogue_rag_flow import load_real_inputs
from test_orchestrator import LedgerModel, proposal
from test_planning_service import SETTINGS, FakeProducer, request, runtime

from roomcraft_api.api_cost import PlanCostLedger
from roomcraft_api.llm_client import LLMResult
from roomcraft_api.planning_service import run_planning
from roomcraft_schema import CheckReport, EmbeddingVector
from roomcraft_schema.solving import RecoveryResult

# End-to-end planning flow (real catalogue + solver); deselect with -m 'not slow'.
pytestmark = pytest.mark.slow


@pytest.mark.parametrize("phase", ["style_embedding", "search_embedding", "generation", "solve"])
def test_evidence_expiring_during_planning_cannot_release_a_plan(
    phase: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    data, products = request()
    _, _, _, queries, as_of = load_real_inputs()
    clock = [as_of]
    expired = as_of + timedelta(days=90)

    class Producer(FakeProducer):
        def embed_text(self, text: str) -> EmbeddingVector:
            vector = super().embed_text(text)
            if (phase == "style_embedding" and len(self.texts) == 1) or (
                phase == "search_embedding" and len(self.texts) == 2
            ):
                clock[0] = expired
            return vector

    class Model(LedgerModel):
        def generate(self, contents: object, **kwargs: object) -> LLMResult:
            result = super().generate(contents, **kwargs)
            if phase == "generation" and len(self.histories) == 2:
                clock[0] = expired
            return result

    if phase == "solve":
        from roomcraft_api import orchestrator

        solve = orchestrator.solve_with_recovery

        def slow_solve(*args: object, **kwargs: object) -> RecoveryResult:
            result = solve(*args, **kwargs)
            assert result.status == "verified"
            clock[0] = expired
            return result

        monkeypatch.setattr(orchestrator, "solve_with_recovery", slow_solve)

    result = run_planning(
        data,
        Model(proposal(products), refuse_after=99),
        runtime=runtime(),
        settings=SETTINGS,
        ledger=PlanCostLedger(Decimal("1")),
        producer_factory=lambda settings, ledger, deadline=None: Producer(queries),
        now=lambda: clock[0],
    )
    assert clock[0] == expired, "the requested expiry phase must have been exercised"
    assert not result.outcome.released and result.outcome.plan is None
    assert result.explanation is None or result.explanation.state != "verified"


@pytest.mark.parametrize("late_microseconds", [-1, 0, 1])
def test_manual_release_rechecks_the_exact_price_freshness_boundary(
    late_microseconds: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    from test_manual_planning import candidate

    from roomcraft_api import manual_planning
    from roomcraft_schema.intake import WishProfile

    data, _ = request(profile=WishProfile(must_haves=["desk"]))
    plan = candidate()
    loaded = runtime()
    product = next(p for p in loaded.catalogue.products if p.id == plan.items[0].product_id)
    cutoff = product.price.evidence.observed_at + timedelta(
        hours=loaded.catalogue.policy.max_price_age_hours
    )
    _, _, _, _, as_of = load_real_inputs()
    clock = [as_of]
    verify = manual_planning.verify_plan

    def delayed_verification(*args: object, **kwargs: object) -> CheckReport:
        checked = verify(*args, **kwargs)
        clock[0] = cutoff + timedelta(microseconds=late_microseconds)
        return checked

    monkeypatch.setattr(manual_planning, "verify_plan", delayed_verification)
    result = manual_planning.check_manual_plan(data, plan, loaded, now=lambda: clock[0])
    assert result.outcome.released == (late_microseconds <= 0)
    if late_microseconds > 0:
        assert result.outcome.reason == "catalogue_unavailable_before_release"
        assert result.outcome.plan is None and result.explanation is None
