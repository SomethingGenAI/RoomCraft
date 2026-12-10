from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from ..catalogue_routes import CatalogueData, get_current_catalogue
from ..config import Settings, get_settings
from ..llm import JsonLLM, LLMError, ModelNotConfigured, SpendLimitReached, get_llm
from ..llm_client import plan_cost_ledger
from .models import IntakeRequest, IntakeResponse
from .service import IntakeFailed, run_intake

router = APIRouter(prefix="/intake", tags=["intake"])


def get_catalogue_categories(
    data: Annotated[CatalogueData, Depends(get_current_catalogue)],
) -> frozenset[str]:
    """Source categories of the current database catalogue, as for Picks and planning.

    An unavailable catalogue is 503 before any model call; stock is checked later.
    """
    catalogue, _ = data
    return frozenset(product.category for product in catalogue.products)


@router.post("/messages")
def intake_message(
    request: IntakeRequest,
    llm: Annotated[JsonLLM, Depends(get_llm)],
    settings: Annotated[Settings, Depends(get_settings)],
    categories: Annotated[frozenset[str], Depends(get_catalogue_categories)],
) -> IntakeResponse:
    """Extract a wish profile and a short reply. Never changes the budget or the room."""
    # One ledger per request (Dennis's PR31 R2). Sharing one allowance across a user's
    # concurrent requests needs the session layer, which does not exist yet.
    ledger = plan_cost_ledger(settings)
    try:
        return run_intake(request, llm, settings, available_categories=categories, ledger=ledger)
    except ModelNotConfigured as error:
        raise HTTPException(503, "The language model is not configured.") from error
    except SpendLimitReached as error:
        raise HTTPException(503, "The assistant's usage limit is reached. Try later.") from error
    except LLMError as error:
        raise HTTPException(502, "The language model is unavailable. Try again.") from error
    except IntakeFailed as error:
        raise HTTPException(502, "Could not read the wishes. Try rephrasing them.") from error
