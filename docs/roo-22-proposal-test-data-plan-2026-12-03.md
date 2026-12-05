# ROO-22 — proposal-aligned test-data preparation

Status: **synthetic preparation published in draft PR43; parent/human review and full collection/freeze pending; goal active**. This amendment is part
of the [round-7 review goal](pr-review-round7-plan-2026-12-03.md), not a replacement for its
review fixes. Sources: [approved proposal §§6–8](proposal.md#6-key-deliverables--kpis),
[course requirements](course-requirements.md), PR #20 evaluation contracts and PR #21 human/
final-evaluation contracts. No held-out content was opened or acquired for this planning pass.

Nam confirmed he will coordinate **room access, language authors and two edit raters**.
Individual collectors, authors, raters and delivery dates still need to be recorded.
ROO-22 remains assigned to Nam and In Progress. Coordination is not collected evidence.

Nam clarified that **someone else will supply the 40 held-out edit instructions**; the
contributor's name and delivery date are not yet recorded. Nam/this agent do not author that
set. Our scope is the input contract, coverage/format validation, executable context preparation
and ingestion when supplied. Expected intent needs the contributor/human reviewers' confirmation;
the two later execution raters remain a separate requirement. The 40 wishes are unchanged.

## Deliverable and current gap

Prepare the actual automatically obtainable test data after resume, plus usable intake and
validation for human inputs. Do not stop at another empty template or a list of allocated IDs.
The full proposal inventory is complete only after real measurements and reviewed language
cases arrive and the complete set is sealed. Never invent them to finish the goal.

| Dataset | Proposal requirement | Audited starting point / work remaining |
| --- | --- | --- |
| Development rooms | ≥20 further source rooms, disjoint from test | 20 derivatives exist; retain provenance and fix conversion/checker discrepancies on dev only |
| Held-out synthetic rooms | Proposal minimum ≥20; Nam expanded this goal to **30**, three budgets each | 20 source IDs allocated; extend allocation with 10 distinct non-dev source groups and prepare all 30 records |
| Held-out real rooms | ≥10 distinct tape-measured rooms, five for later physical K1 checks | Actual room records/measurement evidence missing; Nam coordinates collection |
| Development language | ≥20 wishes and ≥20 edits with expected results | 20 each exist, AI-authored with human review pending; align to B contracts |
| Held-out language | 40 human-written wishes and 40 edits with expected results | Actual cases, labels and executable edit contexts missing; Nam coordinates authors and raters |
| Catalogue | 80–120 hand-curated products, mostly IKEA plus another retailer | Audit eligible count, retailer coverage, evidence, image rights and dated snapshot; do not equate acquired candidates with reviewed products |

The proposal calls for both dev checks on every change and a 40-wish hand-labelled check,
while specifying a minimum of 20 dev wishes and 40 held-out wishes. Preserve the held-out
40 for final evaluation. Plan ≥40 reviewed dev wishes as well (the dev minimum is not a cap),
without reusing held-out examples; confirm this scoring interpretation in the methodology
review. AI-authored drafts remain labelled as such even after human review. They cannot
replace the proposal's team/pilot-authored held-out language cases.

## Expanded coverage — Nam's 3 December amendment

Prepare **30 distinct synthetic source groups**, not 20 rooms plus ten rotations or budget
variants. Preserve the separate 10 measured rooms and ≥20 development rooms. Version and
extend the allocation, retaining its history. Update preparation/inventory checks after
resume so 20 synthetic records cannot silently satisfy this expanded goal.

Proposed distribution, fixed before final results:

| Primary stratum | Rooms | Coverage |
| --- | ---: | --- |
| Common | 12 | Ordinary rectangular bedrooms, compact/medium sizes, conventional doors/windows, everyday sleep/study/storage requirements |
| Varied | 10 | Small through spacious rooms, long/narrow proportions, recesses/L/T/U shapes and supported diagonal outlines, varied opening positions |
| Boundary/stress | 8 | Tight routes/clearances, sloped headroom, door/window/radiator conflicts, crowded owned/pinned layouts and difficult budgets |

Each room has one primary stratum and overlapping feature tags. Record a coverage matrix for
area bands (<10, 10–<16, 16–24, >24 m²), aspect ratio, shape, doors/windows, obstacles/slopes,
owned/pinned furniture and must-have categories. Cover every size band; avoid making all
small rooms sloped or all large rooms easy. Include individual features and realistic
combinations. Thirty rooms cannot cover every combination. These are deliberate coverage
quotas, **not a measured distribution of Munich housing**; report actual coverage and gaps.

Styles belong to paired furnishing briefs: spread Scandinavian, minimalist, cosy/natural,
industrial, colourful/eclectic and neutral/function-first preferences across size/shape
strata and budgets. These are evaluation descriptions, not new runtime categories or promises
of catalogue availability. Human authors supply the actual held-out wishes; AI-authored
illustrations remain synthetic fixtures, not replacements for human-written language cases.
Style changes ranking/preferences only, never hard fit/budget constraints or release checks.

Cover just below, at and just above selected walkway/access/headroom limits using documented
source-derived augmentations. Preserve raw source geometry and mark authored changes; never
claim added shapes/features existed in the source. Source-layout validation remains separate
and uses original geometry. All derivatives of a source remain in one partition. Record
unsupported geometry explicitly; this amendment does not authorize unbounded new solver
features or silent approximation. Keep malformed-input fixtures separate from valid rooms.

Fix strata, briefs, budgets and reporting rules before system evaluation. Include difficult
and independently justified infeasible cases; timeout is not proof of infeasibility. Keep
all requests/failures in the overall denominator and report common, varied, stress and
real-room results separately. Correct rejection is not a found plan; do not remove difficult
cases to reach K2. The expanded run is **40 rooms ×3 budgets =120 requests** (90 synthetic
and 30 real), versus the proposal's 30×3. Record this expansion without editing the approved
proposal or claiming its original target was 120. No additional paid runs are authorized.

## Execution after resume

1. **Reconcile existing contracts before acquiring test contents.** Recheck the current #20/
   #21 heads and B's WishProfile/EditCommand contracts. Use existing schema and freeze/scoring
   machinery, not a parallel framework. Stabilise conversion, augmentation and label-adapter
   rules on development data. Fix/test the preparation code with invented temporary fixtures.
   Inspect seal metadata first; if a real seal already exists, stop before opening its data.
2. **Prepare 30 actual held-out synthetic records.** Add an explicit, bounded, pre-freeze
   preparation path alongside the dev-only importer; retain the dev reader's held-out rejection
   before network/file access. Fetch the allocated IDs at dataset revision
   `25e84b957e096691dc93531856561cc0c351ee37`, retain CC BY 4.0 attribution, source archives,
   hashes and conversion version. Derive rooms and deterministic door-swing/radiator/slope
   augmentations from rules fixed on dev, recording original versus added features. Produce
   actual shared-schema inputs, provenance and contexts in private staging. No solver/model/
   scorer run on held-out inputs during preparation, no selecting cases based on outcomes.
   Structural/schema QA is preparation, not KPI evidence. Preserve conversion failures; an
   unrepresentable source is an explicit gap, not grounds for silent replacement.
3. **Supply and process the real-room collection pack.** Reuse #21's measurement protocol,
   with a concise checklist Nam can distribute: all walls/openings, heights/slopes, radiators,
   owned pieces and their access/motion, pins, measurement precision and repeat discrepancies.
   Nam obtains consent and actual collectors; the agent converts supplied measurements into
   schema records, flags missing/contradictory values and preserves originals. Another human
   checks transcription. Use opaque room IDs; names, addresses, consent keys and identifiable
   photos never enter Git. Preselect five measured rooms for later physical checks without
   looking at solver results. Online plans can assist a sketch but do not count as measured rooms.
4. **Build executable requests, not room files alone.** For each of the 40 rooms fix three
   budgets before evaluation; use €250/€500/€900 (25000/50000/90000 cents) as the consistent
   planning default, satisfying the three bands. Record brief, must-haves, optional priorities,
   owned/pinned pieces, catalogue snapshot, policy and fulfilment assumptions. Keep the current
   `engine-room-expectations-1` three-request contract usable with real Plan/VerificationContext
   values, never the four-product synthetic dev profile as an implicit final substitute.
   Separately register the end-to-end request consumed by B's orchestrator: an engine selection
   test is not the same as evaluating agent product selection. Label feasibility only with
   independent evidence; an unknown expected outcome must stay unknown. Do not force every
   low-budget brief to be feasible or tune briefs to improve the score.
5. **Prepare the language pack and ingest supplied human cases.** Give Nam numbered authoring
   slots and a coverage guide; do not fill held-out utterances with model-generated text and
   call it human-authored. Cover taste, priorities, dislikes, owned items and ambiguity; edits
   cover swap/pin/add/remove and preservation. Keep separate safety/adversarial stress cases
   from the primary 40 meaningful edits. Each edit needs a resettable initial room/selection/
   trusted context, referent IDs, expected observable change, protected invariants and permitted
   clarification/confirmation. Map labels to actual B contracts with a versioned offline
   adapter, retaining raw labels and multi-operation order. No new application schema or UI.
   Human reviewers approve expectations before final runs; two distinct teammates later rate
   execution, not merely parsed intent. Human-authored originals/paraphrases stay in one split.
6. **Prepare a complete, inspectable freeze inventory.** Reuse `FreezeIndex` and its three
   per-case files under `docs/private/held-out/` (input, expected, provenance), plus index,
   catalogue/source references and protected raw records. Strengthen semantic contract checks
   where nonempty JSON currently passes; syntax does not certify source truth or label quality.
   Record original source groups, exact-duplicate rejection and human semantic-duplicate review.
   Deliver a counts/coverage/gaps report and hashes without exposing case text in ordinary CI,
   PRs or logs. Store private data in an agreed team-accessible restricted location, not only
   one local checkout; Nam confirms the location/access and custody before sealing. Git-ignore
   is not backup or access control. Publish only the nonidentifying manifest/digest and summary
   after checking that embedded IDs/paths contain no personal information.
7. **Seal only a ready set.** Nam confirms received measurements, human labels, custody and
   reviewer acceptance; then seal the complete proposal inventory once and preserve the digest
   independently. A partial staging manifest may document progress but is not a completed
   proposal freeze. After sealing, do not read, checksum, run or edit held-out contents until
   the team explicitly requests final evaluation. No newly paid runs are authorized here.

## KPI-to-evidence contract

| Commitment | Prepare/register now; measure only in the appropriate later run |
| --- | --- |
| K1: proposal 100% valid shown plans, 30 rooms ×3 budgets | Expanded goal registers all 120 slots (30 synthetic +10 real rooms, three budgets each), with separate strata and the expanded denominator stated. Independent checker shares schema/raw inputs, not solver predicates/preprocessing. Same-room/wish/model LLM-only comparison retains raw failures. Five real-room tape checks record deviations, not just photographs. Zero shown plans gives no validity achievement. |
| K2: ≥90% successful requests within budget and ≤3 revisions | Preserve all slots/failures, must-haves/owned/pins, initial rejection and resolution by round/rule versus agent. Engine-only recovery metrics cannot replace end-to-end agent metrics. |
| K3: ≥85% of 40 edits, two teammate raters | Store expected intent and executable initial state; retain both independent verdicts, disagreements and missing ratings. Proposed conservative both-raters-pass rule needs human methodology agreement before scoring. |
| K4: style/layout ≥4/5, blind preference, higher mean independent CLIP | Register common brief/catalogue/model and identical-view blind display requirements. Keep raw baseline geometry separate from a valid presentation layout of its unchanged selection; retain missing pairs. Image rights, actual ratings and independent CLIP inputs must be available. These remain required proposal outcomes, not optional features. |
| K5: less time, SUS ≥70 with ≥5 eligible users | Reuse consent/eligibility, usual-approach comparison, two-edit task and SUS protocol; Nam coordinates recruitment separately. No team pilot, synthetic room or browser test substitutes for eligible Munich target users. |
| K6: median ≤120s first plan, ≤30s edit, ≤€0.50 API/plan | Register complete request timing, retries, embedding/model costs and failures. Engine-only timings/zero-call spend are not the target measurement. |
| Internal: explanation fidelity 100%, wish-field accuracy ≥90%, alternatives ≥4/5 | Define reviewed field denominators and retain malformed/missing outputs; no expected-label self-comparison. Register 20 products with qualifying cheaper/fitting top-three alternatives and human style ratings. If insufficient qualifying products, report the gap rather than substitute arbitrary candidates. |

Use the same model/settings and common inputs for paired baselines; any approved provider/model
deviation is recorded before comparison. Preserve frozen reference catalogue evidence. Later
live price/stock refresh must not silently rewrite frozen inputs: distinguish reproducible
historical evaluation from current buyability and report any separately versioned live snapshot.
No stale historical record may bypass the production freshness gate.

### Source-checker discrepancy to resolve openly

The existing dev source-policy audit passes 20/20, but the actual product checker passes only
5/9 representable source layouts; 11 are unrepresentable after conversion. A separate custom
audit does not establish the proposal's zero-violation product-checker commitment. Diagnose
precision, rule alignment and conversion on dev; preserve raw geometry and every denominator.
Implement only defensible conversion/checker fixes with independent tests. If faithful
representation remains impossible, record an explicit unmet requirement for team review;
neither silently relax production constraints nor call the audit an accepted proposal deviation.
Run the held-out source-placement check only with later final-evaluation authorization.

## Acceptance, ownership and timing

- **This agent after resume:** actual 30 synthetic test-room artifacts, three-budget request
  preparation, tested import/validation/adapters, usable human collection packs, ingestion of
  supplied records, inventory and precise missing-evidence report. Preserve all review fixes.
- **Nam:** coordinates 10 measured rooms, human language authors and two raters; confirms
  private custody and actual reviewers. No individual has been assigned or claimed to agree.
- **B:** review WishProfile/EditCommand mapping and supply existing orchestrator/edit execution
  contracts. Live UI/session integration and same-view blind comparison remain B's work.
- **Humans later:** physical five-room checks, source/rights review and eligible-user study.
  Tooling completion cannot close these obligations or certify KPI achievement.
- **Tests:** pre-freeze path tested on temporary fixtures for partition/seal rejection before
  reads, reproducibility, source provenance, schema/three-budget/context validity, duplicates,
  missing truth/labels, privacy and immutable publication. Use dev cases for actual regression
  runs; ordinary CI must not enumerate or load the actual private held-out set.
- **Completion reporting:** independently executable preparation may finish with named human
  dependencies. ROO-22 and the proposal freeze stay incomplete until full evidence arrives
  and is sealed. Report separately prepared / reviewed / frozen counts, not a single tooling
  percentage. Do not label final KPI evaluation as completed by preparing inputs.

ROO-22 targets **8 December**; that is a team tracker target. The official deck deadline is
**6 December, 18:00**, and Garching presentation **10 December, 16:00–17:00**. Prepare a
truthful deck snapshot at submission; no promise to update it later. Aim to collect/review
before the ticket target and freeze by midterm, with actual date recorded. Delayed human
inputs are a reported proposal shortfall, not permission to move or fabricate the freeze.

**GenAI acknowledgement:** Codex, operated by Nam Tran, drafted this plan from the proposal,
course requirements, existing evaluation code/contracts and ROO-22 history. No new data,
measurements, human review, study results, model calls or KPI runs were produced in this pass.
