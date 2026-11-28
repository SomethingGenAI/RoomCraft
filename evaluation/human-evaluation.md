# Human evidence collection kit

**Draft protocol and blank forms; no participants, measurements or results supplied.**
Methods and roles need team review. This does not claim that a buyable application or study is ready.

Sources: [course requirements](../docs/course-requirements.md), [proposal §§6/8](../docs/proposal.md),
[freeze workflow](freeze.md), [independent style evaluation](style.md).
Copy completed sheets into private storage. These forms do not replace the shared room schema.

| Evidence | Required coverage | Completion evidence |
| --- | --- | --- |
| Measured rooms | ≥10 distinct tape-measured held-out real rooms, plus ≥20 synthetic held-out rooms; three budgets per room | Raw measurements, shared-schema room, independent measurement review, source-group allocation; separate dev rooms |
| K1 physical checks | 5 distinct measured rooms, chosen before inspecting plan outcomes | Original verified plan, tape-marked positions, measured deviations and limitations |
| K3 edits | 40 registered edits; two distinct team-member raters | Independent verdicts for the same recorded runs; ≥34/40 confirmed successes for the ≥85% target |
| K4 style/layout | Mean style and layout ratings ≥4/5; blind preference over LLM-only selection | Valid paired displays, hidden allocation key, original failures retained, actual ratings/votes; independent CLIP reported separately |
| K5 usability | ≥5 eligible users; mean SUS ≥70; less time to a buyable plan than usual approach | Consent, eligibility, paired task observations, completion/time evidence and ten-item SUS responses |

**The local synthetic demo is for rehearsal/engineering feedback, not buyable-plan UAT.**
Browser automation and team pilots cannot replace eligible users; online floor plans cannot
replace tape measurements. Two edits per UAT user do not replace the 40-case K3 set.

## 1. Set up once

Proposed roles, **not assignments**: data steward; two measurers; moderator/timekeeper; two
independent team-member edit raters; blind-pair preparer/key custodian. Record actual holders privately.

Complete before the first scored session:

| Protocol field | Fill in |
| --- | --- |
| Protocol version / date / reviewer approval | ____ |
| Application commit, catalogue snapshot, model/prompt/settings, optional modes | ____ |
| Registered room/edit/pair/session IDs and planned counts | ____ |
| Eligibility definition and recruitment channels | ____ |
| Condition order and pair-side randomisation procedure / retained allocation | ____ |
| Task time limit and permitted moderator help | ____ |
| Measurement instruments, resolution and any practical deviation tolerance | ____ |
| Data steward, access list, retention/deletion date, withdrawal deadline/contact | ____ |
| Final-evaluation request reference, if consuming frozen cases | ____ |

Keep contacts, consent signatures and the identity key outside the repository in a restricted
team-approved location. Completed pseudonymous forms/room/media files may use the ignored path
below, with access limited to the study team; ignoring a folder does not encrypt it.

    docs/private/human-evaluation/

Do not commit identifying records, publish them to team services, or send them to models.
Publish only reviewed aggregates and separately consented, de-identified excerpts. Record the
retention date, withdrawal deadline and deletion procedure for linked room/session/media files.

Allocate each original and its derivatives to one partition; pilots/tuning use disjoint dev data.
The curator prepares held-out inputs, three budgets and labels before the midterm seal. After
freeze, no reading, editing, running or checksumming without the team's actual final-evaluation
request; [freeze.md](freeze.md) governs access. Held-out physical checks also await that request.

## 2. Room measurement sheet — one per distinct room

Collect ≥10 distinct rooms by tape. Keep raw precision, repeat readings and whole-centimetre
conversions; never adjust measurements to make a plan fit. Online plans are sketching aids only.

| Field | Fill in |
| --- | --- |
| Room ID / source group / dev or held-out | ____ |
| Measurement date / measurer codes / consent evidence reference | ____ |
| Instrument / resolution / repeat-measure discrepancies | ____ |
| Origin marked on sketch / axes / clockwise wall numbers | ____ |
| Raw measurement sheet and redacted sketch references | ____ |
| Encoded Room JSON / schema version / revision / content hash | ____ |
| Reviewer code / review date / unresolved measurements | ____ |
| Three fixed budgets in EUR cents: <30000, 30000–70000, >70000 | ____ / ____ / ____ |

