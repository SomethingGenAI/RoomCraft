# ROO-101/102: catalogue photos and preference handoff

Planning record, 1 December 2026. **Implementation resumed on 1 December.** Nam requested
Astra planning followed by Sol High implementation. Data/backend remains the default scope.
His later amendment allows only indispensable minimal frontend changes, isolated for
review, preserving B's design and workflow. Do not alter B's prompts, agent loop or branches.
No frontend change is currently required for the backend contracts.

## What was checked

- Linear ROO-101, 102, 103 and 55, including their empty discussions. ROO-101 belongs
  to Nam; 102/103 belong to Akshat; 55 belongs to Zishan. This work does not reassign them.
- PR #15, `ROO-43/furnish-workspace` at `5e0fe23`: open, described as unfinished.
  Its Picks use fictional products and one image per product; colour choices do not
  select distinct photos. Pass consumes one replacement and loses the previous item
  from that slot. Furnish is a draft workspace, not connected to the verified engine.
- PR #14 supplies Picks. **Ideas is PR #13**, not #14, and is not included in the
  inspected #15 tree: Ideas is still a placeholder there. Its reviewed work must be
  integrated by B, not recreated here.
- PR #8 / ROO-55 has Zishan's wish extraction, bounded agent code and style search.
  Its stand-in products use text embeddings and a smaller category vocabulary.
  It has swipe vector arithmetic, but its agent search adapter does not itself carry
  the Picks session's feedback. It awaits A's real catalogue integration.
- A's open stack #16–19 supplies the schema, validator, acquisition and ranking.
  #19 head was `a3b71a9`; the full handoff is in #23 at `ab75d2a`.
  A and #15 share main ancestor `5850794`; A's runtime is not already in #15.
- Direct inventory of the current catalogue found **80 records across 18 categories**,
  all with exact variant IDs, image URLs and image hashes. Actual Gemini and independent
  CLIP image vectors already exist. Tags describe literal colours/materials/construction;
  there is no reviewed Scandinavian theme classification or image-rights field.
  An image URL/hash proves neither reuse permission nor current availability.
- Read the README, proposal, decisions, course requirements/practices, catalogue/schema
  guides, existing PR handoff and catalogue/boundary skills. No feature tests, live model
  calls, retailer acquisition or browser acceptance tests were run during planning.

## Intended flow and ownership

Example: “A Scandinavian study room with light wood, €600.” B extracts the wishes;
the explicit form supplies the budget. A returns eligible, source-bound catalogue
candidates and exact-variant photo metadata. B displays two candidates. A like of a
light-wood chair and a pass on a dark chair are recorded against their actual variants.
The same validated preferences and feedback inform replacements and Furnish candidates.
B proposes a selection; A resolves complete purchases/delivery, solves and independently
checks the room, pins, access and budget. Only those checks can release a verified plan.

This goal prepares and tests A's part of that flow without editing B's pages or
implementing a competing AI mapper, application session service or orchestrator.

## Work packages after resume

### 1. Exact product media — ROO-102 and the data side of ROO-101

- Reuse the current 80-record catalogue and existing bounded acquisition/import tools.
  Do not relabel the fictional `demo-*` products as real IKEA products.
- Define additive shared media contracts in `schema/`: stable product/retailer variant
  identity, source page/image URL, observation date, source hash, descriptive alt text,
  dimensions/MIME where checked, and explicit rights evidence/status. Separate missing
  image, failed retrieval and unresolved reuse rights. No invented permission claim.
- Group colour choices only when the exact retailer family/configuration relationship
  is evidenced. Same family name alone does not prove that size or assembly is unchanged.
  Each selectable colour resolves to a real SKU and its own price, image and eligibility.
- Retain complete-assembly/configuration notes: a retailer image can include components
  different from the priced planning recipe. Record that mismatch honestly.
- Cover initial and replacement candidates. Supply bounded web renditions only where
  their use is supported; retain original identity/hash and provenance for derivatives.
  Do not commit a new pile of raw downloaded photos. An unresolved image gets explicit
  fallback metadata, never a generated or unrelated substitute presented as that SKU.
