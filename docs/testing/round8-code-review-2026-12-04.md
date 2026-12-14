# Round-8 combined code review

Reviewed committed application head `b1e1b55` in `RoomCraft-furnish-live-review`, leaving pre-existing documentation edits and untracked planning documents intact. Source inspection covered planning/manual reconstruction, orchestrator selection/release/prior-pose mapping, bounded recovery and cheaper-alternative validation. One authored offline real-catalogue/scripted-model probe ran; no provider, database, browser, held-out or external operation ran. No repository code changed.

## Confirmed finding: wrong cheaper target can pass when the request names furniture to keep

Severity: medium; execution-intent defect affecting K3, not a fit/budget bypass.

Location: `api/src/roomcraft_api/planning_service.py:386–400`. The named-category guard runs only when exactly one category occurs anywhere in the message. A normal request naming the target and furniture to retain disables it. The model can return a cheaper swap of an unpinned item explicitly requested to be kept. All independent fit/budget/source checks still pass.

Reproduced at the actual `run_planning` boundary:

1. Use existing `request()` and `make_real_candidate()`; solve the six-item source with the real solver at the authored fixture date.
2. Pin only `item_bed`. Set change text to **“use a cheaper desk but keep my bed and chair”**.
3. Use existing fake `CheaperDeskInterpreter("item_chair")`, representing an incorrect semantic target in otherwise valid typed LLM output. No model request occurs.
4. `run_planning` returned `verified`, reason `Verified a cheaper replacement.`
5. The only product change was **`item_chair`: `ikea_00457235` → `ikea_30576717`**. The requested desk remained unchanged. The independent report passed.

The existing wrong-target regression uses only “a cheaper desk”, so its one-category guard catches a bed target but misses this keep-clause form.

Smallest bounded correction: resolve explicitly named cheaper targets from the cheaper-target clause separately from keep clauses; reject/clarify a mismatched or ambiguous interpreter target before searching. Do not add a general language parser or relax verification. Add this exact regression, a correct desk-target companion and a multiple/ambiguous cheaper-target clarification case. Preserve explicit existing item-ID targets and the general LLM contract outside the bounded recognized form.

## Source, pose and recovery authority

- Live search receives the injected clock. The orchestrator reassesses the immutable catalogue before selection/context construction and delivery resolution; service/manual release gates reject later expiry or changed source/delivery facts. The frozen-clock gap is addressed. Existing tests cover embedding/generation/solve expiry and the exact manual price cutoff.
- Previous poses match source/product or owned identity, with unique matches and current room revision. Recovery filters them again after substitution. Pins remain hard context constraints. Advisory coordinates supply no dimensions, prices or acceptance.
- The movement objective stays below integer primary preference improvements. Grid fallback preserves it when prior poses exist. A later solve may legitimately improve previously unsatisfied primary preferences; resulting movement is expected.
- The initial candidate allowance is preserved. Revisions share the explicit recovery allowance and original overall deadline, remain capped by the shared constant, and treat exhausted searches as unknown. No reserve reset or constraint relaxation found.
- Cheaper alternatives reconstruct current source facts/delivery, require lower item price and independently checked delivered total, preserve other product identities/hard pins, and exclude current passed/disliked products. Source snapshot-forgery and final expiry gates prevent false price/source acceptance.
- Shared must-have/owned/feedback/pin preflight runs before cheaper interpretation. The remaining deadline reaches interpretation and alternatives. No duplicate planner or paid style query is introduced.

No additional serious fit, budget, source or pin bypass found in this scope. This is not a global correctness or human-acceptance claim.

## Explicit remaining limitations

- Manual source reconstruction used by the cheaper path produces no inherited `Plan.preferences`. Unchanged items receive stability terms; the replacement is freshly placed. If retaining earlier primary layout wishes is promised, it needs a recorded policy and regression. This review does not assert a safety defect merely from removing untrusted prior soft preferences.
- Cross-request/session-wide atomic spend remains a B limitation; per-request ledgers do not establish it.
- Source/photo grants, physical checks, human label/UAT review and final KPIs remain human or later evaluation work.

Read-only review by Codex gpt-6.1-sol under Nam’s requested scope. No human approval, benchmark change, new source observation or final KPI result asserted.

## Implemented disposition

The target-clause finding was reproduced in two service regressions, then fixed by
matching explicitly named categories/item IDs only in the cheaper clause. Keep clauses
cannot authorize a different target; multiple explicit cheaper targets require clarification.
The correct desk-target companion retains other product identities and the pinned bed.
The edit also retains bounded prior soft preferences with valid current item/room targets;
these supply no source, pin or verification authority. Alternatives re-verify and solve.
All 69 cheaper-boundary/route/JSON-task regressions passed after this correction.
Human/B review and final combined-head checks remain pending.
