from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from ..config import Settings, get_settings
from ..llm import JsonLLM, LLMError, get_llm
from .models import IntakeRequest, IntakeResponse
from .service import IntakeFailed, run_intake

router = APIRouter(prefix="/intake", tags=["intake"])


@router.post("/messages")
def intake_message(
    request: IntakeRequest,
    llm: Annotated[JsonLLM, Depends(get_llm)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> IntakeResponse:
    """Extract a wish profile and a short reply. Never changes the budget or the room."""
    try:
        return run_intake(request, llm, settings)
    except LLMError as error:
        raise HTTPException(502, "The language model is unavailable. Try again.") from error
    except IntakeFailed as error:
        raise HTTPException(502, "Could not read the wishes. Try rephrasing them.") from error
