# Bounded recovery development comparison — 4 December 2026

An exhausted initial search can use five additional candidates for an optional-item
removal while keeping the original time limit. The initial selection retains its
entire candidate allowance. No must-have, owned or pinned item may be removed.

All runs use the same 20 public development rooms, three budgets and four authored
synthetic products: **60 requests per run**. No held-out input, real retailer or model
was called. Each shown result passed the separate release checker and its repeated
check. The repeat is consistency evidence, not another independent K1 experiment.

| Initial candidates | Additional recovery pool | Released / requests | Initial / rule successes | Optional items retained | Total candidates used | Median / p95 seconds |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 40 | 0 | 58/60 | 38 / 20 | 38 | 193 | 0.0455 / 0.2395 |
| 40 | 5 | 60/60 | 38 / 22 | 38 | 199 | 0.0454 / 0.2418 |
| 40 | 10 | 60/60 | 38 / 22 | 38 | 199 | 0.0455 / 0.2391 |
| 20 | 5 | 60/60 | 38 / 22 | 38 | 159 | 0.0469 / 0.2824 |

Every run retains its complete raw requests, limits and failed outcomes. The reserve-0
run preserves the two exhausted gen003715 radiator requests at EUR500/EUR900. The
five-candidate reserve recovers those requests by removing the optional wardrobe.
Across the three 40-candidate runs, each initial status/candidate count is identical
and all initial released selections retain the same item IDs. The 20-candidate run
is a separate configuration matching the application's candidate settings; its
three-second engine budget excludes agent/intake/network/database/browser time.

Five is the smallest **tested** nonzero reserve and succeeds with both initial limits.
The ten-candidate comparison adds no benefit here; smaller nonzero reserves were not
tested. This supports the configured development default of five without reducing
the initial allowance. It does not establish final K2 or K6, real fit, style or UAT.

## Artifacts and input identity

`reserve-0/`, `reserve-5/` and `reserve-10/` contain the recorded comparison from the
current application library atop `033f8b2`, subsequently committed as `728c4c7`.
`manifest.json` records that dirty-code run; `commit-validation.json` confirms the
committed recovery/schema source hashes match the measured files. No source bytes
or historical artifact was relabelled. `initial-20-reserve-5/` is the subsequent
existing-CLI run on the focused PR20 implementation, with its own complete manifest.

The original 40-candidate request hashes contain room, selection, verification
context, budget and limits. Adding `max_recovery_candidates` changes that serialized
input even when it is zero. The outer comparison manifest verifies the original
hashes **after excluding only that new field**, with all other inputs unchanged.
This proves legacy-input continuity, not identical full limits: every run records
its actual reserve and new request hashes. Initial 20 differs in another explicit
setting and is not assigned a legacy 40-candidate identity. Historical 58/60 and
60/60 files under `evaluation/evidence/` remain byte-identical.

## Reproduce with the existing benchmark

From the repository root, select a new output directory for each immutable run:

```bash
uv run python -m evaluation.benchmark --max-candidates 40 --max-recovery-candidates 0 --output artifacts/evaluation/recovery-40-0
uv run python -m evaluation.benchmark --max-candidates 40 --max-recovery-candidates 5 --output artifacts/evaluation/recovery-40-5
uv run python -m evaluation.benchmark --max-candidates 40 --max-recovery-candidates 10 --output artifacts/evaluation/recovery-40-10
uv run python -m evaluation.benchmark --max-candidates 20 --max-recovery-candidates 5 --output artifacts/evaluation/recovery-20-5
```

Time defaults to three seconds, one worker and seed zero. Hardware/load affect timing
and bounded outcomes; retain every failure. The CLI records both initial and reserve
limits, total candidate usage and optional retention. Default reserve 0 preserves
the old library behavior. A/B reviewers: Nam/Luis and Zishan/Ishani; human review is
pending. GenAI assistance: Nam operated Codex (gpt-6.1-sol) for implementation, checks
and this development evidence; the AI usage log records actual validation separately.
