---
name: check-llm-solver-split
description: Review RoomCraft changes to agent tools, orchestration, verification, solver integration or explanation assembly for violations of the LLM/code boundary. Also assess proposed agent tools. Produces evidence-backed findings; does not certify code it cannot inspect.
---

# Review the LLM / solver split

Use [references/split-rules.md](references/split-rules.md) for the checks. This is a review
workflow; apply fixes only when the task also requests them. Tool additions are proposals until
an explicit design decision authorizes them. The coding assistant's tools are a separate concept.

1. Establish the review scope: user-named files or current changes, including relevant untracked
   files. Follow proposal → solve → verify → response/render call paths beyond the diff where
   needed. If application code is absent, review the design and list implementation evidence missing.
2. Trace authority and data, not just function names: who sets constraints, who calls verification,
   what binds it to the exact candidate, and what happens on every failure/timeout/retry path?
3. Inspect relevant tests if present. Recommend the smallest regression scenario for each finding;
   use development fixtures, never the frozen evaluation set. Do not claim a test ran if it did not.
4. Report concrete findings as severity, file:line, trigger, consequence and suggested fix. Separate
   confirmed violations from unknowns. End with reviewed scope and actual checks performed.
   “No findings in this scope” is not proof of global correctness or novelty marks.

For a new application-agent tool, describe purpose, why existing tools cannot cover it, input/output
contract, owner and permitted effects. Show that it cannot modify hard constraints, publish an
unverified plan or decide fit/budget. If authorized, update the authoritative whitelist and its
consumers together; otherwise return the proposal without treating your review as approval.