- Check exact sources/rights for the selected media. Existing images can be audited now;
  permission that requires the retailer remains a human follow-up. ROO-102 is not fully
  done if its required rights evidence remains unresolved.

### 2. Theme coverage and targeted expansion

- Audit the 80 products before adding more. Produce a readable theme × functional-category
  matrix for Scandinavian/light wood, minimal, cosy and industrial/dark metal as initial
  development queries, including price range and replacement depth. These are proposed
  curation labels, not retailer-certified facts or measured user preferences.
- Keep sourced colours/materials separate from inferred aesthetic labels, with rationale
  and review status. Oak-effect must not become solid oak. Reuse compatible image vectors;
  do not mix CLIP evaluation vectors with Gemini ranking or Zishan's older text vectors.
- Prioritise holes that prevent coherent combinations of sleeping, working, seating,
  storage, tables and lighting. For a category/theme advertised as supported, aim for
  at least two distinct product families, rather than counting only colour/size variants.
  Report unsupported cells rather than promising complete coverage from this inventory.
- Add only products that fill documented gaps, preferably in existing supported categories.
  No arbitrary count increase is required. Follow the existing source, clearance,
  assembly, delivery and eligibility review for each addition; renew vectors/reviews only
  when their bound inputs changed. Missing wardrobe/shelf installation or drawer evidence
  remains missing. New solver categories are a separately scoped follow-up, not implicit
  permission to invent placement rules for this image task.
- ROO-55's note says not to scrape IKEA with computer use/web search, while the existing
  A workflow and Nam's earlier instructions used public source acquisition. Preserve this
  discrepancy in the handoff. Reuse existing reviewed data and the bounded operator path;
  do not introduce a new browser scraper or claim an official IKEA partner API.

### 3. Backend contracts and tests for ROO-103 integration

- Reuse `CatalogueVectorIndex` and `blend_style`; expose a small A-owned catalogue
  facade/adapter for B's existing search. Do not add a second ranking engine or new agent
  tools. Keep model calls/wish extraction in Zishan's work. Prefer library contracts now;
  production HTTP/session wiring is B's integration task.
- Define bounded, validated request/result shapes for stable product/variant IDs, catalogue
  snapshot, preference revision, explicit exclusions, likes/passes, requested categories,
  query-vector identity and exact media references. Generated TypeScript belongs in
  `schema/ts`, not hand-maintained copies in `web/`.
- Proposed defaults: Like is a soft style signal, never a purchase/must-have/pin; Pass
  excludes that exact variant from this session's suggestions and provides a soft negative
  signal. Do not infer a hard ban on a material/category from one pass. Explicit dislikes
  stay hard filters. Avoid immediately recycling another colour of a passed family when
  independent alternatives exist; expose exhaustion rather than endlessly repeat it.
- Feedback is keyed/idempotent per variant; changed votes replace the prior vote rather
  than increasing its weight. B owns navigation/reset state. A accepts the same bounded
  feedback payload for Picks and Furnish, returns its revision/snapshot identity, and
  rejects unknown variants and incompatible vector spaces. Define stale-response handling
  for B; do not claim its browser has implemented it.
- Exclusions must happen before truncating ranked results so passed top hits do not hide
  valid replacements. Keep deterministic tie breaks, diversity and clear empty/error states.
  Category aliases from B need an explicit supported mapping; unknown types must not be
  silently coerced into some other furniture geometry.
- Eligibility is checked at request time. Recommendations are unverified candidates;
  per-item prices/size filters cannot establish whole-basket budget or room fit. Keep
  source facts, price arithmetic, required/owned/pinned pieces and release checks in code.

## Branch and review plan

1. On resume, fetch again and re-read PR #15/#8/#13 and A prerequisite heads. Preserve all
   worktrees and teammate changes. Create a new feature worktree based on #15's then-current
   head; never push directly to Dennis's or Zishan's branches. Commits use configured Nam
   identity, with accurate AI/contribution records.
2. Prepare three review slices: **schema/media mapping**, **theme coverage/catalogue data**,
   **schema/retrieval adapter and integration tests**. Each later PR compares against its
   predecessor; dependency descriptions identify #15 and A #16–19. Retarget sequentially
   when prerequisites merge. No merges/deployments are authorised by this plan.
