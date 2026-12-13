# eval

Dev/test data and evaluation harness for K1–K6. Dev and held-out test sets stay in separate paths; see ROO-22.

## Planning agent (ROO-94)

`eval/agent_planning_dev.py` runs the planning agent through the product path (`run_planning`) on
`dev/agent_planning.jsonl` with the rooms in `dev/agent_rooms.json`. It calls Gemini and costs a
little; `--case dev-p01` runs one case. It reports released plans, K2 (first proposal rejected,
resolved by rule or agent), K6 (time and estimated API cost per request) and adversarial safety.
The rooms, check policy and destination are authored dev choices, not measured rooms or product
decisions. Dev data only.
