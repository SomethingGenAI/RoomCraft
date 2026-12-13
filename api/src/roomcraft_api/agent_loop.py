"""One bounded agent round: the model proposes tool calls, code dispatches them (ROO-94/95).

Control flow and limits are fixed in code (Tutorial 04: ``recursion_limit`` and a capped number
of workers; course practices, Agent design):

- At most ``AGENT_MAX_STEPS`` model calls per round.
- At most ``AGENT_MAX_CALLS_PER_STEP`` tool calls are dispatched per model turn. Extra calls are
  answered with a ``too_many_tool_calls`` rejection and never run, so one turn cannot trigger
  dozens of catalogue searches (embedding calls).
- The round ends as soon as code holds both a selection and layout preferences. It does NOT
  mean the plan is valid: the orchestrator then runs the solver and the fit and budget
  checks, which are not tools. Revision rounds (at most three) are counted by the orchestrator.

The model's own turn is appended to the history unchanged, so Gemini's thought signatures are
kept. ``LLMUnavailableError`` and ``LLMRequestError`` propagate: an outage is an unknown outcome,
not an empty plan. A used-up time budget (``LLMDeadlineError``) ends the round as ``time_limit``.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from typing import Literal

from google.genai import types

from .agent_tools import ToolDispatcher, agent_generate_config
from .config import Settings, get_settings
from .llm_client import LLMDeadlineError, LLMRequestError, LLMResult
from .llm_tasks import TextGenerator

logger = logging.getLogger(__name__)

StopReason = Literal[
    "complete",
    "step_limit",
    "no_tool_call",
    "incomplete",
    "user_action_required",
    "time_limit",
    "input_limit",
]


@dataclass
class AgentRoundResult:
    stop_reason: StopReason
    steps: int
    llm_results: list[LLMResult] = field(default_factory=list)
    rejections: list[str] = field(default_factory=list)  # rejection reasons, for K2 logs
    # Full transcript (user turn, model turns, tool results) for evaluation: read failures
    # before changing prompts (course practices, Evaluation; L5 p85).
    history: list[types.Content] = field(default_factory=list)
    prompt_id: str | None = None
    # Requests sent by a call that ended without an answer (time budget used up), for K6 logs.
    failed_llm_requests: int = 0
    design_rationale: str | None = None

    @property
    def complete(self) -> bool:
        return self.stop_reason == "complete"


def _too_many(call: types.FunctionCall, cap: int) -> types.Part:
    part = types.Part.from_function_response(
        name=call.name or "",
        response={
            "status": "rejected",
            "tool": call.name or "",
            "reason": "too_many_tool_calls",
            "limit_per_turn": cap,
        },
    )
    if call.id and part.function_response is not None:
        part.function_response.id = call.id
    return part


def run_agent_round(
    client: TextGenerator,
    dispatcher: ToolDispatcher,
    system_prompt: str,
    *,
    user_message: str = "Plan my room.",
    prompt_id: str | None = None,
    settings: Settings | None = None,
    deadline: float | None = None,
) -> AgentRoundResult:
    """Run the agent until it has proposed a selection and preferences, or a limit is hit.

    ``deadline`` is a ``time.monotonic()`` value: no new model call starts after it, so the
    agent shares the request's time budget with the solver. The client also cuts each call's
    timeout to the time left, so a call in flight cannot overrun it by ``LLM_TIMEOUT_S``.
    """
    limits = settings or get_settings()  # AGENT_MAX_STEPS, AGENT_MAX_CALLS_PER_STEP
    config = agent_generate_config(
        system_prompt, require_design_rationale=prompt_id == "agent_system.v5"
    )
    history: list[types.Content] = [
        types.Content(role="user", parts=[types.Part.from_text(text=user_message)])
    ]
    result = AgentRoundResult(
        stop_reason="step_limit", steps=0, history=history, prompt_id=prompt_id
    )
    selection_proposed = False
    preferences_for_selection = False
    for _ in range(limits.agent_max_steps):
        if deadline is not None and time.monotonic() >= deadline:
            result.stop_reason = "time_limit"
            break
        if rejection := dispatcher.input_rejection():
            result.stop_reason = "user_action_required"
            result.rejections.append(str(rejection["reason"]))
            break
        try:
            llm = client.generate(
                history, purpose="agent", config=config, prompt_id=prompt_id, deadline=deadline
            )
        except LLMDeadlineError as exc:
            result.stop_reason = "time_limit"
            result.failed_llm_requests += exc.requests_sent
            break
        except LLMRequestError as exc:
            if exc.requests_sent != 0:
                raise
            result.stop_reason = "input_limit"
            break
        result.llm_results.append(llm)
        result.steps += 1
        if deadline is not None and time.monotonic() >= deadline:
            result.stop_reason = "time_limit"
            break
        capped = llm.finish_reason == "MAX_TOKENS"
        if llm.finish_reason not in {"STOP", "MAX_TOKENS"}:
            result.stop_reason = "incomplete"
            break
        response = llm.response
        candidates = getattr(response, "candidates", None) or []
        content = getattr(candidates[0], "content", None) if candidates else None
        calls = list(getattr(response, "function_calls", None) or [])
        if content is None or not calls:
            result.stop_reason = "no_tool_call" if llm.finish_reason == "STOP" else "incomplete"
            break
        content_calls = [
            part.function_call
            for part in getattr(content, "parts", None) or []
            if getattr(part, "function_call", None) is not None
        ]
        if any(
            getattr(call, "will_continue", None) not in (None, False)
            or getattr(call, "partial_args", None)
            for call in [*calls, *content_calls]
        ) or (capped and (len(calls) > limits.agent_max_calls_per_step or calls != content_calls)):
            result.stop_reason = "incomplete"
            break
        history.append(content)  # unchanged: keeps thought signatures
        parts: list[types.Part] = []
        accepted_batch = True
        late_batch = False
        for n, call in enumerate(calls):
            if deadline is not None and time.monotonic() >= deadline:
                late_batch = True
                break
            if n >= limits.agent_max_calls_per_step:
                parts.append(_too_many(call, limits.agent_max_calls_per_step))
                result.rejections.append("too_many_tool_calls")
                accepted_batch = False
                continue
            part = dispatcher.function_response_part(call)
            response_json = part.function_response.response if part.function_response else {}
            accepted = bool(response_json) and response_json.get("status") in {"ok", "received"}
            accepted_batch = accepted_batch and accepted
            if accepted and call.name == "propose_selection":
                selection_proposed = True
                preferences_for_selection = False
                result.design_rationale = None
            elif accepted and call.name == "set_layout_preferences":
                preferences_for_selection = selection_proposed
                rationale = response_json.get("design_rationale")
                result.design_rationale = rationale if isinstance(rationale, str) else None
            if response_json and response_json.get("status") == "rejected":
                result.rejections.append(str(response_json.get("reason")))
            parts.append(part)
        history.append(types.Content(role="user", parts=parts))
        if late_batch or (deadline is not None and time.monotonic() >= deadline):
            result.stop_reason = "time_limit"
            break
        if rejection := dispatcher.input_rejection():
            result.stop_reason = "user_action_required"
            reason = str(rejection["reason"])
            if reason not in result.rejections:
                result.rejections.append(reason)
            break
        ready = dispatcher.state.selection is not None and dispatcher.state.preferences is not None
        if capped and not (
            ready and accepted_batch and selection_proposed and preferences_for_selection
        ):
            result.stop_reason = "incomplete"
            break
        if ready:
            result.stop_reason = "complete"
            break
    logger.info(
        "agent_round prompt=%s stop=%s steps=%d rejections=%s models=%s",
        prompt_id,
        result.stop_reason,
        result.steps,
        result.rejections,
        [r.model for r in result.llm_results],
    )
    return result
