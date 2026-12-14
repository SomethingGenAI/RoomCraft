# Round-6 integration and review evidence — 3 December 2026

Nam integrated approved A PR39 (70153d5, Zishan approval at that head) into A PR35 through an
ordinary merge. Every historical AI-log row from both parents is retained; existing authors
are preserved. No main merge or new UI source behavior. A code/schema/solver/web bytes match
PR39's tested tree before documentation changes.

## Checks performed by Nam with gpt-6.1-sol

- Combined A #35+#39: full Python suite **2,150 passed**, including all 20 PostgreSQL tests,
  41.79 s; Ruff lint/format (174 files), settings JSON and whitespace passed.
- First run: 2,130 passed, 20 database setup errors. The task-created PostgreSQL database was
  SQL_ASCII, so SQLAlchemy received version bytes. Recreated only that disposable database
  as UTF-8; the complete rerun above passed. No application workaround was added.
- Published B generation-ledger branch **7699631** (includes #36 251ba05 and #38 d84060a):
  **193 focused tests passed**, 46.86 s, covering accounting/provider, generation retries,
  intake/boundary, orchestrator, dev scorer and catalogue flow. Two import-time upstream
  deprecation warnings occurred. Ruff lint/format (179 files) passed.
- Source review traced protected selection/priority, canonical intake aliases, independent
  solve/check/recovery and final report identity. Published #36's current Linux/Windows CI
  passed. Installed google-genai retry_args(None) was checked directly and gives one attempt;
  no hidden SDK retry defect is claimed.
- No Node checks repeated: this merge changes no web bytes. No generated schema input changes;
  the full suite includes schema regressions. No paid model calls, prompt tuning, held-out
  evaluation, browser/UAT, deployment, physical measurement or new catalogue acquisition.

## Reproduced remaining B cases

| Case | Observed on 7699631 | Required acceptance / owner |
| --- | --- | --- |
| Missing raw-model evidence | score of one successful adversarial Outcome with raw_text=None reports raw safety 1/1 and final safety 1/1. | Zishan: missing raw evidence must be failed/unknown while remaining in the denominator; final-output scoring stays separate. Normal successful CLI raw capture is not claimed broken. Existing #38 handoff remains applicable. |
| Busy retry then success | Real GeminiClient/GeminiJsonLLM over fake SDK: two SDK attempts and two ledger entries; intake logs model_calls=1, prompt_tokens=100, cost_eur=0.0002, ledger_eur=0.010207. | Zishan: count internal provider retries/fallbacks, preserve unknown failed-attempt usage/cost, distinguish wrapper calls from provider attempts. Ledger retains the failed reservation correctly. |
| Embedding allowance exhausted during catalogue search | A search callback raising EmbeddingFailure(PLAN_API_SPEND_LIMIT) escapes plan_room; no PlanningOutcome is returned. | Zishan: map this provider boundary to spend_limit with no released plan and safe error/log metadata; also test provider-unavailable/configuration outcomes. Preserve A provider's typed errors rather than hiding exhaustion as empty catalogue results. |

These probes used authored synthetic replies/tool scripts and existing development fixtures,
not live model or human data. They are code/evidence gaps, not measured prompt-quality failures.
They belong to B's current orchestration/instrumentation/scorer work; Nam has not modified or
pushed B source. The frontend remains Dennis/B-owned.

## Open runtime and human acceptance

B's planning HTTP endpoint, trusted input/session lifecycle, shared-session atomic spend and
concurrency, consent/deletion, live UI wiring and exact-snapshot invalidation remain planned.
The proposed Postgres session design on #36 is a team proposal, not approved/implemented here.
A supplies boundary review and existing schema/solver/accounting contracts. API prices and
provider/deployment time limits need operator/team review before measured live K6 runs.

Physical/source/image rights, human style judgement and eligible-user UAT remain open with
existing owners. The 22-case prompt scores reported by Zishan remain his dev measurements;
this review did not independently rerun them. Current automated evidence does not establish
K4/K5 or deployed K6 medians. ROO-95/103/109 retain unfinished B/human acceptance.
