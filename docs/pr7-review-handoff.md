# Subgroup A review split and UI handoff

Updated 3 December 2026. The original implementation remains on `ROO-19/verified-engine`
at `4f4fa68`; commits/authors and dated contribution rows are preserved. The original
review split started from `main` at `5850794`, including Dennis's editor; it does not replay
the original ROO-16 commits already squashed into `8049ff2`. Integration commits use Nam
Tran's configured identity and cite the original implementation rather than reassigning
its authorship.

Nam approved temporary stacked PR bases on 1 December; PRs #16–23 are published for review. Review/merge in the order below,
retargeting the next branch to `main` after its prerequisite merges. The original PR #7
is the source/history and review index. The split has not reached main.

## Current state and review order

Main is `8040f28`, including Dennis's merged Photos #12. The engine/catalogue review
stack remains #16 → #17 → #18 → #19 → #20 → #21 → #22 → #23. Use each PR's current head,
review and CI evidence; the extraction counts below do not describe every later head.

The application prerequisites are Dennis's #14 → #15, then A's #26 → #27 → #28 → #29.
The existing agent/intake follows #31 → #32 → #33, with #34 combining those prerequisites
and #35 connecting the catalogue. Approved #37 is **merged into #35 at 8970851**.
Zishan approved #39 at 70153d5; it is **merged into #35 at adf38bd**, supplying the sequential
EUR ledger/embedding hook and zero-cap rejection. B #36 is now 251ba05 and #38 is d84060a;
published generation-ledger branch 7699631 implements request generation/retry/fallback
accounting. Nam checked 2,150 Python tests on the A integration (including 20 PostgreSQL)
and 193 focused tests on B's published branch. Shared-session concurrency and live HTTP/UI
acceptance remain open, as do the three exact B metrics/scoring/provider-error cases in the
[round-6 evidence](https://github.com/SomethingGenAI/RoomCraft/blob/adf38bd/docs/pr-review-integration-round6-2026-12-03.md).
These checks are attributable software evidence, not new live prompt/K6/UAT measurements.

Dennis published the Photos/Picks integration in #14 at 5ce64a5 and #15 at 897eb26. A's
#26–29/#34–35/#39 now consume that upstream UI, retaining the earlier empty wall-anchor
permission default without new UI authorship. #33 at 939ba3a accepts current Ideas shelf/lamp
request IDs as aliases; output stays canonical shelving/lighting. B still
owns live HTTP/session/navigation, exact feedback/variant rendering and shared-session
generation/query spend enforcement. Backend and mock-demo checks do not establish those live acceptance criteria.

## Historical extraction evidence (1 December)

| Order | PR | Branch | Scope | Original extraction checks |
| --- | --- | --- | --- | ---: |
| 1 | [#16](https://github.com/SomethingGenAI/RoomCraft/pull/16) | `ROO-19/schema-core-split` | Hard schema, placement, independent checks, protected recovery | 990 |
| 2 | [#17](https://github.com/SomethingGenAI/RoomCraft/pull/17) | `ROO-18/schema-catalogue-split` | Catalogue validation, exact quotes, immutable storage, minimal input | 1,482 |
| 3 | [#18](https://github.com/SomethingGenAI/RoomCraft/pull/18) | `ROO-35/catalogue-refresh-split` | Bounded acquisition, source/price/stock refresh | 1,764 |
| 4 | [#19](https://github.com/SomethingGenAI/RoomCraft/pull/19) | `ROO-34/schema-catalogue-ranking-split` | 80 current selections, actual vectors, checked alternatives | 1,838 |
| 5 | [#20](https://github.com/SomethingGenAI/RoomCraft/pull/20) | `ROO-22/dev-freeze-split` | Development data, benchmark, language/adversarial and freeze tools | 2,020 |
| 6 | [#21](https://github.com/SomethingGenAI/RoomCraft/pull/21) | `ROO-40/baseline-final-evaluation-split` | Isolated baseline, independent CLIP, gated final/human/reporting tools | 2,667 |
| 7 | [#22](https://github.com/SomethingGenAI/RoomCraft/pull/22) | `ROO-100/schema-feng-shui-split` | Existing optional room/bed profiles and paired reporting | 2,882 |
| 8 | [#23](https://github.com/SomethingGenAI/RoomCraft/pull/23) | `ROO-18/catalogue-evidence-split` | Historical records, artifact index, source/contribution preservation | 3,126 |

Every applicable extraction stage used actual PostgreSQL tests (20, from stage 2). At that
stage, the extracted tree matched the original Python/generated contracts and dated bytes; the old
detailed catalogue README is preserved as `HISTORY.md`. New checks do not turn historical
untyped research prose into validated source truth. See [artifact scope](../data/catalogue/ARTIFACTS.md).

## One flow, including the feedback fixes

1. B collects a measured room, budget, owned items, taste and fulfilment choice. Its agent
   proposes eligible catalogue IDs/preferences; code keeps the budget and mandatory items.
   Today the separate demo supplies these inputs and manual selections independently of B.
2. A resolves complete purchase recipes and delivery, solves and independently checks the
   exact room, selection, pins, use/access/headroom and budget. An authored 6 × 6 m, €500
   example with complete NEIDEN, TORALD and HAUGA totals €184.99 self-transport or €273.99
   with the reviewed ordinary delivery. Store stock remains unconfirmed for self-transport.
3. A pin fixes the product/assembly and its pose. Changing measurements, budget, existing
   furniture or preferences re-solves with trusted server pins. Incompatible inputs block
   release; explicit unpin/reset permits a changed pose. No old verified room is displayed
   for edited inputs. The demo reads current revision/pins before continuation, because an
   aborted browser request may already have finished on the server.
4. A drag shows an **unverified** footprint and directional use spaces; the last accepted
   furniture stays visible until the actual check accepts the move. Pinned/fixed pieces
   cannot start a drag or send manual/keyboard/rotation moves. Rejection keeps the accepted
   pose and presents its reasons beside the canvas. Capture loss/Escape cancels cleanly.

This is software evidence on authored inputs, not a real measured room, checkout or UAT.
Luis reported roughly 3 s for a first solve in the synthetic 400 × 500 cm, €500 demo; it is
an informal teammate observation, not a complete-flow K6 median.

## Integrating with Dennis's UI

[Merged PR #11](https://github.com/SomethingGenAI/RoomCraft/pull/11) supplies the editor and
general workflow; #12 adds Photos. A supplies the verified planner and the demo test harness.
Boundary reviewers: Nam/Luis (A), Zishan/Ishani (B), with Dennis for editor interaction.

| Boundary | Required agreement/behaviour |
| --- | --- |
| Draft versus verified | B may show an editable unverified draft. Only exact current passed A checks authorize a verified result; stale, partial, failed or errored results block that label. |
| Coordinates and pins | Convert screen pixels to shared centimetres/four facings. Preserve trusted product/assembly/pose pins across re-solves; do not copy an old report into edited inputs. |
| Drag feedback | Guard pinned/fixed pieces, show unverified use-space previews, retain accepted pose while checking, and keep full rejection reasons accessible. |
| Door geometry | B currently checks a quarter-circle swing; A uses a conservative enclosing region. Reconcile or visibly disclose that boundary before promising identical draft/solver acceptance. |
| Reserved areas | B currently allows owned pieces to overlap explicit reservations; A keeps every furniture body off them. A+B must agree the semantics; this work does not silently relax the hard rule. |
| Catalogue and costs | Use validated source IDs/facts and complete recipes; expose source expiry, delivery scope and unconfirmed store stock. Models never author geometry, prices or budget acceptance. |

## Remaining responsibilities

- **A with agents:** Maintain/refresh source evidence and vectors, investigate supported
  storage configurations, extend bounded geometry/use rules with independent boundary tests,
  and prepare development/evaluation tooling. Existing unknown facts stay excluded.
- **A with humans:** Review source/use/cultural assumptions; obtain missing installation/
  drawer specifications or validated measurements; collect measured rooms, physical checks
  and real-user studies; curate/freeze held-out inputs and authorize final evaluation.
- **B with A boundary review:** Connect intake, agent/API/UI, selected IDs/preferences and
  protected edits to the shared contracts and mandatory release checks. Agree the door and
  reservation differences above. No direct teammate message or B-branch rewrite was made.

Linear is authoritative for current assignments; earlier reassignment comments retain the
history. Nam's actual implementation with AI assistance remains credited separately. Thanh
is the confirmed account ge42xag@mytum.de and owns ROO-32/100 review plus ROO-106 second
retailer and ROO-108 physical-product checks. Luis owns refresh/Neon and evaluation follow-up;
Akshat retains his current preference/physical/optional and photo/live-flow tasks. Fixed
ticket counts are not effort estimates or proof of individual contribution/grades.

The current catalogue remains 80 IKEA selections; real wardrobe/bookcase/chest motion and
installation facts, a second retailer, human style/rights/use review and Neon operation are
still open. ROO-104–109 and ROO-35 record the exact work and owners. The proposed 100-item
mix and four-theme vocabulary are not completed data or human-approved labels. The 30-day
tolerance retains source dates; refresh is required before expiry. ROO-22's real rooms,
reviewed language labels and actual freeze, ROO-38's physical rooms and real-user UAT remain
separate from synthetic/software evidence. The official midterm date is still unconfirmed.
Thanh's five-product JYSK pilot is linked from ROO-106; ROO-110/111 track image rights and
exact-basket fulfilment and remain unassigned. It is reported source work, not an approved
catalogue import or a replacement for the 80-product runtime catalogue.

The #20 → #21 → #22 → #23 updates now carry the corrected development denominator and
repeat-check interpretation. Original benchmark results and contribution rows remain
historical. The LISABO receipt pair inherited from #18 is classified as historical JSON/prose
in the artifact index; no retailer data, source timestamp or approval was changed.
