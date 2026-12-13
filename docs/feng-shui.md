# Optional feng shui mode: research and implementation boundary

**28 November 2026.** Nam requested this optional feature and research while A proceeds
independently of B. Proposal §6 already describes an opt-in mode with weighted soft
preferences and code-generated rule results. Nam has prioritized that optional feature now.
Research, the three-rule engine profile, local demo integration and development comparison
are implemented and tested. Review owners are
Nam/Luis (A) and Ishani (B). This is an engineering research note, not a professional
consultation, human review or evidence that the graded MVP is complete.

## Recommendation

Start with a named, versioned **spatial preference** mode that is off by default. Prefer
solid support behind a confirmed bed headboard, avoid headboard/window overlap and avoid
direct alignment with doors. These particular relations need no compass bearing.
Code chooses placements, enforces fit/access/roof/budget and reports each rule as satisfied,
unsatisfied or not assessed for the final verified plan. No preference is a new safety rule.

Do not describe this limited set as all of classical Form School or as universal feng shui.
Traditions differ, and even historical Form practice can incorporate directions. Do not
combine an entrance-aligned Bagua with compass sectors without declaring the chosen method.
Health, fortune, wealth and happiness are not outputs or guarantees of this mode.

## Sources and what they establish

Sources were inspected on 28 November by a delegated research agent. The distinction between
full text and abstract-only access is retained. Several practical articles come from the same
BTB practitioner; they are an internally described approach, not independent cross-school consensus.

