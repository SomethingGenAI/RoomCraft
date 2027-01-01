# Decisions

## 26 December 2026 — Studio finish drawings, pending team review

An ash LISABO with a two-colour seat appeared black in the room. One colour word had
overridden every material. Studio now shares top views by furniture type and maps
colours to the visible parts of the chosen article. The exact photo remains the colour
reference. Bedding and surface textures are illustrative. No model or image download
is needed to draw the plan.

Neon keeps the versioned product and media records. [Intake](catalogue-operator.md#check-new-finishes-in-studio)
can add a two-colour correction tied to one product ID and photo hash. The existing
bundles remain readable without changes. This affects neither dimensions and prices
nor the solver, ranking, photo permissions or release checks. Proposed shared schema
owners are Nam (Group A) and Ishani (Group B), with Dennis for drawing review.

## 26 December 2026 — Studio review, pending team agreement

[Luis's review of #105](https://github.com/SomethingGenAI/RoomCraft/pull/105#pullrequestreview-6511385523)
showed that the pilot had lost useful ways to edit the drawing. Keep one room visible
through setup, furnishing and review. Restore direct editing and keep the original
flow at `/` for comparison. The changes below are in the pilot at `/?studio`.

- **Measure in place.** Drag pieces onto the drawing or add them by button. Change
  wall lengths, openings and owned furniture directly. Catalogue sizes stay fixed
  because changing a drawing cannot change the product sold. The pilot adapts
  Dennis's drawing and 30 m controls (#101, #100), Ishani's slopes and style colours
  (#41, #90) and Thanh's warnings for reserved space (#65).
- **Read the drawing.** Shading shows space needed for a radiator, a tall item near
  a window or an opening part of a product. The blue edge gives the selected side
  and its nearest measured gap. Choosing an access side alone reserves no floor area.
  The server checks the actual arrangement. On new rectangular layouts under the
  relaxed policy, code favours less crowded entrances and a lamp near the head of
  a single bed when there is no lounge seating. These preferences can yield to
  other needs. Walking routes remain unchecked under the policy below.
- **Keep edits specific.** The shared planner adapts Zishan's #68 and #78. Check the
  requested product change again after recovery. Reject a proven budget shortfall
  after intake and before starting product selection. Count pins and explicitly
  kept purchases once. Check a complete fixed layout directly when it already
  covers every request. An abandoned chat proposal can leave the exact previous
  checked plan visible. Changed inputs, expired prices, a failed check of the
  displayed layout or a redesign timeout require a fresh result before review.
  Proposed owners for this integration are Zishan and Ishani (editor and chat)
  and Nam (catalogue and solver).
- **Use photos as a reference.** People can compare a room photo with the drawing
  while editing it. Files stay in this tab until removed, reset or reloaded.
  Measurements still come from the user. Automatic photo alignment is deferred
  because it needs reliable scale and perspective. The original 3D view remains at `/`.
  [Proposal section 6](proposal.md#6-key-deliverables--kpis) excludes 3D this semester.

## 25 December 2026 — Studio pilot, pending team review

Nam requested a working alternative at `/?studio` for comparison. The normal entry
point stays at `/`. Both use the same classroom login, catalogue and planning API.
The approved proposal remains unchanged. The following differences matter for evaluation.

- **One editor.** The original cover and room drawing code stay in use. A high-resolution
  canvas draws the room. An SVG layer lets users move furniture with a pointer or
  keyboard. Catalogue drawings illustrate finishes and footprints. The product panel
  shows the real photo. Chat works without completing a sequence of tabs. Users confirm
  any new room size or budget read from chat. Must-haves start empty.
  A bed works like any other request. People furnishing a study or a sitting room
  can use the same flow.
- **Optional door.** A user may know the room size before measuring the entrance.
  Studio starts without a door. The shared request and checker now accept a room
  with no door when strict route checking is off. The checker receives an explicit
  null entrance in this case. It never assumes a door position. A plan covers only
  the openings drawn. Drawing a door restores swing checks for it and invalidates
  the previous result. Strict routes and entrance-based Feng Shui still require a
  real doorway. For several doors the API still requires an explicit entrance ID.
  Proposed schema owners are Nam (Group A) and Zishan (Group B).
- **Style and review.** Like and Pass advance to another family. Votes on a specific
  finish inform catalogue ranking. Asking for another suggestion skips the current
  option within that comparison. Only confirmation changes the room. The cost review
  and print view include the verified dimensions and positions of owned and new pieces.
- **Furniture budget.** Studio uses the existing Munich self-transport policy to check
  the furniture subtotal. This avoids ruling out an affordable room based on an
  uncertain freight charge. For each retailer with new items, the review separately
  shows one indicative German delivery-to-room rate. It uses [IKEA's non-member
  band](https://www.ikea.com/de/de/customer-service/services/delivery/) for its own
  subtotal and [JYSK's published minimum](https://jysk.de/customer-service-category/2784?question=ka0P9000000PjmjIAC).
  Prices checked on 25 December 2026. Delivery availability, local stock, promotions
  and the final checkout price remain unverified. The original flow keeps its policy.
- **Access and layout.** Strict route checking remains off in the app. A desk chair
  can sit near its desk without a person-sized gap between them. On new rectangular
  layouts, the solver prefers a wall behind the bed or storage and a local standing
  space on a usable side. In a desktop trial one end of a wardrobe was still close
  to the bed. The solver now also prefers 45 cm clear across the front of a wardrobe,
  cabinet or chest. It prefers 35 cm of room to pull back a paired desk chair and a
  side table near the head of a single unambiguous bed. A living room trial put
  the coffee table by the arm of a sofa facing the wall. The layout now favours
  a sofa facing into the room and a single coffee table centred 30–50 cm in front
  of it. Explicit requests still have priority. The solver gets
  the user's existing furniture categories separately from catalogue categories.
  Proposed owners for this internal interface are Nam (backend) and Zishan (UI).
  A bed can use either long side. A standing spot can be cut
  off from the door, and a tight room can still pass without one. This does **not**
  establish the proposal's route guarantee or implement a mandatory accessibility
  check. Shared solver changes also affect the existing app. Measure both under the
  same policy and keep strict-policy results separate.
- **Precise edits.** Simple wall moves try one piece while the rest stay in place.
  A cheaper bed suggestion requires the same listed sleeping dimensions. The user
  reviews the price and size before accepting. Price alone does not establish visual
  similarity. These edits use the manual verification endpoint instead of asking the
  model to select a whole room again. The server still checks the exact candidate.
  Redesign keeps the pins and stops rewarding the old positions of other pieces.
  The solver and independent checks still run. After an over-budget result, a retry
  may suggest a cheaper eligible product for one automatically filled required
  category with matching access sides. It must keep that requirement. This exception
  excludes beds, pins and user-selected products. Owned pieces remain protected.

No new model, tool, prompt version, data store or image provider is enabled. The
optional generated room impression is deferred pending provider access, cost bounds,
image permissions and a fidelity test. No KPI target or acceptance threshold changed.

## 25 December 2026 — Minimal door/window and Furnish integration

Nam subsequently requested a documentation-only draft for the deferred access work:
[PR #103](https://github.com/SomethingGenAI/RoomCraft/pull/103). It adds no replacement
implementation and does not clear Luis's changes-requested review on #86 automatically.

Nam approved merging PRs #79 and #86 with strict walkway enforcement disabled and the
optional AI layout review disabled by default. Keep #79's `require_walkway` switch and
existing checker available: omitted policies still require reachability. The app explicitly
sets it to false; fit, operating clearance, protected placements and budget remain mandatory.
This policy does not guarantee an entrance-to-furniture route. It is an explicit deviation
from proposal section 5, not implementation of Luis's requested replacement access check.
Evaluation must state its policy; earlier walkway-enabled results do not establish this
relaxed app's access performance. No new standing-zone or route algorithm is included.

Preserve current main's placement scoring, provider interfaces and UI. Resolve integration
defects before merging #86; keep its extra verified-layout review opt-in. Proposed boundary
owners are Thanh/Nam (solver/backend) and Dennis/Zishan (UI); fresh reviewer approval is
separate from Nam's authorization to integrate and merge.


## 25 December 2026 — Claude in the example configuration ([ROO-158](https://linear.app/roomcraft/issue/ROO-158))

Following the [team decision](https://github.com/SomethingGenAI/RoomCraft/pull/102#issuecomment-8067151725),
`.env.example` matches the production settings of `LLM_FAMILY=claude` and
`LLM_TIER=balanced`. Intake and planning use Sonnet. Existing installations
that omit `LLM_FAMILY` keep Gemini. Catalogue search still needs `GEMINI_API_KEY`
for embeddings. A fresh live comparison with Gemini remains outstanding.

## 25 December 2026 — Intake wording ([ROO-158](https://linear.app/roomcraft/issue/ROO-158))

Remove the budget and fit phrase filter introduced on 24 December. It discarded
valid refusals and questions such as “Have you changed your budget?” Keep the
digit and language checks. The development evaluation still flags unsupported
claims. Intake text cannot change the budget or verify a plan.

## 24 December 2026 — Bedrock configuration and intake review ([ROO-158](https://linear.app/roomcraft/issue/ROO-158))

Use `BEDROCK_REGION` (default `eu-central-1`) for model discovery, inference
and the price region filter. [Vercel supplies the function's region](https://vercel.com/docs/environment-variables/reserved-environment-variables)
in `AWS_REGION`, which may be outside the source regions for an EU profile.
Reject unregistered `eu.` and `global.` overrides at startup. Existing Gemini
aliases and known cross-family settings still work.

Retry ambiguous connection failures and Bedrock model errors without an
underlying status within the same deadline, retry count and spending cap.
When a model error supplies a status, use it to distinguish a temporary
failure from a rejection. Preserve the complete conversation when changing
models. All six [live synthetic handoffs](../eval/results/roo-158-2026-12-24/README.md#live-fallback-after-a-tool-call)
passed, including additional controls for signed reasoning.

Before each generation attempt, keep the configured model order and check the
remaining API allowance. If the first model's reservation no longer fits and
the other configured model's does, skip to that model without counting a failed
call or putting a healthy primary on cooldown. Log both model IDs and
`reason=insufficient_reserve`. Otherwise the existing ledger blocks unaffordable
calls. This applies to healthy requests and retries alike. The €0.50 default,
actual usage settlement and independent furniture budget checks stay unchanged.

Only an unrecognized single-word wish may inherit an earlier language.
Leave longer unrecognized turns alone. The budget text check preserves
direct refusals and budget-field instructions while still checking other
claims in the same reply. These checks apply to every provider.

## 24 December 2026 — Bedrock defaults ([ROO-158](https://linear.app/roomcraft/issue/ROO-158))

When an operator selects Claude without specifying a tier or model, use Sonnet
with Haiku as fallback for both tasks. Sonnet matched all 41 labelled intake
fields and verified seven of eight ordinary planning cases in the
[development comparison](../eval/results/roo-158-2026-12-24/README.md).
This costs more per token than Haiku. Explicit overrides still win. GPT keeps
Luna as its budget default. Use low effort on Bedrock unless explicitly
configured, matching the six profiles tested. Gemini's defaults are unchanged.
Switching the default family still requires the live comparison and team review.

## 24 December 2026 — intake reply language ([ROO-158](https://linear.app/roomcraft/issue/ROO-158))

Keep v2 for wish extraction. In the [language comparison](../eval/results/roo-158-2026-12-24/README.md#language-investigation-and-replay),
each candidate lost labelled fields on at least one model when used alone.
For a clear English/German reply mismatch, use v5 once for the text only if
the existing validation retry allowance and spend ledger permit it. The latest
recognizable wish determines the target. Keep the first validated profile and
check the new reply and question before display. Fall back to a localized
acknowledgement if correction fails and drop a mismatched question. The API
continues to report the extraction version. The request log records
`language_retry_v5` when correction is attempted. No provider or region change.

## 24 December 2026 — Bedrock review ([ROO-158](https://linear.app/roomcraft/issue/ROO-158))

The [dev comparison](../eval/results/roo-158-2026-12-24/README.md) found GPT tool histories
that exceeded 32,768 bytes. Keep the complete history and use 49,152 bytes by default for
GPT only. Explicit limits still win. Keep Gemini as the default family. The comparison
used scripted Gemini responses and provides no live head-to-head result.

GPT-5.6 reported automatic cache reads and writes separately from ordinary input.
On 24 December the AWS Price List API for `AmazonBedrockFoundationModels` in
`eu-central-1` returned global standard read/write prices of $0.02/$0.25 for Luna,
$0.20/$2.50 for Terra and $0.50/$6.25 for Sol per million tokens (30-minute writes).
Reserve at the write price and settle each counter at its own rate. Earlier GPT
smoke estimates omit cache charges and should not be used for cost comparisons.

Intake replaces common unsupported budget-change and fit statements in replies and
discards affected follow-up questions. This narrow text filter cannot identify every
paraphrase. The trusted budget and verification remain outside the model's control.

## 24 December 2026 — generation prices and fallbacks ([ROO-158](https://linear.app/roomcraft/issue/ROO-158))

All three families now use [one registry](../api/src/roomcraft_api/llm_tiers.json).
Final compatibility review restored the legacy rule. With `LLM_FAMILY` and
`LLM_FALLBACK_MODEL` both absent, Gemini has no fallback. Explicitly selecting
`LLM_FAMILY=gemini` opts into Flash-Lite. An empty `LLM_FALLBACK_MODEL` disables
fallback for every family. This avoids a second paid call on legacy timeouts.
Existing paired Gemini EUR overrides still take precedence for Gemini only.

The [Google price list](https://aistudio.google.com/docs/pricing) checked on 24 December
lists standard text input/output per million tokens at $0.75/$3.75 for Flash 3.8,
rising to $1.50/$7.50 on 1 January 2027, and $0.25/$1.50 for Flash-Lite 3.1.
The live estimate uses the UTC date and the configured USD-to-EUR rate. The offline
baseline retains its own dated pricing and expiry check.

## 24 December 2026 — switching text providers ([ROO-158](https://linear.app/roomcraft/issue/ROO-158))

After credentials and spending controls are set, changing `LLM_FAMILY` and restarting
the API switches generation. Claude and GPT use Bedrock tiers. Gemini uses its existing
Flash configuration regardless of saved Bedrock tiers. Development reports use the
selected registry tier. Gemini remains the default pending the dev comparison and team
review. Catalogue embeddings still use Google independently of text generation.

[Paired Converse checks](../eval/results/bedrock-temperature-2026-12-24.json) in
`eu-central-1` confirmed that all six configured Bedrock profiles rejected
`temperature=0.2` on structured JSON requests with low effort. All six succeeded
with only that field removed. Keep `accepts_temperature` false for these profiles.
The checks did not measure the model's internal sampling temperature.

## 23 December 2026 — GPT and Claude on Bedrock ([ROO-158](https://linear.app/roomcraft/issue/ROO-158))

Implemented on the feature branch. Gemini remains the default pending a full dev
comparison and team review. The [paid smoke runs](../eval/results/bedrock-smoke-2026-12-23/README.md)
covered one synthetic planning case and one intake case. GPT-5.6 uses global profiles
and Claude 5.5 uses EU profiles. Each family has three tiers. Nova remains deferred.

Bedrock rejected Haiku 4.5 because the account lacks Anthropic use-case details.
The budget fallbacks are now Sonnet for Haiku and Terra for Luna. Both cost more
than the corresponding primary. An Opus call exceeded the local €0.04 reservation
setting, although the test used a higher reserve. For each Bedrock model the shared
loop now reserves at least the estimated price of the configured maximum input
(one token per byte) and maximum output, subject to the same operation cap.

## 22 December 2026 — optional Bedrock text generation ([ROO-158](https://linear.app/roomcraft/issue/ROO-158))

Implemented on the feature branch. Team review and a default decision are pending.
Proposed interface owners remain Akshat Tandon (A) and Ishani Budhwar (B).

Gemini remains the default. Selecting the Claude family routes text generation through
Bedrock Converse using an explicit API key. The draft's `LLM_PROVIDER` variable does
not activate Bedrock. Intake and planning can use different tiers. The shared client
still owns retries, deadlines, cooldown and spend reservations. The answering model's
price settles each successful attempt. Unknown usage keeps the reservation.
Embeddings, agent tools, prompts and the solver and verification flow are unchanged.

The four Claude profiles were listed in Frankfurt on 22 December. This confirmed
discovery only. The AWS account check returned `NOT_AVAILABLE` for the Haiku 4.5
agreement. At this stage GPT and Nova were outside the active registry.
Changing the default requires a fresh comparison against Gemini on both development
sets and team approval. The [test plan](roo-158-plan.md) describes the checks.

## 19 December 2026 — provider-neutral text generation ([ROO-157](https://linear.app/roomcraft/issue/ROO-157))

Implemented on the feature branch. Proposed interface owners are Akshat Tandon (A)
and Ishani Budhwar (B), pending review.

The agent, intake and JSON tasks use the messages, tool calls and generation settings
in `llm_messages.py`. In `llm_client.py`, `LLMClient` enforces deadlines, retries,
fallback, cooldown and per-attempt accounting without importing a provider SDK.
Application code uses `make_llm_client` from `llm_factory.py`. The factory builds
`GeminiClient`, the only text provider in this change. Code that needs the concrete
client now imports it from `llm_gemini.py`. That module translates SDK requests and
responses, preserves signed turns and disables automatic tool execution.
The dispatcher still validates all four tools.
The orchestrator retains responsibility for solving and verifying each proposal.

This refactor leaves prompts, model defaults, prices, embeddings and evaluation
evidence unchanged. Any provider switch needs a separate dev-set comparison and
team decision.

## 14 December 2026 — wall targeting and bed access ([ROO-150](https://linear.app/roomcraft/issue/ROO-150))

On this branch, `against_wall` and `long_side_against_wall` accept an optional
`wall_side` naming the left, right, top or bottom edge of the room. Code scores
distance to that wall. Contact does not guarantee headboard orientation.
Optional scored walkway retries each get at most a quarter of the remaining
search time to preserve time for a feasible fallback. Movement edits keep
their objective. Proposed schema owners are Nam (A) and Ishani (B).

Beds keep catalogue clearances by default. An explicit user request such as
`Bed access: left.`, `right`, `either` or `both` can select an approved profile.
An explicit destination setting takes precedence. Sides rotate with the bed.
For either side, current symmetric beds can turn 180° during placement.
Manual checks can try both profiles at the exact pose. A wall request alone
leaves access unchanged.

On 15 December we updated edits to prefer the previous side when either side
is allowed, including for unpinned beds. A cheaper replacement checks the
original placement first. The server rebuilds clearance facts from the catalogue.
An unclear follow-up about bed access restores the two-sided default.

V6 is the branch default unless overridden. With the v5 model settings below,
v6 tied v5 on the planning dev set (7/8 normal, 2/2 expected statuses, 3/3
adversarial, dev-p07 over budget). Median/max times were 8.12/23.04 s.
All 38 live development trials verified under the supplied pickup and
single-side profiles. Wish checks tied v5 at 21/22 original and 55/60 fresh.
Replaying the 11 bed selections with 80331 delivery and default two-sided
access verified 8/11 without reselection. Both delivery and access changed.

Eight of nine targeted live trials passed initially. After correcting the
parser for “access to one side of my bed”, the failed trial passed on rerun.
All nine final layouts passed a fixed-position recheck. Visual inspection
found the blocked wall respected and recurring misses in the conversation
and exercise layouts. These are development results and AI review only.

## 13 December 2026 — final live development review ([ROO-150](https://linear.app/roomcraft/issue/ROO-150))

All 38 live v5 trials verified with the supplied intake profiles and the model
settings below. Original wish checks fell from 22/22 in v4 to 21/22. Fresh
checks rose from 52/60 to 55/60. Of the 24 fresh trials, 21 passed every
check and 10 of 12 wishes passed both times. Initial product sets differed
in 25 trials. This comparison includes model and solver changes.

GPT-6.3 Astra reviewed the wishes and drawings without the scores. It judged
24 workable, 11 mixed and three clear misses. In O09-1 the nearest wall was
60 cm from the bed. In F07-1 the seats faced at right angles. Both accepted
candidates came from grid retries without preference scoring. In F09-2 the
chair and bed entered the requested exercise space. The reviewer also flagged
chairs pulled back from desks and sofas facing a nearby wall. Human review
is still open. Replaying all 38 selections after cleanup reproduced the same
constraints, verification contexts and placements.

## 13 December 2026 — orientation preferences ([ROO-150](https://linear.app/roomcraft/issue/ROO-150))

The existing layout tool accepts two new soft preferences. For
`long_side_against_wall`, code picks a parallel wall and scores the gap and
overhang of the longer footprint edge. For `side_light`, the agent names a
seat and a window. Code prefers the seat near the window facing along its
wall. This is a geometric proxy for light direction. Pins, fit, access and
budget still take precedence. Proposed schema owners are Nam (A) and
Ishani (B), pending team review.

V5 was the branch default before v6. Explicit environment settings still win. With
Gemini 3.8 Flash, 3.1 Flash Lite fallback, temperature 0.2, low thinking and
a 110 s limit, v5 matched v4 on the planning dev set in one run per version.
Both verified 7/8 normal cases, matched 2/2 expected statuses and passed
3/3 adversarial checks. Both rejected dev-p07 for budget. V5 median/max
times were 6.53/29.53 s. Four targeted live v5 trials used the new relations
and passed all ten wish checks.

Separately, all 38 saved selections verified in a solver replay. Only the four
affected trials received the new preferences. Original checks stayed at
22/22. Fresh checks rose from 53/60 to 55/60 and complete trials from
19/24 to 21/24. The gains were both side-lighting trials. Across 24 synthetic
bedroom variations under the same 15 s and 200-candidate limits, long-edge
contact within 10 cm improved from 1/20 to 20/20 verified layouts. The same
four selections remained infeasible. This checks wall contact only.

## 13 December 2026 — walkway retries and desk access ([ROO-150](https://linear.app/roomcraft/issue/ROO-150))

A linked floor lamp or side table now prefers a side of the desk so that the
chair can approach the front. After two walkway rejections, a scored grid
search can try keeping one walkway width free of furniture along the entrance
wall. The trial uses the existing time and candidate limits. Its restrictions
stay out of the fallback grid. A failed trial may cost one candidate, and the
ordinary grid may revisit its pose. Pins and independent verification still
apply. Movement-scored edits and diagonal entrances skip this extra trial.

Replaying 38 saved v4 proposals with the same products and weights verified
all 38. Three layouts changed. The original checks stayed at 22/22. They miss
the optional chair in case 08, which now faces the desk with the lamp clear
of the work area. The fresh set rose from 52/60 to 53/60 checks and 18/24
to 19/24 complete trials. The narrow bedroom verified on candidate 3 instead
of 110. No new model calls were needed.

In 48 synthetic variations of the two selections across three room sizes,
four entrance walls and two door positions, chair alignment improved from
19/24 to 24/24. Both solvers verified 42/48 under a six-second limit, with
four infeasible and two timed out during concurrent testing. None of the 18
verified bedroom variations met the long-edge request. Both timeouts verified
with a separate 30-second limit, one meeting that request in both versions.
At that point the wall preference did not specify an edge. These are
development diagnostics, separate from human layout ratings.

## 13 December 2026 — directional preferences ([ROO-150](https://linear.app/roomcraft/issue/ROO-150))

`beside_left` and `beside_right` express adjacency from the perspective of someone
facing the same way as the target's front. Both require another selected or owned
item as the target. They reuse the existing soft spacing and alignment costs.
Code chooses the orientation and coordinates. A pin or access constraint can
prevent the requested side. The verifier still checks feasibility independently.
Proposed schema owners are Nam (A) and Ishani (B), pending team review.

V4 was the default before the orientation update. The new
relations are available through the existing tool across prompt versions.
On the same 13 planning dev cases and catalogue snapshot as v3, v4 matched
7/8 normal, 2/2 expected and 3/3 adversarial cases. Each version ran once with
Gemini 3.8 Flash, 3.1 Flash Lite fallback, temperature 0.2, low thinking and a
110 s limit. V4 median/max times were 6.58/46.94 s versus 5.99/29.88 s for v3.
Both rejected the over-budget basket in dev-p07, the slowest case.

Six saved proposals asked for a specific side or two items flanking a sofa.
V3 passed all wish checks in two of six trials. With the original selections
and explicit sides, the solver passed all six. For the two flanking requests
this replaced both proximity links and the inferred separation between the
two accessories. Both tables stayed in the plan. This diagnostic bypassed
the model and did not change the recovery policy.

In live runs on 12 fresh dev wishes twice each, v3 and v4 both verified 24/24.
Trials passing every wish check rose from 15 to 18, individual checks from
47/60 to 52/60 and complete directional trials from 2/6 to 6/6. The initial
product sets changed in 15 trials. One new miss placed the short bed edge
by a wall. Side lighting and conversation spacing still failed both times.
Both versions also verified all 14 original layouts and scored 22/22. That
score misses the misplaced optional chair in v4 case 08. Both this case and
the narrow bedroom miss ended on a grid retry without preference scoring.

## 13 December 2026 — planning prompt v3 and room corners ([ROO-150](https://linear.app/roomcraft/issue/ROO-150))

On this branch the existing `set_layout_preferences` tool and plan schema share the
same relation types and target validation. The new `in_corner` preference takes an item
and weight without a target. Code selects a convex vertex of the room outline and
scores the distance to the footprint. All hard checks still apply. The prompt also
explains how to link furniture and prioritise explicit requests. Proposed schema
owners are Nam (A) and Ishani (B), pending team review.

V3 was the default before directional preferences. Explicit `AGENT_PROMPT_VERSION` settings take
precedence. One live run per version on the 13 planning dev cases used the same
catalogue snapshot, Gemini 3.8 Flash with 3.1 Flash Lite fallback, temperature 0.2,
low thinking and a 110 s request limit. Both versions verified 7/8 normal cases,
matched 2/2 expected statuses and passed 3/3 adversarial checks. Both stopped on
the over-budget selection in dev-p07. Median/max times were 6.31/19.00 s for v2 and
5.99/29.88 s for v3. The longer v3 maximum was on dev-p07.

In a separate controlled replay of 14 saved dev proposals, changing only the three
requested bed corners from `against_wall` to `in_corner` raised wish checks from
19/22 to 21/22. The remaining case met the corner request when the inferred
`far_from` door preference was removed. Weights express trade-offs, so a higher
weight does not guarantee that an explicit request wins.

A fresh Gemini v3 run on the same 12 authored requests (14 trials) verified all
14 plans and passed 22/22 wish checks. It used `in_corner` in all three requested
bed-corner trials. Product selections changed in 10 trials, so this run cannot
isolate the effect of the prompt. In case 10 the optional lamp and side table
touched. The checks miss that design issue.

## 13 December 2026 — furniture proximity ([ROO-150](https://linear.app/roomcraft/issue/ROO-150))

On the feature branch, an explicit furniture-to-furniture `near` preference now scores
the edge gap and how much the edges line up. Lamps and side tables prefer either side
of a sofa, armchair or bed. The provisional 10–30 cm band is a design choice for review.
The workstation preference takes precedence. Linked pairs retain their objective for
the first grid retry. Window and obstacle targets, the optional Feng Shui mode and the
independent verifier keep their existing behaviour.

Applying a default gap to every pair lost two verified layouts in a 60-case synthetic
development run. We left that change out. The narrower change kept all 60 verified.
In a separate stress test adding desk-near-bed to the same requests, 38/60 met the
new gap and alignment target versus 2/60 with centre distance. Each version retained
38 wardrobes. One room gained and another lost the wardrobe at two budgets each.
This measures a geometric preference, with human review still open.

## 13 December 2026 — desk and chair placement ([ROO-150](https://linear.app/roomcraft/issue/ROO-150))

Implemented on the feature branch for review. Proposed interface owners are Nam (A)
and Ishani (B), pending confirmation. Planning and alternative searches pass catalogue
categories by product ID to the solver. On each selection the solver can interpret
an existing `near` or chair-to-desk `facing` preference as one workstation preference.
No model tool, schema, hard check or release condition changes.

Before the entrance-aisle trial, the first grid retry kept the objective for
these pairs and a second walkway rejection returned ordinary searches to
feasibility. Edits with advisory poses retained their objective.
In a development replay of 20 synthetic rooms at three budgets,
clearing the objective immediately aligned 26/60 pairs. Keeping it for one grid candidate
aligned 47/60. Both runs verified 60/60. These are development observations with the
synthetic categories supplied locally. Physical usability and team review remain open.

## 12 December 2026: access-side markers in Furnish (Dennis request)

PR #63's selected-item front arrow and access-side markers also appear in step 5,
Furnish, in both 2D and 3D. They use the same local orientation and existing
owned-item access choices as Plan. Catalogue pieces get a front arrow; no access
side is inferred when user access metadata is absent. Existing sourced clearance
shading remains separate. These are visual aids, not evidence that an item fits
or is reachable, and do not change room input, pins, solver checks or verification.
Requested by Dennis and implemented for review; team visual review remains open.

## 9 December 2026 — furnishing edit deadlines ([ROO-135](https://linear.app/roomcraft/issue/ROO-135))

Akshat chose a 60 s edit ceiling instead of 25 s to leave time for substitution.
The K6 median edit target is still ≤30 s. If less than 10 s is available for generation,
skip the attempt without reserving spend. A slow search can therefore end without an
agent substitution (K2); a timeout leaves fit unknown, not infeasible.

## 5 December 2026 — scheduled search recovery (Nam)

Nam authorized a default 1,000-layout ceiling, then chose bounded per-round recovery over
one large shared search. The proposed application defaults are 200 initial attempts and
200/300/300 revision caps within an 800-candidate recovery reserve. This is a starting
configuration to validate on dev cases, not an empirically optimal allocation or K2 claim.
The existing 110 s first-plan/25 s edit request deadlines, three-revision cap, shared spend,
protected items and mandatory exact-context independent verification remain enforced.

After one unsuccessful optional-removal attempt, unresolved search/timeout may reach the
existing agent substitution hook; no fabricated infeasibility reason or second mandatory
removal is required first. Scheduled solve rounds divide the remaining time; substitutions
receive half the remaining time and the next round's candidate cap. A trusted temporary
provider scope bounds generation and search embeddings without rebuilding the ledger/cache.
The additive schedule is optional for legacy solver callers. Implementation is on Nam's
focused branch based on PR48; changed-boundary human review and live acceptance are pending.
Owners: Nam (A), Zishan/Ishani (B), Luis for deployment overrides.
See [the flow, settings and development evidence](recovery-round-budgets.md). The separate
running demo and earlier published worktrees were preserved.

## 5 December 2026 — baseline integrity and portable evidence (Nam)

The LLM-only generation input must be unsolved. A filled initial placement list or any
verification rejects generation before provider construction; legitimate owned/pinned
positions remain trusted room/context constraints. The original three published development
inputs have no placements/verification, and their raw replies, grades and hashes are retained.
No prompt promotion, paid run, actual held-out access or KPI result is implied by these fixes.

The report consumes actual benchmark metadata; the alternatives auditor distinguishes
quote-only skips from placement submissions and retains its product/result caps. Portable
bounded binary reads, UTF-8/LF output and POSIX manifest keys replace inconsistent artifact
handling. Generation CLIs share an operational-failure rule that preserves usable replies
and grades while flagging provider/limit/usage issues. Nam implements the corrections to
Dennis's PR21 review; Dennis retains final-evaluation ownership. Human review, frozen data,
raters, physical checks and UAT remain separate work.
## 2 December 2026 — owned-item and pin/Pass backend follow-up

Owners: Nam/Luis (A), Zishan/Ishani (B).

- Owned categories are confirmed caller metadata keyed by retained measured item IDs, never
  inferred. Validate canonical requirement categories plus current catalogue categories;
  no new shared-schema field. Uncategorised owned items remain without requirement credit.
- A simultaneous pin and Pass needs explicit user resolution and stops the agent round.
  **Open product decision:** whether a future combined Pass action should explicitly unpin.
- Priority 1 is most important; conversion preserves that ordering.

[Caller contract and recovery](owned-pin-recovery.md). Review history stays in the PR.

Record consequential changes with date, owner/source and reason. Accepted does not mean implemented.
The [proposal](proposal.md) is the submitted baseline; [README](../README.md) holds team/source links.

## Accepted

| Date / source | Decision |
| --- | --- |
| 5 Nov 2026, approved proposal | One-room MVP and mandatory code verification; React/TS + canvas, FastAPI, CP-SAT, PostgreSQL, in-memory similarity. Concrete versions and model access still need verification. |
| 22 Nov 2026, team sync | Two subgroups with Luis/Ishani as architects; Linear tasks, Notion docs; feature PRs to main; prototypes in separate repos. |
| 22 Nov 2026, source reconciliation | Proposal KPI targets prevail over the old template. SVG was a suggestion, not an approved replacement for canvas. |
| 25 Nov 2026, Luis (PR #1 review) | Lecture/tutorial best practices are condensed in [course practices](course-practices.md) with page citations and read per task, not at startup. AGENTS adds prompt delimiters and adversarial dev cases for safety mitigations. Project skills get "use when" descriptions, sections and `evals/cases.md`; the AI log is condensed per milestone. The clean tutorial PDF replaces the annotated copy; tutors' emphasis on test data and a real user problem is recorded in course practices. |
| 25 Nov 2026, Luis | Branch naming `ROO-<n>/<description>`, enforced in CI; see [Branch naming](#branch-naming-whole-repo). |
| 25 Nov 2026, Luis (ROO-28) | Scaffold tooling: uv workspace (Python 3.13, one lockfile) with `api` and `solver` packages, the API importing the solver in-process; Vite for `web/`; psycopg 3 with a pool. Postgres via Docker Compose locally and Neon (project `snowy-tooth-66999814`, pooled URL for the app, unpooled for migrations) for the hosted demo. Gemini via an AI Studio API key; model IDs, timeouts, retries and spend cap in env settings. Migrations: Alembic with hand-written revisions (no ORM models), run over the unpooled URL; chosen over Prisma to keep schema work in Python. Python linting/formatting: Ruff. Type checker, CI and demo hosting remain open; Vercel is postponed and tracked in ROO-29. |
| 25 Nov 2026, Luis | Frontend: Tailwind CSS v4 for styling (no theme or design direction yet) and Vitest with Testing Library for tests. Canvas library, routing, data fetching/state and API type generation are Subgroup B's decision (schema-related parts with A via ROO-16). |
| 26 Nov 2026, Luis (ROO-29, trial) | Trial demo hosting on Vercel (Hobby plan) as one project with two public services from `vercel.json`: `web` (Vite) at `/` and `api` (FastAPI) at `/api/*`. The solver stays an in-process library of the API, so there are no internal services or bindings. API routes live under `/api` locally and on Vercel. Neon `production` URLs are set as Vercel env vars. Not yet a final hosting choice: revisit if the Vercel build cannot bundle the uv workspace or OR-Tools, or if solves exceed function limits. |
| 26 Nov 2026, Luis (ROO-29, previews) | Automatic Vercel preview deployments are off; production still deploys from `main`. A team member (owner, member or collaborator) triggers a preview by commenting `/preview` on a PR. The GitHub Action `preview-on-comment.yml` deploys it with the Vercel CLI and comments the URL. Fork PRs are refused because the job holds the Vercel token. This is the repo's first CI workflow; general CI (tests, lint) remains open. |
| 24 Nov 2026, user-requested repo overhaul | One canonical skill library and one Claude directory link. Keep scope, grading, decisions and AI evidence in docs; fold team/development context into README/AGENTS. Remove setup audits and unused authoring workflows. |
| 4 Dec 2026, Nam (A), Zishan's [PR33 R1 review](https://github.com/SomethingGenAI/RoomCraft/pull/33#issuecomment-7418494990) (B) | Scoped intake alias boundary accepted: Ideas request IDs `shelf`/`lamp` map to canonical `shelving`/`lighting`; responses and model profiles retain canonical IDs. This implements Dennis's 3 Dec R1 request and Zishan's ownership confirmation. Unknown/non-string values and more than seven raw selections still fail; duplicate canonical/alias choices are now removed in input order before the prompt. No broader vocabulary, eligibility, unsupported-requirement substitution or UI change is accepted here. Zishan read the existing diff only and did not run tests; renewed combined-head review of this merge/deduplication remains pending. |

## Proposed

- 10 December, Luis / Claude (test speed, ROO-139): `uv run pytest` runs in parallel by default
  (`pytest-xdist`, `-n auto --dist worksteal`; full suite 12.5 → 3 min on 4 cores). The 13
  end-to-end planning test files carry a `slow` marker (~80 % of suite time) so
  `-m "not slow"` gives a ~45 s local loop; CI keeps running every test. The duplicate
  `test_expanded_catalogue_artifact.py` was removed (its cases run in
  `test_catalogue_artifacts.py`, also on Windows CI). Open: whether to cache time-independent
  catalogue work (copies, snapshot/review hashes) across searches; ~60 % of each search,
  but it restructures the eligibility gate, so it needs A+B review.

- 4 December, Luis's earlier Furnish clearance request / Nam implementation: selected
  furniture shows its four local use/operating clearance strips using the existing reserved-area
  canvas styling and whole-centimetre, quarter-turn convention. An optional
  `CatalogueProductView.planning_snapshot` reuses the validated shared `ProductSnapshot` for
  initial drafts. A matching released plan supplies its own snapshot; its item/product, room
  revision and catalogue identities must match. Catalogue-policy fallback is labelled explicitly;
  missing clearance stays unavailable. The current live flow uses 80331, delivery and
  `catalogue_default` bed access. The shade does not certify room fit or desk/chair ergonomics,
  introduce a policy control, or change movement, pinning or mandatory backend checks.
  Owners: Nam (A), Zishan/Ishani (B); Dennis rendering review and parent live acceptance pending.

The list below retains the original pre-implementation ROO-16 notes. The shared schema was
subsequently merged as `8049ff2`, and Nam accepted four furniture facings for this work.
Current implementing sections below describe this review stack; A/B review of those additions
remains pending.
- 2 December, ROO-109 / Luis's PR19 review: one sequential EUR ledger covers generation and
  embedding attempts across a planning operation; reserve before calls and retain estimates
  when usage is missing. USD conversion is explicit operator configuration, with no default
  parity or live-rate service. A's embedding hook is implemented; B attachment to its existing
  generation/orchestrator lifecycle remains pending. Owners Nam/Luis (A), Zishan/Ishani (B).
  See [accounting contract and limits](api-cost-accounting.md).
  3 December, Dennis R2: zero allowance is a valid no-spend state, not a configuration
  error. Every paid reservation fails before a call. The contract remains sequential;
  B owns shared request/session allowance and concurrency before claiming live enforcement.

Awaiting review; move to Accepted when approved.

- Historical 3 December alias proposal (scoped acceptance recorded above on 4 December), Dennis's PR31 R1 and Zishan's ownership confirmation: Nam's shared intake
  request accepts Ideas `shelf`/`lamp` as aliases for canonical `shelving`/`lighting`.
  Responses/model profiles retain canonical IDs; B maps them back for its controls.
  Unknown IDs still fail, and eligibility/requirements are unchanged. Implemented with
  generated contracts and fake-provider regressions; Nam (A), Dennis/Zishan (B) review
  the changed boundary. No frontend wiring or broader vocabulary approval is implied.

- 2 December, PR20 review — **proposed dataset-validation deviation**, owners Nam/Luis (A), Ishani (B): the proposal's zero product-checker violations on source layouts is unmet. The source-rule audit passed 20/20; only 9/20 layouts are representable after conversion, and 5/9 pass the stricter product checker. Preserve both denominators and failures; team acceptance is pending, not inferred from this documentation.
- 2 December, PR20 review — **proposed language-data deviation**, owners Nam (A), Ishani/Zishan (B): the 20 dev wishes/20 edits and expected answers are AI-authored, unlike the proposal's team/pilot-user origin. Require two actual human label reviews before treating these as reference truth for prompt tuning. Align the evaluation projections with B's existing WishProfile/EditCommand through a reviewed adapter; do not add a competing application schema. ROO-22 tracks measured rooms, independent held-out authoring and the actual freeze; individual collectors/reviewers and the official date remain unconfirmed.
- 2 December, Luis's #16/#18 scope review: keep one verified room → selection → solve/check
  flow as the implementation priority. The active catalogue uses the normal German
  subtotal tariff; ordinary-price checks enforce its actual conditions. Exact-basket
  support remains for the dated illustrative snapshot and compatibility, not a second
  default shopping flow. Retain wall-anchor validation where products require it; missing
  evidence keeps those products out. No new acquisition framework, delivery settings,
  optional Feng Shui or evaluation framework in this review pass. Existing backend fields
  do not commit B to exposing every setting. Nam/Luis (A) and Zishan/Ishani (B) still need
  to agree the application-supported subset; do not silently change shared contracts.

- Shared room/plan schema v1 (ROO-16) — see [below](#shared-roomplan-schema-v1-roo-16). Replaces the open "shared schema" choice (JSON Schema/consumer generation, origin/axes, versioning, money precision).
- Rotation 0°/90°/180°/270° (direction the front faces), axis-aligned, instead of the proposal's 0°/90° — see [Rotation and placement](#rotation-and-placement). Proposed by Luis on 25 Nov 2026; changes the solver/checker boundary, so it needs an owner from each subgroup. AGENTS and ROO-19 already describe it; revert both if it is rejected. Subgroup B's editor (ROO-44) depends on it, so Ishani's review is needed before the editor builds rotation.
- Keep-free zones (user-drawn "no-go" areas, ROO-48/ROO-82/ROO-83) — see [Keep-free zones](#keep-free-zones). Decided in a Subgroup B meeting; not in the proposal, so it needs Subgroup A's agreement as a product addition.
- 2 December, Luis review #16 / Nam implementation: expose proven selection/fixed-placement conflicts through `SolveResult.conflicts` and recovery feedback. Numeric facts remain in code; unresolved searches and arbitrary rejected candidates cannot establish a measured global cause. Boundary reviewers: Nam/Luis (A), Zishan/Ishani (B); review of this extension is pending.

- 4 December, [Luis re-review #16](https://github.com/SomethingGenAI/RoomCraft/pull/16#pullrequestreview-6189440363) / Nam correction:
  retain an explicit diagnostic limit rather than assign a closest trial's shortfall to
  every layout. Measured conflicts cover fixed-placement collisions and simple proven
  selection bounds (budget, item envelope/ceiling and entrance width/headroom). They do
  not yet quantify generic packing/access failures for freely moving items. A 300 × 250 cm
  unpinned item in the synthetic 300 × 300 cm room can be proved infeasible without a
  measured global cause; code returns no invented centimetres. This leaves proposal §5 /
  K2's quantified conflict explanation only partially implemented. A trial diagnostic could
  be added separately with explicit trial identity and wording; it is not a proven repair
  or global cause. Nam/Luis (A), Ishani (B) must review this limitation before acceptance.

## Settle with implementation

PR 2 editor draft (30 Nov 2026, Dennis's requested UI migration): reuse the room types
from ROO-16 `fbd6b805aee8361ee5f5e76f2cf4576f37097c2a`, with unchanged shapes;
unused declarations and generated comments are omitted.
Lengths are whole centimetres; origin is the bounding box's top-left, x right/y down,
and wall offsets follow the clockwise outline. Canvas pixels are view coordinates only.
The editor currently creates rectangular rooms and does not edit money
(the shared contract uses integer euro cents). Schema/API integration review
contacts remain Luis (A) and Ishani (B); no approval of the unmerged contract is claimed.
Sample geometry comes from prototype `1b3010d`. Its 250 cm ceiling, 60 cm radiator
height and 30 cm window reserve are labelled demo assumptions, not measured facts or clearance policy.
Backend validation and solver enforcement remain pending; this UI never marks a plan verified.
At Dennis's request, pointer moves, furniture resizing and wall resizing now preview locally;
Only Add saves a new element; Update saves an existing edit. Cancelling or changing selection
discards that preview. Furniture and room elements support native drag-and-drop; clicks remain
available for keyboard users. Dennis requested quarter-turn rotation in both directions:
the editor stores facing angles 0/90/180/270 from the existing TS contract, while footprint
checks still use the two orthogonal orientations. Backend reconciliation remains pending.
The measurement toggle shows code-computed gaps to walls, furniture and radiators, not verified walkways.
The preview camera stays fixed during wall resizing, so the other furniture does not shift.
Radiators snap to the nearest wall. Room resizing preserves measured opening positions and
keeps radiators attached to their walls. Window-access strips block furniture above the sill;
pieces at or below sill height are allowed underneath. Radiator footprints and explicit
reserved zones remain clear. These are frontend draft rules awaiting backend reconciliation.

| When / owners | Open choice |
| --- | --- |
| First running flow — architects | Package/test/deployment tools; reproducible DB migrations/seed and isolated test data. An API importing a solver package is a candidate; no separate solver service is required. |
| Catalogue/verification — A+B | Clearance assumptions, freshness/availability, delivery aggregation, embedding invalidation, geometry tolerances and failure statuses. Timeout must remain distinct from infeasibility. |
| LLM integration — B with A; architects/Akshat for access | Exact model IDs, embedding compatibility/pricing, what three revision rounds count, separate malformed-output retries, timeouts/cancellation and session spend cap. Other providers are not approved replacements. |
| Persistence/UAT — B and report owners | Consent/deletion lifecycle and participant-data handling; confirm UAT owner and official dates. |
| Solver outcome — A, before the orchestrator | ROO-16 review item 5: how "no layout found" is represented. Today only `UNPLACED_ITEM` can express it. Proposal: `solver_status: solved \| infeasible \| timeout` next to the verification, and a structured hint for the agent on `infeasible` (e.g. the area/budget pre-check, or items that fail when solved one at a time). |
| Wish/intake schema — B with a reviewer from A | ROO-16 review item 6: a `Wish` model (budget, must-have categories, style text and presets). Code copies the budget into the plan and checks that the selection covers the wished must-haves, so the LLM no longer decides alone what is a must-have. Also the structured output for the wish-extraction accuracy target. |
| Revision tracking (K2) — A+B | ROO-16 review item 7: whether `parent_plan_id`, `revision_round` and `resolved_by` (rule/agent) live in the plan schema or only in the request log table. |
| Chat edits (K3) — B with A | ROO-16 review item 8: whether swap/pin/add/remove are `propose_selection` diffs with `pinned`, or a structured `EditOp` model. A new agent tool needs a team decision. |
| Movement stability (K3) — A with B | Luis's 4 December #16 suggestion, separate follow-up: pass an exact previously verified plan to a soft movement objective for retained unpinned items (Manhattan position distance plus rotation penalty), below explicit layout preferences. Define identity/edit semantics and weights with B, including the grid-trial fallback that currently clears the objective; test local edits, explicit preference precedence and hard-fit precedence. No previous-position objective or consumer integration is implemented in this correction. |
| Scope: 3D view and photo editing — team, before the midterm | Subgroup B's meeting planned a 3D view and a photo/2D/3D toggle (ROO-57, ROO-58) and moving furniture in photos (ROO-50, ROO-88, ROO-89). The proposal and AGENTS list 3D/AR as out of scope this semester; the inspiration photo and drag and drop are in. Needs a team decision before those tickets start; the schema has no 3D or photo fields. |
| Evaluation — A+B | Disjoint dev/test paths, freeze manifest, commands, independent checker and isolated baseline; how K4 presents valid layouts while preserving raw baseline failures. |

Close rows with the chosen implementation and real commands. These choices do not block unrelated
work or authorize scope changes. Keep architecture/Gantt evidence with the relevant course report.

## Details

### Optional spatial preferences slice (1 December 2026)

This slice restores the existing bedroom-v1/room-v2 source, schema and paired reporting
from `4f4fa68`, after the independent hard engine, catalogue and evaluation prerequisites.
All originally deferred optional tests/assertions are restored. No new principle, threshold,
tradition or user measurement is introduced by this extraction.

Roles, local sides and relationships need source-bound confirmation. Unknown facts remain
unassessed; preferences never override fit, use/access/headroom, budget or protected items.
Entrance direction is a 2D proxy rather than measured visibility. Compass/Bagua, lighting
quality, reflections and health/fortune effects remain outside the verified claim.

Code/scoped tests and historical development comparisons do not establish cultural or
human acceptance. Nam/Luis (A), Ishani (B) remain boundary reviewers; human review and B UI
integration remain pending. The current rules and numeric assumptions are documented in
[Feng Shui](feng-shui.md).

### Isolated baseline and final-reporting slice (1 December 2026)

This slice restores the existing LLM-only baseline, independent CLIP, physical/human scoring,
registered final runners and report tools from `4f4fa68`. Baseline coordinates remain outside
the verified product path. No model run, measurement, participant, held-out evaluation or
source observation is created by this split. The optional paired Feng Shui reporting is
temporarily absent and is restored with its own feature slice.

The original prompt/model/API/thinking/token/spend limits, raw failures, frozen digest
and final authorization gates remain intact. Both optional evaluation dependencies and
all locked package versions are preserved. Ordinary tests need no model key or weights.
Portable CLIP vectors now have their actual independent model/schema validation.

Reports validate captured inputs, hashes, denominators and authorization without rerunning
the solver/model. Software checks and reported historical development outcomes do not
establish physical acceptance, UAT or final K1–K6. A+B human review and final-run authorization
remain required; the real-room/held-out inventory is still unprepared.
### Development and freeze tooling slice (1 December 2026)

This slice restores original allocated development rooms, attribution/source split, authored
challenge variants and wish/edit labels from `4f4fa68`; it does not curate or inspect a new
held-out set. NumPy is now an explicit development dependency. Dataset/freeze/benchmark,
adversarial, source comparison and language scorers use their existing implementations.

Disjoint development/held-out allocation, immutable manifests and final authorization gates
remain required. The proposal's measured rooms and held-out wishes/edits are not prepared or
frozen by this change. Historical failures and policy-dependent development results remain
unaltered; software tests do not establish final K1–K6 or physical/user outcomes.

Boundary owners: Nam/Luis (A), Ishani (B); human curation, source/physical review, ratings and
final-run authorization remain pending. Baseline/final reporting and optional Feng Shui
are separate review slices.

### Furnish workspace (2026-12-01, Dennis request)

UI PR 6 is stacked on Picks PR #14. Reuse the Design V2 Plan editor and its
panels, canvas, toolbar, furniture properties, history and confirmation dialog.
Furnish omits room/architecture editing and the owned-furniture palette, shows
liked Picks as style references and reserves the right panel for furniture and
the shopping cart (ROO-43/67/68/69/70). Invalid furniture edits are rejected with
a message above the workspace (ROO-44/72/73); these draft checks do not verify
the 60 cm walkway. Catalogue selection, pinning new products, chat, solver
verification and cart totals still require the application/backend integration.
No fictional Pick is promoted into catalogue data or solver input.

When room photos exist, show Photos beside 2D and the existing inactive 3D
control (since PR #40 the 3D room view; see "3D room view" below).
Browse original uploads using Previous/Next or the left/right keys.
Dennis explicitly assigns photo/2D mapping and rendering newly furnished items
to the future backend: this PR performs no alignment, projection, photo editing
or overlays. Existing owned furniture is not rendered onto photos again.
The original-photo caption remains until actual furnished images are available.
Room and photos remain in memory; no upload or storage is added.

Dennis's follow-up adds the eight existing Plan presets as explicit mock
furnishings for interaction testing. Reuse the same palette and drawings;
mock selections have no prices, delivery fees or verified product identity.
Keep mock items and their pins in separate session state, combining them with
owned items only inside the Furnish preview and filtering them out before
updating the measured room. They survive step navigation and clear on room
replacement/reset. New mock items must also respect user-reserved areas;
owned furniture keeps the existing Plan draft policy. Keep in place blocks
mock movement, resizing and rotation until the user chooses Allow moving.
This is a local UI fixture, excluded from catalogue and solver input. Photo
mapping/rendering remains backend work, including mock furnishings.

### 3D room view (2026-12-03, Ishani request, ROO-57)

A prototype for the open scope decision "Scope: 3D view and photo editing"
above; it records the prototype, not that decision. The 3D button on Plan and
Furnish opens a 3D view of the same `RoomDraft` the 2D plan draws, built in the
browser with three.js (loaded only when 3D opens). It changes no schema, solver
or verification code, and the plan stays an unverified draft.

Every wall piece, door, window, radiator, keep-free area and furniture part is
an axis-aligned box computed in code (`model/scene3d.ts`). Furniture shapes
reuse the photo overlay's part models from PR #25, so photo, 2D and 3D show the
same objects. Sloped zones lower the knee wall and add the slope plane.
Illustration assumptions, not schema fields: 10 cm walls drawn outside the
outline, 205 cm door height, window head at 220 cm or 15 cm below the ceiling,
and a door frame and handle.

Editing in 3D goes through the 2D functions: dragging uses `moveItem` and
`snapToWalls` with the same undoable preview and commit, so the same draft
conflicts appear. Library and product drops, arrow keys and Delete/Backspace
(with the 2D confirmation) work in 3D too. In Furnish, as in 2D, only furniture
can be selected and pieces kept in place cannot be dragged; arrow keys on them
are rejected with "Choose Allow moving". Conflicts are tinted red and stay red
until fixed; the selection is soft blue. A click stops at the first visible
solid, so a visible wall hides the piece behind it. Only the pointer that
started a drag moves a piece; a second finger cancels it.

Doors can be shown closed: click a door (in Plan, a door that is already
selected) or use "Close doors". This changes only the picture. A closed inward
door shows its swing area on the floor, and the draft check still keeps that
area free, because it reads the room, not the view.

The scene is rebuilt at most once per frame, the pixel ratio is capped at 2,
and WebGL contexts (including the availability probe) are released when 3D
closes. A lost context or missing WebGL shows a short notice instead.

### Reviewed catalogue and retrieval slice (1 December 2026)

Nam authorized preserving the final 80-selection IKEA catalogue and actual image vectors
while splitting PR #7 for review. These are the existing source bytes from `4f4fa68`,
not new product approvals, model runs or stock observations. Boundary owners: Nam/Luis (A),
Ishani (B); human source/use and integration review remain pending.

`CatalogueVectorIndex` ranks eligible source/image/model-bound candidates. Unit-price
filters do not establish cheaper delivered fit; `find_similar_for_less` re-solves and
independently checks the complete basket while retaining required, owned and pinned items.
Code owns budget and release, including assembly purchases and delivery/self-transport.

The embedded catalogue policy retains the accepted 30-day demo tolerance, actual source
dates, complete lamp packs and stationary cart configurations. All 80 support self-transport
planning with unconfirmed store stock; 78 have dated delivery availability at 80331.
Unknown drawer travel or installed wall gaps stay excluded. Source hashes cannot substitute
for human/physical validation or guarantee checkout/store availability.

The current portable checks bind catalogue approvals, recorded eligibility and expiry,
purchase-pack arithmetic, Gemini vectors and store identities. Full CLIP schema checks land
with independent evaluation; some raw source images/manifests remain cache-only. Historical
research files are a separate review slice, preserving original dates/assertions.

Nam also approved a temporary review stack on 1 December: each dependent PR compares to
its preceding feature branch, then is retargeted to `main` as dependencies merge. This is
a session exception to the default main-target workflow; it does not authorize merging.
Original source history and authors remain intact; integration commits are authored by Nam.

### Operator source acquisition and refresh slice (1 December 2026)

3 December review follow-up implements the requested narrow operator-reviewed renewal path
without accepting new product facts or a new policy. It reuses acquisition receipts, source
and postcode parsers, existing Approval records and immutable expected-current imports.
Price renewal requires unchanged parsed structural evidence; missing/changed evidence refuses
renewal and retains the general refresh invalidation path. Separately reviewed structural,
assembly/component and image evidence retain their original dates. A real operator supplies
the new exact-content approval; software cannot attest that a human reviewed it.
The current-date expiry report keeps historical fixture tests reproducible and the existing
30-day tolerance unchanged. No observation, human signoff, source fetch or database import
was performed in this implementation. Boundary owners remain Nam/Luis (A), Ishani (B).

Original slice record follows unchanged.

Extracted unchanged production code and offline tests from engineering `4f4fa68`, under Nam's
authorized PR split. Boundary owners: Nam/Luis (A), Ishani (B); human review pending. This
implements the existing operator workflow without new observations, policy acceptance or
product approvals.

- Source acquisition selects exact IKEA Germany/JYSK Germany products and public HTTPS paths,
  bounds requests/bytes/time/products and preserves immutable input/response/receipt evidence
  in a new run directory. No retries or background scheduling; denial responses stop the batch.
- Offline parsing verifies product/offer identity and assembled dimensions independently of
  packaging. Package counts/components must reconcile; missing source facts remain missing.
- Source refresh requires an aware actual acquisition time, rejects backward/future dates and
  clears approval, image hashes, assembly/completeness, installation and reviewed bed profiles.
  Failed acquisition/parsing leaves the prior input intact; successful candidates need review.
- Postcode stock refresh changes availability and clears approval while retaining other facts.
  Its provider response timestamp controls age, so a later capture cannot renew cached stock.
  Stock does not prove a delivery fee, complete-basket fulfilment or quantity reservation.
- Freshness thresholds remain explicit catalogue policy. Bounded acquisition configuration
  stays in `AcquisitionLimits`; no model/provider configuration or schema expansion is required.
  These are operator commands, not agent tools or implicit permission for recurring scraping.

See [acquisition/refresh](../data/catalogue/refresh.md) and [availability](../data/catalogue/availability.md).
Ordinary checks inject source fragments/transport and make no retailer or model calls.

### Catalogue validation and immutable storage slice (1 December 2026)

Extracted from engineering `4f4fa68` after the core slice, under Nam's authorized PR split.
Boundary owners: Nam/Luis (A), Ishani (B); human review pending. This retains existing schema
and implementation choices rather than granting new retailer/product approvals.

- Source records and policies remain separate from trusted solver snapshots. Content-bound
  review, source dates/expiry, destination availability, complete recipe cost and installation/
  motion evidence all gate eligibility. Imported but incomplete research records remain blocked.
- Mechanical travel and provisional human-use allowances are distinct. Exact rational conversion
  precedes outward rounding; missing motion cannot become zero or be filled by an ergonomic
  heuristic. Bed-access profiles change only explicit reviewed approach sides.
- Complete assemblies retain required purchase lines and review identities. Backend code
  resolves validated exact-basket delivery options before every solve/revision; the unchanged
  independent checker reconstructs the full total. Self-transport is an explicit user choice.
- PostgreSQL stores immutable typed catalogue snapshots and an atomic current pointer.
  Imports require the expected current identity, retain historical facts and never renew
  source timestamps. Every current request rechecks freshness and destination.
- This slice carries only the unchanged minimal three-selection catalogue and its historical
  evidence. Existing accepted demo policy/approval assertions are preserved, not renewed.
  Research archives, larger catalogues, retrieval and evaluation remain separate PRs.
- Source parsing, acquisition and refresh follow separately. No public import/approval route
  or new agent tool is introduced. Tests use authored source fixtures and an isolated `_test`
  database; the artifact regression checks the dated real file without network acquisition.

See [catalogue contract and storage](../data/catalogue/README.md). API collection now includes
the repo root on Python's test path because existing integration fixtures import `api.tests`.
Test-only retrieval dependencies were separated; production hard-engine behavior is unchanged.

### Core engine extraction and boundary (1 December 2026)

Implemented in this slice; boundary owners Nam/Luis (A), Ishani (B), human review pending.
Luis's PR #7 review requested separate core, catalogue, refresh, retrieval, evaluation and
optional Feng Shui PRs. Nam authorized the split. The source is engineering commit
`4f4fa68ec993deaef6888bbb4ed6904c78319389` (engine code last changed in `2d94178`); original
history and contributor authors remain on `ROO-19/verified-engine`. The original schema tip
`fbd6b80` and main's squash `8049ff2` have identical trees, so this branch starts from current
main `18de075` without replaying the duplicate schema ancestry or removing Dennis's UI.

The core retains current hard contracts together: polygon geometry, directional operation
space, standing headroom, permanent wall anchoring, complete purchase lines, delivery rules,
exact quotes and explicit self-transport. These are required by placement and independent
verification. Catalogue source intake/approval, embeddings, research data and evaluation
implementations follow separately. No provider, agent tool or product endpoint is added.
Optional Feng Shui types/objectives/reports are deferred; unsupported optional input remains
rejected by strict schema validation rather than silently ignored.

- Coordinates and money retain the original schema conventions below. Room outlines may be
  simple concave/diagonal polygons; furniture, obstacles and keep-free zones remain rectangular.
  No curved walls or holes. Diagonal-wall slopes/anchors remain unsupported.
- Code supplies `VerificationContext` with trusted budget/product facts, exact catalogue
  identity, pins, required items, access sides, entrance and policy. The candidate cannot
  authorize itself. The policy explicitly supplies walking width and a bounded 5 cm grid;
  optional standing headroom applies to walking/use envelopes. No physical-use assumption
  is promoted to a sourced measurement by this engine contract.
- `SolveResult` distinguishes verified, infeasible, timeout, search limit, invalid input and
  error. Only verified results release a plan after the independent checker passes and its
  exact-input/context identity matches. A changed room, budget, pin, product or delivery
  choice requires a new report. Frontend hash checks cannot authenticate product facts.
- Recovery records initial attempt plus at most three revisions, tries deterministic optional
  removal before substitution, and preserves owned/must-have/pinned identities and assemblies.
  It cannot change the budget, delivery mode, store or destination. Current exact basket
  quotation is required after each selection change. A timeout is not proof of infeasibility.
- Solver and checker independently reconstruct hard geometry/access/costs. The checker may
  share schema and raw input, never solver preprocessing/predicates. Complete assemblies
  remain one plan item; required SKU quantities and purchase totals remain explicit.
- Wall permissions are trusted user confirmations tied to exact products/owned items. They
  do not certify wall strength/fixings. Permanent extra installed height is checked when
  recorded; temporary assembly/raising/tool workspace is outside final-layout verification.
- Source-bound explanation facts come from fresh checker results and trusted lookup. Model
  prose cannot fabricate numbers or relax hard constraints. This implements engine feedback
  support; B still owns production orchestration, model calls and the user flow.

These implemented outcomes supersede the earlier open solver-outcome/revision implementation
proposals above; broader B intake/persistence decisions and human boundary review remain open.
See [engine interface and limits](../solver/README.md). Physical tests, measured rooms, UAT
and the held-out final evaluation are not supplied by this extraction.



### Ideas intake (2026-12-01, Dennis request)

Status: implemented UI request, pending team confirmation. This records the requested
preview behaviour, not an accepted team decision or approval of a backend contract.

PR 4 follows ROO-42/64/65 and Design V2: a simple wishes message area above style,
budget and must-have controls, without the static original-room photo. Inputs live in
the React flow state; there is no durable persistence. Following ani-ib's review, all
Ideas inputs survive room replacement and Reset; only photos are cleared by those actions.
Only the explicit budget input sets the limit (whole euros, €0–100,000, following Dennis's
2026-12-02 feedback). Spinner steps are €1; fractional inputs are rejected rather than
rounded. Domain money remains integer cents. Invalid or missing budgets block Picks and
later steps, including visited tabs.
Free text is retained as text and cannot change money, geometry or owned items.
This is local UI intake, not an AI conversation or a verified planning result. Shared wish
schema/API mapping, model replies and mandatory solver verification remain integration work;
no schema or backend contract changes are introduced here.

Ideas visual revision (2026-12-01, Dennis feedback): the supplied `roomcraft-ideas.html`
supersedes the stacked panel layout above. Use one divided workspace with wishes on the
left and vertically grouped preferences on the right, stacking on mobile. Wish rows can
be removed; counts and selection ticks reflect the same session state. Keep the existing
application header, navigation, footer and budget validation.

PR #13 review fixes: each wish has a stable local ID; the local intake accepts up to
20 wishes of 2,000 characters, with deletion freeing a slot. Only additions scroll the list;
mobile empty lists use only their content height. Budget interaction state persists across
steps so invalid inputs keep their error message on return. The intake limit is a local
preview safeguard pending team confirmation; backend prompt/input limits still need
their own validation when the intake API is agreed.

Review follow-up (2026-12-02): must-have choices store stable local IDs separately from
display labels (`shelf` / Shelving, `lamp` / Lighting, as requested in review).
The newer, unmerged ROO-94 intake branch uses `shelving` / `lighting` profile terms and
maps them to catalogue IDs; reconciling those terms remains part of API integration.
No backend contract is changed here. Budget errors use an always-mounted alert region.

Selection layout (2026-12-02, Dennis feedback): reserve the checkmark space in every
style/category chip and keep its font weight unchanged, so selecting options never
changes their widths or row wrapping.

Ideas robustness follow-up (2026-12-02): after adding a wish, keyboard focus returns to
the composer. Removing a focused wish sends focus to its next neighbour, previous neighbour
or the composer. The shared 2,000-character limit is enforced in the submit handler as well
as the textarea; overlong input is retained for correction. The budget helper now reads
"Your total limit." following Dennis's text-removal request.

### Branch naming (whole repo)

**Status:** decided by Luis, 25 Nov 2026.

- Every branch is named `ROO-<ticket number>/<short-description>`, e.g. `ROO-16/adding-room-schemas`.
- The description says what the branch does, in lowercase kebab-case (letters, digits, single hyphens). No personal names.
- Lowercase `roo-16/...` is also accepted, because Linear writes ticket IDs in lowercase.
- Linear's branch format is set to `identifier`: "Copy git branch name" gives `roo-16`, and you add `/<description>` by hand.
- CI (`.github/workflows/branch-name.yml`) fails PRs from branches that don't match. Dependabot branches are exempt.
- *Why:* the ticket ID links the PR to Linear automatically; the description shows what the branch is for without opening the ticket.
- To rename a branch: `git branch -m <new-name> && git push origin -u <new-name>`, then delete the old remote branch.

### Shared room/plan schema v1 (ROO-16)

These original design notes are retained as history. The current hard engine above additionally
supports simple diagonal polygons and the accepted use/headroom policies. Domain coordinates
remain centimetres in the declared room frame; screen pixels are converted only in the UI.

**Status:** proposed by Luis, 25 Nov 2026. Needs review by Ishani and one owner from each subgroup.
**Code:** `schema/` (see `schema/README.md`)

#### Source of truth and type generation
- The Pydantic models in `schema/roomcraft_schema/` are the source of truth.
- `schema/scripts/export_json_schema.py` writes JSON Schema to `schema/json/`. `npm run gen:ts` (json-schema-to-typescript) writes `schema/ts/roomcraft.ts` from it.
- Generated files are committed. CI (`.github/workflows/schema.yml`) runs the tests with uv, regenerates both and fails if anything changed.
- `schema/` is a member of the repo's uv workspace (Python from `.python-version`, one `uv.lock`), so `uv run pytest` at the root includes its tests and the API and solver can depend on it.
- *Why:* the backend already validates LLM output with Pydantic, so one side can't drift from the other. JSON Schema in between is language-neutral, and the frontend doesn't depend on the FastAPI app existing yet.
- *Rejected:* hand-written JSON Schema as the source (codegen needed on both sides); generating TS from FastAPI's OpenAPI (needs a running backend, only covers types that appear in endpoints).

#### Units and precision
- All lengths are whole centimetres (`*_cm`). Floats are rejected, not rounded.
- *Why:* CP-SAT is an integer solver, the SVG editor already uses cm, and the 5 cm walkway grid divides cm evenly. 1 cm is finer than a tape-measured room.

#### Coordinates
- Origin is the top-left corner of the room's bounding box; x grows to the right, y grows downwards (SVG convention).
- The outline is a list of corners in clockwise order on screen; every wall is horizontal or vertical. Wall `i` runs from `outline[i]` to `outline[i+1]`.
- Doors and windows are placed by wall index plus `offset_cm` from the wall's start corner, not by absolute position.
- Obstacles and fixed owned items must lie inside the outline itself, not just its bounding box (`Room.contains_rect()`), so nothing can sit in the missing corner of an L-shaped room.
- *Why:* the editor needs no conversion. Fixed orientation means the inside of the room is always on the same side of each wall. Wall-anchored openings can't end up off the wall.

#### Rotation and placement
- `rotation` is the direction the item's front faces, in degrees clockwise on screen: 0 = down (+y), 90 = left, 180 = up, 270 = right.
- v1 accepts only 0, 90, 180 and 270 (axis-aligned). The field is plain degrees, so more angles can be allowed later without breaking stored data.
- `x_cm`, `y_cm` of a placement are the top-left corner of the footprint **after** rotation. At 90/270, width and depth swap (`footprint()`).
- *Why four angles and not two:* door/drawer clearances and the access side depend on which way the item faces.
- *Why not free rotation:* CP-SAT's no-overlap constraint and the independent checker (K1) stay simple only for axis-aligned rectangles. Diagonal placement rarely helps in small student rooms. Known gap: an armchair angled into a corner.
- Deviates from the proposal's "rotated 0° or 90°": footprints stay axis-aligned, but the four facing directions are distinct. **Proposed**, not yet accepted (see [Proposed](#proposed)).

#### Money
- Whole euro cents (`*_cents`), EUR only. *Why:* the budget check is exact; no float rounding.

#### Sloped ceilings
- Stored as a real slope along one whole wall: height at the wall (`low_height_cm`) and the distance at which the ceiling reaches full height (`full_height_at_cm`). The solver turns this into a no-go area per item height.
- *Why:* this is what users can measure, and it's exact rather than an approximation in steps.

#### Keep-free zones
- `Room.keep_free_zones`: rectangles the user draws (`id`, optional `label`, `x_cm`, `y_cm`, `w_cm`, `d_cm`), inside the outline. No furniture footprint may overlap one (violation `KEEP_FREE_BLOCKED`); door and drawer clearances and the walkway may pass through it.
- Separate from `obstacles`: an obstacle is a physical thing with a height that takes up space, a keep-free zone is the user's wish that space stays empty. Using `obstacles` with kind `other` would blur that and make zones invisible to the explanation text.
- Proposed with the rest of the schema; the solver (ROO-19/ROO-51) enforces it as a hard constraint.

#### Owned furniture
- The editor (room schema) owns size and position. `mode`: `fixed` (needs a placement, must not move), `place_anywhere` (solver places it), `replace` (not in the plan).
- Wish extraction may mention owned items but doesn't define their geometry.
- `mode` is set only by the user in the editor. No agent tool can change it; choosing `replace` in the editor counts as the confirmation AGENTS requires for removing owned furniture.

#### Plans
- A plan records `room_id` + `room_revision`. When the room changes, older plans are outdated and must be re-solved.
- Catalogue items carry a `snapshot` of everything the solver and checker need, as it was at planning time: size, height, `front_clearance_cm`, `price_cents`, `delivery_fee_cents` and `price_checked_at`. So a plan can be re-checked from the plan and room alone. The plan records `catalogue_snapshot` (format TBD with ROO-18; proposal: git commit of the catalogue files).
- Only front clearance in v1, the same as owned items. Side clearances are added with ROO-18 if the catalogue shows they are needed.
- `priority` is unique across a plan's catalogue items (gaps allowed). So the revision rule ("drop the optional item with the highest number") always picks the same item, and K2 can attribute each fix to the rule or the agent.
- Verification results are structured: a `code` plus numbers (`amount_cm`, `amount_cents`). User-facing explanations insert these numbers and never generate them.

#### Budget and delivery
- `Verification.total_cents` = price + delivery fee of every catalogue item; owned items cost nothing (`Plan.total_cents()`). The budget check compares this total with `budget_cents`. The schema rejects a verification whose total doesn't match the items.
- Delivery fees are added per item in v1. When several items come from one retailer order this overstates the total, which errs on the side of staying within budget. Per-order delivery is decided with ROO-18 ("delivery aggregation").

#### Verification must match its plan and inputs
- A plan may reference each owned item only once.
- A `passed` verification requires every plan item to be placed exactly once. A failed one may leave items unplaced (`UNPLACED_ITEM`).
- `checked_at` must include a time zone.
- `Verification.input_hash` is `compute_input_hash(plan, room)`: SHA-256 over the whole room plus the plan's room id/revision, catalogue snapshot, budget, items (incl. pins and product snapshots) and placements. Preferences are left out because they steer the solver but don't change whether a layout fits.
- Before showing a plan, the API calls `can_show_plan(plan, room)`: the plan matches the room (`check_plan_against_room()`), the hash matches and the check passed. One function, so a caller can't skip part of the gate. Any change to those inputs makes the old result outdated, without relying on every code path to clear `verification`.
- The LLM-only baseline outputs the same plan format, so the same checker measures it (K1).

#### What the schema does not check
- Fit (overlaps, clearances, walkway, ceiling height for placed items). That is the solver and the independent checker.

#### Right angles
- Right angles stay a hard rule in v1. The editor only lets users draw horizontal and vertical walls. Rooms with angled walls or bay windows are out of scope and listed as a limitation in the reports. Revisit only if a room collected for the dev or test set can't be drawn this way.

#### Open questions
- Catalogue snapshot format (with ROO-18).

UI refinement (2026-11-30, Dennis request): all four walls can resize independently. Left/top drags normalise domain coordinates to the new top-left origin; the preview camera compensates so existing contents stay visually stationary. Wall-bound elements stay attached to their wall. Offset inputs are removed; dragging sets wall position. Distance labels now cover every editable element kind and remain draft geometry, not solver verification.

Hybrid UI adaptation (2026-11-30, Dennis request): use the supplied hybrid/custom-update HTML as visual references within the existing React/canvas editor. This supersedes the Add/Update-only editing behaviour above: existing edits and palette additions apply immediately; a pointer gesture is one undoable edit. Conflicting drafts remain editable with a visible warning and are always unverified. Reset restores the existing 17 m² sample after confirmation. Removing owned furniture through history also requires confirmation. Pan, zoom, pinch and grid affect only the view. Custom rectangle/rounded/oval choices are editor-only `piece_shapes` metadata; checks still use the full rectangular footprint and the shared schema remains unchanged. Backend reconciliation and verification remain pending.

Hybrid UI follow-up (2026-11-30, Dennis feedback): copy the reference SVG icons and furniture art (desk without a computer), panel structure and selected-object label. Remove the visible element list, example notes and distance summary; selection and deletion remain available through the canvas/Properties panel and keyboard. Custom pieces are created directly in Properties with three shape buttons. Conflicts overlay the canvas without changing layout. Grid starts enabled and ordinary touchpad wheel gestures zoom as well as pinch gestures. The requested 3D button is an inactive visual placeholder, not a 3D implementation or scope commitment. (Since PR #40 it opens the 3D room view; scope is still open.)

Editor refinements (2026-11-30, Dennis feedback): keep wall handles in spans clear of openings and allow clicks just outside the painted window edge. Clear floated fieldset headings before Wall inputs. Restore native number steppers, permit typed zoom percentages (40–300%), and support native gesture events alongside wheel/pointer zoom. Match palette defaults to the supplied hybrid reference; the original prototype's 17 m² room, six furniture measurements, openings and radiator already match and remain unchanged. Desk art now includes the reference's grey rectangle without a keyboard, positioned near its back edge. Add illustrative owned-item presets for a floor plant and side table; they are editable examples, not validated catalogue products.
Editor maintainability (2026-12-01, Dennis request): keep the existing components/interaction/model/drawing separation. Extract cohesive editor controls and interaction state, keep room-data changes in model functions, and share coordinate conversion and window-clearance updates. This is a behaviour-preserving refactor; the only intended visual change is a stable document scrollbar gutter so navigation does not shift between Plan and shorter steps.
Reserved areas (2026-12-01, Dennis request): explicit user-reserved areas exclude future suggested furniture, while furniture already owned may occupy them in the Plan editor. Keep the reservation geometry in the room data and blocked-area list. Physical obstacles, door swings, window height clearances, room boundaries and furniture-to-furniture conflicts remain enforced for owned items. The later suggestion/solver path is still scaffold-only; its placement enforcement remains to be implemented and tested.
Window keep-clear depth (2026-12-01, Dennis request): default new windows and the sample's demo clearance to 10 cm; retain explicitly edited depths. Furniture intersecting a window access strip now raises the standard draft conflict regardless of sill height. Exact edge contact is allowed. This supersedes the earlier below-sill exception; explicit user-reserved areas still allow owned furniture. Sill height remains measured metadata and is validated against ceiling height.
Door swing collision fix (2026-12-01, Dennis request): draft furniture collision checks and automatic starting positions now use the actual inward quarter-circle, matching the canvas drawing for all four walls and either hinge. Keep rectangular bounds only for broad-phase intersection and room-boundary checks; compare the nearest furniture point to the hinge against the door radius for the exact check. Tangent contact is allowed, as with other draft footprints. Outward doors block no room interior. This changes editor geometry only; backend solver verification remains pending.
Plan navigation gate (2026-12-01, Dennis request): disable Continue and all later-step navigation while the saved room has a draft validation error. Guard the shared step-change handler as well, so previously visited tabs cannot bypass the check. Correcting the room or Undo restores access immediately. This gate checks draft validity and does not claim solver verification.

### Design V2 merge with main (2026-12-01)

The editor imports the official generated schema from main unchanged. Its unverified draft UI currently checks the drawn quarter-circle door swing, whereas schema documentation describes a conservative square. At Dennis’s request, owned furniture may overlap explicit reserved areas in the manual draft. Future generated placements must still respect those reservations. These frontend policies require reconciliation with the backend before integration; proposed boundary reviewers: Luis (A) and Ishani (B). This merge does not change backend rules or claim a verified plan.

### Exact catalogue media and implementation scope (1 December 2026)

Media lives in an additive shared sidecar, bound to the unchanged catalogue snapshot;
image rights are distinct from source identity and planning eligibility. Exact variant
photos are references, not permission claims. Only explicit sourced compatible groups
may drive colour choices; aesthetic family labels do not prove interchangeability.

Nam resumed implementation and requested usable backend RAG support. He later allowed
only indispensable minimal frontend adaptations, isolated for review; data/backend is
the default and B's design/workflow remain owned by B. No frontend change is required
for this media slice. Proposed boundary reviewers: Nam/Luis (A), Ishani/Zishan (B), with
Dennis for any later UI adaptation. Human review remains pending. See the
[goal implementation plan](roo-101-102-plan.md).

### Picks retrieval/feedback and human boundary (1 December 2026)

Nam requested usable backend RAG support while preserving B's AI mapper, design and workflow.
One current eligible catalogue path now serves Picks/replacements/Furnish and compact grounded
facts for B's agent. It reuses actual compatible image/query vectors and source facts; Like
is soft, Pass excludes its exact variant, and code retains plan/budget/pin authority.

The independently checked authored example totals EUR304.94 for six selections. It is not
physical/UAT or live B integration evidence. Photo reuse remains unconfirmed and no current
photo is labelled display-ready; proposed themes are not human/retailer-approved facts.
The sole frontend exception is an empty wall-anchor default needed to compile PR15 with A's
schema, permitted by Nam's later minimal-necessary-change instruction. No design/workflow
change or wall-fixing permission is introduced. See [handoff](picks-rag-handoff.md) for the
remaining source/rights and B integration work; boundary review remains pending.

### Furnish Studio refinement (2026-12-01, Dennis request)

Use Dennis's supplied `roomcraft-furnish-studio.html` as the Furnish visual reference while retaining the existing application shell and shared Plan editor. The studio reuses Plan furniture art, snapping, measurement labels and draft collision checks. Rejected edits preserve the saved layout and highlight affected furniture. Furniture adjustment and owned-item removal confirmation are inline; Furnish opens no dialogs.

The product panel contains 16 explicit mock fixtures with copied reference images, store links, store/category filters and mock finish preferences. Only newly added mock furnishings appear in its In plan list. Fixtures have no prices or verified clearances, stay separate from the measured room and never enter production catalogue/solver input. Asset provenance and the whole-centimetre rounding of FELIA's mock height are documented beside the images.

The AI Assistant is scripted preview UI: sample prompts, product attachments and dummy replies. Let AI choose tries two fixed mock products through code-based draft placement checks; no model decides geometry or budget. Product drops into a photo record only the selected source file and product choice, with an explicit unavailable-rendering message. Photo mapping and furnished-image generation remain backend work. Side by side shows the original photo beside the editable room; 3D remains inactive. (Since PR #40, 3D opens the 3D room view.)

Furnish simplification (2026-12-01, Dennis feedback): remove the Furniture adjustment form, name/dimension editing, resize handles, Adjust, Preview, Sample reply, Mock collection and the visible Unverified draft footer from this studio. These removals do not change its unverified draft status or enable Review verification. Keep fixed-width rotation controls, pinning and minus/removal actions with new products in In plan. Confirm every removal inline, including mock products; keyboard minus follows Delete. Retain the full toolbar in photo views and add image-only zoom/pan/fit. The clickable Furnish 3D tab opens a placeholder, not a 3D renderer. Room-to-chat pointer transfers attach the saved furniture without committing the movement; native canvas image dragging is suppressed so the pointer gesture continues. Errors overlay the room without shifting the rotation controls.
Furnish simplification (2026-12-01, Dennis feedback): remove the Furniture adjustment form, name/dimension editing, resize handles, Adjust, Preview, Sample reply, Mock collection and the visible Unverified draft footer from this studio. These removals do not change its unverified draft status or enable Review verification. Keep fixed-width rotation controls, pinning and minus/removal actions with new products in In plan. Confirm every removal inline, including mock products; keyboard minus follows Delete. Retain the full toolbar in photo views and add image-only zoom/pan/fit. The clickable Furnish 3D tab opens a placeholder, not a 3D renderer. (Since PR #40 it opens the 3D room view.) Room-to-chat pointer transfers attach the saved furniture without committing the movement; native canvas image dragging is suppressed so the pointer gesture continues. Errors overlay the room without shifting the rotation controls.
### Backend platform and exact checkout bytes (2 December 2026, Nam’s feedback goal)

Catalogue acquisition remains POSIX-only and must never run without advisory locking/no-follow opens. Imports/help remain portable; unsupported acquisition fails before outputs or requests. Windows users can run the complete workflow in WSL2. A native Windows CI smoke checks schema/import and a CP-SAT solve; it does not establish the full acquisition suite or fix an unidentified local DLL failure. Catalogue JSON and acquisition source identities use LF checkouts even with core.autocrlf=true. See [setup](backend-setup.md).

### Shared intake and unmet requirements (2 December 2026, Nam’s backend feedback goal)

Intake request/response shapes move into schema with backward-compatible API imports. Wardrobe remains a distinct requirement; a clothes rail is an explicitly reported alternative. Unsupported must-haves cannot be silently dropped. Only a caller-supplied category mapping to measured retained owned IDs may satisfy ownership; model-extracted categories alone do not. Budget/geometry remain outside the intake model request. Proposed boundary reviewers: Nam/Luis (A), Zishan/Ishani (B); review pending. See [boundary handoff](intake-catalogue-boundary.md).

### Backend feedback completion boundary (2 December 2026, Nam)

Nam chose backend/catalogue work only. The existing agent now has a real catalogue search/selection adapter; intake reads the configured source vocabulary, while request-time eligibility remains separate. Current exclusions and unmeasured ownership cannot silently remove requirements. The priority conversion preserves the established agent/solver conventions. No UI adaptation, new agent tool, catalogue approval without evidence or theme-assignment filtering was introduced. B owns live cards/state/Furnish wiring, and humans supply missing installed specifications/permission and UAT. See [review handoff](pr-feedback-handoff.md).


### Parked spatial-room-v2 window overlap correction (4 December 2026)

Nam's review-resolution pass preserves optional Feng Shui outside the critical merge
path. The [PR #22 diagonal-window finding](https://github.com/SomethingGenAI/RoomCraft/pull/22#discussion_r4797685394)
is corrected on an isolated branch: a window conflicts only when a positive-length
part of the confirmed headboard edge simultaneously overlaps its wall projection
and the inclusive configured near-wall band. Requiring the entire headboard edge
to be near the wall incorrectly missed this case. Whole-edge wall support, hard
verification, weights and policy thresholds stay unchanged.

Exact integer/square-root comparisons are shared only by the soft objective and
its score; the independent hard checker remains separate. This correction does
not promote optional work into the active application, change a shared contract
or establish Feng Shui efficacy or a KPI. See [scope and regression cases](feng-shui.md#parked-diagonal-window-correction-4-december-2026).

## 4 December raw development baseline publication

Publish byte-preserved existing development baseline inputs, prompts, raw calls
and grades separately from the lean ROO-22 core evidence slice. The saved
29 November run remains zero passing raw layouts out of three requests for one
room, with its original US$0.00961050 reported-token estimate. Do not repair or
reinterpret historical failures as a paired real-agent or final KPI result.

Preserve the historical 58/60 engine requests and summary; sanitize only the
22 private absolute input-file keys in that run's manifest, retaining both hashes
and every digest value. Null historical optional-schema fields remain in raw
baseline records even when a current lean replay validator rejects them.
See [publication evidence](../evaluation/evidence/README.md). No production policy,
held-out access, new call, prompt promotion or final-evaluation acceptance follows.

## 3 December review correction: release context and bounded recovery

Nam authorised this correction for A implementation; A owners Nam/Luis and B owner
Ishani must review the changed contract. Verification.context_hash binds the full
trusted policy, products, access, delivery, required items and pins. Legacy records
remain readable but cannot pass can_show_plan without a new context-bound check.
The existing independent checker context serialization is moved into the shared
schema, retaining its byte identity; solver predicates remain independent.

Unresolved search is unknown feasibility. Recovery may remove an eligible optional
item and retry within at most three revisions, without inventing a geometric cause.
Without an adapter, code may remove up to three eligible optional items, one per
revision. Time and candidates remain one total request allowance. The initial
apportioning across rounds is superseded by Nam's 4 December correction following
Luis's re-review: every solve gets the full remaining allowance, including the first
attempt. Exhausted time/candidates stop before any removal or adapter call; only work
actually left over can fund a revision. Early unresolved results may request a
substitution with feedback explicitly labelled unknown feasibility. If the adapter
returns no proposal, recovery stops with the original timeout/search-limit outcome;
it does not claim a proven substitution need. Invalid input and errors still stop. These code
corrections do not establish human source validation, live integration or K2 results.

Furnish pieces after a room change (2026-12-04, Ishani, follow-up to PR #15): opening the 17 m² example from the Plan page now clears the added Furnish pieces, as Create my room and Reset already did, so pieces from the previous room never land on the new one. Furnish edits are rejected only when they add a new draft problem; an edit that removes or moves pieces while an existing conflict remains is allowed, so a conflict can always be resolved. This is still a draft check, not verification.

### Manual Plan/Furnish audit follow-up (2026-12-05, Dennis request)

Stack the confirmed UI corrections on Ishani's PR #52. Draft recovery compares every conflicting object pair with stable issue codes, and reserved conflicts include the zone identity. History restores pass the same current pin/conflict checks as direct edits; deleted pin identities remain available for Undo until the room is replaced. Plan and Furnish editor instances stay mounted across planning steps to retain their history, camera and scripted conversation. An external room revision invalidates stale history; room replacement resets both editors.

The manual draft placer searches whole-centimetre positions within the existing 850 cm input limit and tries a 90-degree footprint only when the default orientation has no free position. It does not choose products or change dimensions. Radiator wall identity and cumulative coordinate-origin shifts are editor metadata, alongside existing piece shapes, with no shared-schema/API change. Origin shifts apply equally to separately stored mocks, including pinned pieces. Door swings also exclude physical radiators. Invalid displayed room measurements block onward navigation; Review additionally checks the combined owned/mock draft. Split-view zoom/fit follows the photo or plan pane last used, retaining the photo target when switching from Photos to split view.

These remain provisional editor checks. There is no model/provider, production catalogue, solver, verified-plan display or photo-mapping integration in this correction. Preserve the existing owned/reserved-area exception in the manual draft; backend reconciliation remains pending as documented above. This records the requested implementation, not team acceptance or real-user UAT.
## 4 December development evidence publication

Publish the saved 60/60 development engine run and its source diagnosis with exact
denominators and unchanged artifact bytes. Repeated release checking is consistency
evidence, not another independent K1 experiment. The original source-policy audit
passes 20/20, while the unchanged product diagnostic passes 5/9 representable layouts
and 11/20 remain unrepresentable after conservative integer-centimetre conversion.
Access-side probes are counterfactual diagnosis only; they authorize no production
access exception or checker relaxation. Faithful source coverage remains an unmet
proposal requirement for team review. See [evidence](../evaluation/evidence/README.md).

Keep raw baseline development evidence on the compatible ROO-40 branch, preserving
responses, historical failures and original grades. Publication is offline and
does not authorize new calls, held-out access, final evaluation or a freeze claim.

## 4 December full-allowance development remeasurement

Following core `edd3e60`, the explicitly authorized existing 60-request development
benchmark was run once with unchanged cases, input hashes and 3-second/40-candidate/
one-worker/seed-zero limits. It releases 58/60, compared with the preserved earlier
60/60. Two gen001282 slope requests retain their optional wardrobe; two gen003715
radiator requests exhaust all candidates before optional removal and remain unknown
feasibility. Both effects are reported; no cases, limits or production predicates
were tuned to restore the earlier count. This evidence does not approve a policy
change or demonstrate final K1/K2/K6. The source diagnostic and raw baseline history
remain unchanged. See [comparison](../evaluation/evidence/README.md).

## 4 December bounded recovery candidate reserve

Nam requested implementing Luis's remaining PR16 recovery follow-up. Preserve the
full initial candidate allowance and expose `max_recovery_candidates`, default 0 in
the common schema, as an additional pool shared by all revisions. The application
configures five extra candidates through `PLAN_MAX_RECOVERY_CANDIDATES`; the existing
development CLI leaves its default at 0 and accepts an explicit reserve. Total
candidates are bounded by initial plus reserve, the deadline never restarts, and
must-have/owned/pinned protections and the three-revision cap remain unchanged.
Exhausted search remains unknown feasibility. This supersedes the earlier statement
that candidate exhaustion always stops before any removal.

On the unchanged 60 development room/selection/context/budget inputs, initial 40
candidates plus reserve 0 reproduces 58/60; reserves 5 and 10 each produce 60/60.
Initial 20 plus reserve 5 also produces 60/60, with all 38 initial successes and
38 retained optional items. Five is the smallest tested nonzero reserve, selected
for the development application; smaller nonzero values were not compared. These
runs vary explicit candidate limits. Legacy hashes match only after excluding the
new reserve field for the 40-candidate comparison; new full request hashes remain
different. No held-out, physical, model or final KPI result is inferred. See
[raw development comparison](../evaluation/data/dev-core-recovery-2026-12-04/README.md).
Boundary reviewers: Nam/Luis (A), Zishan/Ishani (B); human/combined-head acceptance
remains pending. Earlier evidence and author claims are preserved.

Review integration with main (2026-12-04): use the validated Ideas budget in Review instead of the earlier default-only App integration. Preserve main's normal document flow for laptop-height pages, which supersedes the earlier Review-specific fixed-height exclusion.

Review PDF page split (2026-12-04, Dennis request): supersede the earlier single-page
reference layout. Give the room its own first A4 page: concept, room measurements,
full-width 2D plan and supporting idea notes. Begin furniture selection, budget and
costs on page two, with larger product images and more table spacing. Long shopping
lists can continue onto further pages without truncation. Screen Review is unchanged.
This update is local for review; Dennis explicitly requested no direct push.

Review provenance labels (2026-12-05, Dennis request): label the fixed concept, style and
ideas copy (Demo) on screen and in the PDF, including the fixed Scandinavian room style.
Do not claim agent authorship until actual agent output supplies the content. For the
explicit unverified mock preview, show "Sample prices, not verified" beside screen totals,
above the PDF shopping list and in the PDF page footers. A verified Plan does not get the
sample-price note. This supersedes the earlier request to hide the preview-price warning.

## 3 December: live catalogue storage and minimal UI integration (Nam)

Nam authorized real catalogue data in the existing Picks/Furnish UI while preserving
Dennis's design, with Neon development imported first and local PostgreSQL second.
Reuse immutable JSONB catalogue storage and the existing in-memory cosine recommender;
store snapshot-bound media/vectors in one immutable retrieval bundle, published atomically
with expected-current pointers. No new vector database or fictional runtime fallback.
Only current eligible variants supply display/solver facts. Unconfirmed image rights
remain explicit and supply no display URL; database import does not grant permission.

Shared owners: Nam (A), Zishan/Ishani (B), Dennis for UI review. Nam also authorized
up to EUR5 total for image-plus-sourced-text embeddings, a development comparison and
small live smoke tests. The image-only vectors stay intact; no paid call or promotion
has occurred yet. This allowance excludes final held-out/KPI/baseline runs.

## 3 December: optional sourced image/text embedding profile (Nam)

At the historical 0df1623 head, this source-gate slice did not include the separate profile implementation. The 4 December review stack now combines that prerequisite; this does not promote the live recipe.

Nam's authorized amendment is implemented as the optional
`image-sourced-profile-retrieval-v1` recipe, with bounded source-only canonical descriptors,
actual descriptor/image hashes and content-bound cache reuse in the existing producer.
Legacy image-only vectors/receipts/bundle identities remain intact. One immutable retrieval
bundle holds one exact recipe; query/feedback/index compatibility fails closed. No second
vector database or new agent tool. Shared owners: Nam (A), Zishan/Ishani (B); human review
pending. Aggregate multimodal token accounting uses the higher modality tariff as a
conservative upper bound when the SDK lacks a modality split.

The [20-query provisional dev set and predeclared scorer/promotion rule](product-profile-embeddings.md)
were authored before observing real ranks. No paid call, shared database mutation, enriched
production catalogue, promotion or held-out/KPI measurement occurred in this implementation.
Parent/team owns the shared EUR5 allowance, live comparison and any later promotion.

## 3 December: planning backend integration hardening (Nam)

The PR44 service remains the sole planning HTTP/backend loop. The request owns its lazy
Gemini transport and closes it, while the existing shared generation/embedding ledger owns
all attempts within that request. Cheap catalogue-feedback, owned/pin and unsupported-need
checks precede producer construction. Query producer model/revision/dimensions/recipe come
from the actual runtime embedding space, including optional image_text profiles.

Generation has a configured complete input-byte/output/candidate bound, SDK retries are
explicitly disabled, and generation/embedding attempts share remaining request time.
Cut-off model output is incomplete. Stateless prior positions remain user constraints and
never prior acceptance evidence; retained owned/pinned ID collisions are invalid input.
Fit/budget/revision rules and the existing independent release check remain code-owned.
See [backend review and sourced configuration](planning-boundary-review-2026-12-03.md).
Boundary owners: Nam (A), Zishan/Ishani (B); changed-head human review and paid/live acceptance
are pending. The parent-managed EUR5 authorization is separate from per-request accounting.

### 4 December follow-up: planning client lifetime

Zishan's PR48 review identified that the request-scoped client above reset primary-model
cooldown between HTTP requests. The app now lazily retains one GeminiClient across planning
requests and closes its initialized SDK transport at app shutdown. Initialization and close
are locked; generation remains concurrent. Each request still constructs its own cost ledger
and passes its deadline through the existing planning service and ledger-bound client view.
There is no shared session/global allowance or new planning loop. Unsupported requests and
manual verification still need no provider construction. Runtime configuration changes require
an app restart so the shared client's key/tariffs cannot disagree with request accounting.
This supersedes the earlier transport-lifetime choice only; fit/access/budget release, retry,
model and deadline rules remain in the existing code. Owners: Nam (A), Zishan/Ishani (B);
changed-head review and combined live acceptance remain pending.

## 3 December: deterministic manual Furnish checks (Nam)

The user's necessary UI-integration authorization requires checking manual catalogue edits
without paying for generation. Add POST /api/plans/check with the existing PlanResponse and
ManualPlanRequest wrapper. The candidate accepts either an existing untrusted Plan or an
ID-only ManualPlanDraft; catalogue cards do not contain complete solver snapshots and must
not invent them. This small refinement preserves full-plan compatibility and permits initial
manual drafts without depending on an agent-generated plan.

Rebuild all catalogue/price/delivery/requirements/owned facts from the current request and
validated runtime. Hold exact user geometry through the existing independent checker (the
same path used for placement previews), preserving declared pins and binding fresh final
verification to actual user pins. No temporary solver pins, model calls, competing agent loop,
automatic rearrangement or storage are introduced. The existing agent solve/verification
flow remains intact. See [the exact manual-check payload and rules](manual-planning-check.md).
Boundary owners: Nam (A), Zishan/Ishani (B planning), Dennis (B frontend); human changed-head
review and browser acceptance remain pending.

### Bounded catalogue/Furnish frontend integration — 3 December 2026

Nam's catalogue UI scope amendment authorizes source data and planning wiring while preserving
Dennis's design. Furnish reuses CatalogueProductView and the existing renderer/panels; generic
studio products/finishes remain isolated test fixtures. Catalogue visual overlays stay separate
from Room.owned_items. The existing drawing-status band now remains visible in Furnish, and
owned-piece controls accept explicit category/access-side confirmation without inference.

Generation reuses shared intake and PlanRequest/PlanResponse; manual actions consume B's shared
ManualPlanDraft/check endpoint. Exact colour changes transfer corresponding Likes, invalidate
verification and check the new SKU. Only backend verified responses bound to current inputs
supply acceptance, totals, facts and shopping lines. No backend implementation, model tool or
new product schema was authored in this frontend slice. Runtime choices remain transient; no
new plan storage or consent mechanism was introduced. Nam owns this integration (A); Dennis's
frontend review and B's combined-boundary review remain pending. Evidence and remaining limits:
[UI integration checks](testing/furnish-catalogue-ui-2026-12-03.md).
## 3 December: actual image/text development run and shared allowance (Nam)

The optional profile recipe now has 80 real image-plus-sourced-text Gemini vectors and
two registered 20-query development runs. Labelled precision@5 is equal (41/90 slots,
45.56%); required-category recall is 86.57% image-only versus 88.43% profile. The labels
are provisional and AI-authored; this does not establish K4, human style preference or
held-out performance. [Raw evidence](../data/catalogue/product-profile-dev-2026-12-03/README.md).

Nam authorized EUR5 total for this pass. The same ignored POSIX operator journal persists
reservations before calls and rejects allowance/configuration resets; interrupted usage
remains charged. Accounted spend including the initial probe is EUR0.0155208245 at
USD-to-EUR 0.97, a conservative estimate rather than an invoice. This allowance excludes
final KPI/baseline runs. No new retailer image fetch, photo grant or database promotion
occurred in the run. The November image-only export stays intact. Human label review and
Nam's beta-default preference remain pending; publication alone changes no current bundle.
## 3 December: affirmative exact-photo permission assertions (Nam's round-7 scope)

The authorized PR27 review fix requires explicit sourced licence/written-grant basis,
an affirmative operator assertion, intended RoomCraft use/audience and reviewed conditions,
bound to the exact SKU/photo URL/hash. Original-URL display, rehosting and derivative display
are distinct. Code enforces structured assertions and exclusive expiry; it cannot adjudicate
rights or supply human approval. All 80 IKEA rights stay unconfirmed. The new absent grant
field is omitted to preserve old media/bundle identities; no image delivery pipeline changes.
See [the contract and human/B handoff](photo-permission-gate.md). Shared owners: Nam (A),
Zishan/Ishani (B), Dennis rendering review. This is an enforcement decision under the existing
scope, not a new permission grant or the still-needed team/source choice of permitted image use.

## 3 December: live bundle rebinding after reviewed commercial renewal (Nam)

The source-gate integration uses the existing immutable bundle importer for reviewed price/
stock changes. --rebind-from-bundle copies archived media/rights/vectors, changes only the
catalogue/media snapshot binding and validates against the new catalogue before atomically
publishing both expected current pointers. Image/variant changes fail; profile-aware
validation also requires unchanged descriptor input. It never renews observation dates,
approvals or photo bytes. Changed source content requires reviewed matching sidecars.
The catalogue-only store remains usable for isolated workflows, but is not the live API
renewal path. Concurrent changes and publication failures retain the previous consistent
head. Human/operator approval remains a separate content-bound source assertion.

Independent agent review additionally reproduced an old-media configuration-note mismatch.
Rebinding now requires identical product sets, structural/configuration/image fields,
policy and delivery records; only product price, availability and approval may differ.
This prevents a commercial renewal from becoming structural review.

## 3 December: catalogue manual-draft and identifier corrections (Nam)

Real source/browser checks reproduced duplicate Picks SKUs after overlapping colour
replacements, and IDs exceeding the shared ASCII/64-character contract for German titles.
Occupied colour choices are disabled and state transitions preserve distinct cards/feedback.
New element IDs retain bounded ASCII prefixes plus UUIDs; exact product IDs stay separate.
Canvas captions omit variant suffixes; cards retain full source identities and descriptions.

An initial manual basket missing must-haves remains visibly unverified so the user can add
its remaining pieces. This exception applies only before any plan has verified and only to
the explicit missing_must_have rejection. Once a plan has verified, required-item removal
still reverts. Geometry/budget/source/pin failures never release a plan. The real Neon manual
path passed desktop/mobile with synthetic entered dimensions; live generation encountered
HTTP504 and remains incomplete. No source/physical/human approval is inferred from tests.

## 4 December: reuse interpretation and retain cumulative furnishing intent (Nam)

An unchanged retry reuses the completed typed intake profile, including after a provider
outage. New chat wishes are appended to the same Ideas context; established must-haves
are passed as explicit intake choices so later interpretation cannot silently discard them.
Changing style reinterprets taste while retaining that context. Editing the original Ideas
wishes/must-haves starts a new context; resetting clears it. Hard-source/fit/budget checks
still run afresh for every plan and manual edit. Cached interpretation is not verification.

The existing previous.change_request supplies the newest edit once; cumulative wishes are
retained for later retries. Known wish/colour count and text limits are checked before paid
intake. This removes redundant calls and stale intent, not the remaining live generation
or overall first/edit latency acceptance. Shared owners Nam(A), Zishan/Ishani(B), Dennis UI
review. No layout/CSS, new tool/session service or prompt promotion is introduced.
## 3 December: intake completion guard (Nam)

After inspecting B44 head b708670 (its cold planning-client fix is already separate), the
JSON intake adapter still discarded generation finish status. GeminiJsonLLM now releases
text only for STOP, using the existing LLMError for every cut-off, blocked, unknown or
missing-status answer. This runs after GeminiClient has settled the sent attempts, preserving
known charges or unknown-usage reservations and the actual retry/fallback request count.
An incomplete response is not retried as malformed JSON. No prompt promotion, model loop,
shared schema or placement/budget rule changes are introduced.

Boundary owners: Nam (A integration), Zishan/Ishani (B intake/planning). The corresponding
adapter/service/HTTP regressions are offline, synthetic provider outcomes. Human changed-head
review, end-to-end browser/real-database acceptance and KPI evaluation remain pending;
root owns the separately authorized frontend history/cache and live-acceptance work.
## 4 December: unused theme prototype outside the application path (Nam)

Nam's accepted core-first review scope parks the unused proposed-theme schema, coverage
helper, hint JSON and isolated tests outside the active application. They had no planning,
recommender or frontend consumer; only package exports, schema generation and their own
tests referenced them. PR28 and its source commit remain intact. The dated catalogue gap
analysis stays in the app documentation with immutable archival links and no claim of
current eligibility or human style approval.

Source attribute tags, actual image/text embeddings, retrieval/feedback/RAG, catalogue/media
provenance and mandatory fit/budget verification are unchanged. No new model tool, hard
theme filter, catalogue observation, approval or prompt version is introduced. Shared
owners: Nam (A), Zishan/Ishani (B). Human review remains pending; optional revival needs
the existing vocabulary/source decision and fresh consumer/quality checks.
## 4 December: price observations in catalogue and shopping lines (Nam)

The existing Picks and Furnish text now shows source price-check dates without a layout/CSS
change. A complete-product catalogue card uses the oldest observation among its base and
required purchases. The additive ShoppingLine.price_checked_at is optional for compatibility;
current server output copies each trusted purchase date or single-product snapshot date.
Missing legacy dates display as unavailable; neither plan time nor source renewal becomes a
fabricated component date. Shared owners Nam (A), Zishan/Ishani (B); Dennis reviews rendering.

Inspection disproved the suspected duplicate-root renewal defect: compile_assembly already
charges the refreshed base once, rejects self-purchases and retains dated component prices.
An executable valid-assembly regression confirms that behavior, including an older component
observation. No renewal, source approval or commercial policy was changed in this slice.

## 4 December: optional Gemini thinking setting from actual cut-off evidence (Nam)

A real synthetic-room intake returned MAX_TOKENS: 1,963 thinking tokens and 71 output
 tokens under the unchanged 2,048-token cap. The completion guard rejected its truncated
JSON. Google's documented thinking controls list low/medium/high for gemini-3.8-flash
(default medium): https://aistudio.google.com/docs/thinking, checked 4 December.

LLM_THINKING_LEVEL is now optional configuration. Unset preserves provider/caller defaults;
a configured level preserves tools, disabled automatic dispatch, one candidate and the
existing output, timeout and spend bounds. Nam's ignored local environment uses low for
bounded development smoke only. No prompt, global default, fallback or budget was promoted.
A same-brief retry completed intake in 4.25s and a verified plan in 20.80s, total EUR303.98.
That single development case is not prompt-quality, UAT or K6 evidence. A later pinned
cheaper-desk edit failed after a solver timeout/provider HTTP400 and remains under diagnosis.
Owners: Nam (A integration), Zishan/Ishani (B provider/planning); human review pending.


## 9 December: LLM_THINKING_LEVEL=low in production and .env.example (Luis)

On production, chat follow-ups often failed with "The language model is unavailable. Try
again." It is the same cause as the 4 December entry above: with no thinking level, Gemini
spends almost all of LLM_MAX_OUTPUT_TOKENS=2048 on thinking, the reply is cut off, and the
completion guard rejects it. Luis's local check: 10/10 follow-ups succeeded with low, 3/10
failed with the setting unset (development smoke, not K6 or UAT evidence).

Decision: set LLM_THINKING_LEVEL=low for Vercel Production and Preview (set and production
redeployed on 9 December) and make low the documented value in `.env.example`. The output cap,
spend bounds and LLM_ATTEMPT_RESERVE_EUR=0.04 are unchanged, and no prompt was changed. Not
yet confirmed on production after the redeploy. Human review pending.

## Retained 2 December catalogue review notes

These dated proposals/access observations are preserved from the current published
PR17 lineage. They are historical: the current database bundle integration supersedes
the JSON-only storage proposal, and official presentation dates are now recorded in
[midterm announcement](midterm-announcement-2026-12.md). No historical note below grants
source/photo permission or declares a later proposal implemented.

- 2 December, ROO-105 / Luis's catalogue review: target a useful **100-selection active
  bedroom/study catalogue**, within the proposal's 80–120 range. Proposed mix: beds 12,
  desks 12, chairs 12, wardrobes 8, shelves/bookcases 10, drawers 8, bedside/side tables 12,
  other seating 8, coffee/dining tables 6, lamps 6, rails/other 6. Nam owns the data work;
  Luis reviews A coverage and Zishan/Ishani review category compatibility. Target before
  the midterm freeze; the official date remains unconfirmed (ROO-22 currently targets
  8 December). This is a proposed future mix, not 100 approved products or permission to
  delete current useful entries before replacements are eligible. Prioritise new useful
  families and affordable combinations over colour variants. Storage facts and a second
  retailer remain ROO-104/106 dependencies.

- 2 December, ROO-107: retain sourced colour/material exclusions and image/text embedding
  ranking; PR28's Scandinavian/minimal/cosy/industrial themes remain proposed audit labels,
  not runtime hard filters. Nam proposes this existing four-theme vocabulary for B's wish
  examples, with subjective product labels requiring human review. No second taxonomy or
  mandatory theme-tag gate; Zishan/Ishani alignment remains open.

- 2 December, PR19 storage deviation: image vectors currently live in a versioned JSON
  artifact plus local cache and are loaded for in-memory cosine ranking, instead of being
  stored alongside products in PostgreSQL as proposed. Keep this bounded 80-product path
  for the beta, pending team acceptance. Snapshot/model/image hashes prevent stale joins;
  operators must deploy the compatible vector file with catalogue updates. Missing or
  incompatible vectors exclude retrieval hits. A database move is not required for this
  review pass. Owners Nam/Luis (A), Zishan/Ishani (B); Neon population remains ROO-35.

Awaiting review; move to Accepted when approved.

- Beta catalogue policy: Nam authorised a 60 cm walkway, 200 cm standing headroom, 60 cm chair pull-back, explicit one-person bed access of 80 cm on one long side, 30-day freshness and self-transport planning with unconfirmed store stock. The catalogue default still reserves both bed sides unless that profile is chosen. These are provisional use/demo rules, not retailer measurements. A owner Nam/Luis; B reviewer Ishani. A+B acceptance and physical validation remain pending. The three-product illustrative file retains its dated 80331 availability and exact-basket quote; #19 provides general delivery tariffs, with broader stock evidence tracked in ROO-35.

### Retailer access review (2 December 2026)

An AI-assisted Chrome review inspected [IKEA robots.txt](https://www.ikea.com/robots.txt),
[IKEA terms index](https://www.ikea.com/de/de/customer-service/terms-conditions/) and
[Impressum](https://www.ikea.com/de/de/customer-service/impressum-pub8c45c280/), plus
[JYSK robots.txt](https://jysk.de/robots.txt) and [AGB](https://jysk.de/agb). The generic robots
groups do not disallow the simple product URL paths used by the adapters, but disallow
search/filter/cart/account or infrastructure paths. IKEA has stricter named-bot groups.
Robots rules must be checked for the actual agent/path and are not a licence to reuse data.

The inspected terms concern purchases/services and privacy; no observed grant establishes
RoomCraft scraping, product-photo rehosting or derivatives. Permission remains unresolved.
ROO-55 contains a no-browser-scraping note, while Nam earlier authorised source research;
the team still needs to agree the permitted operating method under ROO-35/106. No retailer
contact or rights approval occurred. Use existing evidence and permitted sources; do not
extend automated acquisition or turn robots access into an approval claim.

A saved successful 28 November HTTPS acquisition is linked from
[the operator README](../data/catalogue/refresh.md). Its hashes were rechecked on 2 December.
This is historical access evidence, distinct from live source freshness and human review.
Boundary owners remain Nam/Luis (A), Ishani (B); the PR owner list should match.

## Operator maintenance workflow — 4 December, Nam

Nam authorised a focused operator workflow around existing acquisition/parsing, source
review, expiry and immutable bundle storage. Saved HTML/DOM/JSON may enter offline staging
with an explicit exact URL, actual aware capture time, byte hash, completeness assertion
and capture operator; no HTTP success or source permission is inferred. Price-only saved
page renewal shares the existing structural checks and keeps all separate evidence dated.
Batch results/reviews are published atomically and never overwritten; missing tasks resume,
failed tasks remain failed. Preview reads the selected database; publication requires
explicit apply and both expected heads. Changed structure/configuration/product sets need
matching media/vectors rather than rebinding. These are private operator inputs, not a new
agent tool or shared UI/schema change. Luis retains ROO-35 operating/cadence/permission
coordination; Thanh retains full embedding/retrieval leadership; B contracts/UI stay as is.
Source-access choice, actual human review/rights and proposed cadence remain open.

## Current review integration — 4 December 2026


Luis approved core PR16 at edd3e60 and merged it at 7be5fd5. His review accepts
the documented centimetre-diagnostic limitation; scope extras and previous-position
stability remain follow-ups. His new exhausted-budget recovery finding remains open
for a separate dev-backed allowance decision; the current run records 58/60 rather
than changing constraints or labelling unknown feasibility impossible. Current PR17
7f23905 contains the squashed refresh/ranking prerequisites. This application merge
preserves its alternative-search placement-count/error rules and UTF-8 output fixes
alongside the current profile provenance, manual release gate and bounded orchestrator.
No catalogue/source dates, source approvals, live recipe or model defaults were renewed.

## 4 December 2026 — advisory placement stability after edits

Nam requested Luis's movement-minimisation follow-up in the round-8 review goal.
`solve_layout(..., previous_placements=...)` now accepts shared `ItemPlacement` poses
as advisory input for exact retained identities selected by the application. They do
not create pins, establish previous verification, or supply product facts. The caller
must match the retained item and product identity; replaced/removed products receive
no prior-pose term. Hard geometry, access, pins, catalogue/budget and independent
release verification stay unchanged.

Movement cost is Manhattan centimetres plus one configured access-grid step for a
facing change. For `n` valid movable prior poses, the maximum movement cost is bounded
by `n × (room width + room depth + grid step)`. Multiplying the integer explicit
preference score by one more than that bound makes every one-unit preference
improvement outrank all possible movement cost. The existing time/candidate limits
still bound solving; a verified feasible result need not be a proven objective optimum.

The grid fallback retains this combined objective when advisory poses exist, so it
can also prefer stable positions without losing explicit-preference precedence.
Without prior poses, its existing feasibility-only behavior is retained. Fixed poses
remain exact, including off-grid pins. Duplicate, removed and out-of-bounds advisory
poses add no objective; a mutated pose violating the shared schema is rejected.
This records implementation policy under Nam's requested scope, not physical/UAT
evidence or a new A/B approval. Proposed boundary reviewers: Nam (A), Zishan/Ishani (B).

## 4 December: forward prerequisite integration and teammate handoff

Nam requires later corrections to be delivered explicitly to owners who consumed earlier
published A components. Current main and catalogue history are merged forward through
A45 into the application; the app never becomes a prerequisite of its own foundation.
Optional theme PR28 is removed from the required PR29 -> PR27 review edge and preserved
in its original branch/history. B/Thanh owners consume ordinary published A updates; Nam
will provide exact heads, absent fixes and validation in comments rather than pushing
into their branches. A published component is not the completed review goal.

The existing historical 2 December proposals above preserve catalogue mix, vector-storage
and use-policy notes. The incoming foundation's full earlier wording is retained in
[its immutable decision history](https://github.com/SomethingGenAI/RoomCraft/blob/ef4ba9bfc21f980eaf0f4e0cd1a366786cb705e8/docs/decisions.md).
Current database integration supersedes its JSON-only proposal. Current recovery preserves
the full initial allowance plus one explicit additive reserve within the same deadline;
old apportioning and no-reserve descriptions remain historical. Source dates, approvals,
photo grants and proposal/KPI evidence are unchanged. Owners: Nam (A), Zishan/Ishani (B);
Thanh leads embeddings/retrieval through ROO-55, with prior contributions retained.

### 4 December: published forward prerequisites

Zishan's new main -> PR33 -> PR34 -> PR35 request is implemented with ordinary merges.
Published heads are PR33 f9b8355, A34 8afea9d, A35 ba0e4c2, A45 0fbe482, A46 b885a5e
and A47 cffd0d2. The application consumes these forward; B/Thanh branches remain owner-
controlled and do not automatically receive later A fixes. Current local checks passed,
with final CI/handoff recorded separately. Earlier foundation notes remain in
[the retained prerequisite history](https://github.com/SomethingGenAI/RoomCraft/blob/cffd0d25ce4463a1f3d46a65d5ed02bcbcc17be5/docs/decisions.md).
No source dates, grants, recipe default, dimensions, price or hard checks are changed.

## 4 December: bounded complete tool batches at token limit (review proposal)

Nam's review implementation distinguishes a complete code proposal from completed model
prose. MAX_TOKENS may continue only when the chosen candidate contains the exact returned
bounded calls, no continuation/partial metadata is present, every call is accepted, and
this round supplied the current selection and explicit preferences. Missing/rejected/
oversized/stale batches remain incomplete; JSON tasks retain STOP validation. Late calls
and deadlines crossed during tool work remain blocked. The existing trusted construction,
solver, fit/access/budget and current-source release checks remain mandatory.

This responds to Zishan's 19:14 UTC PR48 review; B review of this proposed policy remains
pending. No new agent tool, prompt/model promotion, geometry or budget authority is added.
### 4 December: actual edit-request accounting and shortcut routing

The API service owns one K2/K6 request record after final catalogue release eligibility,
including preflight, embedding, interpretation, solver and release-check elapsed time.
Standalone plan_room callers retain default logging and ledger binding. Its additive
ledger_bound and log_request options let the service bind the trusted adapter once
before embedding and suppress the earlier intermediate log. A missing, broken or invalid
binding view returns agent_unavailable / planning_ledger_binding_unavailable before paid
work; known invalid must-have/owned/pin/feedback/access input still stops before binding.
The adapter owns the actual charge; structural capability checks are not proof that an
arbitrary custom implementation charges correctly.

JSON interpretation results, including rejected/late replies, retain their actual usage
internally. The common record keeps llm_calls as returned answered calls and adds
llm_requests for answered plus failed attempts; unknown retry costs stay reserved.
Actual alternative statuses/candidates and code resolution are recorded without invented
agent/revision rounds. Prompt, answer and provider exception content are not logged.
These development regressions are not final K2/K6 results or human K3 acceptance.

The deterministic cheaper path accepts only conservatively routed single-swap requests,
with typed target checks and current source, expiry, pin, Pass/dislike, prior preference,
complete-item price and delivered-total safeguards unchanged. Compound, negated and other
edit requests use Zishan's existing agent loop and the same mandatory solver/checker path.
This routing is not a general intent classifier and does not guarantee that every generic
edit is semantically satisfied; K3 human ratings remain required. No extra agent tool,
competing planning loop, model/prompt change, UI edit or source-fact change is introduced.
Owners: Nam (A accounting/verified alternative boundary), Zishan/Ishani (B agent and
application handoff). Changed-boundary human/B review remains pending before merge.

### 4 December: embedding overrun review disposition

Zishan's PR42 question about matching generation's already-paid-answer policy was
considered. Keep the existing embedding token guard: reserve the configured maximum
token charge before sending, reject responses above that bound, and retain their actual
cost while blocking further calls. Under the supported sequential shared ledger, a
valid within-bound vector cannot overrun its reservation. Exact-cap text/image tests
show the valid result is retained, cached images remain free and the next paid call is
blocked. No over-bound vector is admitted or provider call made for this review.
Generation's B-owned d22b6c8 behavior is integrated with its charge/next-call block intact.
Cross-request atomic/session allowance remains a separate B contract, not proven here.

## 3 December 2026 — expanded synthetic pre-freeze preparation

Nam authorised 30 distinct held-out synthetic source groups (instead of the proposal's minimum
20), preserving the 20 disjoint development sources and original 20 held-out allocations.
The preparation uses 12 common / 10 varied / 8 boundary cases and fixed €250/€500/€900 budgets;
styles are authored scenario labels. Nonrectangular geometry, size changes, relocated openings,
radiators, slopes and owned items are labelled authored augmentations with original source
archives/hashes retained. The second recipe revision adds two long/narrow proportions after
structural coverage QA, before any solver/model/outcome evaluation.

30 rooms and 90 real-catalogue engine inputs were prepared privately, with 0 reviewed, frozen
or evaluated. Inputs use the 80-selection catalogue's historical 3 December eligibility
snapshot, self-transport and reviewed single-left bed access; store stock is not established.
Unknown feasibility remains unknown. Neither source placements nor any actual held-out cases
were evaluated; existing development checker discrepancies remain open. Full cases/recipes
stay ignored/private; only allocation and aggregate progress enter Git.

Nam coordinates actual measured rooms, human wish authors and two later edit-execution raters;
somebody else supplies the 40 edit instructions. Named people/dates, actual inputs, B mapping
review and restricted shared custody remain pending. The expanded final denominator is 40
rooms ×3 budgets=120 requests; this does not rewrite the approved proposal's original target.
[Preparation/evidence and limits](../evaluation/prefreeze.md),
[human intake](../evaluation/test-data-intake.md).

## 5 December: classroom access password and classroom photo display (Luis, proposed)

**Status: proposed by Luis, implemented on `claude/gracious-babbage-0nvdns`; needs team
confirmation, Nam's (A) review of the media boundary and Dennis's rendered-card review.**

RoomCraft is used only in the course, but the Vercel deployment was publicly reachable.
Vercel's own password protection needs a paid plan, so the API now enforces one shared
password (`APP_ACCESS_PASSWORD`). While it is set, every `/api` route except `/api/health`
and `/api/access` needs a signed, HttpOnly, `SameSite=Strict` session cookie
(`APP_ACCESS_SESSION_HOURS`, default 12). Changing the password ends every session. This
is classroom access control, not user accounts: it keeps strangers out and protects the
paid model calls. The static frontend shell stays public but holds no catalogue data.

With access closed, `PHOTO_DISPLAY_MODE=classroom_demo` additionally returns the retailer's
original photo URL for products whose photo rights are only `rights_unconfirmed`. Settings
refuse this mode without the password. It does **not** create or imply a licence:
`photo_status` is unchanged, restricted/expired photos stay hidden, nothing is downloaded or
rehosted, and the UI labels each such photo "IKEA photo · classroom use, rights not
confirmed" next to the product link. Images load with `referrerPolicy="no-referrer"`. The
default `licensed_only` keeps the 3 December photo gate unchanged, so any public deployment
needs both settings removed. Rationale: course-internal illustration of the retailer's own
product (see §60a UrhG for teaching use); this is the team's risk judgement, not legal advice
or a rights review, and the exact-photo grant records remain the only way to mark a photo
`ready`.

Production cost settings were also added on 5 December so recommendations and planning
could run: `API_USD_TO_EUR=0.9236` (ECB, 3 Dec), `LLM_ATTEMPT_RESERVE_EUR=0.04` (from the
3 December boundary review) and Gemini Flash EUR prices 0.6927/3.4635 per million tokens
(valid until 31 December). Review the rate and prices in January.

### Door and window checks, and optional walking connectivity (11 December 2026)

The app's planning policy has `require_walkway: false`. In that mode the independent
checker and solver skip entrance-to-furniture reachability and its grid limits. They
still enforce room boundaries, protected placements, collision and operating
clearances, relevant standing headroom, and budget. Policies that omit the new flag
retain their original connectivity requirements and context hashes.

An inward door reserves a 90° sector for furniture and fixed obstacles. The checker
also rejects a wall that cuts through that sector. Axis-aligned solver constraints
match the sector on the integer placement grid. Diagonal solver constraints stay
inside the sector and any remaining collisions are rejected independently before a
plan can be released.

Window operation is optional. For a known, single inward-hinged leaf the checker tests
fixed obstacles above sill height against its 90° sweep. Outward-hinged, sliding,
fixed and untyped windows add no inward obstacle check. The existing furniture/window
clearance remains a separate rule. Frontend input for measured window operation
needs the Group B handoff. Human boundary review is pending.

### Furnish designer preview (11 December 2026)

The local Furnish preview combines prompt v5, a short user-facing design rationale and a
progress indicator with the existing solver and independent verification. The model describes
its proposed relationships. Code still owns coordinates and verification. The preview
uses 4,096 output tokens per request, low thinking, and deadlines of 110 seconds for initial
planning and 30 seconds for an edit. Prompt v2 remains the default outside this profile.

Human boundary review and prompt promotion remain pending.

### Removal of walking connectivity on the Furnish branch (11 December 2026)

Historical branch choice, superseded by the 25 December minimal integration above.

The checker and solver no longer require a route from the entrance to furniture. The active
policy has no route width or enable flag. Older input files can still be read. Their retired
policy fields are discarded, and older verification results must be checked again against
the current policy. Existing evidence files and the proposal retain their original scope.
The branch continues to validate door swings, window clearance, radiator clearance, protected
areas, room boundaries and budget. Reachability is outside the fit claim for new runs.

### Operating clearance only in the Furnish app (11 December 2026)

The app's planning policy carries approved operating measurements, derived hinge geometry
and manufacturer-backed installation requirements into product snapshots. Generic human-use
margins, such as the fixed chair pull-back and fixed bed approach assumptions, are kept in
the catalogue evidence. They are excluded from the app's hard constraints. When a record
combines sourced movement with a use allowance, the planner keeps only the sourced movement.
Product eligibility, measured owned furniture and other room rules still apply. Historical
and offline catalogue assessments keep their original interpretation unless requested with
the app policy.
## 12 December 2026 - restore editor UI (Dennis request)

Frontend-only changes restore the simpler Plan properties, remove the extra owned-furniture
category/access controls, and keep only a left-aligned "Drag to move." footer in Furnish.
No replacement confirmation dialog remains. Existing backend metadata requirements still
apply, so planning can be unavailable for retained furniture without these details.

Wall snapping uses a fixed 5 cm in both views. The 2D furniture and architecture palettes
use pointer gestures to avoid the embedded browser's native drag coordinate mismatch;
previews use the displayed floor scale. Doors, windows and radiators follow the nearest wall.
Furnish product cards use proportionate native drag artwork. Picks cards have equal heights.
Dialog backdrops use a tint without blur to avoid the reported duplicated scene.

Window preview clearance permits zero by removing its generated zone. The local overlap
warning allows furniture up to the sill height. Zero is retained as editor metadata and
stripped from API room serialization. Server window policy and exclusion-zone checks are
unchanged and can reject a locally allowed draft. The preview states this limitation;
verification remains enforced by the existing API and assistant status. No schema, solver,
backend API or prompt changes are included. Human review pending.

### 2026-12-13: ROO-151 review follow-up

Dennis approved restoring the Furnish verification status beside the left-aligned "Drag to move." instruction. This supersedes the footer-only choice above. Pointer palette drags disable native dragging until completion and clean up on cancellation, lost capture, blur, hidden tab and unmount. The native 3D fallback remains available. No backend or verification rules change.

### PR55 integration follow-up (2026-12-14, Dennis request)

Integrate the earlier manual-editor audit with the current live-catalogue flow and PR52's updated base. Use catalogue overlay identity for reservation recovery; backend manual checks remain mandatory. Furnish history tracks the combined draft content because overlay edits do not increment the measured room revision. Current pins still gate history restores; deleted pin identities stay local for Undo and never become absent-item pins in backend requests. Radiator wall and origin metadata are stripped alongside other editor metadata before API serialization. Physical obstacle overlap blocks navigation, including two radiators; exact edge contact remains allowed. Retain main's UUID element IDs so rapid additions cannot share an ID and bypass pair checks. This is implemented draft validation, not new solver or UAT evidence.

## 16 December 2026 — catalogue expansion

Nam approved a target of 300 reviewed products, adding 220 across existing room-furniture
categories and storage, with around 25 suitable second-retailer products. This expands the
proposal’s 80–120 catalogue range to support testing; it adds no product feature or KPI claim.
Existing and new display text uses the exact article’s official IKEA Germany English source
where available. German-market commercial facts and original evidence are retained.

For reviewed fixed open shelves, use the existing provisional 60 cm front approach. For
reviewed chests, add that same human allowance to the exact sourced drawer opening distance,
rounding outward to whole centimetres. Neither rule supplies missing mechanical measurements.
A narrow, source-supported wall-contact configuration may use a fixed gap; it must retain
the supplied fixing requirements and exact room permission/suitability checks. Temporary
assembly space is excluded. Unknown permanent projections and incomplete fixing purchases
remain exclusions. This is an engineering assumption awaiting physical/human review.

B owns the wall-confirmation control; this pass changes backend/data and generated contracts,
without frontend source/design edits. Self-transport may use checked product cost and fit
while clearly reporting unconfirmed store stock. Unknown delivery prices are not treated
as free. Prepared, reviewed, eligible, published and embedded counts are reported separately.

The cumulative paid API allowance for this pass is €10, including embedding comparisons,
smoke calls and retries. Thanh retains retrieval leadership. Compatible vector recipes must
stay separate; an enriched recipe needs recorded development evidence and a compatible
deployed reader before promotion. No provider migration or held-out evaluation is included.

## 16 December 2026 — catalogue coverage follow-up policy

**Approved by Nam; implementation is in progress on the follow-up branch and is not deployed.** The published 300 meet the
total target but miss five category targets. Preserve them and aim to add 90: 20 wardrobes,
31 shelves/bookcases, 16 chests/cabinets, five floor lamps and 18 clothes/coat/shoe storage
or stationary trolleys, reaching 390. See the [follow-up plan](catalogue-coverage-follow-up-2026-12-16.md).

Nam puts wall suitability and drilling permission outside the planning scope: assume
suitable fixing on ordinary supported wall sections. This supersedes the previous demand
for B's wall-confirmation control. Implement it as a planning assumption, not a claim that
the user confirmed a wall. Preserve required wall placement, door/window/obstacle checks,
documented permanent installed space and opening/access clearances. Unknown required
geometry is not zero, and temporary assembly space remains outside permanent clearance.

Separately purchased small wall screws/plugs are excluded from the budget; furniture,
other required components and delivery remain included. Fixing-inclusion conflicts alone
no longer exclude a candidate, allowing HAUGA to be reassessed. Retain original source
facts and manufacturer requirements. Nam requests no new UI messaging, labels or controls;
record this scope in technical documentation. Catalogue expansion is not final KPI evidence.

The follow-up uses independent checker version `independent-0.8.0` and server policy
`check_policy_v2`. Solver and checker choose ordinary horizontal/vertical wall sections
directly, preserving full attachment-side gaps, installed headroom and opening exclusions.
Legacy room permission fields remain accepted but are not an eligibility prerequisite;
the backend does not manufacture user confirmations. Earlier checker reports are rejected
by the version check and the API policy identifier changes verification context.
Boundary owners: Nam (A/backend/checker), Zishan/Ishani (B/application integration review).
No frontend source, agent tool or geometry authority is changed.

## 17 December 2026 — coverage publication and source bounds

The 390-product follow-up is published in Neon: all 300 original products preserved plus
90 additions, with English media, 390 active image-only vectors and 390 inactive enriched
vectors. All category targets are met. Self-transport eligibility is 390; delivery to 80331
is 300 at the recorded date. The ordinary-wall policy is implemented on the follow-up
branch and still needs merge/deployment. It supersedes the previous confirmation-control
request to B; no new frontend controls or messages are requested.

Exact complete purchases include PAX rails and full bulb packs. In a nominal source-supported
fixed assembly, a component contained inside an exact compatible frame may use the frame's
conservative envelope, explicitly identified as a containment bound rather than measured
component dimensions. Preserve source body dimensions. Some rigid lamp components use
conservative geometric bounds from complete source packaging and reviewed fixed topology;
this does not equate packaging dimensions with assembled furniture. Full bulb envelopes are
reserved. These bounds may exclude physically possible layouts and are not physical evidence.
Three glass-top chest candidates were replaced because mounting projection remained unclear.
The white KULLEN chest uses an explicit retained non-telescoping guide upper bound, not a
borrowed sibling stroke or interior drawer depth. Human source review remains pending.

Both vector recipes were stored within one database transaction, with image-only active at
commit. Previous catalogue/bundles are retained for rollback. Thanh retains retrieval lead;
the enriched set is not promoted, and old 300-product comparison scores are not 390-product
quality results. No provider migration, agent tool, placement model or held-out evaluation
was added. The cumulative operator ledger is EUR 2.119690628 of the approved EUR 10 cap.

## 17 December 2026 — catalogue backend review consolidation

Nam requested two review PRs for the completed catalogue work: backend support first,
catalogue/data/evidence second. The backend combines collection and English-source tools,
category/schema/retrieval support and ordinary-wall planning from PRs #91, #92 and #94.
The second combines #93 and #95; historical 300-product artifacts remain available.
The original branches and discussions are retained. No PR merge is part of this pass.

The backend assumes suitable fixing/drilling on ordinary supported wall sections and
excludes separately purchased small wall screws/plugs from budget, as Nam agreed. It
retains wall-relative placement, openings/obstacles, permanent installed envelopes,
access/headroom and complete furniture/required-component/delivery costs. Legacy wall
confirmation fields are accepted without requiring or fabricating confirmation. Policy
v2 and independent checker 0.8.0 invalidate older verification. B does not need a new
confirmation control. Backend deployment and human boundary review remain pending.

The English image-plus-text reader preserves recipe/input identity and does not activate
the stored enriched vectors. Thanh retains retrieval lead. No frontend code, provider,
agent tool, catalogue publication or held-out evaluation changes.

## 17 December 2026 — two-PR catalogue review handoff

[PR #96](https://github.com/SomethingGenAI/RoomCraft/pull/96) combines backend/schema support
from #91/#92/#94. [PR #97](https://github.com/SomethingGenAI/RoomCraft/pull/97) combines
catalogue/data/evidence from #93/#95. Original branches and discussions remain available.
The two tickets retain their scopes: ROO-34 is catalogue coverage/data; ROO-35 is ongoing
price/availability maintenance. Existing ownership and contribution records are preserved.

Merge #96 into main first; then retarget/update/recheck #97 against main before its merge.
Neither merge is performed by this consolidation. The live 390-product publication, active
image-only vectors and inactive enriched vectors are unchanged. No database or paid call
is required. Thanh retains retrieval lead; suggested B checks remain optional.

## 25 December 2026 — catalogue backend merged with optional walkways

Merging current main into #96 combines the ordinary-wall policy with the optional-walkway
change. Policy v2 keeps `require_walkway: false`, so the app's walkway behaviour matches main.
The combined checker is `independent-0.8.1`, newer than both main's 0.7.4 and #96's 0.8.0,
so reports from either earlier checker are not current. Recorded evidence keeps its original
checker versions.

Merging #86 (69ae4d2) afterwards: main had independently added its own `check_policy_v2`.
The combined v2 keeps main's settings (`require_walkway: false`,
`include_catalogue_use_clearance: false`) with a note covering the ordinary-wall assumption.
Policy loading stays in main's `planning_policy.py`. The new installation hash test pins the
ordinary-wall room, which has no wall-anchor permission entry.

## 29 December 2026 — save rooms and plans in the browser, not PostgreSQL (ROO-169)

Status: requested by Luis and implemented; team confirmation pending.

**Deviation.** Proposal §5 lists PostgreSQL for "rooms, plans and logs". Rooms and plans are
instead kept in the user's browser (`localStorage`, one versioned record). The §7 commitment
is unchanged: "room plans are stored only with consent and can be deleted at any time."

**Reason.** Users can return to a room without an account, and RoomCraft holds no database of
people's rooms. This does not mean the data never leaves the device: planning still sends the
room to our API, and wishes to the model provider.

- Nothing is written before the user confirms "Save on this device". Later edits then update
  the record. Deleting removes it completely and stops saving in every open tab.
- Consent covers the room it was given for. Starting another room, Reset or opening the example
  pauses saving and keeps the saved room until the user confirms saving the new one.
- Saved: room, furniture and pins, last plan, wishes and their interpretation, budget and step.
  Not saved: photos, chat replies, furniture-pick votes and undo history.
- A reopened plan is an unverified draft. It must pass `POST /api/plans/check` against the
  current catalogue before it is shown as verified. If it fails, the furniture stays as an
  unverified draft so the user can fix it. Unreadable or other-version records are discarded.
- Only the standard editor at `/` saves. The opt-in Studio pilot (`/?studio`) does not.
- Limits: one room per browser and web address; no sync between devices or share links;
  clearing browser data, and automatic clean-up in some browsers, removes the room.

**Still open:** request logs belong in PostgreSQL as K2/K6 evidence and are not part of this
change (ROO-146/ROO-169). UAT needs its own consented way to collect plans.
Owner: B (frontend). No shared-schema, solver or orchestrator change.

## 1 January 2027 — limitation: retailer photos and the support link (ROO-174)

Status: proposed by Luis in the review of PR #111, agreed by Akshat; team confirmation pending.

The app shows IKEA and JYSK product photos whose usage rights are not confirmed (see the
5 December entry on classroom photo display). We accept this because RoomCraft is a course
project and is not planned for public release.

- The Buy Me a Coffee link in the footer weakens the non-commercial argument from 5 December.
  Pilots may also include people from outside the course, which weakens the teaching argument.
- Tips are voluntary and unlock nothing. The support page uses no retailer photos or logos.
- While the photos stay as they are, we do not promote the app or the support page publicly.
  This may cost us the course bonus, which asks for target users outside our own circle.
- Before any public release, the photos must be licensed, replaced or removed.

This is the team's risk judgement, not legal advice. To be included in the final report.
