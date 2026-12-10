# Bounded planning recovery — ROO-33

Implemented on Nam's `ROO-33/schema-recovery-round-budgets` branch, based on PR48.
A/B review and native deployment acceptance remain pending. This changes solver scheduling
and backend deadline wiring; it does not change the UI, prompts, catalogue or retrieval model.

## One flow

The existing B agent proposes a selection. A's solver tries up to 200 layouts of that full
selection. If the search is unresolved or infeasible, code removes the lowest-priority
eligible optional item and tries up to 200 further layouts. If that attempt still fails,
the existing B substitution adapter gets structured feedback and can propose a different
product, such as a smaller bed; code checks the new selection and tries up to 300 layouts.
One final revision has up to 300 layouts. If no optional item can be removed, recovery can
go directly to substitution. Without an adapter, code may attempt further optional removals.

The four caps total **1,000 layout attempts**, not model calls or furniture pieces. They are
ceilings, not guaranteed work: success, proven conflicts, elapsed time or missing/invalid
substitutions can stop earlier. There are still at most three revisions after the initial
solve. Must-have, owned, required and pinned items remain protected. Substitutes never
change the budget, protected identities or pinned product/position. Every displayed result
must pass the existing independent checks against its exact current context.

## Settings and time

```dotenv
PLAN_MAX_CANDIDATES=200
PLAN_MAX_RECOVERY_CANDIDATES=800
PLAN_RECOVERY_ROUND_CANDIDATES=[200,300,300]
PLAN_TIME_LIMIT_S=110
PLAN_EDIT_TIME_LIMIT_S=60
```

The additional recovery allowance remains one shared total. Each revision's cap is also
clipped to unused total candidates; a configured smaller total cannot be enlarged by the
round caps. Unused work does not increase any later round's configured cap.

With the schedule enabled, each solve gets the remaining request time divided by the
number of remaining solve rounds. A substitution adapter gets half of the unused request
time, leaving time to solve its proposal. The backend applies that temporary deadline to
generation and uncached search embeddings using the same producer, cache and spend ledger;
it restores the original deadline afterward. Late substitutes are discarded even if the
overall request still has time. Synchronous delivery/checker work must still respect the
existing whole-request boundary; these scopes do not add process cancellation.

Gemini generation requires a usable window of at least 10 s; a shorter window sends no
request and reserves no spend. No caller waits for 10 s before starting. An explicit local
or deployment `PLAN_EDIT_TIME_LIMIT_S=25` still overrides the new 60 s default.

A per-round timeout is unknown feasibility, not proof that the furniture cannot fit. It
may lead to recovery while request resources remain. Complete request exhaustion stops
before further removal or adapter calls. Numbers and measured conflicts remain code-owned.

## Compatibility and B handoff

`SolveLimits.recovery_round_candidates` is an optional additive schema field. Omitting it
retains legacy shared time/candidate allocation for direct solver callers. Setting
`PLAN_RECOVERY_ROUND_CANDIDATES=null` opts the application out of scheduled allocation;
initial/recovery totals still come from their own settings. Three positive integer caps
are required when supplied. Agent feedback exposes the next solve's candidate cap and the
adapter time allowance; final recovery feedback still reports unused request resources.

Owners: Nam (A recovery/schema), Zishan/Ishani (B orchestration), Luis (deployment settings).
The focused PR includes the necessary configuration, `SolveLimits` forwarding and deadline
wiring. Zishan reviews/adopts it after its PR48 prerequisites; she does not need another
agent, new tools or UI changes. Check provider environment overrides for old 20/5 values.
The running local demo was left at its existing defaults, in a different worktree.

The 200/200/300/300 mix is Nam's requested starting policy, not a measured optimum. Further
tuning belongs on disjoint dev cases, with K2 success and K6 latency/cost reported together.
Prompt changes or promotion need their own versioned dev evidence. Physical checks, the
held-out evaluation and UAT remain human/team work.

## Development evidence

Recorded four-product compact-room selection replay (390 × 325 cm; no model calls):
20 candidates ended `search_limit` after 0.886 s. A 200-candidate standalone solve verified
at attempt 90 after 4.400 s. Scheduled recovery verified at attempt 90 in the initial round
after 4.430 s, retaining all four products. This replay uses the earlier recorded selection
with the smaller TORALD desk; it does not establish that the different larger-desk choice
fits, or that a live agent will always propose these products. These are internal software
diagnostics, not actual-room, UAT or final KPI evidence.

Authored regressions cover initial/rule search limits and local timeouts reaching a real
independently verified substitute; all four round caps and the shared total; smaller
configured totals; protected must-have/owned/pinned pieces; invalid schedules; late adapter
answers; generation/provider scope restoration; bounded embedding retry timeouts and shared
spend retention. The full repository checks and their actual results are recorded in the PR
and AI usage log. No paid/model call, source renewal or Neon write is part of this change.
