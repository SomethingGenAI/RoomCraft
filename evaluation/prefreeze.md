# Synthetic test-data preparation

**Prepared on 3 December 2026: 30 distinct source-derived held-out rooms and 90 numeric
engine requests. Human-reviewed: 0. Frozen: 0. Evaluated: 0.** This is preparation evidence,
not K1/K2 success or a completed ROO-22 freeze.

The approved [proposal §8](../docs/proposal.md#8-test-data-or-input-sources) requires
at least 20 synthetic and 10 tape-measured rooms. Nam expanded the synthetic target to 30.
The full expanded evaluation has 40 rooms × three budgets = 120 requests; this preparation
supplies the 90 synthetic slots. It does not change the proposal's original 30-room target.

## What is ready

- The [expanded allocation](data/source-split-30.json) retains every original development and
  held-out ID in order, adding ten distinct non-development sources. The original
  [20/20 allocation](data/source-split.json) remains unchanged.
- Sixty actual source NPZ archives and acquisition receipts were retained at pinned dataset
  revision 25e84b957e096691dc93531856561cc0c351ee37. Conversion retained source items and
  original geometry separately from authored variants. All 30 converted without replacement.
- Each private case has a shared-schema room, original-source record, provenance and three
  actual Plan/VerificationContext requests at €250/€500/€900. Products come from the reviewed
  80-selection catalogue, assessed at 3 December, 10:00 UTC, with explicit self-transport.
  This establishes no store stock. Bed access uses the reviewed single-left-side profile.
- Initial selection is fixed by category/priority and lowest eligible price, before any solve:
  bed, desk and chair are required; a storage trolley is optional. Required owned pieces and
  original desk pins remain in trusted context. These engine fixtures do not evaluate AI
  product selection; B's end-to-end request and human wishes are still needed.
- Thirty private index entries use the existing EvaluationCase paths and three-budget bands.
  The fragment lacks measured rooms/language/dev artifacts and is not a complete FreezeIndex.
- Exact archive hashes, acquisition timestamps, attribution and the pinned upstream licence
  table are retained. All 135 referenced source assets have their original ABO licence row.
  No meshes or retailer images were copied into the test cases.

The [aggregate report](data/synthetic-preparation-progress-2026-12-03.json) contains counts,
coverage and gaps only. Actual cases and per-source recipes are ignored/private under
docs/private/roo22-heldout-staging-2026-12-03/ in the preparation worktree. They are not
loaded by CI or included in the PR. Nam must arrange restricted shared custody and backup;
a local ignored directory does not provide either.

## Coverage fixed before evaluation

| Coverage | Prepared |
| --- | ---: |
| Common / varied / boundary rooms | 12 / 10 / 8 |
| Area: <10 / 10–<16 / 16–24 / >24 m² | 8 / 6 / 13 / 3 |
| Rectangular originals / authored rectangles | 12 / 9 |
| L / T / U / recess / triangle / trapezoid | One each |
| Two-chamber outlines with a 59/60/61 cm neck | Three |
| Aspect ratio ≥1.8 | Two |
| Radiator / slope / fixed owned / pinned scenarios | 6 / 3 / 7 / 5 |
| Window | 30 |
| Six style labels | Five each |

Source originals are rectangular. Other shapes, resized envelopes, relocated openings,
radiators, slopes and owned pieces are **authored synthetic changes**, recorded per case.
The first recipe pass omitted long/narrow proportions; a second fixed pre-evaluation recipe
revision corrects that structural coverage gap. Both plans and preparation summaries are
retained privately. No system outcomes were used to select or replace sources.

The narrow-neck rooms require access to an authored owned piece in the second chamber.
Three slopes use 199/200/201 cm low-wall heights around the standing-headroom boundary;
owned-use allowances also cover 59/60/61 cm. These are boundary inputs, not asserted feasible
or infeasible outcomes. Six style labels are scenario metadata, not human-written wishes
or a measured distribution of Munich housing. Thirty rooms cannot cover every combination.

## Reproduce preparation before a seal

Use a new private root for a different plan/catalogue/configuration; publication rejects
changed existing artifacts. Preparation refuses any seal in the private inventory before
opening source files or making downloads. Development acquisition/conversion still rejects
held-out IDs before file/network access.

    uv run python -m evaluation.prefreeze plan --existing evaluation/data/source-split.json --output docs/private/roo22-plan.json
    uv run python -m evaluation.prefreeze prepare --plan docs/private/roo22-plan.json --root docs/private/roo22-staging --catalogue data/catalogue/expanded-beta-catalogue.json --as-of 2026-12-03T10:00:00+00:00

The timestamp is an explicit historical eligibility snapshot for reproducibility, not a
claim that products remain currently purchasable. A later snapshot needs current source
review/eligibility and separately registered requests; never change facts or dates to force
acceptance. This command downloads source data, validates structure and constructs trusted
inputs. It runs no solver, checker, scorer, model, benchmark or sealing operation.

No expected feasibility was invented: acceptable_outcomes stays null. Numerical context
validation checks exact room/budget/catalogue identity, trusted snapshots, required pieces,
access sides and original pins; it does not prove fit or affordability. The final evaluator's
engine-room-expectations-1 contract is supplied by the dependent evaluation PR.

## Human and integration dependencies

Use the [intake handoff](test-data-intake.md) for the ten measured rooms, 40 human-written
wishes and 40 edit instructions supplied by someone else. Nam coordinates access/authors/
two later execution raters; individual people and dates remain unrecorded. Human labels,
measurement transcription review, five preselected physical-check rooms, data custody and
the full inventory must be ready before the agreed freeze. B reviews the real wish/edit and
end-to-end request mapping. The later K1–K6 evaluation and eligible-user UAT remain separate.

The development-source discrepancy remains open: the source-policy audit passed 20/20,
but the actual product checker passed 5/9 representable original layouts and 11 were not
representable. This preparation does not change constraints, evaluate held-out source
placements or satisfy the proposal's zero-violation checker commitment.

**GenAI acknowledgement:** Nam Tran used Codex (gpt-6.1-sol) for preparation code,
source acquisition, synthetic authoring and this documentation. Automated checks and
structural counts are recorded separately from pending human review. No real measurements,
human wishes, supplied edits, ratings or KPI results were generated.
