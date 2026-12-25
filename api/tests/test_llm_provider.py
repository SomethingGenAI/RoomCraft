"""Offline compatibility checks at the provider boundary."""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from google.genai import types
from pydantic import ValidationError

from roomcraft_api import check_llm
from roomcraft_api.agent_loop import run_agent_round
from roomcraft_api.agent_tools import ToolDispatcher, TurnState, agent_generate_config
from roomcraft_api.config import Settings
from roomcraft_api.llm import GeminiJsonLLM, ProviderJsonLLM
from roomcraft_api.llm_client import LLMResult, Usage
from roomcraft_api.llm_factory import make_llm_client
from roomcraft_api.llm_gemini import GeminiClient
from roomcraft_api.llm_messages import GenerationConfig, Message, ToolCall, ToolResult


def test_neutral_agent_turn_needs_no_sdk_response() -> None:
    calls = (
        ToolCall("raise_budget", {"budget_cents": 999999}, id="forbidden"),
        ToolCall("propose_selection", {"items": "invalid"}, id="bad-args"),
    )
    model = Mock()
    model.generate.return_value = LLMResult(
        text=None,
        model="fake",
        purpose="agent",
        usage=Usage(),
        latency_s=0,
        used_fallback=False,
        finish_reason="STOP",
        assistant_message=Message(role="assistant", tool_calls=calls),
    )
    dispatcher = ToolDispatcher(TurnState())
    result = run_agent_round(
        model, dispatcher, "system", settings=Settings(_env_file=None, agent_max_steps=1)
    )
    assert isinstance(model.generate.call_args.kwargs["config"], GenerationConfig)
    assert not result.complete and dispatcher.state.selection is None
    assert result.rejections == ["tool_not_authorized", "invalid_arguments"]
    assert [r.id for r in result.history[-1].tool_results] == ["forbidden", "bad-args"]


def test_gemini_round_trip_preserves_signature_tools_and_result_id() -> None:
    content = types.Content(
        role="model",
        parts=[
            types.Part(
                thought_signature=b"\xff\xfe\x00",
                function_call=types.FunctionCall(
                    name="search_catalog", args={"category": "desk"}, id="search-1"
                ),
            )
        ],
    )
    sdk = Mock()
    sdk.models.generate_content.return_value = types.GenerateContentResponse(
        candidates=[types.Candidate(content=content, finish_reason=types.FinishReason.STOP)]
    )
    settings = Settings(_env_file=None, llm_thinking_level="low")
    client = GeminiClient(settings, client=sdk)
    config = agent_generate_config("system")
    first = Message(role="user", text="desk")
    answer = client.generate([first], purpose="agent", config=config)
    turn = answer.assistant_message
    assert turn is not None
    assert turn.tool_calls == (ToolCall("search_catalog", {"category": "desk"}, "search-1"),)
    result = ToolResult("search_catalog", {"status": "ok"}, "search-1")
    client.generate(
        [first, turn, Message(role="user", tool_results=(result,))], purpose="agent", config=config
    )
    request = sdk.models.generate_content.call_args.kwargs
    user, model, reply = request["contents"]
    assert user == types.Content(role="user", parts=[types.Part(text="desk")])
    assert model is content
    assert reply.parts[0].function_response.id == "search-1"
    assert reply.parts[0].function_response.response == result.response
    sent = request["config"]
    assert sent.system_instruction == "system" and sent.automatic_function_calling.disable
    assert sent.thinking_config.thinking_level == types.ThinkingLevel.LOW
    assert [d.parameters_json_schema for d in sent.tools[0].function_declarations] == [
        spec.parameters for spec in config.tools
    ]


def test_intake_matches_legacy_json_request(monkeypatch: pytest.MonkeyPatch) -> None:
    sdk = Mock()
    sdk.models.generate_content.return_value = types.GenerateContentResponse(
        candidates=[types.Candidate(finish_reason=types.FinishReason.STOP)]
    )
    monkeypatch.setattr("roomcraft_api.llm_gemini.genai.Client", lambda **kwargs: sdk)
    settings = Settings(_env_file=None, gemini_api_key="test-key", llm_temperature=0.25)
    schema = {"type": "object", "properties": {"style": {"type": "string"}}}
    assert GeminiJsonLLM is ProviderJsonLLM
    ProviderJsonLLM(settings).generate_json("wish", schema)
    legacy = types.GenerateContentConfig(
        response_mime_type="application/json",
        response_json_schema=schema,
        temperature=settings.llm_temperature,
        max_output_tokens=settings.llm_max_output_tokens,
    )
    GeminiClient(settings).generate("wish", purpose="wish_intake", config=legacy)
    neutral_request, legacy_request = sdk.models.generate_content.call_args_list
    assert neutral_request == legacy_request


def test_check_llm_lists_models_and_closes_without_generation(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    settings = Settings(_env_file=None, gemini_api_key="test-key", llm_fallback_model="backup")
    sdk = Mock()
    sdk.models.list.return_value = [
        SimpleNamespace(name=f"models/{settings.llm_model}"),
        SimpleNamespace(name=settings.embedding_model),
    ]
    constructor = Mock(return_value=sdk)
    monkeypatch.setattr("roomcraft_api.llm_gemini.genai.Client", constructor)
    monkeypatch.setattr(check_llm, "get_settings", lambda: settings)
    assert isinstance(make_llm_client(settings), GeminiClient)
    constructor.assert_not_called()
    assert check_llm.main() == 0
    # Model discovery uses SDK defaults, independent of the generation timeout and retries.
    constructor.assert_called_once_with(api_key="test-key")
    assert capsys.readouterr().out.splitlines() == [
        f"{settings.llm_model}: available",
        "backup: NOT available",
        f"{settings.embedding_model}: available",
    ]
    sdk.models.generate_content.assert_not_called()
    sdk.close.assert_called_once_with()


def test_settings_validation_message_omits_secret_input() -> None:
    with pytest.raises(ValidationError) as error:
        Settings(_env_file=None, app_access_password="private")
    assert "private" not in str(error.value)