Use the shared [room contract](../schema/README.md): top-left bounding-box origin, x right,
y down, clockwise outline; UI pixels never become room measurements. Make one repeatable
sketch with wall IDs before measuring openings or slopes.

| Measure | Record on the sketch/raw sheet |
| --- | --- |
| Outline | Every wall length and corner coordinate; recesses/L-shapes; cross-check opposite spans and diagonals. Flag non-orthogonal walls instead of silently making them square. |
| Door | Wall, offset along that wall, width, hinge end, swing direction, threshold/obstructions; distinguish opening width from available walking width. |
| Window | Wall, offset, width, sill height and any projecting sill; record actual opening motion separately if the schema cannot represent it. |
| Ceiling/slope | Full ceiling height; low-wall height; distance from that wall to full height; intermediate height checks and affected wall/span. Record multiple slopes and beams/dormers separately. |
| Fixed obstacles | x/y, width/depth/height of radiators, pillars and built-ins; protrusions and required operating spaces. |
| Owned furniture | Measured assembled width/depth/height, local front/access side, drawer/door travel, fixed position/rotation or permission to reposition. Do not infer a headboard. |
| Access/keep-free | Entrance used, narrow points, requested clear areas and their purpose; agreed walkway/operating-clearance policy with source or stated assumption. |
| Installation | Relevant wall/anchoring restrictions and permissions; unknown fixing suitability remains unknown. A tape layout does not certify fixings or assembly motion. |

Keep measured height-distance pairs; derived angle = atan((full height − low height) / rise
distance). Record deviations from the supported whole-wall linear slope. Flag unsupported or
inaccessible geometry. A second person checks encoded values against the raw sheet.

## 3. Physical fit sheet — five preselected rooms

Preserve the exact room, plan, product facts, policy, catalogue snapshot, pins, delivered total
and passing independent report. Tape every footprint/front, operating rectangle and walkway.
An empty outline cannot establish vertical clearance or actual door/drawer motion.

| Check ID / room / plan and report hashes / date / measurer codes | ____ |
| --- | --- |
| Consent / source measurement sheet / evidence references | ____ |

Repeat this row for each item, clearance, narrow route and relevant roof sample:

| Item/feature and location | Planned value cm | Tape value cm | Signed difference: tape − plan cm | Uncertainty / predeclared tolerance | Finding and evidence |
| --- | ---: | ---: | ---: | --- | --- |
| ____ | ____ | ____ | ____ | ____ | ____ |

Check all footprint corners against walls/obstacles; real door swing; full drawer/door travel;
minimum walkway width and continuity from the entrance to the required access side; height
at the lowest point over the **whole body and operating area** under a roof. Do not substitute
the centre-point height. Note where tape markings simulate unpurchased furniture and which
motions/vertical facts therefore remain untested. No purchase or heavy-furniture move is required.

Record **confirmed / discrepancy / not checked** per claim, signed deviations, exclusions and
reasons. Photos need separate consent. Preserve original failures and separately version any
correction/recheck. Report all five attempted rooms.

The [physical measurement scorer](physical.md) now validates a preregistered anonymous
claim inventory and supplied observations, computes signed decimal differences with explicit
uncertainty/tolerance, and retains missing or unchecked claims. It does not supply measurements
or certify fit. Registration, consent, evidence and protocol completeness still need human review.

## 4. K3 edit sheet — 40 cases, two independent raters

Review expected intent **before** running each case; reset to its recorded initial state.
Retain raw utterance/response, resulting plan, verification, timing and failure/retry logs.
Do not repair outputs before rating them.

| Registration, one row per case | Fill in |
| --- | --- |
| Edit ID / source group / partition / initial-state hash | ____ |
| Exact command / intended operation and target | ____ |
| Expected changed fields and invariants: budget, must-haves, owned items, pins | ____ |
| Observable success criteria / expected clarification or refusal, if applicable | ____ |
| Trial/run ID / raw output reference / final-state and verification references | ____ |

Each of the two registered opaque rater IDs fills this independently, without seeing the
other's verdict. The private roster establishes that they are two distinct team members.

| Edit ID / trial | Rater ID | Pass / fail / cannot rate | Criterion-by-criterion reason | Evidence reference |
| --- | --- | --- | --- | --- |
| ____ | ____ | ____ | ____ | ____ |

