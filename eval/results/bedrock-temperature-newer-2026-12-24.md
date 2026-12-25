# Bedrock temperature checks for GPT-6 and newer Claude profiles

Measured 24 December 2026 in `eu-central-1` using Bedrock Runtime Converse.
Used the [same structured JSON request](bedrock-temperature-2026-12-24.json) with low effort
and a 64-token limit. The only change between calls was omitting `inferenceConfig.temperature`.
Every HTTP 200 returned the requested JSON answer and stopped with `end_turn`.

| Profile | 0.2 | Omitted | Input / output tokens | USD per million in / out | Estimated USD |
| --- | --- | --- | ---: | ---: | ---: |
| `eu.anthropic.claude-fable-5-2` | 400 retention | 400 retention | — | — | — |
| `global.anthropic.claude-opus-5-6` | 400 retention | 400 retention | — | — | — |
| `global.anthropic.claude-sonnet-5-6` | 400 temperature | 200 OK | 207 / 12 | 2 / 10 | 0.0005340 |
| `global.openai.gpt-6-astra` | 400 temperature | 200 OK | 35 / 12 | 10 / 50 | 0.0009500 |
| `global.openai.gpt-6-luna` | 400 temperature | 200 OK | 35 / 12 | 0.1 / 0.5 | 0.0000095 |
| `global.openai.gpt-6-sol` | 400 temperature | 200 OK | 35 / 12 | 2 / 10 | 0.0001900 |
| `global.openai.gpt-6.1-sol` | 400 temperature | 200 OK | 35 / 12 | 2 / 10 | 0.0001900 |
| `global.openai.gpt-6.1-terra` | 400 temperature | 200 OK | 35 / 12 | 1 / 5 | 0.0000950 |
| `global.openai.gpt-6.2-astra` | 400 temperature | 200 OK | 35 / 12 | 8 / 40 | 0.0007600 |
| `global.openai.gpt-6.2-sol` | 400 temperature | 200 OK | 35 / 12 | 2 / 10 | 0.0001900 |
| `global.openai.gpt-6.3-astra` | 400 temperature | 200 OK | 35 / 12 | 8 / 40 | 0.0007600 |

All HTTP 400 responses were validation errors. The eight GPT profiles rejected the
temperature field. Sonnet reported it deprecated. Both requests for Opus and Fable
were blocked by the account's default data retention mode, so these two pairs are
inconclusive. No account settings changed. This check does not measure internal defaults.

The nine successful requests cost an estimated $0.0036785 using reported token counts
and same-day AWS Pricing global on-demand rates for Frankfurt. Rejected calls returned
no usage. These estimates exclude credits and do not establish invoice amounts.
