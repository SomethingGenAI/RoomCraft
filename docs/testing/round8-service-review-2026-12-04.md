# Additional service review — 4 December 2026

This records the follow-up to Zishan's [19:14 UTC review](https://github.com/SomethingGenAI/RoomCraft/pull/48#issuecomment-7421579094).
The earlier `5608e49` validation and failed native edit receipts remain historical evidence.
Nam posted the [ownership/shortcut proposal](https://github.com/SomethingGenAI/RoomCraft/pull/48#issuecomment-7422170065)
before changing B-owned service code. B retains review and future ownership; these changes
stay on Nam's PR48 branch. No frontend design or source data is changed.

## Corrections and rationale

| Review item | Disposition |
| --- | --- |
| Client lifetime/cooldown | `6532951`, integrated by `b5234f2`: one lazy app-owned client preserves cooldown across requests and closes at lifespan shutdown. Each request has a separate ledger/deadline view. App/SDK initialization and shutdown are locked; changed runtime configuration requires restart rather than mixing tariffs/keys. |
| Punctuated target IDs | `c0ab931`: existing bounded item-name matching accepts IDs followed by comma/period and still rejects a different target or ambiguity. Two distinct real desk products exercise the duplicate-category path. |
| Code-owned success reason | `c0ab931`: the HTTP response preserves the verified outcome reason, including the cheaper-replacement reason. The model cannot supply verification evidence. |
| Complete MAX_TOKENS tool batches | `f0cd129`: only bounded, matching, accepted calls without continuation/partial metadata may reach mandatory verification. The current round must establish selection and its preferences. Missing/rejected/oversized/mismatched/stale batches fail closed. JSON tasks continue to require STOP. |
| Post-call deadline | Intentionally retained, with checks before, during and after tool work. A paid answer may be too late to execute/release; cost remains accounted. This is distinct from a complete proposal received within the deadline. |
| Missing common request metrics and implicit ledger capability | `2fe616a`, integrated by `e516da2`: one common final record includes actual overall elapsed time, JSON usage/failures and code alternative attempts without invented agent/revision rounds. Binding must be usable before any embedding or generation. Sixteen original-source regressions failed before correction; 149 focused tests passed afterward. |
| Compound cheaper edits | `2fe616a`: the checked-code shortcut is reserved for a conservative single cheaper swap; compound/general/negated requests use B's existing agent loop. Real catalogue/solver/checker regressions retain must-haves/pins. B reviews that boundary and remains responsible for broader semantic edit acceptance. |
| Native cheaper-edit missing item ID | Zishan reproduced the failure and published `6c351c7`; ordinary merge `e63f4f5` preserves his authorship. The provider JSON schema now requires every field recursively while retaining allowed nulls. Models/prompts are unchanged. His 40/50 before and 50/50 after diagnostic results are **reported single-room dev evidence**, not Nam's rerun or K3. |

The release path still reconstructs current catalogue facts and checks the exact room,
selection, preferences, pins, purchase/delivery budget and source snapshot. No new agent
tool, competing planner, prompt promotion or model geometry/budget authority is introduced.

## Additional owner comments

Zishan's [PR42 overrun question](https://github.com/SomethingGenAI/RoomCraft/pull/42#issuecomment-7421717007)
is explicitly considered. His generation change `d22b6c8` keeps an already-paid answer and
charges its overrun; the next reservation is blocked. It is integrated with B44.
A's embedding producer retains its existing rejection policy: its reservation covers the
configured maximum input-token charge, and code rejects a response exceeding that token
bound. Under the supported sequential shared ledger, a valid within-bound answer cannot
overrun its reserved cost. Tests cover valid text/image answers **at** the reserved cap,
free image-cache reuse and zero additional paid requests after exhaustion, plus the existing
over-bound rejection. Retaining an over-bound vector would relax a separate input guard.
Cross-request atomic/session spending remains outside this in-process contract.

Dennis's [new PR50 request](https://github.com/SomethingGenAI/RoomCraft/pull/50#issuecomment-7423136481)
asks for partial retrieval-evaluation receipts after an API failure and named postcode/top-k
settings. Thanh owns that runner/ROO-123 and has full lead freedom. This is an explicit
owner follow-up, not a claim that a failed run is complete. No new retrieval evaluation or
provider call was run in this review pass; existing results and source work are retained.
Zishan's deployment pricing/configuration comment is Luis/B deployment work; no deployment
or current provider pricing verification is claimed here.

## Verification status

- Combined output/client/JSON checks after B44 `6c351c7`: **121 passed**.
- Node22 production build, lint and **222 web tests passed** on `e63f4f5`; subsequent
  request-metrics work has no frontend edits.
- Final combined code `453d359`: **2,697 Python tests passed, no skips**, including
  disposable PostgreSQL, in 190.99 seconds. The first full attempt was interrupted after
  a wrong-port database setup error; the corrected run above supersedes it.
- Shared JSON/TypeScript regeneration/freshness, Ruff and 245-file format check, settings
  JSON, whitespace and UV lock passed. Web/schema/catalogue/CI trees are unchanged from
  the checked `e63f4f5`; all distinct contribution rows from `5608e49`, B44 `6c351c7`
  and metrics `2fe616a` are retained. The 302-file secret-pattern scan found no match.
- Published A45 `54f9d53` includes current B42 `e4982ed`; A46 `4d98397` also includes
  current B44 `6c351c7`; A47 `0a4795b` carries them forward. Their full Python suites
  passed: 2,292/41 PostgreSQL skipped, 2,389/44 skipped and 2,462/49 skipped respectively.
  The app's full 2,697-test run includes PostgreSQL with no skips. Root merge `00e5808`
  retains byte-identical runtime/test/schema/web/catalogue/CI files to tested `453d359`.
- Final published-head CI and exact owner/tracker readbacks are recorded on [PR48](https://github.com/SomethingGenAI/RoomCraft/pull/48);
  they are separate from local test evidence. Current-main merge readiness is separate: a
  read-only PR17 merge-tree check finds config/AI-log/decisions conflicts. Resolve those
  before landing that prerequisite; do not merge the application backwards into foundations.

Nam made no shared Neon mutation, embedding recalculation/promotion, new paid call, held-out
evaluation, B/main/Thanh push, force rewrite, branch deletion or demo restart occurred.
The original EUR5 journal remains conservatively accounted/reserved at EUR3.6438854610.
All 80 photo grants remain unknown. Synthetic preparation remains 30 rooms/90 budgets,
reviewed 0/frozen 0/evaluated 0; real rooms, human language/raters/physical checks/UAT remain
human work. Software checks and handoff are not human approval or KPI achievement.

GenAI acknowledgement: Nam Tran operated Codex (exact model unknown) for this review,
offline integration/regressions and evidence. Original teammate commits and claims are
preserved; changed-head human/B review remains pending.
