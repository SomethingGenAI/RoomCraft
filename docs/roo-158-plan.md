# ROO-158 implementation and test plan

Draft, 22 December 2026. Start from ROO-157 at `d093206`. Use [PR #83](https://github.com/SomethingGenAI/RoomCraft/pull/83)
at `f159736` for its Converse translation, tier data, pricing parser and test cases.
Keep Gemini as the default. Defer environment file cleanup and the settings helper.
Embeddings, deployment, prompt changes and the evaluation baseline stay outside this change.

## Three reviewable changes

Write each new regression test first. Check that it fails for the intended reason and
passes with the smallest implementation. Use fake SDK responses and synthetic inputs.

### 1. Select models and account for cost

Extend the draft's validated registry. Resolve family and task tier at client construction.
Derive the provider, primary, fallback and route. Use the actual model for intake and ledger
pricing. The draft's `config.py` applies explicit prices to every model.

- Preserve Gemini defaults. Switch to Claude with existing Gemini model and price overrides
  present. Neither override may carry across. Reject invalid family and tier combinations.
- Select distinct intake and planning tiers in one process. Check fallback selection for each.
- Simulate a busy primary with no usage followed by a differently priced fallback. Confirm
  the ledger keeps the first reservation, charges the fallback at its own rate exactly once
  and refuses the next attempt if the cap is exhausted.

### 2. Add Claude through Bedrock

Port the adapter to `llm_messages.py`, `PreparedRequest` and the existing factory. Keep retry,
deadline, cooldown and spend policy in `LLMClient`. Inject a fake transport in tests and
block accidental SDK network calls.

- Round-trip a tool call and its result ID. Validate structured intake with Pydantic.
  Reject a budget increase, malformed call and incomplete batch.
- Exercise a shortened timeout with no fallback or cooldown. Check that the SDK sends
  once per reserved attempt, even on an error.
- Run a synthetic proposal through real verification. Confirm a valid plan is released
  and a failed or stale check releases nothing.

### 3. Extend family support

Verify GPT and Nova access and request shapes before enabling entries. Record capabilities
and EU or global routes in data. Extend the AWS price refresh and `check_llm`.

- Test primary and fallback request options independently. Missing or ambiguous prices
  must leave the registry unchanged.
- Check each configured model in the discovery output. The current Gemini check returns
  zero even when a fallback is listed as unavailable (`test_llm_provider.py`). Preserve
  that CLI behaviour and record missing-model cases as unverified. Check embeddings separately.
- Run one bounded planning smoke test per configured family. A fallback success cannot
  establish that the primary works.

## Keep the diff small

- Reuse `test_llm_provider.py`, `test_llm_client.py`, `test_llm_limits.py` and
  `test_api_cost.py`. Add adapter and registry cases only where behaviour differs.
  Keep the existing Gemini assertions intact. Use parametrized cases for family differences.
- Review the diff for duplicate policy, provider checks in callers and unrelated refactors.
  Keep the four tools, solver, recovery and release checks unchanged. Exercise
  `test_agent_output_completion.py`, `test_orchestrator.py` and `test_planning_client_lifetime.py`.
- Run focused tests during each change, then `uv run pytest -m "not slow"`.
  Before merge run full `uv run pytest`, Ruff lint and format checks, `git diff --check`,
  settings JSON validation and the LLM/solver split review. Compare failures and skips
  against the starting commit. Verify Gemini request payloads and cost totals with fake SDKs.

## Live validation and default decision

Keep network calls separate from pytest. Check access to primary and fallback models,
including the previously unavailable Haiku 4.5 fallback. Discovery alone cannot prove
generation works. Use bounded calls and record the actual model that answered.

Compare the candidate and Gemini on the same planning and intake dev cases with fixed
prompts and inputs. Compare verified plans, expected outcomes, intake fields and adversarial
safety separately. Report latency, cost and fallback use. Save dated results in a new
directory, leaving previous evidence and held-out data untouched. Retain Gemini unless
both tasks meet or beat it, safety holds and the team approves a recorded decision.
