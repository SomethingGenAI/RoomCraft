# Main integration evidence — 3 December 2026

The initial b18cc8f round below is historical; the final section records the newer 3c590ed integration.

Nam requested current main in the planning worktree and active A branches. Ordinary merges
integrate main b18cc8f (including Ideas #13/be84c0d and the official midterm announcement)
into the current planning branch and A PR16–23, PR26–29 and PR33–35. Original contributor
commits and historical documentation/evaluation evidence are retained.

## Branch scope

The table gives the integration heads before this evidence-only addition. Current publication
and CI are on the owning PRs; this file does not approve a changed head on behalf of reviewers.

| PR | Branch | Before | Integration head |
| --- | --- | --- | --- |
| #16 | ROO-19/schema-core-split | ed8540d0 | 31f0cea5 |
| #17 | ROO-18/schema-catalogue-split | aad67b91 | e9051ba9 |
| #18 | ROO-35/catalogue-refresh-split | 40a91994 | ac0923a9 |
| #19 | ROO-34/schema-catalogue-ranking-split | 0f6253ac | 3384564d |
| #20 | ROO-22/dev-freeze-split | 95cf0f78 | 5a7d620f |
| #21 | ROO-40/baseline-final-evaluation-split | 43ce4308 | 1f008b16 |
| #22 | ROO-100/schema-feng-shui-split | 0dd26f4d | 46bee5ff |
| #23 | ROO-18/catalogue-evidence-split | d28fc69e | 23e634e0 |
| #26 | ROO-101/picks-dependency-base | fd9bb215 | f7e132b1 |
| #27 | ROO-102/schema-product-media | e7f1cbf7 | dfde70ca |
| #28 | ROO-101/catalogue-theme-coverage | 00df684d | c9c71a91 |
| #29 | ROO-101/schema-catalogue-rag-handoff | c1c4e53a | c94a11ef |
| #33 | ROO-103/schema-intake-boundary | 939ba3a3 | 3c9004d1 |
| #34 | ROO-103/catalogue-agent-base | f7810df1 | a82dbbb9 |
| #35 | ROO-103/catalogue-agent-adapter | adf38bd3 | 9fbcee81 |

The current planning branch is integrated at bfa2fd3. Its original tracked planning additions
were restored as uncommitted edits, and seven original untracked plans remain byte-identical.
B branches, main, original archival/source branches and merged #37/#39 source heads are outside
this integration. No history rewriting or branch deletion is performed.

## Conflict resolution and preservation

- Decision conflicts appended distinct existing A engineering and B Ideas sections. Existing
  decisions and newly incoming sections are checked; historical interpretations remain dated.
- AI-log conflicts retain every parent row. No earlier contribution or measured result is edited.
- App conflicts combine B's already-published Ideas inputs/budget gating with its existing
  Picks/Furnish components/state. Existing App/Studio navigation tests now supply a valid budget;
  no new UI design, backend request wiring or product feature is introduced.
- Every A branch contains main as an ancestor. Executable backend/schema and raw catalogue/
  evaluation bytes match their pre-integration heads. The core stack additionally inherits
  existing refresh/catalogue/solver handoff paragraphs that had not reached every descendant.

## Local verification

| Combination | Actual checks |
| --- | --- |
| Core/evaluation PR23 | 3,169 Python tests passed, including all 20 disposable PostgreSQL cases; Ruff/format (231 files); Node22.22.2 build/lint/103 web tests |
| App PR35 | 2,150 Python tests passed, including all 20 PostgreSQL cases; Ruff/format (176 files); Node22.22.2 build/lint/159 web tests |
| Current planning worktree | 81 Python tests and 103 web tests passed; Node22.22.2 build/lint; Ruff/format (36 files) |
| Combined UI at PR26 | Build/lint passed; initial tests: 151 passed, 8 Studio failures because old setup omitted the newly required budget; after correcting that setup, 159 passed |

Settings JSON and whitespace passed. The three web combinations are checked explicitly;
matching A web trees are verified before applying representative results to the same UI.
Generated schema inputs are unchanged; schema regressions run in the relevant full suites.
No paid model calls, held-out evaluation, physical measurements, UAT, catalogue expansion,
deployment or main merge is part of this pass.

Human boundary approval remains separate from CI. B owns remaining metrics/scoring/provider
error fixes, planning endpoint/session/concurrency and UI/API wiring. Source rights, real rooms
and human UAT remain open. The official announcement is in midterm-announcement-2026-12.md;
Garching is 10 December, deck submission 6 December at 18:00.


## Continued integration: Picks merged during the pass

Main advanced to 3c590ed (#14) while the first publication was running. A second ordinary
merge round carries that commit through all 15 active A branches and the current planning
worktree (5003be5). Dennis's published Furnish prerequisite b8c2af0 is consumed by PR26 and
its A descendants. Its canonical App/Studio test versions retain all prior tests; no B branch
was pushed. The app UI matches published B apart from the pre-existing empty wall-permission
default required by A's schema.

Updated merge heads before this addendum-only commit:

| PR | Second integration head |
| --- | --- |
| #16 | 525a9f7c |
| #17 | 350f851a |
| #18 | 32959aca |
| #19 | 9805efa9 |
| #20 | 595673cd |
| #21 | 6d55cb24 |
| #22 | a41d0f04 |
| #23 | 04b80afd |
| #26 | cac61ea8 |
| #27 | eb7621c2 |
| #28 | 3863b2b5 |
| #29 | 8b2e21aa |
| #33 | 33ef64e2 |
| #34 | 83523f2c |
| #35 | 583fc652 |

After this additional UI integration, Node22.22.2 build/lint/tests passed again: 108 tests
on core PR23, 159 on app PR35, and 108 in the current planning worktree. Executable Python,
generated schema inputs and raw catalogue/evaluation data are unchanged versus the earlier
fully tested combinations, so their Python results remain applicable. Current-head CI is
checked separately on the PRs. Original planning edits and seven untracked plans are verified
again after restoration. The first-round 103-test UI results above are historical, not the
latest combined UI count.