Proposed primary measure: **both raters pass / all 40 registered edits**. Fit alone does not prove
intent was met. Separately count attempts, jointly rated cases, disagreements, missing verdicts
and failures. Agreement = matching verdicts / jointly rated cases; show both counts. Keep any
adjudication as an extra record without replacing independent ratings or the primary rule.
Clarification/refusal is correct only when preregistered; report these separately from completed
edits and unrelated safety cases. The scorer leaves its ≥85% threshold unestablished until all
registered cases have both ratings and at least 40 cases exist. Method review is pending.

## 5. K4 blind comparison sheet

Use the same room, brief, budget, protected items and catalogue for RoomCraft and same-model
LLM-only selections. Preserve raw baseline coordinates/malformed outputs and original K1 failures.
For the blind display only, the unchanged baseline selection may receive a separately recorded
verified layout. If either selection cannot be shown validly, retain a missing-pair reason;
do not show an unsafe plan, change products to force fit or call absence a lost vote.

| Private pair-preparation record | Fill in |
| --- | --- |
| Pair/trial ID / room, wish, budget and catalogue hashes | ____ |
| Original RoomCraft/baseline run references and raw baseline grade | ____ |
| Each displayed plan hash / exact current verification reference | ____ / ____ |
| Any presentation-only placement transformation / code version | ____ |
| Randomised label-to-method allocation / left-right order / key custodian | ____ |
| Available, or missing-pair reason | ____ |

Show both valid plans in the same renderer, scale and treatment, labelled A/B. Hide method/model
names and scores. Retain randomised/balanced side allocation separately. Ask without coaching:

| Participant code / pair ID | A style 1–5 | B style 1–5 | A layout 1–5 | B layout 1–5 | Prefer A / B / tie / neither | Reason, optional |
| --- | --- | --- | --- | --- | --- | --- |
| ____ | ____ | ____ | ____ | ____ | ____ | ____ |

Style: “How well does this plan match your requested style?” 1 = not at all, 5 = very well.
Layout: “Would you arrange your room like this?” 1 = definitely not, 5 = definitely yes.
Preference: “Which plan better matches your requested style?” Keep ties, neither and missing
responses. Report available/planned pairs, ratings and unique participants; repeated pairs from
one person do not create more participants. Unblind only after responses are recorded. Report
style and layout means separately, with n and participant-level summaries; do not treat CLIP,
fit checks or the optional feng shui rule count as human preference evidence.
Record which label appeared left/right; the scorer uses those sides. Transcribe the decoded
RoomCraft ratings into its `style`/`layout` fields and preserve both arms' original sheets.

## 6. K5 session sheet — at least five eligible target users

Eligible: student, trainee or early employee moving into a Munich room, or moved within the
last 12 months. Record category/timing band, not full address or birth date. Team pilots do not
count toward five; document actual eligibility and participation, not merely an opaque ID.

| Intake and consent | Fill in |
| --- | --- |
| Participant code / eligibility category / Munich and move-timing checks | ____ |
| Room code / already furnished? / new, second-hand, taken over or mixed furniture | ____ |
| Consent to voluntary session, private room/response storage and aggregate course reporting | yes / no; consent reference ____ |
| Separate optional consent for screenshots/photos, recording and attributable quotations | ____; no recording by default |
| Withdrawal/deletion information given / moderator and observer codes | ____ |
| Same room, style, budget, must-haves and buyability checklist for both methods | ____ |
| Counterbalanced order: RoomCraft first or usual approach first / usual tools | ____ |

Explain that no purchase is made and participation is voluntary. Agree the brief and buyability
checklist: actual product/configuration links, availability, complete delivered price, required/owned
items, verified fit and participant acceptance. A fixture layout cannot meet this endpoint.

1. Measure/intake the real room and confirm the brief. Provide the same measured facts to both
   conditions; record intake time separately and state whether it is included in the task clock.
2. Start each condition's timer when its planning task begins. Use the participant's normal
   browsing/planning tools for the usual condition. Apply the same declared time cap and help
   policy; log every intervention, interruption, error and abandonment.
3. Record candidate-ready time when the participant says the plan is ready, then check the
   agreed buyability evidence. Preserve candidates that fail that review as non-completions;
   do not turn their elapsed time into a successful completion or backdate later corrections.
