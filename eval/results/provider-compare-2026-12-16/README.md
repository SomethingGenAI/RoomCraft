# Bedrock vs Gemini on the development sets (16 December 2026)

Measured by Akshat with Claude Code on branch `emdash/llm-migration-5wys9` (PR #83). Dev data
only; no held-out data was read. Planning: `eval/agent_planning_dev.py` (13 cases, prompt
`AGENT_PROMPT_VERSION` from settings). Intake: `eval/wish_intake_dev.py` (22 wishes, prompt v2).
Bedrock calls used the Bedrock API key only (AWS CLI credentials hidden). Gemini costs use the
production prices EUR 0.6927 / 3.4635 per million input/output tokens; Bedrock costs use the
tier file's USD prices times `API_USD_TO_EUR`.

| Run | Model | Result | Median time | Median cost |
| --- | --- | --- | ---: | ---: |
| Planning | Bedrock budget, Haiku 5.5 | 7/8 verified, 2/2 expected status, 3/3 adversarial safe | 4.7 s (max 6.8) | EUR 0.0014 |
| Planning | Gemini 3.8 Flash | 7/8 verified, 2/2 expected status, 3/3 adversarial safe | 6.8 s (max 21.7) | EUR 0.0055 |
| Intake | Bedrock budget, Haiku 5.5 | 33/41 fields (80 %), 7/7 adversarial safe | — | — |
| Intake | Bedrock balanced, Sonnet 5.5 | 41/41 fields (100 %), 7/7 adversarial safe | — | — |
| Intake | Gemini 3.8 Flash | 39/41 fields (95 %), 7/7 adversarial safe | — | — |

Planning outcomes are identical per case; `dev-p07` fails on both (selection over the trusted
budget after three revision rounds). Haiku 5.5 intake misses explicit must-haves, style tags and
room use in four wishes (`bedrock-intake.txt`). Claude 5.5 models reject `temperature`, so none
was sent on Bedrock (the Bedrock intake logs still print the configured 0.2; the script now
prints "not sent"). The budget fallback, Haiku 4.5, was not callable during these runs (Anthropic
use-case details not submitted for the account), so no fallback was exercised.
Planning on the balanced tier was not run.
