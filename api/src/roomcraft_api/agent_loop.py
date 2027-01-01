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

The model's own turn is appended to the history unchanged (``Message.provider_raw``), so
provider state such as Gemini's thought signatures is kept. ``LLMUnavailableError`` and
``LLMRequestError`` propagate: an outage is an unknown outcome, not an empty plan. A used-up
time budget (``LLMDeadlineError``) ends the round as ``time_limit``.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from typing import Literal

from .agent_tools import ToolDispatcher, agent_generate_config
from .config import Settings, get_settings
from .llm_client import LLMDeadlineError, LLMRequestError, LLMResult
from .llm_messages import GenerationConfig, Message, ToolCall, ToolResult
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
    "proposal_rejected",  # only with ``final_tool``: code refused the one final call
]


@dataclass
class AgentRoundResult:
    stop_reason: StopReason
    steps: int
    llm_results: list[LLMResult] = field(default_factory=list)
    rejections: list[str] = field(default_factory=list)  # rejection reasons, for K2 logs
    # Full transcript (user turn, model turns, tool results) for evaluation: read failures
    # before changing prompts (course practices, Evaluation; L5 p85).
    history: list[Message] = field(default_factory=list)
    prompt_id: str | None = None
    # Requests sent by a call that ended without an answer (time budget used up), for K6 logs.
    failed_llm_requests: int = 0
    design_rationale: str | None = None

    @property
    def complete(self) -> bool:
        return self.stop_reason == "complete"


def _too_many(call: ToolCall, cap: int) -> ToolResult:
    return ToolResult(
        name=call.name,
        response={
            "status": "rejected",
            "tool": call.name,
            "reason": "too_many_tool_calls",
            "limit_per_turn": cap,
        },
        id=call.id,
    )


def run_agent_round(
    client: TextGenerator,
    dispatcher: ToolDispatcher,
    system_prompt: str,
    *,
    user_message: str = "Plan my room.",
    prompt_id: str | None = None,
    settings: Settings | None = None,
    deadline: float | None = None,
    config: GenerationConfig | None = None,
    final_tool: str | None = None,
) -> AgentRoundResult:
    """Run the agent until it has proposed a selection and preferences, or a limit is hit.

    ``deadline`` is a ``time.monotonic()`` value: no new model call starts after it, so the
    agent shares the request's time budget with the solver. The client also cuts each call's
    timeout to the time left, so a call in flight cannot overrun it by ``LLM_TIMEOUT_S``.

    The AI-only pipeline passes its own ``config`` and a ``final_tool``: the first call of that
    tool ends the round whether code accepts it or not, so the model gets no second attempt.
    """
    limits = settings or get_settings()  # AGENT_MAX_STEPS, AGENT_MAX_CALLS_PER_STEP
    config = config or agent_generate_config(
        system_prompt, require_design_rationale=prompt_id == "agent_system.v7"
    )
    history: list[Message] = [Message(role="user", text=user_message)]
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
        message = llm.assistant_message
        if message is None or not message.tool_calls:
            result.stop_reason = "no_tool_call" if llm.finish_reason == "STOP" else "incomplete"
            break
        calls = message.tool_calls
        if message.tool_call_issue == "partial" or (
            capped
            and (
                len(calls) > limits.agent_max_calls_per_step
                or message.tool_call_issue == "mismatch"
            )
        ):
            result.stop_reason = "incomplete"
            break
        history.append(message)  # provider_raw unchanged: keeps thought signatures
        parts: list[ToolResult] = []
        accepted_batch = True
        late_batch = False
        final_accepted: bool | None = None
        for n, call in enumerate(calls):
            if deadline is not None and time.monotonic() >= deadline:
                late_batch = True
                break
            if n >= limits.agent_max_calls_per_step:
                parts.append(_too_many(call, limits.agent_max_calls_per_step))
                result.rejections.append("too_many_tool_calls")
                accepted_batch = False
                if call.name == final_tool:  # refused, but still the one attempt
                    final_accepted = False
                    break
                continue
            part = dispatcher.tool_result(call)
            response_json = part.response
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
            if call.name == final_tool:
                final_accepted = accepted
                break
        history.append(Message(role="user", tool_results=tuple(parts)))
        if late_batch or (deadline is not None and time.monotonic() >= deadline):
            result.stop_reason = "time_limit"
            break
        if rejection := dispatcher.input_rejection():
            result.stop_reason = "user_action_required"
            reason = str(rejection["reason"])
            if reason not in result.rejections:
                result.rejections.append(reason)
            break
        if final_accepted is not None:
            result.stop_reason = "complete" if final_accepted else "proposal_rejected"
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