| Source | Evidence used and limits |
| --- | --- |
| [Baratta & Magli (2021), The Role of Astronomy and Feng Shui in the Planning of Ming Beijing, Nexus Network Journal](https://link.springer.com/article/10.1007/s00004-021-00555-y) | Open-access full text. Historical landscape/Form and compass/luopan practices, including overlap and north/south siting. Establishes history and concepts, not health or prosperity effects. |
| [Huang & Seeumpornroj (2024), Comparative Analysis of Form and Compass Schools in Feng Shui Architecture, Nakhara](https://ph01.tci-thaijo.org/index.php/nakhara/article/view/258799) | Public abstract/reference page only; PDF was not read. Distinguishes approaches and their architectural application. Not used as detailed evidence for a numerical placement rule. |
| [Han (2023), An empirical study of consistency in the judgments of Feng Shui scholars and practitioners regarding taboos for residential space, Heliyon](https://pmc.ncbi.nlm.nih.gov/articles/PMC10119760/) | Full text. Studies judgments concerning 108 taboos, including bed support, door alignment and beams. Good internal consistency but unsatisfactory test–retest reliability. The paper calls links to luck inconclusive; agreement is not causal validation. |
| [Anjie Cho (2021), The Best Feng Shui Bed Position](https://www.anjiecho.com/holistic-spaces-blog/best-feng-shui-bed-position) | Practitioner guidance: see the door without direct alignment, avoid feet pointing directly out, prefer a solid supporting wall and avoid headboard/window placement. Allows compromises in constrained rooms. |
| [Anjie Cho (2017), Bed Direction and Entry Mirrors](https://www.anjiecho.com/holistic-spaces-blog/2017/12/qa-sunday-bed-direction-entry-mirrors) | Explicitly BTB. Seeing the entrance from the occupant's position differs from pointing a furniture rectangle's canonical front at it. Diagonal placement is distinct from direct alignment. |
| [Linda Bischoff / International Feng Shui Guild, Harmonizing Feng Shui and Ergonomics in the Workplace and Home Office](https://www.ifsguild.org/harmonizing-feng-shui-and-ergonomics-in-the-workplace-and-home-office/) | Practitioner desk-command guidance: entrance visibility, support behind the seated occupant, avoid the doorway directly behind/in line. Not a substitute for ergonomic standards or measured chair space. |
| [International Feng Shui Guild, The Feng Shui Bagua](https://www.ifsguild.org/the-feng-shui-bagua/) | Distinguishes entrance-aligned Western Bagua and compass Bagua. Compass application may include inhabitants and building age. A plan's back-left corner must not silently be equated with geographic southeast. |
| [Anjie Cho (2019), Schools of Feng Shui](https://www.anjiecho.com/holistic-spaces-blog/2019/8/q-a-sunday-schools-feng-shui) | Describes school differences and her BTB orientation. Supports explicitly selecting an approach rather than combining conflicting advice. |
| [Anjie Cho (2017), Feng Shui for Dorm Rooms (And Other Tiny Spaces)](https://www.anjiecho.com/holistic-spaces-blog/2017/7/qa-sunday-feng-shui-for-dorm-rooms-and-other-tiny-spaces) | Directly relevant to student rooms: studying and sleeping may share one small room. Prefer better bed/desk positioning without requiring separate rooms. |
| [The Feng Shui Society, What Is Feng Shui](https://www.fengshuisociety.org.uk/what-is-feng-shui/) | Professional-body overview explicitly says feng shui cannot guarantee wealth, health or happiness. Supports restrained feature descriptions. |

## What must be measured or confirmed

Current furniture snapshots supply dimensions and a canonical front, not a bed category,
headboard edge, seated use point or human gaze direction. An item ID or a 90 × 200 cm
rectangle is not evidence of any of those facts. The first implementation needs an explicit
bed target and confirmed local headboard side. Confirmation must bind to the exact selected
product/owned item and its current source identity; a substitute or changed catalogue
orientation cannot inherit it. Missing or changed facts yield **not assessed**.

| Principle | Supported geometric interpretation | Boundary |
| --- | --- | --- |
| Headboard supported by solid wall | Evaluate the confirmed headboard edge relative to a wall span covering the whole edge, excluding door/window spans. | Generic nearest-wall distance is insufficient. This cultural preference grants no permission to anchor furniture or drill. |
| Avoid headboard under a window | Check the headboard's relation and overlap with the window's wall projection. | A low bed may pass the hard sill-height check and still fail this preference. Generic distance from window centre is not the same rule. |
| Avoid feet directly aligned with entrance | Use a documented foot-facing/door-width geometric approximation. | Sources do not supply a universal centimetre tolerance or angle. Application choices must be declared, soft and tested. |
| See entrance from bed or desk | Needs confirmed occupant use point/gaze and consideration of intervening walls/furniture. | Existing furniture-front cone scoring is not visibility. A floor-plane ray alone cannot establish eye-height visibility. Defer this claim until its facts and tested approximation exist. |
| Space at both bed sides / balanced arrangement | Needs bed role, intended accessible sides and occupancy. | Do not impose double-bed advice on every single dorm bed or override the actual access policy. |
| Avoid overhead beams or mirror reflections | Needs beam height/extent or reflective surface/orientation and occupant geometry. | A floor obstacle is not an overhead beam. Neither fact is inferred from the current schema or images. |
| Compass-based auspicious orientation | Needs a named method and measured bearing; some methods also need person/building/time inputs. | Deferred. Do not infer top-of-drawing north or collect birth/building details without a concrete selected method. |

## Compass directions (Himmelsrichtung)

For the first relational rules, the UI can truthfully say **north direction is not required**.
If a later compass preference is selected, define one bearing tied to the drawing, together
with magnetic versus true north, measurement source and uncertainty. Indoor compass readings
should not be treated as exact without checking their measurement conditions.

A possible future convention is the bearing toward the top of the drawing. With current
four-facing rotation, the canonical furniture front would have bearing:

    (room_top_bearing_deg + 180 + rotation) mod 360

The confirmed local headboard/gaze-side offset is applied separately. This is a proposed
coordinate conversion, not an implemented compass field or an auspicious-direction rule.
Furniture remains axis-aligned; a compass input does not authorize arbitrary-angle placement.

## Acceptance and reporting

- Mode off preserves the existing behaviour and schema compatibility where optional fields
  are absent. No new model tool or prompt determines hard geometry or money.
- Keep-free zones, doors, window access, operation/installation clearance, roofs, walking
  access, protected items and budget retain their existing enforcement. Every shown plan
  still needs a current independent report for the exact hard inputs.
- Show rule statuses and code-derived reasons/measurements for the actual final plan.
  Missing confirmations, stale identities and removed targets never count as satisfied.
  Fit verification and the cultural-preference report must be visibly distinct.
- The engine's grid feasibility fallback drops the preference objective. Report that fact
  when it occurs and evaluate the returned layout; enabling the mode cannot promise that
  every rule improved or was satisfied.
- Compare on/off with identical rooms, products, pins, budgets, limits and input identities.
  Record fit outcomes and applicable/missing rule counts separately. Report worse outcomes
  and unknowns; do not claim the proposal's no-loss K1/K2 condition from a few unit tests.
- Cover all four rotations, concave rooms, doorway/window edges, constrained rooms, pins,
  missing orientation, changed product/source identity and drag invalidation. No held-out
  run is authorized by this feature request. Human preference remains a separate evaluation.

## Implemented spatial-bedroom-v1 contract

The off-by-default `VerificationContext.feng_shui` identifies explicit bed targets. Each
target carries an item ID, exactly one product/owned identity, a confirmed local headboard
side and a confirmation flag. Product confirmation binds to the original catalogue snapshot;
owned-item confirmation binds to the original room revision. Missing/mismatched confirmation
is not carried to a substitute or scored as success. No role is inferred from names or sizes.

The solver adds three reified soft penalties to the existing weighted objective:

| Rule ID | Actual definition | Weight |
| --- | --- | --- |
| `solid_headboard_support` | The whole confirmed headboard edge projects inside a parallel wall span, with a 0–5 cm inclusive gap, and no positive overlap with any door/window span. | 3 |
| `avoid_headboard_window` | No window positively overlaps the headboard projection on a parallel wall within that same 0–5 cm gap. Sill height does not override this cultural preference. | 2 |
| `avoid_foot_door_alignment` | No door positively intersects the full foot-width forward strip on a parallel wall ahead of the bed's foot edge. | 1 |

Each failed rule contributes its weight multiplied by 200 to the existing doubled-centimetre
objective. These weights, the scaling and the 5 cm gap are explicit application policy, not
universal traditional constants. Touching projection endpoints have zero overlap. Door
alignment checks **every door**, not only the selected walking entrance; it ignores occlusion
and side/perpendicular doors. It is not a visibility test. A nearby wall report is not proof
of structural attachment or support. The named report rules retain their measured facts.

`SolveResult.feng_shui` is separate from its mandatory hard verification report. The scorer
`score_feng_shui(room, plan, context, report)` requires a current successful hard report and
binds the result to its input/context hashes. Accepted drags are rescored; changed confirmations
invalidate prior reports. Missing/dropped/stale targets retain three `not_assessed` results.
An empty target list explicitly says no rules were assessed. The report identifies whether
the final plan came from the soft objective, the grid fallback without that objective, or
a recheck. A failed grid trial followed by unrestricted success is distinguished from a
successful grid result.

Source ID `cho-bed-position-2021` refers to the bed-position article above.
`roomcraft-spatial-bedroom-v1` identifies these application definitions and their limits.
The report's unsupported areas include occupant/desk visibility, compass methods, mirrors,
beams, balance and health/luck outcomes. This first mode is a subset of the optional proposal
feature; it does not implement its LLM explanation/chat integration or all feng shui traditions.

Initial engine validation passed 426 solver/schema tests, including 59 new cases for rotated
and reflected rooms, exact gaps/projection edges, concave walls, missing/stale identities,
pins, budgets/access, accepted/rejected moves, mode-off compatibility, objective/report
agreement and actual fallback provenance. JSON Schema and TypeScript were regenerated from
Pydantic. Full integration and measured development comparison results follow separately;
no physical, human-rating, held-out or compass-school correctness is claimed.

## Measured development comparison and local demo

Run `uv run python -m evaluation.feng_shui` to compare the modes on the 20 existing dev rooms
at three budgets. This runner has no arbitrary/frozen input path. It uses the explicitly
synthetic test bed with an authored headboard side, not inferred retailer facts. The two
arms have identical room, selection, pins, budget, policy, normal preferences and limits;
only the optional profile differs. Run order alternates. Standard layouts are rechecked
and scored unchanged under the same profile; raw original outputs are retained first.

Actual run: `artifacts/evaluation/feng-shui-dev-20261128T204216039001Z`, 60 pairs,
3-second/40-candidate limit per arm, with before/after code and input hashes unchanged.

| Measurement | Standard | Enabled |
| --- | --- | --- |
| Verified requests | 58/60 | 58/60 |
| Released plans passing independent recheck | 58/58 | 58/58 |
| Solid headboard support, among assessed plans | 31/58 | 42/58 |
| Window preference, among assessed plans | 55/58 | 58/58 |
| Door alignment, among assessed plans | 56/58 | 56/58 |

Both modes retain the same two radiator search limits at EUR 500/900 and two missing
assessments per rule. Of 58 fully comparable pairs, weighted penalties improved in 16,
tied in 38 and worsened in 4. Mean penalty fell from 1.534 to 0.862. All four regressions
came from grid fallback; 23/58 enabled layouts used that fallback. These are development
observations, not a general no-loss K1/K2 result. Missing reports/rules stay in denominators;
conditional penalty means are explicitly labelled and exclude incomplete pairs.

The separate `RoomCraft-engineering-demo` repository exposes the mode at
http://127.0.0.1:8765 under “Feng shui: spatial preferences”. It defaults off, with an unknown
headboard and unchecked confirmation. A marker shows the confirmed headboard. The adapter
rejects stale displayed-profile identities, clears confirmation when the side changes and
recomputes cultural scores after accepted moves/pins. Met/unmet/not-assessed statuses are
separate from fit verification. No paid models or real B application are involved.

Final combined checks: **943 Python tests** including all 18 real PostgreSQL tests, 59 new
engine/schema spatial tests and 20 comparison-harness tests; Ruff, formatting, JSON/schema
freshness, generated TypeScript compilation and product web build/lint/two tests passed.
The demo passed **31 API tests** and **29 Chrome assertions** (17 existing, 12 spatial),
desktop and 390 px mobile inspection, and clean normal-flow console/network checks. Root
also manually enabled and confirmed the mode through Chrome and observed a current verified
layout with three met rules. Demo commit `0fd6f09`; its ignored artifacts contain evidence.
Human UAT, physical confirmation and real catalogue integration remain pending.

### Directional-clearance regression, checker 0.7.0

The subsequent paired development run is
artifacts/evaluation/feng-shui-dev-20261128T211819421531Z. It retains all 60 pairs under the
tightened door/window operating-space rules: standard released 58/60, enabled 60/60; every
released plan independently passed. Enabled alone solved the two gen003715 radiator cases.
Among 58 comparable pairs, enabled penalties improved in 22, tied in 30 and worsened in six.
Mean penalty conditional on those pairs was 1.983 standard and 1.034 enabled. All six worse
layouts used the grid fallback that clears soft objectives; 23/60 enabled results used it.
The six cases and raw failures are retained. These are one development observation, not a
general no-loss or superiority claim. No held-out inputs or model calls were used.

The benchmark profile still has zero side/rear furniture allowances. Dedicated violation,
boundary and rotation tests exercise the new directional geometry; this paired run does not
substitute for those tests or physical validation. The new local demo commit f8956ff passed
35 actual-engine API tests, 46 Chrome assertions, real accepted/rejected pointer drags and
true 390 px mobile inspection. Hiding use-space hatching leaves verification enforced.

### Standing-height policy regression, 29 November

`artifacts/evaluation/feng-shui-dev-20261129T143903123192Z` retains all 60 pairs with the new
explicit 200 cm standing-height policy. Standard released 49/60 plans, enabled 51/60; every
released plan independently passed. Nine room/budget requests have intrinsically low entrances
under this rule and fail in both modes; enabled again resolves the two standard radiator
search limits. Among 49 comparable pairs, enabled penalty improved in 19, tied in 28 and
worsened in two. Eleven pairs are incomparable and remain in the record. Median engine times
were 0.0453 s standard and 0.0537 s enabled; timings are local observations, not K6 evidence.
Code and inputs stayed unchanged during the run. No model calls or held-out reads occurred.
This changed-policy dev result does not establish universal preference improvement or usability.

## Role-aware spatial-room-v2, 30 November 2026

Nam expanded this optional feature to all applicable floor furniture. V2 has a separate
typed configuration/report; v1 defaults, serialized input, rule enum and evaluation runner
remain unchanged. This section expands v2's scope without changing historical measurements.
Boundary owners: Nam/Luis (A), Ishani (B); human and physical validation remain pending.

### Additional source review

These practitioner/editorial pages were read in Chrome on 30 November. They do not provide
causal evidence or the coded numerical thresholds. Their health, energy and fortune claims
are not outputs of this implementation.

| Source ID | Inspected evidence and limits |
| --- | --- |
| `ifsg-office-command-2025` | [Bischoff / IFSG, Harmonizing Feng Shui and Ergonomics](https://www.ifsguild.org/harmonizing-feng-shui-and-ergonomics-in-the-workplace-and-home-office/), full text. Desk orientation, entrance alignment, support, clutter and lighting. Page references the May 2025 summit; the ID is not a publication-date claim. |
| `cho-living-room-2019` | [Cho, Feng Shui Must-Haves for Your Living Room](https://www.anjiecho.com/holistic-spaces-blog/2019/10/feng-shui-must-haves), 2 October 2019 excerpt read on the author's archive. Seating facing others, fewer backs to doors and useful chair/table groupings. Exact gaps and relationship tests are RoomCraft interpretations. |
| `gh-living-room-2025` | [Garrity & Valeris, How to Feng Shui Your Living Room](https://www.goodhousekeeping.com/home/decorating-ideas/g69687131/feng-shui-living-room-tips-balance/), full text, dated 10 December 2025; the older author link redirected here. Entrance-facing seating, circulation, lighting and constrained-layout alternatives. Extending nearby full-edge support to a sofa back is this profile's design choice. |
| `cho-misconceptions-2021` | [Cho, 3 Common Feng Shui Misconceptions](https://www.anjiecho.com/holistic-spaces-blog/common-feng-shui-misconceptions), full text read on the author's mirrors archive, dated 22 December 2021. Explicit BTB disagreement with universal bedroom-mirror bans; v2 imposes no such taboo. |
| `cho-bed-position-2021` | The existing [bed-position source](https://www.anjiecho.com/holistic-spaces-blog/best-feng-shui-bed-position) was reread in full; its original limits remain. |

### Contract and rules

`FengShuiRoomConfig` has explicit profile `spatial-room-v2`, targets, relationships and
policy. Targets bind confirmed roles to item/product/catalogue or owned-item/room identities.
Roles may be prefilled from validated category metadata; orientation and intended pairings
need confirmation. No names, dimensions, images or nearest neighbours infer those facts.
Changed sources, removed targets and missing confirmations remain **not assessed**.

Every actual furniture footprint receives the geometry-only Clear entrance rule. Missing
roles additionally get an unassessed confirmation row. Bed/sofa support_side identifies
the physical headboard/back; seat facing_side identifies use direction; desk use_side is
the edge where the user sits. Local front/left/back/right rotate with the furniture.
Task chairs do not get the close-wall support rule, preserving their required rear pullback.

| Public rule | Actual geometric interpretation | Weight |
| --- | --- | --- |
| Clear entrance | All footprints avoid the entrance's true wall-aligned width × max(entry depth, hard walkway width) inward rectangle. Local openness proxy, not another global route check. | 1 |
| Headboard / Sofa back support | Both endpoints of the full confirmed edge lie within the support band behind the same finite wall, within its tangent bounds and without door/window projection overlap. Wall must face that edge. | 3 / 1 |
| Headboard away from windows | No positive-length part of the confirmed headboard edge simultaneously overlaps a window's wall projection and lies within the inclusive support band. Point contact alone does not count; sill height does not override this preference. | 2 |
| Entrance in front or beside you | Entrance centre lies in the reference point's closed forward half-plane. Bed/seat reference is its footprint centre. Desk reference is its confirmed use-edge midpoint plus the outward policy offset, facing the desk. | 2 |
| Feet / Desk away from the door line | No door intersects the forward furniture-width strip. Bed strip starts at its foot edge; desk strip starts at its use reference. Positive transverse overlap is required; a parallel door exactly on the front plane counts. | 2 |
| Chair at its desk | Explicit chair/stool → desk pair, facing the desk from its use side with positive transverse overlap and a 0–maximum edge gap. | 2 |
| Seating faces together | Explicit seat pair: each centre strictly inside the other's forward half-plane; nearest-edge Manhattan gap within the maximum. Parallel side-by-side seats do not count. | 1 |
| Coffee table near seating | Explicit coffee table → seat pair, in front with positive transverse overlap and inclusive provisional 40–60 cm gap. | 1 |
| Side table beside its furniture | Explicit side table/open-storage table → bed/seat pair, on either relative side with positive transverse overlap and inclusive 0–40 cm gap. | 1 |

The coffee-table preference does **not** require a 60 cm gap across the whole seating front.
Nam selected a reachable 60 cm approach on one chosen table side. The independent hard
checker still enforces every required side. Another approach or partial overlap can allow
a 40–60 cm table gap; failed hard access always blocks release. Desk/chair footprints remain
disjoint: this relation does not model tucking a chair under a desk.

Storage contents/clutter, mirror reflections and lighting quality have descriptive unassessed
rows; floor rectangles cannot establish those facts. They never increase satisfied counts.
Lamps participate in the entry preference. No sockets, cords, illumination, mounted objects,
compass/Bagua, overhead beams, health or luck rules are inferred.

### Policy, exactness and integration

`FengShuiRoomPolicy` contains bounded whole-cm thresholds and is included in reports/hashes.
Defaults: wall support 5 cm; desk-use offset 30 cm; entrance depth 100 cm; desk-chair maximum
gap 80 cm; conversation maximum Manhattan edge gap 250 cm; coffee-table 40–60 cm; side-table
maximum gap 40 cm. These and the listed weights/objective scale 200 are **provisional
RoomCraft assumptions**, not sourced traditional or ergonomic standards. Physical/UAT review
is pending. Any changed policy invalidates earlier verification context identity.

V2 supports triangles, trapezoids and concave diagonal rooms. It uses exact integer
projections and square-root floor/ceiling bounds for physical wall/opening lengths.
Enclosing boxes do not replace reservations. Both endpoints must pass the support band;
a near diagonal corner alone does not qualify. Furniture stays axis-aligned. Entrance
direction and doorway strips are **2D proxies, not measured visibility**: eye height,
occlusion and reflected views are unknown. Near-wall support grants no anchoring permission
and does not certify wall strength.

The soft geometry interpreter shares rule definitions between reified CP-SAT objective
terms and final score measurements. It is deliberately shared within this preference
feature; it is **not the independent K1 checker**, which imports none of these predicates.
Rule satisfaction is never a hard requirement. Missing semantics adds no objective cost
or success. Scoring requires complete, passed, current independent verification. Stale
policies, pins and identities cannot reuse it. Grid fallback reports when it cleared the
objective; the final plan is still rescored.

`FengShuiRoomReport` retains common hashes, mode, counts and weighted penalty, with a policy
snapshot and public titles, reasons, source IDs and typed facts. Pair gap measurements are
exact cardinal/Manhattan distances; no unsupported visibility, angle or penetration value
is invented. V1's rule enum stays v1-only, keeping its old evaluation denominators intact.
JSON/TypeScript export and demo integration are handled by the parent integration task.

### Parked diagonal-window correction, 4 December 2026

[PR #22's review fixture](https://github.com/SomethingGenAI/RoomCraft/pull/22#discussion_r4797685394)
exposed a false satisfied window preference: for wall `(0,0) → (300,30)`, window
offset 125 cm / width 40 cm, and headboard `(100,17) → (150,17)`, part of the
headboard is within 5 cm of the window even though its full edge is not near the wall.
The corrected window test clips the edge against both the window projection and
the inclusive near-wall band, then requires positive-length simultaneous overlap.
Whole-edge wall support remains a separate rule.

The correction uses the existing doubled integer-centimetre coordinates and exact
signed square-root thresholds; it does not sample the edge or add a floating-point
tolerance. Authored regression cases cover all four facing directions, an overlap
only at the far end, the 5/6 cm boundary, projection-only point contact, and a diagonal
window that only touches the near-wall band. Each case independently passes hard
verification and compares the pinned CP-SAT objective with the final soft score.

This is a defect fix on a parked optional branch, outside the current application
and critical merge path. It adds no rule, schema, UI, provider call or KPI measurement.
Earlier development measurements above are historical and were not rerun or replaced;
human and physical validation remain pending.
