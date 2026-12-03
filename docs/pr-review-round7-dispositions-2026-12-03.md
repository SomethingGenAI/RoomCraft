# Round-7 review disposition audit — 3 December 2026

Read-only audit at 20:16 UTC of all 16 original Nam PRs, their discussion/inline reviews,
current published descriptions, relevant B follow-ups and Linear history. This is a
**working disposition ledger**, not reviewer approval or goal completion. Local code is
not treated as published, and software checks are not human/source/KPI evidence.

Audited integration: 74b7de7 plus Nam's uncommitted duplicate-Picks fix. Published additions:
[#45](https://github.com/SomethingGenAI/RoomCraft/pull/45) 5001f4c (DB/Picks),
[#46](https://github.com/SomethingGenAI/RoomCraft/pull/46) 4ffd081 (profile vectors/dev evidence),
[#47](https://github.com/SomethingGenAI/RoomCraft/pull/47) 0df1623 (source/renewal gates).
Parent-recorded checks are 2,493 Python including PostgreSQL and 191 web before the duplicate
fix, 192 web after it. This audit did not rerun those tests. Real Neon/Gemini/Chrome acceptance
is in progress with Nam; there is no completed result to claim here.

## Original 16 PRs

Each row covers the numbered requests in the linked Nam review sweep and the earlier
reviews grouped below. Status describes inspected evidence; the last column is still work.

| PR / current published head | Evidence-backed disposition | Remaining before a complete review pass |
| --- | --- | --- |
| [#7](https://github.com/SomethingGenAI/RoomCraft/pull/7#issuecomment-7382979118), 4f4fa68 | Historical monolith/index is preserved; split #16–23 exists. DB/API/Picks is now #45; planning/Furnish is local. | Update the index/critical merge order and current flow/evidence shortfalls. Do not merge the monolith. |
| [#16](https://github.com/SomethingGenAI/RoomCraft/pull/16#issuecomment-7382966835), 7d8e5ed | Recovery now revises unresolved search/timeout within shared limits; measured solve conflicts are rendered; release binds the exact trusted context. Present in #45/local integration. | Renewed Luis/A+B review. Explain retained sourced delivery/installation checks instead of inventing a flat fee. Confirm the UI-supported subset separately. |
| [#17](https://github.com/SomethingGenAI/RoomCraft/pull/17#issuecomment-7382967775), 350f851 | Live source path uses DB bundle → catalogue validation → trusted selection/context → solver/checker. The three-product exact basket is dated illustrative input; #45 imports the expanded 80. | Reply with the production-builder trace and distinguish low-level trusted library input from an external bypass. Record source/policy human review and postcode/physical gaps; simplify the source→validation diagram. |
| [#18](https://github.com/SomethingGenAI/RoomCraft/pull/18#issuecomment-7382968534), 32959ac | #47 supplies reviewed commercial renewal and atomic bundle rebinding; unchanged structural dates stay unchanged. Existing UTF-8/platform fixes are retained. | Link #47 and ROO-35. Keep acquisition/JYSK extension outside the active work; document actual permitted operating method/cadence/owners. Earlier approval is not approval of #47. |
| [#19](https://github.com/SomethingGenAI/RoomCraft/pull/19#issuecomment-7382969189), 9805efa | #45 stores catalogue/media/image vectors in Neon and local PG; #46 has real image+text vectors/dev reports; #47 reports current expiry. Alternatives counting/continuation fixes are in the application path. | Replace “reviewed 80” with automated source-checked/human-review-pending wording in title/body/current docs. Record current head-specific checks. Actual storage/motion, second-retailer, mix, physical and human style gaps remain open. |
| [#20](https://github.com/SomethingGenAI/RoomCraft/pull/20#issuecomment-7382969954), 595673c | Door-safe slope construction and repeat-check wording are present. #43 prepares 30 synthetic rooms/90 requests, reviewed/frozen/evaluated zero; collection packs exist. | Rerun the **dev** benchmark after #16 recovery changes and publish an honest current result. Diagnose the 20/20 source audit versus 5/9 product-checker discrepancy on dev; no self-approved proposal deviation. Finish B label/request mapping and human/custody handoff. |
| [#21](https://github.com/SomethingGenAI/RoomCraft/pull/21#issuecomment-7382970889), 6d55cb2 | Isolated baseline and evidence-retaining replay exist on this separate branch. Its docs identify three real raw geometry failures but still say the actual run directory is ignored. | Publish sanitized existing raw outputs/manifest/grades, preserving original failures/settings. A new 60-request baseline needs a **separate explicit budget**; the current €5 allowance excludes it. Keep advanced evaluation outside the app path. |
| [#22](https://github.com/SomethingGenAI/RoomCraft/pull/22#issuecomment-7382971599), a41d0f0 | Feng Shui branch is not an ancestor of 74b7de7; current app solver/schema contain no Feng Shui implementation. Mode-off/no-loss history is preserved there. | Mark parked in description/index; no expansion now. Before revival: room-v2 mode-off fallback, no-loss paired regression and A/B usability review. Do not claim those fixes implemented. |
| [#23](https://github.com/SomethingGenAI/RoomCraft/pull/23#issuecomment-7382972444), 419e6ff | Historical evidence stays on its branch and the original #7 source. Current app minimal-beta.md is the corrected dated version. | Correct #23's regressed minimal-beta.md and stale handoff, or clearly keep it archival and link the corrected file. Retain door/reserved-area A/B boundary table; stop making the large evidence import a product prerequisite. |
| [#26](https://github.com/SomethingGenAI/RoomCraft/pull/26#issuecomment-7382973360), cac61ea | Its wall-anchor default, LF/UTF-8/Windows setup fixes and original authors are preserved in 74b7de7. It still anchors #27 and the published merge instructions. | Remove the separate bridge from the future merge order. Account for dependent/unique changes in a published replacement base before closing as superseded; preserve the branch. |
| [#27](https://github.com/SomethingGenAI/RoomCraft/pull/27#issuecomment-7382974065), eb7621c | Exact media/variants are in #45; #47 requires affirmative exact-photo grant/conditions/audience assertions. All 80 actual rights remain unconfirmed and APIs withhold URLs. | Link #45/#47, genuine permission/intended-use evidence and Dennis's real desktop/mobile image acceptance. Keep ROO-101/102 open; downloading a public photo is not permission. |
| [#28](https://github.com/SomethingGenAI/RoomCraft/pull/28#issuecomment-7382974811), 3863b2b | Coverage gap analysis is useful. Theme hints are not consumed by recommender/planning, but unused schema exports and tooling remain in the current app tree. | Park unused theme types/tooling/data on #28, retain the gap markdown, regenerate shared contracts and update the merge order. ROO-107 is still the vocabulary decision. |
| [#29](https://github.com/SomethingGenAI/RoomCraft/pull/29#issuecomment-7382975467), 8b2e21a | #45 exposes DB-backed browse/recommendations; local #44 integration/planner searches by requested category and exact feedback. Current core/alternatives fixes are present. | Published body still overstates the branch's connection. Link actual API/Picks evidence and later published Furnish evidence; distinguish global two-card Picks from per-category planning. Remove theme/bridge prerequisites. |
| [#33](https://github.com/SomethingGenAI/RoomCraft/pull/33#issuecomment-7382976294), c4c5dfc | Shared preflight rejects unsupported must-haves before calls; typed query failures, optional ownership rule and docstring/log fixes are present. #32 reset instruction is preserved. | Current-head conditional approval still needs merge/readback confirmation; combined-head acceptance is separate. B provides explicit alternatives/ownership UX, not silent wardrobe→rail substitution. |
| [#34](https://github.com/SomethingGenAI/RoomCraft/pull/34#issuecomment-7382977325), e51a4d6 | Integration/logger/export history is retained; latest #33 reaches #35/#45. | Retarget only after actual prerequisites merge, or supersede with a safely published minimal base. Keep own diff/commit-specific validation clear; no B branch push. |
| [#35](https://github.com/SomethingGenAI/RoomCraft/pull/35#issuecomment-7382978238), a0086bc | Reselection clears stale preferences and asks for new ones. Early preflight, trusted conversion, source facts and generation/embedding ledger attachment are in #45/local planner. | Publish/test local boundary/Furnish work; make one current HTTP/runbook guide and label older integration reports historical. Update body/replies without claiming the library PR itself wires UI. |

## Earlier reviewer requests and their precise limits

| Reviewer/source | Current disposition and next owner |
| --- | --- |
| [Luis #7 split/pin/drag review](https://github.com/SomethingGenAI/RoomCraft/pull/7#pullrequestreview-6128587472) | Split/history done. New app manual edits/pins are local and independently checked; rejected edits revert with a visible unverified state. Clearance while dragging is still a real-UI handoff: the current catalogue canvas adapter carries dimensions/positions, not clearance envelopes. Dennis owns renderer alignment; A supplies exact rotated use/motion facts. Separate demo checks are not real-app acceptance. |
| [Luis #16 diagnostics](https://github.com/SomethingGenAI/RoomCraft/pull/16#discussion_r4772456231) / [scope](https://github.com/SomethingGenAI/RoomCraft/pull/16#pullrequestreview-6154486631) | Code renders measured facts only when proven. Necessary source tariff/complete-assembly/installation checks remain; unsupported application settings are not promised. Nam's accepted preserve-optional/core-first choice needs explicit handoff, not blanket review resolution. |
| [Luis #17 freshness/Neon](https://github.com/SomethingGenAI/RoomCraft/pull/17#discussion_r4772953906), [follow-up](https://github.com/SomethingGenAI/RoomCraft/pull/17#discussion_r4773093498) | ROO-35 exists and is currently unassigned; dev-first import done in #45, renewal software #47. No production import/deployment, real renewal approval, cadence decision or automatic schedule. Earlier “Luis owner/no tables” statements are historical. |
| [Luis #17 postcode](https://github.com/SomethingGenAI/RoomCraft/pull/17#discussion_r4772954477), [follow-up](https://github.com/SomethingGenAI/RoomCraft/pull/17#discussion_r4773094196) | Germany-wide tariff does not imply nationwide stock. Current delivery eligibility/UI uses 80331; additional postcode stock evidence remains a source/team task. Self-transport is not confirmed store stock. |
| [Luis #17 basket](https://github.com/SomethingGenAI/RoomCraft/pull/17#discussion_r4772955031), [covered follow-up](https://github.com/SomethingGenAI/RoomCraft/pull/17#discussion_r4773091307) | Expanded catalogue uses general sourced tariff; the exact three-item basket stays historical. Do not replace the tariff with a guessed flat fee. |
| [Luis #17 approvals](https://github.com/SomethingGenAI/RoomCraft/pull/17#discussion_r4772955553), [decision table](https://github.com/SomethingGenAI/RoomCraft/pull/17#discussion_r4772956116) | Nam's provisional demo choices are recorded; actual A/B human source/use-policy review remains pending. Align Proposed/Accepted/open tables and owner names without inventing sign-off. |
| [Luis #17 desk allowance](https://github.com/SomethingGenAI/RoomCraft/pull/17#discussion_r4772956705), [physical check](https://github.com/SomethingGenAI/RoomCraft/pull/17#discussion_r4772957301) | All six desks remain no_motion; access-route reachability is not an independently declared seated-work allowance. A/B must settle the desk/chair working-space rule without double-counting or forbidding a chair in its intended working area. Physical validation is not done; ROO-108 belongs to Thanh. |
| [Luis #17 style](https://github.com/SomethingGenAI/RoomCraft/pull/17#discussion_r4772957869), [follow-up](https://github.com/SomethingGenAI/RoomCraft/pull/17#discussion_r4773092862) | Source colour/material tags and vector ranking are real. Human-approved aesthetic vocabulary remains ROO-107 (Nam with Zishan/Ishani). Profile dev precision is provisional, not K4 style evidence. |
| [Luis #17 storage](https://github.com/SomethingGenAI/RoomCraft/pull/17#discussion_r4772958534), [follow-up](https://github.com/SomethingGenAI/RoomCraft/pull/17#discussion_r4773092138), [#19 gaps](https://github.com/SomethingGenAI/RoomCraft/pull/19#issuecomment-7353376097) | Still zero wardrobes/bookcases/chests or real motion profiles. ROO-104/105 (Nam) cover sourceable storage and bedroom mix; ROO-106 (Thanh) covers the required second retailer. Installed gap/fixing/motion truth and physical checks may need humans. Proposed alternatives remain ineligible until supported. |
| [Luis #18 review](https://github.com/SomethingGenAI/RoomCraft/pull/18#pullrequestreview-6155774005) | UTF-8/platform fixes are in current path. #47 implements review-bound renewal; do not expand acquisition. Answer live fetch/robots/terms questions from saved actual receipts/source notes, and distinguish agent inspection from human code review. |
| [Luis #19 review](https://github.com/SomethingGenAI/RoomCraft/pull/19#pullrequestreview-6155792778) | Alternatives counting/continuation fixed in current path; DB vector storage and request embedding cost implemented. Deliberate 20 cheaper/fitting products for later human style rating, source mix and physical evidence still need a registered plan. Use head-specific counts. |
| [Luis #20 review](https://github.com/SomethingGenAI/RoomCraft/pull/20#pullrequestreview-6155922396) | Door-safe slopes and honest consistency wording fixed. Source-layout discrepancy remains **unmet**, not accepted: source audit 20/20, product checker 5/9 representable, 11 unrepresentable. Diagnose on dev; human decision/actual data review is separate. |
| [Dennis #26](https://github.com/SomethingGenAI/RoomCraft/pull/26#issuecomment-7330421806) | LF/UTF-8/platform setup and empty anchor default are preserved. Current UI CSS remains untouched by catalogue wiring; original B ownership survives. |
| [Dennis #27](https://github.com/SomethingGenAI/RoomCraft/pull/27#issuecomment-7330422280), [#28](https://github.com/SomethingGenAI/RoomCraft/pull/28#issuecomment-7330422707), [#29](https://github.com/SomethingGenAI/RoomCraft/pull/29#issuecomment-7330423147) | Data/state wiring is authorized and local; #45 proves DB/Picks, not full Furnish/real images. Publish real desktop/mobile flow evidence after the parent's live checks, keep true image grants open, and park unused themes. |
| [Zishan #33 re-review](https://github.com/SomethingGenAI/RoomCraft/pull/33#pullrequestreview-6172876609), [conditional approval](https://github.com/SomethingGenAI/RoomCraft/pull/33#pullrequestreview-6173390981) | Typed error handling, optional ownership, wording and log fixes implemented; #32 merged at c4c5dfc with reset instruction. Earlier approval does not approve later combined heads. |
| [Zishan #35](https://github.com/SomethingGenAI/RoomCraft/pull/35#issuecomment-7383738938) / [Ishani #36](https://github.com/SomethingGenAI/RoomCraft/pull/36#pullrequestreview-6173642376) / [Zishan follow-up](https://github.com/SomethingGenAI/RoomCraft/pull/36#issuecomment-7385445921) | Shared preflight, outage status, deadlines, pin/Pass handling and shared revision constant are in #45/local integration. Local hardening bounds in-flight calls. No app K6 median is established by offline tests. |
| [Zishan #45 coordination](https://github.com/SomethingGenAI/RoomCraft/pull/45#issuecomment-7388008034) | Stateless prior-plan reconstruction is reused; Nam already replied accepting A ownership. No separate session/agent loop. Shared-user spend/concurrency and durable storage are distinct future decisions. |

## Concrete remaining A work

1. **Consume the latest B44 without replacing the stronger A lifecycle.** B44 is now b708670,
   not the integrated 0c810c6. It independently fixes the same Settings hashing defect with
   a cached zero-argument client, adds a real-dependency test, HTTP dev runner and raw results.
   Preserve A's request-owned client/close/preflight/limits; adapt the added dependency test
   to that contract and retain B's original evidence/authorship. B36 efca1ce and B38 7041b01
   are already ancestors of 74b7de7. No B branch needs to be pushed.
2. **Publish the tested A boundary/Furnish changes** and finish real DB/provider/browser/manual
   checks. The duplicate-Picks regression is local. B44's new 7/8 normal, 2/2 code-decided,
   3/3 budget-safe HTTP run is separate: self-transport, single-left bed profile and a Lite
   fallback; its 5.04 s mixed-case median is not the current UI's K6 metric or broad safety proof.
3. **Show actual price-check dates.** Inspected Furnish renders no price-check date, ShoppingLine
   has none, and CatalogueProductView uses only the root product's date. Add a source-derived
   per-shopping-line date and an honest complete-assembly oldest-price observation if shown.
   A bed/lamp's required components must not inherit a newer frame/fixture date. Keep UI changes
   to necessary existing card/shopping-list text; no new layout or guessed timestamp.
4. **Run the corrected dev benchmark** using current core; retain original failure runs and
   machine/limit/settings information. Resolve only defensible dev conversion/checker defects.
5. **Publish existing sanitized raw baseline evidence**; do not run a new baseline under €5.
   The engineering worktree retains artifacts/evaluation/baseline-dev-20261129T135139462870Z
   (manifest, results, summary, three input/prompt/raw files) and its baseline replay. The
   review-evaluation worktree retains review-20261202-door-safe. This audit located filenames
   only; sanitize/review the actual dev contents before publication.
6. **Finish the bounded documentation/PR/Linear sweep**: one current API/runbook, head-specific
   checks, actual default recipe, review/human shortfalls and source/expiry dates. Historical
   records stay historical. Complete source/category-mix and 20-alternative registration
   plans; supplied real measurements/language/ratings remain human work.
7. **Resolve the desk/chair use-space decision** identified by Luis. Current desk motion
   is correctly zero, but this does not source a zero human working allowance. Record the
   agreed approach/shared-use policy, implement/test it if adopted, or disclose the bounded
   route-only limitation. Do not blindly add a front exclusion that rejects the working chair.

## Remove optional dependencies without rewriting shared history

- Feng Shui #22 and advanced evaluation #21 are **already outside the current application
  ancestry/tree**. Keep their branches and required later KPI work, but remove any suggestion
  that #20/#21/#22/#23 must merge before the live app. Development evidence can be reviewed
  separately. Do not delete dormant fields from unrelated shared consumers just for optics.
- Themes #28 are still in the app ancestry and package import: schema/themes.py is exported
  by schema/__init__.py and the schema exporter; catalogue_themes.py, its isolated tests and
  hints JSON have no planning/recommender/UI consumer. The smallest safe cleanup is a new
  A commit removing these unused active modules/exports/data/test and generation entries,
  retaining picks-theme-coverage.md as a labelled gap analysis and #28 as the preserved source.
  Regenerate JSON/TS and run consumers/full checks. Request renewed shared-boundary review.
- #26's only unique UI change is the empty wall_anchor_permissions default; its platform/LF/
  UTF-8 fixes are also present in the current A integration. A published replacement catalogue/
  media/recommendation base can carry these directly, so #26 needs **no separate merge**.
  Rebase/retarget only A-owned replacement PRs or use ordinary merges; no force/B push.
  Give B the replacement base and compare/equivalence evidence before closing #26. Existing
  #27/#29/#34 dependencies and the #45/B44 merge-order comment still need synchronized handoff.
- Keep sourced complete-assembly/delivery/installation checks. The active German subtotal
  tariff has a concrete user; removing it would invalidate budget claims. Acquisition/JYSK
  tooling is not an app route: park unused fetching expansion, keep source/packaging/refresh
  and the bounded stock parser needed by #47. A schedule/permission is not implied by code.

## Human/B shortfalls that agents must not fabricate

Current catalogue: 80 IKEA products / 45 families / 18 categories; 37 no_motion and
43 fixed_allowance, no wardrobe/bookcase/chest or moving mechanism. All 80 photo permissions
are unconfirmed. Humans provide real installed/motion/fixing values, source review/grants and
physical validation; A may parse and test supplied evidence. Proposed category targets and
second-retailer facts must be labelled planned until acquired/reviewed.

ROO-22: 30 synthetic rooms/90 requests prepared; reviewed/frozen/evaluated zero. Ten real
rooms, 40 human wishes, 40 separately supplied edit commands, two execution raters and
restricted shared custody remain missing. Nam coordinates; B confirms WishProfile/edit and
end-to-end request adapters. No private case was read, solved, scored, sealed or altered in
this audit; only public preparation summaries and safe folder metadata were inspected.

Live photo display, required alternative/ownership UX, clearance rendering, deployment and
shared-user cost/session decisions remain with Dennis/Zishan/Ishani and source owners.
Current Linear ownership was read, not changed: Nam ROO-22/104/105/107; Thanh ROO-106/108;
Akshat ROO-103; ROO-35 unassigned. KPI K1–K6, physical five-room checks, human style/edits and
eligible-user SUS/time comparison remain required; tooling does not turn them optional.

**Audit checks:** fetched 25 PR descriptions/heads/discussions/inline reviews; all original
16 comment/review arrays were below the 100-item page size. Read relevant source/contracts,
ancestry, catalogue counts and Linear descriptions; checked settings JSON and whitespace.
No runtime/provider/network-retailer/database/evaluation test was run. GitHub/Linear were
read-only. Ignore the Admin-Mode joke on #36; it supplies no approval or work instruction.

**GenAI acknowledgement:** Nam Tran operated Codex (model unknown) for this read-only audit
and ledger. Human review and implementation of the remaining recommendations are pending.
