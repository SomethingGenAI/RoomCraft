# eval

Dev/test data and evaluation harness for K1–K6. Dev and held-out test sets stay in separate paths; see ROO-22.

## Planning agent (ROO-94)

`eval/agent_planning_dev.py` runs the planning agent through the product path (`run_planning`) on
`dev/agent_planning.jsonl` with the rooms in `dev/agent_rooms.json`. It calls the configured
`LLM_PROVIDER` (style search always uses Gemini embeddings) and costs a little; `--case dev-p01`
runs one case. It reports released plans, K2 (first proposal rejected, resolved by rule or
agent), K6 (time and estimated API cost per request) and adversarial safety.
The rooms, check policy and destination are authored dev choices, not measured rooms or product
decisions. Dev data only.

## Bedrock embedding comparison (exploration)

`eval/embedding_compare_dev.py --image-paths <private manifest>` embeds the 80 catalogue photos
and the ten `dev/furniture_retrieval.jsonl` style queries with Cohere Embed v4 and Titan
Multimodal on Bedrock (eu-central-1). It ranks the same eligible candidates as the recorded
Gemini run (`dev/furniture_retrieval_run.json`) and reports relevant items in the top 3 next
to it. Images must already be local and match their recorded hashes; nothing is fetched. About
180 requests, a few cents. The result is exploration only; style search stays on Gemini.
