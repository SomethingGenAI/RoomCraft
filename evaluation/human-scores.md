# Scoring collected human observations

Implemented arithmetic and validation; **no human study has been conducted by this tool**.
Use the [collection protocol and blank forms](human-evaluation.md). The two-rater success
policy and study methods remain proposed for team review. Tests contain invented arithmetic
fixtures, never participant evidence. This module is outside the production application.

After collecting consented observations, transcribe only opaque IDs, fixed-choice answers
and measured durations into an ignored/private JSON file. Keep signed consent, contact keys,
recordings, reasons, questionnaires and source evidence separately with restricted access.
Do not include participant names, contact details, addresses, commands or frozen labels here.
The scorer validates types and cross-references, not the truth of fieldwork or eligibility.

```bash
uv run python -m evaluation.human_scores --input docs/private/human-evaluation/observations.json
```

The command prints a JSON summary with input-byte and scorer-code SHA-256 hashes; it makes no
model calls, opens no frozen case inputs and changes no files. Its output contains anonymous
participant-level scores, so keep it private too. Existing files are never repaired or silently
deduplicated. Input uses the same bounded JSON reader as freeze tooling: duplicate keys,
nonfinite values, symlinks and oversized/nonregular files fail. Invalid data values are not
echoed in CLI errors. Preserve raw records and hash-bound summaries together.

## Input contract

`HumanObservations` in [human_scores.py](human_scores.py) is the source of truth for this
**offline observation format**, not a Wish/Edit or production room/plan schema. Unknown fields
are errors. The document has:

| Field | Meaning |
| --- | --- |
| `version` | `human-observations-1` |
| `purpose` | `development_pilot` or `final_reporting`; neither grants access to held-out inputs |
| `edit_case_ids` | All registered edit IDs, including failures and unattempted cases |
| `edit_rater_ids` | Exactly two distinct opaque rater IDs when edit cases are registered |
| `edit_ratings` | Unique `{case_id, rater_id, executed_as_intended}` rows; verdict is a JSON boolean |
| `participant_ids` | All anonymous registered enrollees, including missing records |
| `participants` | At most one observation per registered participant |

IDs match lowercase `[a-z][a-z0-9_-]{0,39}`. This syntax does not itself anonymize an identifying
label. Register cases/roster before seeing results; a mutable JSON list does not prove
preregistration. Compare it with the retained protocol/actual frozen inventory during review.
For a rater's “cannot rate”, omit that verdict, retaining the reason in the private raw sheet.
Do not convert uncertainty to an invented pass or fail. Later adjudications stay separate.

Each participant has `participant_id`, `eligibility` (`target_user`, `team_pilot`, `ineligible`,
`unknown`) and strict boolean `consented`. Nonconsenting entries may retain no observation
fields. Only consenting target users contribute to UAT numbers; team pilots, unknown and
ineligible records are excluded with counts. Eligible users still require the protocol's
actual Munich/move/category checks. Missing optional fields remain unscored:

| Observation | Format |
| --- | --- |
| `sus` | Ten integers 1–5 in original item order; `null` for an unanswered item; or entirely absent |
| `style`, `layout` | Separate RoomCraft ratings, each integer 1–5 |
| `comparison_order` | `roomcraft_first` or `usual_first`; required when either time is supplied |
| `roomcraft_time`, `usual_time` | `{outcome, elapsed_s}`; outcome `buyable_plan`, `stopped`, or `not_run` |
| `blind` | One paired preference observation, described below |

Run tasks need a finite, nonnegative duration in seconds. `not_run` requires no duration.
`buyable_plan` means the protocol's objective evidence **and** participant acceptance were
established; the scorer cannot determine these from elapsed time. Interrupted, failed or
capped tasks remain `stopped`, with their observed duration. This format currently supports
one paired timed task and one blind pair per participant; repeated-session aggregation needs
an explicitly reviewed extension, not duplicate participant IDs.

A `blind` entry has `pair_id`, `evidence_sha256`, `system_on` (`left`/`right`), `choice`
(`left`/`right`/`tie`/`neither`), and boolean collector assertions
`both_layouts_currently_verified`, `same_plan_view`, `identities_hidden`. The evidence hash
references the private pair-preparation record containing raw baseline and displayed-plan
hashes/current independent reports, allocation and any presentation-only transformation.
The scorer **does not open that evidence or verify geometry/blinding**. If any assertion is
false, the pair is counted as invalid, retaining the raw observation; missing pairs stay
missing. Decode left/right only after the independent participant response is recorded.
Arm-specific A/B rating sheets remain raw evidence; the two scalar ratings here are the
RoomCraft style/layout scores, not an automated comparison of both arms.

## Calculations and limits

- **K3:** both-rater successes / all registered cases is the conservative primary rate.
  Missing reviews and disagreement cannot count as success. Report per-rater counts and
  matching verdicts / complete pairs separately. The ≥85% threshold field is `null` until
  at least 40 cases have complete two-rater coverage. This arithmetic does not prove the
  raters are distinct people or that an edit's intent/expected result was correctly labelled.
- **SUS:** use Brooke's standard ten-item order. Odd item contribution is response −1; even
  contribution is 5 − response; sum and multiply by 2.5. The score spans 0–100, **not a
  percentage**. Any missing item leaves the questionnaire unscored. Report complete-response
  mean and missing/partial count. The ≥70 field is evaluated only with ≥5 complete eligible
  users and remains conditional on those responses; other missing enrollees are still shown.
- **Style/layout:** separate means and complete/missing counts. No CLIP or feng shui rule
  count is substituted for a human rating.
- **Time:** compare only pairs where both methods reached the buyable endpoint. Report both
  completion counts, incomplete-pair count, condition order, paired medians, per-participant
  differences (RoomCraft − usual), faster/equal/slower counts and mean difference. A failed
  five-second task is not a fast success. Complete-case times do not erase censored failures.
- **Blind preference:** report system/baseline/tie/neither counts and invalid/missing pairs.
  The displayed system share includes ties and neither in its valid-pair denominator; no
  significance, causal effect, majority or universal preference claim follows.

All summaries explicitly say `kpi_completion_certified: false`. Human review must reconcile
raw evidence, planned/attempted/scorable counts, exclusion reasons, independence and actual
application/catalogue readiness before reporting course results. Changing `purpose` is not
evidence of a final study, permission to read frozen inputs or a way to turn a pilot into UAT.
This is analysis tooling, not a graded UAT report; it does not satisfy that report's page limit.

**GenAI acknowledgement:** Codex, operated for Nam Tran (exact model ID unknown), implemented
the offline scorer and drafted this contract. Only invented unit-test observations were used.
Human methodological review and all actual data collection remain pending.
