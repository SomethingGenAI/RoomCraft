from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import ValidationError

from ..config import Settings, get_settings
from ..llm import JsonLLM, LLMError, get_llm
from .catalogue_terms import read_catalogue_categories
from .models import IntakeRequest, IntakeResponse
from .service import IntakeFailed, run_intake

router = APIRouter(prefix="/intake", tags=["intake"])


def get_catalogue_categories(
    settings: Annotated[Settings, Depends(get_settings)],
) -> frozenset[str]:
    """Load actual source capabilities before asking a model; stock is checked later."""
    try:
        return read_catalogue_categories(settings)
    except (OSError, ValidationError) as error:
        raise HTTPException(503, "The catalogue is unavailable. Try again later.") from error


@router.post("/messages")
def intake_message(
    request: IntakeRequest,
    llm: Annotated[JsonLLM, Depends(get_llm)],
    settings: Annotated[Settings, Depends(get_settings)],
    categories: Annotated[frozenset[str], Depends(get_catalogue_categories)],
) -> IntakeResponse:
    """Extract a wish profile and a short reply. Never changes the budget or the room."""
    try:
        return run_intake(request, llm, settings, available_categories=categories)
    except LLMError as error:
        raise HTTPException(502, "The language model is unavailable. Try again.") from error
    except IntakeFailed as error:
        raise HTTPException(502, "Could not read the wishes. Try rephrasing them.") from error
