# Review integration and evidence — 4 December 2026

**Latest service-review validation:** [follow-up evidence](round8-service-review-2026-12-04.md)
records combined code `453d359`, 2,697 Python tests including PostgreSQL/no skips and
222 web tests. It includes app-owned client lifetime, final request metrics/ledger binding,
compound routing, complete-tool guards and Zishan's `6c351c7` missing-ID fix. His live
diagnostic is reported evidence; Nam did not rerun native acceptance. The earlier receipts
and failures below remain intact. Final publication/CI and changed-head B review are
reported separately.

## Earlier combined snapshot

The final combined application code at `07f48fe` contains current main `2deae5d`,
the tested A45 foundation `ef4ba9b` and B44 `2bb5c25`. Commits and
ordinary merges preserve teammate authorship. The reviewed intake alias/deduplication fix `f9b8355` is included. Nam's two previously unpublished fixes,
`fe1805f` and `8b5d1f7`, are included. This is development evidence;
it does not establish human/source acceptance, the live MVP or proposal KPIs.

## Implemented review corrections

- Recovery retains the full initial candidate allowance and shares five additional
  application recovery candidates within the original deadline and three-revision cap.
  Library/CLI defaults remain zero unless configured. Protected pieces cannot be dropped.
- Retained furniture has a bounded Manhattan/rotation movement preference below explicit
  layout preferences; product replacements do not inherit the old product's pose.
  Pins remain exact hard constraints, including in the grid fallback.
- Catalogue eligibility uses a live clock before retrieval, selection, revisions and
  final/manual release. Expired or mismatched facts cannot retain a verified explanation.
- Thanh's cheaper-edit and retrieval-evaluation work is reused. Cheaper edits rebuild
  current source facts, enforce complete lower item and delivered-basket prices, retain
  dislikes/pins/valid preferences and reject the wrong target in requests with keep clauses.
- Zishan's `48ca369` deadline handling replaces the earlier per-generation total timeout.
  Primary/retry/fallback attempts share the request deadline; a 29/30-second primary failure
  retains fallback time when the request permits it. Input/output/thinking limits, caller
  headers, transport close and one SDK attempt are preserved. JSON edits pass the same
  deadline; exhaustion becomes `time_limit`, and malformed output becomes incomplete.
  SDK HTTP timeouts are bounds, not proof of an absolute wall-clock/session-spend guarantee.
- Zishan's `34927fd` includes the compound refusal/budget case and all credited PR49
  cases. All 57 scorer tests passed; redundant PR49 was closed with its history retained.
  No prompt promotion or paid baseline rerun was performed by Nam.
- Optional theme tooling is removed from the required PR29 -> PR27 review path and
  propagated through A34/A35/A45. Feng Shui and advanced evaluation remain parked.
  Sourced delivery/installation and mandatory fit/access/budget checks remain enforced.

## Combined validation

| Check | Actual result |
| --- | --- |
| Full Python with explicit disposable PostgreSQL | 2,637 passed; no skips, 160.01 seconds |
| Node22 web tests | 222 passed across 16 files |
| Node22 production build and lint | Passed |
| Ruff/check/format | Passed; 241 Python files checked for format |
| Shared JSON export and TypeScript regeneration/freshness | Passed |
| Settings JSON, whitespace and UV lock | Passed |
| Changed client/agent/JSON/edit/scorer regressions | 188 passed; subsequent final cheaper-boundary set 12 passed |

Three AST-identical duplicate test definitions created by the foundation merge were removed;
each test remains once, with unchanged assertions. All incoming/original AI-log rows were
preserved. Configured GitHub checks must be read at the final published head separately;
an absent workflow is not a CI pass. No main/B/Thanh branch was pushed or force-rewritten.

## Native browser evidence and remaining edit limitation

[Captured requests](evidence/round8-live-edit-2026-12-04.json) retain a real Neon catalogue
read, a zero-model manual plan check and two native intake -> planning attempts. The room
was invented: 500 x 400 cm, 250 cm ceiling, one inward 80 cm entrance, desk must-have,
EUR500 budget. The actual LAGKAPTEN/ADILS 140 desk cost EUR44.99; manual release verified
EUR133.99 including EUR89 delivery. The catalogue returned 78 eligible real products and
withheld all unconfirmed photo URLs.

Both native “Use a cheaper desk” attempts failed safely and released no new plan. The first
cause was not captured. The later logged failure returned STOP with 587 input/17 output
tokens but invalid JSON; its metadata accounting was EUR0.00048888. The existing UI shows
an unverified draft, [visible in this screenshot](evidence/round8-live-edit-2026-12-04.png).
HTTP200 alone is not a verified outcome. These attempts predate the final combined merge;
there was no new live retest of `22abbaa`.

Three separate direct Gemini diagnostics returned valid typed output: 2.312s for a shorter
ID, 2.612s for the actual 64-character UI ID and 2.401s for that ID with a 25-second deadline.
Their [saved receipts](evidence/round8-edit-diagnostics-2026-12-04.json) do not prove native
UI edit acceptance. The offline native-context trace matched the direct prompt context.
There is no proven long-ID defect; no aliases or speculative prompt changes were added.
Zishan owned this reproduction and subsequently fixed missing required JSON fields in
`6c351c7`; see the latest service-review evidence above. A post-fix native acceptance
retest and broader edit-intent review remain separate. The latest B-synced A prerequisites
are consumed in 00e5808 with runtime/test/schema/web/data/CI byte identity to tested453d359.

The original private EUR5 allowance journal still conservatively accounts/reserves
**EUR3.6438854610**, including unsuccessful attempts and worst-case reservations. This is
not invoice spend. No additional provider or held-out call was made in the final integration
pass. Temporary API/Vite servers and the isolated Chrome tab were stopped afterward.

## Owner handoff and proposal evidence

Earlier published components were already incorporated by teammates: B44 contains A45;
Thanh PR50/51 use earlier A bases. They do not automatically acquire later A corrections.
Nam publishes exact updated A heads and gives owners the missing-fix/merge-direction evidence
in comments. Owners retain their branches; the application is never merged backwards into
its foundations. Review/integration confirmation remains human work.

Thanh leads all embedding inputs/types, models/recipes, vector storage and retrieval/RAG
through ROO-55. His existing work and prior Zishan contributions remain credited. Existing
80 image+text vectors/dev comparisons are unpromoted; production remains image-only until
the lead's validated decision. A code can extend the solver/catalogue and regression evidence.
Humans must supply permitted source/photo evidence, physical specifications/rooms, language
labels, ratings and UAT. B owns agent/client/service/routes, prompt quality and UI workflow.

Thirty synthetic rooms/90 budget requests are prepared, **reviewed 0, frozen 0, evaluated 0**.
The proposal still requires ten tape-measured rooms, 40 human wishes, 40 separately supplied
edits, two edit raters, later five physical room checks and eligible-user UAT. No such
measurements, approvals, participants or final KPI results were fabricated. All 80 photo
grants remain unconfirmed, and storage/motion/second-retailer source gaps remain explicit.

GenAI acknowledgement: Nam Tran operated Codex (exact model unknown) for this integration,
test/evidence publication and handoff. Teammate source commits and prior model records are
preserved; human review of the combined head and proposal/source evidence remains pending.