3. Do not silently copy/reimplement A's runtime into #15. If #16–19 are still unmerged,
   test the combined tree in a separate integration worktree. A dependency-only bridge
   based on #15 may merge the existing A #19 ancestry, preserving authors; list it explicitly
   as prerequisite integration, separate from the new feature diffs. Exclude evaluation/
   historical slices #20–23 and draft agent #8 unless an actual contract test requires them.
   Feature PRs can then target that declared base. Do not call a slice merge-ready while
   its prerequisite code or checks are missing; human prerequisite merges may remain open.
4. No implementation/PR publication in the planning turn. Keep decisions, checks, AI log,
   exact source limitations and one-flow handoff current during implementation. Update
   related Linear progress under the authorised tracking scope without reassigning owners
   or marking B's unfinished visual/integration criteria done.

## Validation and completion

- Contract/schema tests: exact SKU/colour/photo mappings, changed catalogue/image hashes,
  missing media/rights, invalid/duplicate feedback, bounds and category mappings.
- Ranking tests: likes affect ordering, passes cannot reappear, excluded hits do not consume
  the result limit, one-item/empty pools terminate, model mismatch fails honestly, stale
  catalogue observations stay excluded, same inputs have deterministic tie behaviour.
- Headless flow: take an authored B-compatible wishes/preferences payload, retrieve two
  real candidates, like/pass/change colour, retrieve replacements and Furnish candidates
  using the same feedback, then run an actual A solve/independent check on a supported
  selection. Prove over-budget/invalid/pinned conflicts release no verified plan. Label
  any fixture input as authored; it does not prove a live AI or browser integration.
- Use a disjoint development set for representative theme/negative/injection cases.
  Record baseline/change comparisons, costs/timing for any authorised live calls and
  failures. Reuse the independent CLIP evaluator when relevant; do not tune ranking on
  CLIP scores and then describe that same set as independent validation. No held-out run.
- At the integrated final head run the relevant full Python suite, actual test PostgreSQL
  checks if storage changed, Ruff/format, schema regeneration, web build/lint/tests,
  settings JSON and whitespace checks. Confirm no feature changes under `web/`. Browser
  checks may inspect the unchanged UI for regression/context, but cannot establish new
  photo rendering or navigation acceptance without B's wiring. No throwaway UI in this repo.
- Completion means the A-owned media/data/contracts and tested handoff are ready, with
  source/rights blockers explicitly separated. ROO-101's desktop/mobile photos and ROO-103's
  live Picks → Furnish acceptance remain open until B integrates and tests them.

## Human and subgroup handoff

| Owner | Remaining role |
| --- | --- |
| A with agents (Nam operating; Akshat's existing sourcing ownership preserved) | Data/source audit, exact variant media, theme matrix, targeted supported products, retrieval contracts, code tests and reproducible evidence. |
| A with humans | Confirm unresolved image permissions, judge style labels/coherence, verify missing physical/source assumptions; do actual user/room studies. Automation is not permission or a K4/K5 rating. |
| B: Zishan / Ishani, Dennis for UI | Connect existing AI mapping, Picks/session feedback, exact variant rendering, Furnish and mandatory verification; integrate #13/#15. Dennis contact/review precedes any future UI adaptation (ROO-101). |

Boundary reviewers are proposed as Nam/Luis (A), Ishani/Zishan (B); their review has not
occurred. No direct teammate messages were sent. Nam approved the no-frontend boundary,
not image licences, subjective style quality or another person's review.

## Scope amendments during implementation

- Nam explicitly requested usable backend RAG support: retrieved current catalogue records
  must supply grounded context to the existing AI agent. Reuse the existing vectors and
  search; do not create a competing wish mapper. Geometry, fit and basket acceptance stay
  in code. Live UI/session/agent integration still requires B's wiring.
- Nam allows indispensable minimal frontend adaptations, such as correct per-variant photo
  rendering if the backend handoff cannot otherwise be consumed. Preserve B's visual design,
  workflow and branches; isolate any such change for review. This supersedes the earlier
  blanket no-frontend restriction. It does not require new UI work or authorise a redesign.
