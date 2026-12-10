# Reading the agent logs

The API logs what the planning agent did, how long each part took and what failed (ROO-146).
Lines come from the `roomcraft_api` loggers at INFO level. They carry codes, counts and
durations only. User wishes, model text, retailer text, tool arguments and exception messages
are never logged.

## Find one request

Every HTTP request gets a random 12-character ID. It appears as `request=` on each line and in
the `X-Request-ID` response header. When a plan fails in the browser, copy that header from the
network tab and search the logs for it (`grep request=<id>`, or the Vercel log search).

## Line types

| Line | One per | What it shows |
| --- | --- | --- |
| `planning_phase phase=… outcome=ok\|error duration_ms=…` | phase | Where time goes. Phases: `validate_catalogue`, `style_embedding`, `agent_round` (with `revision_round`), `solve_and_recover`, `release_check`. On failure: `error_type`, the exception class only. |
| `agent_tool tool=… status=… reason=… results=… duration_ms=…` | tool call | What the agent did. `status` is `ok`, `received`, `rejected`, `unavailable` or `error`; `reason` is the rejection code. |
| `agent_round … steps=… rejections=… duration_s=… llm_latency_s=… failed_llm_requests=…` | agent round | How the round ended (`stop`), and how much of it was model latency. |
| `llm_call purpose=… model=… fallback=… latency_s=… …tokens` | answered model call | Model, fallback use, latency and tokens. Retries and failures are WARNING lines from `llm_client`. |
| `planning status=… elapsed_s=… …` | request | Final outcome, revision rounds, solver results, call counts, tokens and cost (K2/K6). |

Example (scripted model, development catalogue; abridged):

```text
INFO roomcraft_api.planning_service request=a9e1659ccc64 planning_phase phase=validate_catalogue outcome=ok duration_ms=41
INFO roomcraft_api.agent_tools request=a9e1659ccc64 agent_tool tool=search_catalog status=ok reason=None results=1 duration_ms=153
INFO roomcraft_api.agent_tools request=a9e1659ccc64 agent_tool tool=propose_selection status=received reason=None results=- duration_ms=0
INFO roomcraft_api.agent_loop request=a9e1659ccc64 agent_round prompt=agent_system.v2 stop=complete steps=2 rejections=[] models=['fake', 'fake'] duration_s=1.12 llm_latency_s=0.00 failed_llm_requests=0
INFO roomcraft_api.orchestrator request=a9e1659ccc64 planning_phase phase=agent_round revision_round=0 outcome=ok duration_ms=1119
INFO roomcraft_api.orchestrator request=a9e1659ccc64 planning_phase phase=solve_and_recover outcome=ok duration_ms=492
INFO roomcraft_api.orchestrator request=a9e1659ccc64 planning_phase phase=release_check outcome=ok duration_ms=51
INFO roomcraft_api.orchestrator request=a9e1659ccc64 planning status=verified elapsed_s=1.93 agent_rounds=1 …
```

## Typical questions

- **Slow?** Compare the `planning_phase` durations. In an agent round, `llm_latency_s` close to
  `duration_s` means the model is the bottleneck; otherwise look at the `agent_tool`
  `search_catalog` durations.
- **Failing?** The last `planning_phase … outcome=error` names the phase and exception class.
  `agent_tool … status=rejected reason=…` shows which tool calls code refused, and why.
- **Repeated rejections?** Several `propose_selection status=rejected` lines with the same
  reason in one round usually point to a prompt problem, not a solver problem.

If you add a line, log codes and counts only and keep the `request=` field.
