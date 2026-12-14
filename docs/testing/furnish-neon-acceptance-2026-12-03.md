# Actual catalogue-to-browser acceptance — 3 December

These are development checks using agent-entered synthetic rooms, real Neon catalogue
facts and real provider calls. No participant, tape measurement, physical fit, UAT, final
held-out evaluation or proposal KPI success is claimed. Dennis's layout/CSS is retained;
canvas labels omit variant suffixes while cards retain the full source titles and exact SKUs.

## Observed flow

The live API read the existing 80-product Neon bundle; 78 products were eligible for 80331.
Its snapshot is sha256:5e35a050a10b56fe895a2e3f89e4f97fc12bfbd0b4c15d5199318173a3f6c1ca,
legacy bundle sha256:6a7c0928c3ed88722f79958dded110901a36530bea596631d94cb41a44da1139.
No source dates, approvals, stock observations or database pointers were changed.

Desktop 1440×900: actual Scandinavian query → NEIDEN/ash LISABO recommendations → exact
black LISABO colour/Like → NEIDEN Pass → replacement response bound to that exact feedback.
A stale colour list allowed both cards to become the same SKU. The new state guard and
disabled occupied colour choice fix that reproduced issue without changing layout.

Real intake interpreted bed/desk/chair. The first planning request returned
agent_unavailable / LLMUnavailableError with no plan: intake 16.940 s plus planning 79.039 s,
95.979 s combined backend time. There were two reported generation charges and a retained
EUR 0.04 unknown-attempt reservation. The task server subsequently emitted the actual
retryable provider code HTTP 504 DEADLINE_EXCEEDED. This was a provider deadline, not an
authentication rejection. Per-turn metadata and the next live generation remain pending.
The automated text-entry sequence accidentally repeated the same style sentence three
times; the captured failure request is retained unchanged, not treated as a quality score.

Manual construction exposed invalid IDs made from German source titles and initial
missing-must-have selections reverting before users could complete their basket. IDs are
now ASCII/bounded; initial incomplete baskets stay visibly unverified. Once a plan has
verified, removing a required item still reverts. Genuine failed fit checks still revert.

A 500×400cm synthetic room then held TORALD, HAUGA and SLATTUM through real canvas drops and
POST /api/plans/check. The independent checker verified the exact positions, requirements,
current facts and budget: merchandise EUR 208.99 + delivery EUR 89 = total EUR 297.99.
The bed's shopping list includes its exact mattress purchase; no pictured accessory is
invented. A repeated same-request check passed in 0.201 s with freshly dated verification.

Pinning the bed changed the trusted context and verified. A real keyboard move was rejected
without changing its position or issuing a new check. After unpinning, a one-centimetre
move passed a new check. A Chrome drag beyond the room was rejected, reverted and cleared
verification. A subsequent valid keyboard move verified again. These checks demonstrate
software behavior, not physical installation or user-rated comfort.

Mobile 390×844 used a fresh tab state with explicit must-haves and no free-text/style request:
real catalogue browse → initially incomplete manual selections → full three-product basket
→ exact verification at EUR 297.99. No model request occurred in this mobile journey. Its
final HTTP check took 0.183 s. Document width and scroll width were both 390 px. Actual source
photos remain unavailable because all 80 permissions are unconfirmed. Reloads discard
transient plans/preferences; no consent-based server plan storage was added.

[Desktop](furnish-neon-manual-desktop-2026-12-03.jpg) and
[mobile](furnish-neon-manual-mobile-2026-12-03.jpg) screenshots show actual database-backed
manual verification with synthetic entered dimensions. The desktop image predates the
canvas-label shortening; the mobile capture includes it. Full source titles stay in cards.

## Accounting and limitations

The same ignored EUR 5 operator journal was used. Total accounted spend is EUR 0.0630732445,
including the earlier profile comparison, two real retrieval queries, intake and the failed
planning request. This includes unknown conservative reservations and is not an invoice.
No final baseline/KPI run is included. The temporary wrapper reserved each paid request's
full allowance before forwarding it to the real app and settled from its request ledger;
no fixture response or competing planner was substituted.

The relevant defects have executable offline regressions. Full changed frontend checks and
final publication are recorded in the AI log/PR, separately from these browser observations.
Profile retry/history continuity, non-STOP intake rejection, latest B integration, live
agent-generated verification and complete original review handoffs remain active work.
A desk/working-chair pairing policy is pending Nam's answer; current tests do not certify
an ergonomic shared workstation. Actual photo grants, human source review, real rooms,
language authorship and raters remain human tasks.

GenAI acknowledgement: Nam Tran operated Codex (model unknown) for implementation and
these automated development checks. Gemini supplied actual retrieval/intake outputs;
manual room/position choices were agent-authored synthetic input. No human review or
participant result is inferred from automation.
