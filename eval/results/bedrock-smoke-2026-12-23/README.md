# Paid Bedrock smoke tests, 23 December 2026

Measured on the ROO-158 worktree with synthetic dev inputs. All six primary models
returned schema-valid intake results and produced verified plans after the Terra
fix. These are individual checks of the integration. No held-out cases, prompt
tuning, provider promotion or full comparison with Gemini were involved.

| Primary | Intake fields matched | Planning v2 | Furniture total | Planning cost estimate |
| --- | ---: | ---: | ---: | ---: |
| GPT-5.6 Luna | 2/3 | 8.31 s | €284.96 | €0.000639 |
| GPT-5.6 Terra, rerun | 2/3 | 8.00 s | €418.97 | €0.005460 |
| GPT-5.6 Sol | 3/3 | 7.23 s | €284.96 | €0.012574 |
| Claude Haiku 5.5 | 2/3 | 4.95 s | €403.98 | €0.001404 |
| Claude Sonnet 5.5 | 3/3 | 6.00 s | €219.98 | €0.027757 |
| Claude Opus 5.5 | 3/3 | 11.68 s | €458.96 | €0.074148 |

The local planning prompt was v2. A separate repeat on the repository default v6
also passed verification for Luna (9.13 s, €284.96) and Haiku (6.12 s, €393.98).
All successful plans used the selected primary and the same €1,000 budget.
Luna recovered from a duplicate priority rejection on v2. The first Terra run
failed after a tool call when binary data in the returned turn could not be
serialized for the input-size check. Encoding only the copy used for sizing
fixed the regression. The original turn still goes to the SDK.

## Method and evidence

- [Capability probes](probes.jsonl) cover short Converse tool and JSON
  requests with low effort and a 96-token output cap. The account rejected Haiku 4.5
  for missing use-case details. It is excluded from active tiers. Discovery listed
  the six active profiles. Failover was exercised offline, not forced on live calls.
- [Application runs](runs.jsonl) record the actual answering models, elapsed time,
  field matches or plan result and ledger entries (purpose, EUR, basis). The failed
  Terra run precedes its rerun. No conversation or private credentials are stored.
- A local runner used the normal client factory, `run_intake` on `dev-w01` with
  `wish_intake.v2`, and `eval.agent_planning_dev.run_case` on `dev-p01` with real
  Gemini embeddings, solver and verification. Field matches compare sets of must-haves,
  owned items and room uses. Every missed field was room use.
- Requests used `eu-central-1`, global GPT and EU Claude profiles, low effort,
  no temperature, 32,768 input bytes, 2,048 output tokens, and zero busy or
  malformed-output retries. Initial per-attempt reserves were €0.12 for budget and
  balanced, €0.25 for quality. The v6 runs also included the model-specific reserve
  check. Each operation was capped at €0.50 within a €1 combined test allowance.
- At the configured 0.97 EUR/USD, reported usage estimates total €0.148366 for
  the application runs including the failed attempt and €0.007885 for the probes.
  The denied request reported no usage. These figures are estimates before credits,
  not an invoice.
