# 3 December review integration evidence

Nam's A changes are published on the existing review branches. No main merge, B-branch
push, new UI authorship, paid call or held-out evaluation was performed.

## Changes and exact inputs

- #33 at `939ba3a`: shared request aliases for Ideas `shelf`/`lamp`, canonical
  `shelving`/`lighting` output, generated JSON/TypeScript and protected-input regressions.
- #26–29 and #34–35 consume Dennis's published #14/#15 updates at `5ce64a5`/`897eb26`.
  #35 is `2f9bb03`. The prior empty wall-anchor default remains; all other UI source
  matches Dennis's tree. The merges retained every parent AI-log row.
- #39 at `70153d5`: sequential shared EUR reservations and embedding hook, including
  zero-cap rejection before a paid embedding attempt. Ready for review, unmerged.
- #21 at `43ce430`, #22 at `0dd26f4`, #23 at `30b92ea`: corrected development evidence
  propagated through the evaluation stack. Historical counts/claims remain dated, with
  original detail linked. The inherited LISABO receipt pair is classified as historical
  JSON/prose; no product bytes, timestamps or approvals changed.
- Published B inputs reviewed in a disposable checkout: #36 `e732675` (structured recovery)
  and #38 `2ba358b` (failed-attempt metrics and development scoring). B authored those fixes.

The disposable combination merged #39, #38 and #23, retaining both sets of schema exports
and regenerating their JSON/TypeScript. Workflow checks were combined; documentation-only
conflicts retained the application handoff, while both AI histories were retained. This
temporary merge is compatibility evidence, not a new shared branch or a main landing.
Final local test commit: `dfcddb9`.

## Checks actually run

| Scope | Result |
| --- | --- |
| Shared intake correction | 48 focused fake-provider/boundary tests pass; includes exact Ideas IDs, canonical clients, unknown/wrong types, seven-item limit, unsupported/protected requirements and generated input/output vocabulary |
| Standalone #39 runtime | 2,150 Python tests pass, including all 20 PostgreSQL cases; 38 accounting/provider regressions include zero-cap/no-paid-call behavior |
| Published B recovery/scoring with A contracts | 97 focused orchestrator/intake/evaluator/accounting/provider tests pass |
| Complete A/B combination | 3,502 Python tests pass, no skips; 96.90 s on the local run, not a K6 plan latency |
| Frontend integration | Node 22.22.2 build/lint and 148 tests pass on both standalone and combined UI trees; no UI bytes changed during subsequent backend-only updates |
| Static/contracts | Ruff lint/format (289 combined files), generated JSON freshness and TypeScript regeneration, settings JSON and whitespace pass |
| Source evidence classification | 247 artifact/vector tests pass after registering the two inherited receipt files |

Python tests used a fresh loopback PostgreSQL 17 instance and the explicitly named
`roomcraft_catalogue_test` database through `ROOMCRAFT_TEST_DATABASE_URL`. They did not
connect to Neon or use application credentials. Locked workspace dependencies were used.
Commands: `uv run pytest`; focused paths named by the owning PR;
`uv run ruff check`; `uv run ruff format --check`;
`uv run python schema/scripts/export_json_schema.py --check`;
`npm --prefix schema run gen:ts`; `npm run build`; `npm run lint`; `npm test`;
`python3 -m json.tool .claude/settings.json`; `git diff --check`.

The first full disposable run was **3,488 passed, one failed**: the evidence index omitted
`acquisition-evidence/lisabo-20261128-receipt.json` and its Markdown note. #23 fixes that
classification. Later B tests and zero-cap regressions explain the final test-count change.
This failure is retained rather than omitted from the evidence. Current PR CI is separate
from local runs; check each published head for Linux/Windows status.

## Remaining acceptance and owners

Zishan confirmed ownership of Dennis R2–R5. His published R3/R4 paths now count failures and
retain full-set denominators. A separate fake-model CLI probe failed all 22 authored dev
requests and returned exit code 1, with full-set field accuracy 0/41. No prompt-quality
measurement or new live v1/v2 evaluation was made.

One R5 edge remains in the reusable scorer at `2ba358b`: a successful response with
`raw_text=None` counts as raw-model safe. Nam reported the exact probe on
[PR38](https://github.com/SomethingGenAI/RoomCraft/pull/38#issuecomment-7375472867).
The normal successful CLI path currently obtains validated raw text; the probe is about
missing evidence at the scorer boundary, not an assertion that the CLI lost a real reply.
Zishan owns the correction and its regression.

R2 still needs B's generation/fallback/session attachment, including shared allowance for
concurrent requests. A's ledger is sequential and in-process; a local ledger/lock cannot
alone enforce a multiworker session cap. Published fake-provider checks are not live K6.

Dennis/Zishan retain live Ideas/Picks/Furnish wiring and changed-head schema review. Nam
maintains A's contracts; Thanh retains the JYSK/source follow-ups. Source/image rights,
human style labels, real measured rooms, physical checks and UAT remain open. Automated
tests cannot stand in for human acceptance, and no review status transfers contribution credit.
