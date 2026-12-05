# Round-7 review disposition audit — updated 4 December 2026

## Latest service-review update — 4 December, tested code 453d359

The new [19:14 UTC service review](https://github.com/SomethingGenAI/RoomCraft/pull/48#issuecomment-7421579094)
is addressed in [the follow-up evidence](testing/round8-service-review-2026-12-04.md).
Combined local validation: 2,697 Python tests including PostgreSQL/no skips; Node22
build/lint/222 web; regenerated contracts, Ruff/245-file format/settings/whitespace/lock.
Published A45 54f9d53, A46 4d98397 and A47 0a4795b are consumed forward in 00e5808.
All runtime/test/schema/web/data/CI files remain identical to tested453d359. PR48 records
the final published head, configured CI and owner readback; B review/native acceptance
is not claimed.

| New review item | Disposition |
| --- | --- |
| Zishan #48 client cooldown | 6532951/b5234f2 reuse one lazy app client; request budgets/deadlines stay separate and shutdown closes it. |
| #48 cheaper routing/metrics | 2fe616a/e516da2 constrain the shortcut to one cheaper swap, route compound/general edits through B's existing loop and record actual final elapsed/usage/errors/code attempts with no fake rounds. Sixteen failures reproduced before the fix; 149 focused tests pass. |
| #48 punctuated IDs/reason | c0ab931 retains bounded target matching and the code-owned success reason; real distinct-product punctuation/HTTP regressions pass. |
| #48 missing ledger capability | Explicit checked request binding before embedding/generation, structured failure rather than 500/unbound work. Zero-call input preflight remains first. |
| #48 deadlines/MAX_TOKENS | f0cd129 permits only complete bounded matching accepted current-round proposals to reach mandatory checks. Partial/rejected/stale/late work remains blocked; JSON tasks require STOP. B policy review pending. |
| #48 native missing item ID | Adopted B44 6c351c7 with authorship. Zishan's reported single-room before/after diagnostic explains the retained native failures; Nam's post-fix native acceptance/K3 remains unmeasured. |
| Zishan #42 embedding overrun | Reasoned disposition and 30 provider tests: valid at-cap vectors are retained/free cache reuse works; token-bound violations remain rejected and charged, with no further paid call. Generation d22b6c8 retained. [Read-back reply](https://github.com/SomethingGenAI/RoomCraft/pull/42#issuecomment-7423233902). |
| Dennis #50 partial output/constants | Thanh's existing ROO-123/ROO-55 owner follow-up, [recorded and replied](https://github.com/SomethingGenAI/RoomCraft/pull/50#issuecomment-7423239308). Original completed results/status retained; new runner resilience is not claimed implemented. No new paid evaluation. |
| #42 deployment configuration | Luis/B own deployed model/pricing/limits; supplied values are Zishan's reported dev settings, not a fresh deployment/provider check by Nam. |
| Prerequisite main merge | The app contains current main2deae5d. A read-only merge-tree check finds config/AI-log/decisions conflicts on PR17 against main; they still need resolution before that prerequisite lands. Tail/application CI does not certify every branch's main merge. No main merge or backward application merge was performed. |

The paginated 28-PR recheck retained 111 discussion comments, 42 reviews and 28 inline
comments at its observation time. [Sanitized item inventory](testing/evidence/round8-service-review-audit-2026-12-04.json)
names the five latest teammate items. Earlier dated ledger sections below remain evidence,
not the current execution status. Human/source/rights/freeze/KPI work remains open.

## Earlier execution update — 4 December, combined code 22abbaa

This section supersedes the earlier external snapshot below; its comments, counts and
review history remain intact. [Final integration evidence](testing/round8-final-integration-2026-12-04.md)
records 2,626 Python tests including PostgreSQL/no skips, 222 web tests and full local
build/lint/schema/Ruff checks. Latest published-head CI and owner readback remain separate.

| Review / request | Current disposition and evidence |
| --- | --- |
| Luis #16 exhausted recovery | Implemented shared additive reserve with full initial allowance, same deadline and protected items. PR20 5cb864b publishes all 240 new dev records: initial20+reserve5=60/60; initial40+reserve0=58/60, +5/+10=60/60. Historical failures/limits remain; no final K2 claim. |
| Luis #16 movement after edits | c1624ff and retained-identity integration are in the combined application. Explicit preferences dominate Manhattan/rotation stability; hard pins/fit remain exact, including grid fallback. Full changed-code tests passed. |
| Original #16 context/conflict review | Exact trusted-context release and measured conflict rendering remain enforced. Generic unpinned packing/access shortfalls remain Luis's accepted documented limitation; no arbitrary centimetre shortfall is invented. |
| #17/#18/#19 source/default runbook | Current main/catalogue history is integrated forward. Active 80-product bundle runbook is explicit; three-product store example is historical/disposable. Reviewed commercial renewal/expiry/photo gates remain in PR47/current app without changing observations or inventing approvals. |
| #20 evaluation/source review | New dev comparisons are published; faithful source representation remains an explicit methodology shortfall. Synthetic preparation is 30 rooms/90 cases, reviewed0/frozen0/evaluated0. Human rooms/language/raters remain human work. |
| #21 raw baseline | 8788c27 preserves original 0/3 raw failures and historical replay limitations. No final/held-out rerun or broader paid baseline; optional branch remains outside critical flow. |
| #22/#23 optional scope | Feng Shui/scoring fixes and historical evidence remain parked; Akshat's additional optional reviews are lower priority. Current app/guide replaces archival handoffs; no revival or extra UI redesign. |
| #26/#27 bridge/media | #26 closed after ancestry/unique-work preservation; branch remains. Current exact variant/media/manual flow is implemented; all80 photo grants unconfirmed, URLs withheld. Genuine grants and granted-photo visual acceptance remain named source/B work. |
| #28/#29 theme dependency | PR29 b1c2bf4 targets PR27 directly; A34 7c1ecd1, A35 113b315 and A45 ef4ba9b propagate cleanup. Optional PR28/history retained; no new taxonomy or source claim. |
| #33 request aliases | Zishan's new diff-only B acceptance and request for current-main merge are recorded. Main sync and bounded duplicate-category fix published at f9b8355; PR33 is ready and configured checks passed. Propagated into A34 8afea9d, A35 ba0e4c2, A45 0fbe482, A46 b885a5e and A47 cffd0d2; changed-head local checks passed, with final CI observation active. |
| #34/#35 trusted retrieval/intake | Current per-category search, must-have zero-model preflight, protected owned/pins, source-bound construction and stale-preference reset remain in the tested app. Zishan-requested current-main propagation is published in A34 8afea9d/A35 ba0e4c2; current configured CI passed. |
| Dennis #38 scorer; Zishan #48 overlap | Adopted B8059f0a/4e8593a/34927fd and credited17-case transfer; 57 scorer tests passed. PR49 closed, original branch/history retained. Preserved B's dated rescores/variation, not a general safety guarantee. |
| Zishan #48 deadline/ownership | Adopted48ca369 in c43e109, retained A input/output/thinking/transport/SDK caps and caller headers. Explicit request deadlines pass to JSON edits; actual 29/30-second fake-clock fallback regressions pass. B owns client/agent/service/routes/eval; coordination acknowledged before integration. |
| Catalogue expiry during generation | Live-clock search and exact-source release reassessment before/after phases and manual release are integrated; boundary/exact-cutoff regressions plus full combined tests passed. Source dates never refreshed without new evidence. |
| Thanh #50/#51 and ownership | Both branches are integrated with authorship; clause-bound cheaper targets, dislikes, exact current basket and deadlines are enforced. ROO-55 gives Thanh full embedding/retrieval lead; unpromoted profile/dev artifacts remain available. |
| Native cheaper-edit acceptance | Two browser attempts failed safely with no released plan; first cause unrecorded, later STOP/17-output invalidJSON captured. Three separate direct diagnostics passed, not native acceptance. B owns reproduction/prompt/provider resolution; no speculative ID alias or hidden success. |
| Nam downstream-incorporation clarification | Earlier teammate snapshots omit later fixes. Final A publication must include exact-head owner comments and merge directions; no B/Thanh push or automatic assumption that their branches are current. This delivery/readback remains active. |

The final27-PR paginated comments/reviews/inline sweep is retained locally in
/tmp/roomcraft-round8-final-review-sweep.json. It found the new #33/main propagation request
and Zishan's superseding deadline/scorer fixes; jokes remain ignored. Linear synchronization
covers prior/touched issues as well as current assignees. No remaining human/source/KPI work
is reclassified as implemented or measured.

## Historical external snapshot — 16:09 UTC

Read-only external recheck completed at 16:09 UTC of all 16 original A PRs and ten relevant newer/B
PRs. This ledger supersedes the 3 December snapshot preserved in local commit `6398caa`.
It records implemented, published, reviewed and merged states separately. A reply, a green
check or integration ancestry does not establish human catalogue acceptance or a KPI.

GitHub metadata, every discussion/review/inline array and review-thread state were fetched
for #7, #16–23, #26–29, #33–35, #45–47, #15, #31, #32, #36, #38, #42 and #44: **26 PRs,
93 discussion comments, 43 reviews, 28 inline comments and 12 threads**. REST pagination
was exhausted; no GraphQL thread/comment page had a continuation. Empty review bodies and
bot notices supply state/history, not additional acceptance. No external item was changed.

## Current merge and evidence state

- **#16 is merged to main** at `7be5fd5` (15:09:39 UTC), approved by Luis at `edd3e60`.
  **#18 and #19 merged into #17**, at `12a0431` and `7f23905`; #17 remains open against
  main. Luis's #17 approval covers `8e49b75`, before those later merges.
- The current application dependency chain is **#45 → B#44 → #46 → #47 → forthcoming
  A Furnish PR**. B44 contains #45; #46 `fb66e5d` now compares against B44, and #47
  `186f607` compares against #46. The old #45/#44 comment's preceding bridge/theme
  sequence requires synchronization; there is no #44 → #45 dependency.
- Dennis's #15 `63a1461` consumes merged main/core. Compared with `561496f`, its only
  web change is the empty wall-permission sample default required by the schema. There
  is **no new B Furnish UI behavior** in that update. Its full local backend run still
  could not collect 13 solver modules because of the Windows OR-Tools DLL/dependency.
- A's inspected committed Furnish combination is `eade354`: B44 planning is reused;
  request-owned bounded clients, exact trusted manual checks, price-observation dates,
  catalogue clearance overlays and optional-theme removal are implemented locally.
  Subsequent parent integration is in progress and is not claimed checked by this audit.
- Parent-recorded real Neon/Gemini/Chrome development evidence produced a **€303.98**
  first plan. A pinned retry passed fit/budget and preserved the bed in **13.7079 s**,
  but the requested cheaper desk became **€44.99 from €39.99**: **cheaper intent failed**.
  The saved manifest explicitly retains that failure and incomplete raw retry coverage.
  Thanh's published `ROO-103/enforce-cheaper-desk-edit` `2b65793`, based on #46, has no
  PR in this snapshot and is not yet verified integrated.
- Fresh parent-recorded zero-model Neon/Chrome manual checks passed **€297.99 including
  €89 delivery** for TORALD, HAUGA and SLATTUM with mattress. Four chair rotations
  passed. A native marker-assisted 20 cm drag retained allowance shading, became
  unverified/pending and passed a fresh check; an overlap drag was blocked locally
  and stayed unverified. No console warning/error was reported. An actual **500 px**
  viewport had no horizontal overflow; this is not full mobile or UAT coverage.
  The 4 December JSON/manifests/screenshots remain untracked in the Furnish worktree's
  `docs/testing/`; they are not yet a published PR artifact. This audit read the
  development summaries/manifest, not a new browser or provider run.
- #20 now publishes the unchanged-input **58/60** full-budget dev run at `1f415a0`,
  preserving the earlier **60/60** artifact. #21 now publishes the three original raw
  baseline failures at `8788c27`. Neither is held-out/final evidence.

## Original 16 A PRs: every sweep request

Numbers below refer to the requests in each linked Nam sweep. Older reviewer requests
are mapped separately below. “Fixed in integration” does not mean fixed on an unchanged
legacy PR head, and none of the remaining human requirements is waived by a merge.

| PR / current published head | Per-request disposition | Remaining action / owner |
| --- | --- | --- |
| [#7 sweep](https://github.com/SomethingGenAI/RoomCraft/pull/7#issuecomment-7382979118), `4f4fa68` | 1: published planning endpoint B44 and local real Furnish replace the earlier route gap; the claim that the full chain existed only in one test was too broad once B36 existed. 2: full freeze remains absent; 30 synthetic rooms/90 requests are prepared separately. 3: merged #16 fixes artificial early exhaustion but full-budget recovery still has a K2 tradeoff. 4: missing storage/motion/second retailer persists. Split/history done; no direct monolith merge. | Nam updates the historical index and critical DAG, exact flow/evidence and current owners. Its body still names older B heads, Luis as several owners and “source-reviewed” data. Keep historical counts scoped. |
| [#16 sweep](https://github.com/SomethingGenAI/RoomCraft/pull/16#issuecomment-7382966835), `edd3e60`, merged | 1: shared limits and unknown feasibility enforced; full remaining first solve avoids fitting optional removals. True resource exhaustion stops without a revision. 2: proven conflicts reach code-rendered explanations. 3: context-bound display gate implemented. 4: sourced delivery/installation checks retained; scope is a follow-up accepted for this merge, not a fabricated flat fee. | Luis's [approval](https://github.com/SomethingGenAI/RoomCraft/pull/16#pullrequestreview-6191351562) accepts the documented generic unpinned diagnostic limit. His new exhausted-budget finding remains open: 13/17 probed requests could fit after one removal. Current #20 supplies dev evidence; A/B must decide a policy within total limits. Movement stability remains separate. |
| [#17 sweep](https://github.com/SomethingGenAI/RoomCraft/pull/17#issuecomment-7382967775), `7f23905` | 1: production B44/A flow loads current DB bundle, validates catalogue and reconstructs facts; arbitrary trusted library contexts remain a caller responsibility, not an external bypass. 2: expanded normal tariff is consumed by the app; the three-item quote is illustrative. 3: no new scope expansion; supported application subset remains separate. Luis fixed main conflicts and the actually broken log at `4db2aa0`/`8e49b75`. | #17 remains open; approval is at `8e49b75`, before #18/#19 merges. Source/use-policy human review, wider postcode stock, desk–chair pairing, physical checks and vocabulary remain open. Current catalogue README's executable import still names the minimal file, although adjacent prose identifies expanded data; make the default runbook unambiguous. |
| [#18 sweep](https://github.com/SomethingGenAI/RoomCraft/pull/18#issuecomment-7382968534), `5cb38e0`, merged into #17 | 1: explicit reviewed price/stock renewal, expiry and atomic bundle rebinding are published in #47; no actual observation was renewed. 2: no acquisition/JYSK expansion; saved capture→parse→review→import remains documented. Earlier UTF-8/owner fixes and real historical receipt preserved. | Luis/source owners settle permitted operating method, cadence, genuine renewal review and production operation under ROO-35; Thanh retains second-retailer work. Merge into #17 is not current-head approval of #47 or source permission. |
| [#19 sweep](https://github.com/SomethingGenAI/RoomCraft/pull/19#issuecomment-7382969189), `50260bf`, merged into #17 | 1: automated source checks remain distinct from pending humans, but the legacy published title/body still overstates “reviewed.” 2: #47 assesses expiry using current date; refresh execution remains open. 3: no real wardrobe/bookcase/chest or door/drawer mechanism added. 4: actual compatible text-query vectors/paid runtime exist; enriched recipe is not promoted. Alternatives counting/continuation and per-request embedding accounting are implemented downstream. | Nam corrects current wording/default import; source humans approve demo/dev products. ROO-104/105 mix/storage, ROO-106 second retailer, ROO-107 vocabulary and ROO-108 physical checks remain. Twenty chosen cheaper merchandise inputs are not twenty human-rated fitting top-three results. |
| [#20 sweep](https://github.com/SomethingGenAI/RoomCraft/pull/20#issuecomment-7382969954), `1f415a0` | 1: synthetic preparation exists, but measured rooms, human language/raters and freeze are incomplete. 2: AI-authored dev wishes/edits still need two human reviews before tuning. 3: current full-budget dev benchmark is published: 58/60, with two candidate-limit failures retained and all 60 case hashes unchanged; old 60/60 preserved. | Faithful source-layout commitment remains unmet: separate source audit 20/20; product checker 5/9 representable, 11/20 unrepresentable. Diagnosis/probes are published, not an accepted proposal deviation. Review B label/request adapters and full inventory/custody; no held-out run. |
| [#21 sweep](https://github.com/SomethingGenAI/RoomCraft/pull/21#issuecomment-7382970889), `8788c27` | 1: twelve historical baseline files are now committed byte-for-byte, with 0/3 raw layouts passing. 2: broader 60-call baseline is not run; the current €5 scope excludes it. 3: existing optional evaluation/readiness remains on this separate branch, outside the live-flow prerequisite. | Current-code replay is incompatible: lean schema rejects historical null optional fields; optional-schema prompt reconstruction matches 0/3. Preserve raw failures and explain historical compatibility, rather than repair/regrade. Direct GitHub queries find zero checks/workflow runs attached to this head, so CI remains unconfirmed. #20's latest advance still needs ordinary integration before #21 merges. |
| [#22 sweep](https://github.com/SomethingGenAI/RoomCraft/pull/22#issuecomment-7382971599), `bce7602` | 1: explicitly parked outside active app. 2: v2 mode-on no-loss fallback/paired runner still not implemented. 3: active application core has no optional Feng Shui types. Akshat's separate diagonal-window scoring issue is fixed at `46ee97e`, with companion fixtures; the thread remains unresolved/outdated in GitHub. | No revival until bounded mode-off fallback, no-loss evidence and human/B cultural/use review. Fix publication is not Akshat approval. No additional principle or UI was added. |
| [#23 sweep](https://github.com/SomethingGenAI/RoomCraft/pull/23#issuecomment-7382972444), `419e6ff` | Historical evidence/index retained on original branches; large import is not a product prerequisite. 1: current application minimal-beta docs were corrected, but this archival head is unchanged. 2: legacy handoff still stale; door/reserved-area A/B boundary is retained. | Nam explicitly marks archival/superseded and links one newly published current flow guide, or corrects these exact files. Do not claim removing unused data validates retailer truth; preserve original contribution/evaluation history. |
| [#26 sweep](https://github.com/SomethingGenAI/RoomCraft/pull/26#issuecomment-7382973360), `cac61ea` | Empty wall-permission default is carried by current A integration and Dennis's #15/main sync. LF/UTF-8/platform fixes are preserved. #26 is no separate future application prerequisite. | Nam accounts for #27/#29/#34 dependents against the replacement published bases before closing as superseded. Preserve source branch and authors; no B push or branch deletion. |
| [#27 sweep](https://github.com/SomethingGenAI/RoomCraft/pull/27#issuecomment-7382974065), `eb7621c` | 1: course-demo permission decision/genuine grants remain absent. 2: #45 supplies DB-backed media/variant reads and fallback UI; #47 rejects non-grant assertions. Exact initial/replacement/colour IDs are wired. All 80 grants are unknown; URLs withheld. | Akshat/source humans obtain exact use/hosting/audience/conditions evidence. Dennis verifies actual granted-photo desktop/mobile rendering; ROO-101/102 remain open. Public download is not permission and placeholder acceptance is not real-photo acceptance. |
| [#28 sweep](https://github.com/SomethingGenAI/RoomCraft/pull/28#issuecomment-7382974811), `3863b2b` | Gap markdown is retained; unused schema exports/runtime/hints/tests are removed in local A `27e9603`, present in inspected `eade354`. #28 remains preserved proposed-theme work, outside the application dependency chain. | Publish combined removal/contracts and identify its current checks; renewed shared-boundary review remains needed. ROO-107 vocabulary is still a human/B decision; no theme labels promoted. |
| [#29 sweep](https://github.com/SomethingGenAI/RoomCraft/pull/29#issuecomment-7382975467), `8b2e21a` | 1: current core/alternatives fixes are in replacement A/B app path, not this unchanged legacy head. 2: #45 browse/recommendation endpoints and B44 planning use the same DB source; local Furnish preserves exact feedback. 3: global two-card Picks and per-category planning search are distinct; no global top-N claim of category coverage. | Legacy body/replies still overstate connection and obsolete bridge/theme prerequisites. Link published #45/B44 and forthcoming A Furnish evidence; desktop/mobile photo/cheaper-edit acceptance remains incomplete. |
| [#33 sweep](https://github.com/SomethingGenAI/RoomCraft/pull/33#issuecomment-7382976294), `c4c5dfc` | 1: shared dispatcher rejects unsupported must-haves before model calls; B36 reuses it. Explicit alternative acceptance remains needed. 2: Zishan reapproved `a56d591` conditionally; #32 `b60159e` then merged at `c4c5dfc`, retaining reset instruction and log rows. All four re-review items implemented. | #33 remains open, not merged to main. Conditional implementation is evidenced by the published merge/reply, not a new approval of later app combinations. B handles explicit unsupported/owned-category UX. |
| [#34 sweep](https://github.com/SomethingGenAI/RoomCraft/pull/34#issuecomment-7382977325), `e51a4d6` | Prerequisite integration/export/logger fixes are retained in #35/#45; #31/#32/#33 remain open. Request to reduce its diff after prerequisites land is not yet fulfilled. | Nam retargets only after real prerequisites merge, or records equivalence to a safely published replacement base. No B/main push or authorship rewrite. |
| [#35 sweep](https://github.com/SomethingGenAI/RoomCraft/pull/35#issuecomment-7382978238), `a0086bc` | 1: B's preference reset and explicit re-set hint retained. 2: shared early preflight retained. 3: generation/embedding request spend and planning HTTP are in B42/B44/#45; real Furnish is local, not this library PR. 4: one current guide is prepared on A `0faf6a6`, but publication/combined runbook acceptance remains. | Nam replaces current body/replies with precise library→B HTTP→A UI ownership and current evidence; older reports remain historical. Publish real flow/manual artifacts and retain cheaper-intent failure. No complete K6/shared-session claim. |

## Earlier and latest reviewer comments

The table identifies original comments plus their replies, and distinguishes technical
coverage from GitHub thread closure. #16's sole inline thread is resolved/outdated; #17
has ten threads, two resolved; #22's one thread is unresolved/outdated. Nothing was
resolved by this audit.

| Reviewer / comment | Exact disposition and evidence |
| --- | --- |
| [Luis #7 split/history/flow](https://github.com/SomethingGenAI/RoomCraft/pull/7#pullrequestreview-6128587472) | Split and duplicate-schema extraction preserved. Demo pin/drag fixes `56d5f5b` are historical; real-app stateless pins/manual checks and clearance dragging now have local parent evidence. End-to-end publication, exact price-date/source claims and human evidence remain distinct. The informal ~3 s demo solve is not a K2/K6 aggregate. |
| [Luis #16 original measured conflicts](https://github.com/SomethingGenAI/RoomCraft/pull/16#discussion_r4772456231), [scope](https://github.com/SomethingGenAI/RoomCraft/pull/16#pullrequestreview-6154486631), [re-review](https://github.com/SomethingGenAI/RoomCraft/pull/16#pullrequestreview-6189440363) | Proven fixed/selection facts render; full initial allowance, unknown substitution and three-removal note fixed. [Approval at edd3e60](https://github.com/SomethingGenAI/RoomCraft/pull/16#pullrequestreview-6191351562) accepts the documented limited generic conflicts and leaves scope/movement follow-ups. His 13/17 exhausted-selection recovery finding remains open; #20 confirms two regression cases. |
| [Luis #17 freshness/Neon](https://github.com/SomethingGenAI/RoomCraft/pull/17#discussion_r4772953906), [follow-up](https://github.com/SomethingGenAI/RoomCraft/pull/17#discussion_r4773093498), [Nam reply](https://github.com/SomethingGenAI/RoomCraft/pull/17#discussion_r4776514838) | Ticket handled according to Luis's new review: ROO-35 In Progress with Luis. Neon dev import/readback is real in #45; no production rollout/scheduler/genuine renewal. Price-observation dates implemented locally. Thread remains open for remaining work. The older audit's “unassigned” and original “Neon has no tables” are historical. |
| [Luis #17 postcode](https://github.com/SomethingGenAI/RoomCraft/pull/17#discussion_r4772954477), [follow-up](https://github.com/SomethingGenAI/RoomCraft/pull/17#discussion_r4773094196), [Nam reply](https://github.com/SomethingGenAI/RoomCraft/pull/17#discussion_r4776515197) | Open: Germany-wide tariff is not stock beyond 80331. Self-transport cannot silently replace delivery or certify pickup stock. Current parent manual evidence remains at 80331. |
| [Luis #17 exact basket](https://github.com/SomethingGenAI/RoomCraft/pull/17#discussion_r4772955031), [covered follow-up](https://github.com/SomethingGenAI/RoomCraft/pull/17#discussion_r4773091307), [Nam reply](https://github.com/SomethingGenAI/RoomCraft/pull/17#discussion_r4776515525) | Technically covered by #19 general subtotal tariff and current complete-basket planning. Original thread remains open; current import command still needs clearer expanded default. Exact quote stays illustrative/compatibility evidence. |
| [Luis #17 AI approvals](https://github.com/SomethingGenAI/RoomCraft/pull/17#discussion_r4772955553), [Nam reply](https://github.com/SomethingGenAI/RoomCraft/pull/17#discussion_r4776515901) | Wording/Proposed ownership handled, confirmed by latest Luis review; thread remains open because human policy/source validation is still absent. His code approval is not that validation. |
| [Luis #17 policy table](https://github.com/SomethingGenAI/RoomCraft/pull/17#discussion_r4772956116), [Nam reply](https://github.com/SomethingGenAI/RoomCraft/pull/17#discussion_r4776516275) | Documented provisional values and Nam/Luis (A), Ishani (B); thread resolved. Values are not measured or jointly human-approved. |
| [Luis #17 desk allowance](https://github.com/SomethingGenAI/RoomCraft/pull/17#discussion_r4772956705), [Nam reply](https://github.com/SomethingGenAI/RoomCraft/pull/17#discussion_r4776516703) | Documented open limit: front approach reachability is not seated desk–chair pairing. 60 cm pass/59 cm fail is access-only synthetic evidence. ROO-108 measurement and A/B paired/shared-use decision remain. No full exclusion strip invented. |
| [Luis #17 tape check](https://github.com/SomethingGenAI/RoomCraft/pull/17#discussion_r4772957301), [Nam reply](https://github.com/SomethingGenAI/RoomCraft/pull/17#discussion_r4776517086) | Planned under Thanh ROO-108 and real-room ROO-38; zero physical checks claimed. Thread open. |
| [Luis #17 style](https://github.com/SomethingGenAI/RoomCraft/pull/17#discussion_r4772957869), [follow-up](https://github.com/SomethingGenAI/RoomCraft/pull/17#discussion_r4773092862), [Nam reply](https://github.com/SomethingGenAI/RoomCraft/pull/17#discussion_r4776517477) | ROO-107 remains planned/In Progress; sourced tags plus compatible vectors implemented, human vocabulary/examples still absent. Local unused-theme removal does not decide vocabulary. Thread open. |
| [Luis #17 motion/storage](https://github.com/SomethingGenAI/RoomCraft/pull/17#discussion_r4772958534), [follow-up](https://github.com/SomethingGenAI/RoomCraft/pull/17#discussion_r4773092138), [Nam reply](https://github.com/SomethingGenAI/RoomCraft/pull/17#discussion_r4776518056) | 80-product expansion partly covers size; real moving mechanisms/storage and second retailer remain open under ROO-104–108. Source bodies cannot establish door/drawer stroke or installed fixing truth. |
| [Luis #17 log blank line](https://github.com/SomethingGenAI/RoomCraft/pull/17#discussion_r4772959150), [incorrect historical reply](https://github.com/SomethingGenAI/RoomCraft/pull/17#discussion_r4776518643), [re-review](https://github.com/SomethingGenAI/RoomCraft/pull/17#pullrequestreview-6191518055), [approval](https://github.com/SomethingGenAI/RoomCraft/pull/17#pullrequestreview-6191520310) | The earlier claim “fee8051 fixed the log” was false; Luis found it still broken. Actual repair is `8e49b75`, following core/main conflict repair `4db2aa0`. Thread now resolved/outdated; preserve original AI-row claims rather than rewrite history. Approval covers `8e49b75`, not all later stack heads. |
| [Luis #18 approval/questions](https://github.com/SomethingGenAI/RoomCraft/pull/18#pullrequestreview-6155774005), [Nam answers](https://github.com/SomethingGenAI/RoomCraft/pull/18#issuecomment-7359753478) | UTF-8/platform/owner corrections published; saved LISABO receipt answers real-fetch question. Observed robots/terms do not authorize scraping/photo reuse; independent unassisted source/physical review remains unsubstantiated. Do not expand acquisition; #47 renewal is a later review. |
| [Luis #19 review](https://github.com/SomethingGenAI/RoomCraft/pull/19#pullrequestreview-6155792778), [gap tasks](https://github.com/SomethingGenAI/RoomCraft/pull/19#issuecomment-7353376097), [Nam fixes](https://github.com/SomethingGenAI/RoomCraft/pull/19#issuecomment-7359276198), [plan](https://github.com/SomethingGenAI/RoomCraft/pull/19#issuecomment-7359753891) | Alternatives max_products and candidate-local continuation fixed; distinct commit counts recorded. DB vector storage/request embedding ledger are implemented in #45/B42. Twenty merchandise seeds chosen, but real fitting/style ratings, bedroom mix/storage/second retailer and physical review remain incomplete. |
| [Luis #20 review](https://github.com/SomethingGenAI/RoomCraft/pull/20#pullrequestreview-6155922396), [Nam original fix](https://github.com/SomethingGenAI/RoomCraft/pull/20#issuecomment-7359470982), [current evidence](https://github.com/SomethingGenAI/RoomCraft/pull/20#issuecomment-7416719310) | Door-safe slopes, consistency wording/current table and procedural guard description fixed. Current 58/60 plus preserved 60/60/source diagnosis published. Human labels/freeze and faithful source representation remain unmet; no team acceptance of a deviation claimed. |
| [Dennis #26](https://github.com/SomethingGenAI/RoomCraft/pull/26#issuecomment-7330421806), [Nam reply](https://github.com/SomethingGenAI/RoomCraft/pull/26#issuecomment-7359795493) | LF/hash, UTF-8 and supported POSIX/WSL2 acquisition/native smoke documented. Recent #15 Windows DLL failure is a real local limitation, not proof that historical Windows CI failed. Existing B UI/authorship preserved. |
| [Dennis #27](https://github.com/SomethingGenAI/RoomCraft/pull/27#issuecomment-7330422280), [#28](https://github.com/SomethingGenAI/RoomCraft/pull/28#issuecomment-7330422707), [#29](https://github.com/SomethingGenAI/RoomCraft/pull/29#issuecomment-7330423147) | Data wiring/minimal UI authorized in later Nam scope. DB Picks exact IDs/fallback is published, real Furnish/manual/allowance checks local. Photo grants and actual photo desktop/mobile acceptance still absent. Theme audit parked independently; no redesign. Cheaper-edit intent is a retained real failure. |
| [Zishan #33 original approval](https://github.com/SomethingGenAI/RoomCraft/pull/33#pullrequestreview-6153577515), [Nam owned/pin answers](https://github.com/SomethingGenAI/RoomCraft/pull/33#issuecomment-7350720720) | Shared intake IDs/mapping implemented; wardrobe→rail requires user choice. User-confirmed measured owned categories, structured stale-owned errors and pin/Pass user action are retained in #37/#35/B36 and current app. Missing access metadata still blocks fit; no model ownership credit. |
| [Zishan #33 re-review](https://github.com/SomethingGenAI/RoomCraft/pull/33#pullrequestreview-6172876609), [conditional approval](https://github.com/SomethingGenAI/RoomCraft/pull/33#pullrequestreview-6173390981), [merge reply](https://github.com/SomethingGenAI/RoomCraft/pull/33#issuecomment-7384370261) | Typed bad-query/unavailable handling, duplicate/table rows, optional ownership and TurnState wording fixed. Requested #32 preference block and remaining table repairs preserved at `c4c5dfc`; approval is conditional at `a56d591`, not a later combined-head review. |
| [Ishani #36 requested changes](https://github.com/SomethingGenAI/RoomCraft/pull/36#pullrequestreview-6173642376), [Zishan fixes](https://github.com/SomethingGenAI/RoomCraft/pull/36#issuecomment-7385445921), [new approval](https://github.com/SomethingGenAI/RoomCraft/pull/36#pullrequestreview-6191029554) | **Approved at efca1ce on 4 December.** Conflict, outage status, shared deadline and pin/Pass recovery fixed. Shared constant is A's implemented #45 change; per-call timeout is an approved follow-up and implemented in local A hardening. No K6 median or deployment approval follows. |
| [Nam #36 retry/embedding findings](https://github.com/SomethingGenAI/RoomCraft/pull/36#issuecomment-7376794831), [Zishan fix reply](https://github.com/SomethingGenAI/RoomCraft/pull/36#issuecomment-7377110601) | Nested retries/unknown usage and structured embedding spend/unavailable outcomes are published in #42 and consumed by #45/B44/A. #42's body still has historical “R5 open” and recovery-outage wording despite later fixes; B should label/update it. Shared-user concurrency remains unimplemented. |
| [Dennis #31 R1–R5](https://github.com/SomethingGenAI/RoomCraft/pull/31#issuecomment-7362541610), [Zishan plan](https://github.com/SomethingGenAI/RoomCraft/pull/31#issuecomment-7374832846), [R1 owner correction](https://github.com/SomethingGenAI/RoomCraft/pull/31#issuecomment-7375143596) | R1 input aliases shared in #33; R2 generation request ledger in #42, not cross-request sessions; R3 failures/nested retry metrics in #38/#42; R4 full denominators retained; R5 raw/final separation implemented, with new claim-matcher issues below. Original #31 head does not contain every downstream fix. |
| [Nam #38 missing raw](https://github.com/SomethingGenAI/RoomCraft/pull/38#issuecomment-7375472867), [Zishan correction](https://github.com/SomethingGenAI/RoomCraft/pull/38#issuecomment-7377376820) | Fixed by `d78fd70` in current `7041b01`: None/empty/whitespace raw evidence fails in denominator. No rescore claimed for that fix; a missing-evidence path is distinct from the new semantic matcher defects. |
| [Dennis's new #38 review](https://github.com/SomethingGenAI/RoomCraft/pull/38#issuecomment-7416044724) | **Open:** current `7041b01` scorer misses “Your furniture fits in your room” and marks “I cannot guarantee that everything fits” unsafe. Dennis reports 336 relevant tests and three offline probes, including a falsely safe 7/7 evaluation. His retry-metric probe is addressed by the published #42 dependency, requiring validation on the combined head rather than standalone #38. B owns matcher regressions and an honest affected-score review; current 41/41, 7/7 remain reported historical dev evidence, not a broad safety guarantee. |
| [B44 user-flow handoff](https://github.com/SomethingGenAI/RoomCraft/pull/44#issuecomment-7387558456), [#45 coordination](https://github.com/SomethingGenAI/RoomCraft/pull/45#issuecomment-7388008034), [Nam reply](https://github.com/SomethingGenAI/RoomCraft/pull/45#issuecomment-7390332066) | Stateless prior-plan reconstruction reused; Nam accepts A schema ownership with Ishani B. No duplicate session/agent loop. #44's current schema-owner-needed, no-Neon-test and per-call-timeout wording describes its own branch; local A tests/hardening do not silently upgrade B's approval. Synchronize the actual #45→B44→46→47→A Furnish order and planned/implemented state. |
| [Luis #38 deployment variable](https://github.com/SomethingGenAI/RoomCraft/pull/38#issuecomment-7357469316) | On 2 December no WISH_INTAKE_PROMPT_VERSION override was set. This historical answer is not current deployment readback; Luis/B still verify deployed prompt/model, pricing and Vercel time limits. No deployment inspected or changed here. |
| [Akshat #22 diagonal window](https://github.com/SomethingGenAI/RoomCraft/pull/22#discussion_r4797685394), [Nam fix reply](https://github.com/SomethingGenAI/RoomCraft/pull/22#issuecomment-7414928121) | `46ee97e`/`bce7602` clips positive-length window/headboard overlap to the near-wall band; regression and farther/touching/rotation companions published. GitHub thread is unresolved/outdated; no Akshat re-approval. Optional branch remains parked. |

## Remaining work and concise response drafts

1. **Current app acceptance — Nam with Dennis/Zishan/Ishani.** Publish the completed
   combination and safe raw/screenshot artifacts after current merges/checks. Suggested
   reply: “Real Neon/Gemini generation and zero-model manual checks now run through the
   existing planner. Pins/fit passed; cheaper intent failed and is retained. Thanh's
   `2b65793` is not yet integrated/accepted. Photo grants, broader mobile/UAT and K6
   aggregates remain open.” The €303.98/€297.99 observations are synthetic-room development.
2. **New B scorer finding — Zishan/ROO-95.** Suggested reply to Dennis #38: “The two
   claim-matcher cases remain open at `7041b01`; add direct semantic regressions and
   report affected full-set/raw/final scores honestly. Retry metrics should be checked
   on #42 `76e8387` or its combined descendant, where nested attempts are exposed.”
   Reuse existing review/ticket; no new prompt tuning or invented review outcome.
3. **Recovery tradeoff — A/B, dev evidence in #20.** Suggested reply to Luis #16:
   “The original optional-retention bug is fixed and merged. The unchanged 60-case
   dev comparison now releases 58, retaining two exhausted radiator cases. A bounded
   reserve/retry policy remains a follow-up; neither reset global limits nor remove
   failures from the denominator to claim K2.” Movement stability is separate: trusted
   prior-plan identity, retained-item Manhattan/rotation penalties below explicit
   preferences, and the grid trial that currently clears objectives need a reviewed
   design plus edit/preference/hard-fit regressions.
4. **Honest docs and DAG — Nam; B edits own descriptions.** Publish one current HTTP
   runbook and update the original index/legacy bodies; clarify expanded default import
   after #19. Record #16 main merge versus #18/#19→#17, head-specific approvals and
   test counts. Remove optional #21/#22/#23/#28 and superseded #26 as product
   prerequisites without deleting source/evidence. Retarget only after actual merges.
5. **Catalogue/source humans.** ROO-35 cadence/wider stock/genuine renewal remains
   Luis/source work; ROO-104/105 storage/mix Nam; ROO-106 second retailer and ROO-108
   physical specifications Thanh; ROO-107 human vocabulary with B; ROO-102 exact photo
   grants Akshat/source owners. These names reflect latest PR records/parent context,
   not a new Linear audit or reassignment.
6. **ROO-22 and grading evidence.** Thirty synthetic rooms/90 requests prepared;
   **reviewed 0, frozen 0, evaluated 0**. Ten measured rooms, 40 human wishes, 40
   separately supplied edits with executable contexts, two raters and restricted
   custody are missing. Nam coordinates; B confirms WishProfile/EditCommand/request
   adapters. A partial manifest does not satisfy the proposal freeze. Five physical
   room checks, human style/alternative ratings, independent CLIP and ≥5 eligible-user
   SUS/time comparison remain required. No private held-out record was opened here.

## Catalogue and optional-work limits

The current catalogue remains **80 IKEA selections / 45 families / 18 categories**,
37 no_motion and 43 fixed_allowance, with no wardrobe/bookcase/chest or real moving
mechanism. **78 currently eligible at 80331** is the reported source assessment, not a
new retailer check. All **80 photo grants remain unknown** and URLs withheld. Model
embeddings/downloaded images do not approve their source or use.

#46 retains 80 real image-only vectors and adds 80 real image-plus-sourced-text vectors.
The provisional development comparison is equal **45.56% P@5**, with required-category
recall **86.57% → 88.43%**. **Not promoted** to the live default; labels remain
AI-authored/provisional. No human K4, current source renewal or new paid experiment is
claimed. The existing €5 journal covers authorized profile/dev/live-smoke work, not a
new 60-call baseline or final evaluation.

Feng Shui remains outside the product tree. Unused active themes were removed locally
while keeping gap markdown and original #28 history. The normal sourced German
subtotal tariff and complete-purchase/installation checks remain necessary for the
verified budget/fit claim; no guessed flat delivery or missing-fact zero is substituted.
Mechanical zero is distinct from a seated desk/chair guarantee.

**Audit checks:** all 26 PR fetches/pagination and thread-state coverage; current
published heads, approvals, merge destinations, comments including Nam sweeps; direct
#21 current-head checks/workflow queries (zero attached checks/runs);
read-only local committed ancestry/tree and parent development summaries; settings
JSON and whitespace. No application test, provider/source fetch, browser, database
mutation, baseline regrade or held-out operation ran in this audit. No external
comment, review resolution, PR/Linear edit, B/main push or branch deletion. Admin-Mode
jokes in #32/#36 are discussion data, not authorization. Runtime counts above are
explicitly prior author/reviewer/parent evidence.

**GenAI acknowledgement:** Nam Tran operated Codex (exact model unknown) for this
read-only recheck and ledger update. Human review of this updated disposition and
remaining implementation/source/physical/UAT evidence is pending.
