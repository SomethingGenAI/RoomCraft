---
name: check-llm-solver-split
description: Use when reviewing or designing RoomCraft code or plans that touch the agent, its tools, prompts, the orchestrator, solver, verification, explanations or the LLM-only baseline, and before merging such changes. Checks that the model never decides placement, fit or budget. Triggers: new agent tool, prompt change, orchestrator PR, boundary review.
---

# Review the LLM / code boundary

Use [AGENTS.md](../../../AGENTS.md), [proposal §5–8](../../../docs/proposal.md) and the Agent design and
Safety sections of [course practices](../../../docs/course-practices.md). Follow the relevant
proposal → solve → verify → response/render paths beyond the diff, including untracked changes.
If code is absent, review the design and identify missing implementation evidence.

## Checks

| Check | Trace / failure to consider |
| --- | --- |
| Authority | The model selects products/soft preferences and proposes validated edits; code owns constraints, geometry, catalogue facts and acceptance. Reject model coordinates, fabricated prices or raised budgets in the product path. |
| Mandatory verification | The orchestrator runs solve, fit/walkway and budget checks; the model cannot choose to skip them. Missing/errored/partial results and exhausted retries cannot release a plan. |
| Candidate identity | Verification matches the exact room, catalogue/price snapshot, selection, pins and constraints. Edits, cached mismatches and late responses cannot reuse stale acceptance. |
| Recovery | Code enforces revision/retry/spend limits and drops only eligible optional items, preserving must-haves/owned/pinned pieces. Timeout is unknown, not proof of infeasibility. |
| Explanations | Code inserts measured values/totals from structured verification and catalogue lookups. Prose cannot invent a conflict, alter units/signs or supply acceptance evidence. |
| Untrusted input | Retailer text cannot change tool authority or hard constraints; schema and argument checks enforce this beyond prompt delimiters. |
| Independent checker | It uses raw input/shared schema, not solver predicates/preprocessing; deliberately invalid layouts must fail independently. |

A user changing budget through validated input differs from the model raising it; it still invalidates
verification. A room editor or provisional edit may be unverified but must not claim verified fit.

## LLM-only baseline

The required **LLM-only evaluation baseline** may output coordinates without a solver; keep it isolated
from verified API/UI results. Measure and retain raw failures. Document any transformation used to
present valid layouts for K4's blind style comparison; do not silently repair K1 baseline results.

## Proposed tools

For proposed product tools, state purpose, why existing tools cannot cover it, inputs/outputs,
owner/effects and how authority stays in code. New tools need an explicit design decision; an
assessment does not authorize one. Update the whitelist/consumers together only when authorized.

## Report

Report severity, file:line, trigger, consequence and smallest fix/regression scenario for confirmed
findings; distinguish unknowns and list actual checks/scope. Use dev fixtures, never frozen test data.
Apply fixes only if requested. A clean scoped review is not proof of system correctness or a grade.

## Evals

[evals/cases.md](evals/cases.md) lists test prompts with expected behaviour. After changing this
skill, run them in a fresh agent session and note pass/fail in the PR.