4. In RoomCraft, perform two meaningful chat edits, including a preservation request. Record
   actual commands, intended changes and outcomes. Missing chat functionality is a recorded
   limitation, not a successful simulated task. Complete the blind comparison and ratings.
5. Immediately after RoomCraft use, collect SUS independently. Finish with “What stopped you?”,
   “What would you change?” and whether the final plan is one they would buy, with reasons.

| Condition | Start / ready / stop times | Elapsed s / interruptions | Completed buyable plan? | Failed/missing requirement or cap reason | Plan/evidence references |
| --- | --- | --- | --- | --- | --- |
| RoomCraft | ____ | ____ | yes / no / not established | ____ | ____ |
| Usual approach | ____ | ____ | yes / no / not established | ____ | ____ |

| Edit 1 command / outcome | Edit 2 command / outcome | RoomCraft style 1–5 | Layout 1–5 | Would buy? / reason | Feedback |
| --- | --- | --- | --- | --- | --- |
| ____ | ____ | ____ | ____ | ____ | ____ |

Report completions for **all** attempts. Compare time only for paired completed buyable outcomes:
show paired n, medians and each participant's RoomCraft-minus-usual difference. Also show failed,
capped and interrupted sessions and condition order; a timeout is not zero. Note learning effects
and small convenience-sample limitations.

### SUS response sheet

Use the standard ten items unchanged (Brooke, 1996, “SUS: A quick and dirty usability scale”).
Scale: **1 strongly disagree, 2 disagree, 3 neither agree nor disagree, 4 agree, 5 strongly agree**.
Here “system” means the RoomCraft application actually tested. Do not answer for participants.

| # | Statement | Response 1–5, or blank |
| --- | --- | --- |
| 1 | I think that I would like to use this system frequently. | ____ |
| 2 | I found the system unnecessarily complex. | ____ |
| 3 | I thought the system was easy to use. | ____ |
| 4 | I think that I would need the support of a technical person to be able to use this system. | ____ |
| 5 | I found the various functions in this system were well integrated. | ____ |
| 6 | I thought there was too much inconsistency in this system. | ____ |
| 7 | I would imagine that most people would learn to use this system very quickly. | ____ |
| 8 | I found the system very cumbersome to use. | ____ |
| 9 | I felt very confident using the system. | ____ |
| 10 | I needed to learn a lot of things before I could get going with this system. | ____ |

For a complete response, sum (answer − 1) for odd items and (5 − answer) for even items;
multiply the sum by 2.5. SUS is a **0–100 score, not a percentage**. With any missing/out-of-range
answer, retain the raw form and leave SUS unscored; do not impute. Report mean SUS and the
complete-response n alongside all eligible consenting participants and missing forms. Fewer
than five eligible users or insufficient completed evidence leaves the proposal target unmet
or unestablished, regardless of a high mean among a smaller subset.

## Evidence handoff

The private study index links protocol/allocation versions, originals, consent references,
failures/exclusions and code/model/catalogue versions. Transcribe observations using the
[offline scoring contract](human-scores.md); [human_scores.py](human_scores.py) validates that
format and computes conditional summaries. Keep its input and output private. Register the full
case/participant lists before results; retain registration evidence separately. A “cannot rate”
edit has no boolean verdict; an unanswered SUS item is `null`. Preserve reasons in the raw sheet.

The format currently supports one timed comparison and one blind pair per participant. Record
pilots as `development_pilot` and team members as `team_pilot`; changing labels cannot turn a
pilot into final evidence. A blind evidence digest points to the retained preparation record,
including allocation, originals and both current verification reports. Arithmetic does not
certify consent, rater independence, physical measurements, buyability or validity references.

Reconcile **planned → attempted → valid/scorable → included** counts before reporting. Missing
denominators mean “not established”, not 0%/100%. Nothing here authorises outreach, publication or
frozen-data access. This working kit is not the three-page graded UAT report; it has not been
rendered or checked against that limit.

**GenAI acknowledgement:** Codex, operated for Nam Tran (exact model ID unknown), drafted this
collection protocol from the repository requirements. No participants were contacted or study
records examined. Human method review is pending. Project-level AI usage is tracked in the
[AI usage log](../docs/ai-usage.md).
