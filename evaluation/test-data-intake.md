# Human test-data intake — what Nam needs from the team

The agent has prepared 30 synthetic rooms and their three-budget engine inputs. The proposal
also needs **ten real tape-measured rooms, 40 human-written wishes and 40 edit instructions**.
Nam coordinates collection; somebody else authors/supplies the 40 edits. No actual human
inputs have been supplied. Authors, collectors, reviewers and delivery dates need recording.

This handoff adds no new application schema or UI. Reuse Room/Plan/VerificationContext and
the existing freeze/language contracts. The fuller human measurement/UAT protocol is on the
dependent evaluation PR; software validation cannot certify a person's measurement or rating.

## Ten rooms

Give each distinct room a neutral ID, real_room_01 through real_room_10. Before seeing solver
results, nominate five of those IDs for the later physical tape-layout checks. Record consent,
identity/contact mapping and identifiable photographs in separate restricted human custody,
never in Git or provider prompts. The evaluation files contain anonymous IDs only.

For each room, deliver these three files under the private inventory:

| File | Required content |
| --- | --- |
| rooms/real_room_01/input.json | An object with room, validated by the shared Room schema: schema_version, ID/revision, ceiling height, clockwise measured outline starting at bounding-box origin, openings, obstacles/slopes and owned items. No UI pixels. |
| rooms/real_room_01/provenance.json | measurement_method=tape; collection date; instrument/resolution; opaque raw-sheet/sketch references; original readings and repeat discrepancies; recorded conversions; anonymous collector/reviewer codes; transcription review status and unresolved values. Keep consent signatures/identity keys elsewhere. |
| rooms/real_room_01/expected.json | The existing engine-room-expectations-1 contract: exactly three initial Plan/VerificationContext requests at 25000/50000/90000 cents. Trusted catalogue facts/policy, requirements/access and original pins; no solved placements/verification. Expected feasibility remains unknown unless independently justified and human-reviewed. The agent constructs this from supplied inputs, not imagined measurements. |

Measure every wall/corner and cross-check diagonals; each door's wall/offset/width/hinge/swing;
window offset/width/sill; radiator/built-in dimensions; full and knee-wall heights and slope
distance; owned pieces' assembled dimensions, true front, operating travel, position/rotation
and permission to move. Record narrow routes and wall-fixing restrictions. Flag unsupported
curves/dormers or missing values instead of making the room rectangular or guessing motion.
A second person checks JSON transcription against the raw readings. Tape-measured rooms are
required; property-listing plans may aid a sketch but cannot replace those measurements.

## Forty wishes and forty supplied edits

Use wish_001…wish_040 and edit_001…edit_040. Authors write natural requests themselves; do
not substitute AI-authored drafts or turn this document's examples into the claimed human set.
Keep authorship/source-group/date and human expectation review recorded privately. Originals,
paraphrases and derivatives stay in one partition; dev examples never enter held-out.

| File | Wish / edit intake |
| --- | --- |
| input.json | text plus the existing CaseInput/SemanticContext projection: budget_cents, item IDs/categories/sources/roles/pins and opening IDs. For each edit, also retain its resettable exact Room, initial Plan and trusted VerificationContext as private execution context, with referent IDs that agree. A projection alone cannot exercise Furnish or K3. |
| expected.json | language-expectations-1: expected WishAnswer or EditAnswer, label_notes and label_review=pending/reviewed. Preserve the author's original intent, clarify permitted ambiguity and record expected observable change/protected invariants for edits. These evaluation projections are provisional; B must confirm its WishProfile/EditCommand adapter before freezing. |
| provenance.json | human authorship assertion, anonymous author/source-group/date, original input/context references, reviewer status and disagreements. Authorship/review assertions require actual people; parsing does not authenticate them. |

Spread wishes across room uses, style/material/colour requests, priorities/dislikes, owned
pieces and meaningful ambiguity. Spread edits across swap, pin/unpin, add, remove, preferences
and restyling; include preservation of must-haves/owned/pinned pieces and any required user
confirmation. Do not count 40 trivial paraphrases or use a model-generated adversarial pack
as the 40 meaningful edits. Multi-operation order and expected clarification must be explicit;
where the current evaluator supports only one operation, retain the raw intent and flag the
adapter gap rather than flattening it silently.

Two teammates later independently rate execution of the same 40 recorded edit runs for K3.
Approving intent labels now does not count as rating execution. UAT with at least five eligible
users, physical checks of five rooms and blind style comparison are later human evidence.

## What the agent can do once inputs arrive

The agent can preserve originals; validate shared schemas, IDs, partitions, three budgets and
trusted contexts; reject missing/contradictory data; build private inventory entries; and
report precise gaps. It can validate authored labels' format and assist a reviewed B adapter.
It cannot certify human authorship, manufacture measurements or approve participants/ratings.
Full ROO-22 stays incomplete until actual reviewed inputs and private custody are ready and
the team agrees to seal. After a seal, stop reading/running/checksumming held-out data until
the team explicitly requests final evaluation.

**GenAI acknowledgement:** Codex (gpt-6.1-sol), operated by Nam Tran, prepared this collection
handoff. All human inputs, measurement/expectation reviews and study results remain pending.
