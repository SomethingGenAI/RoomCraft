# Catalogue-backed Furnish UI — 3 December 2026

Implemented on an isolated feature branch from 28912d0. The shared manual-check dependency
was consumed by an ordinary merge of df48cbc, preserving its commits and authors; no backend
implementation was edited in the frontend change. Nam authorized this bounded integration in
catalogue-ui-integration-plan-2026-12-03.md. Dennis's CSS, navigation, canvas renderer, cards,
filters, tabs and pane structure are retained. Furnish now reuses the existing drawing-status
band so verification remains visible when the chat is scrolled. Plan's owned-piece form adds
explicit category/access-side confirmation; neither is guessed from labels or sample IDs.

## Connected behavior

- Furnish browses CatalogueProductView records from the same catalogue hook as Picks, including
  when ranking fails. It uses current source titles, dimensions, complete-product merchandise
  prices, exact compatible colour IDs and permitted image URLs. Missing/failed photos have an
  explicit fallback; no RGB values, materials, photos or universal finishes are fabricated.
- A colour choice swaps the exact record/link/image/price together. A corresponding Like moves
  to the new exact SKU; a Pass still excludes its exact old SKU. A colour choice cancels an
  obsolete pending ranking response. Back/Continue retains choices in App's transient state.
- Let AI choose and chat call /api/intake/messages followed by /api/plans. Requests carry current
  wishes, explicit must-haves, budget, source variant IDs and exact feedback. Those variant IDs
  are soft generation wishes, not a promise that the model will select them. Manual selection
  and colour substitution use /api/plans/check with the shared ManualPlanDraft: IDs, priorities,
  pins and placements only, with no placeholder snapshots or client verification assertions.
- The frontend releases only a backend verified response bound to the current room, budget,
  catalogue and request identity. Missing/mismatched responses, edits, previews and resets clear
  verification. Late replies cannot restore old acceptance or revert a newer successful edit.
  Rejected manual edits revert their pieces and remain visibly unverified. Must-have/owned/pin
  authority remains in backend code.
- Catalogue canvas pieces are explicit visual adapters. They are split from measured owned items
  before room updates and never serialized into Room.owned_items. Totals, delivery, explanation
  facts and shopping lines come from the released backend result. Review's placeholder no longer
  falsely says that no plan exists after a successful generation.

## Checks and scope

Offline frontend suite: 190 passed, including synthetic HTTP, state and UI regressions for
intake/planning/check routes, exact variants, hidden Like removal, pending ranking, backend
refusal, malformed/mismatched acceptance, input edits, reset, late replies and manual reversion.
Node22 build/lint passed. Combined Python suite: 2360 passed, 42 PostgreSQL cases skipped because
no disposable database was configured here. Ruff check/format, settings JSON and whitespace
passed. The shared contracts were generated and committed by the backend dependency; this
frontend task did not author a schema or regenerate it independently.

Chrome inspected a temporary task-owned standard-library HTTP fixture server at 127.0.0.1:5196.
The server served the production frontend build and authored synthetic catalogue/intake/planning
responses; its ranking route deliberately failed. The browser reached Furnish despite that
failure, displayed source placeholders, rendered a scripted verified result and rejected a
scripted colour edit while clearing verification. Actual emulated viewports: desktop 1440×900
and mobile 390×844, with no horizontal page overflow. Desktop pane columns remained
220px / 614px / 320px within the 1154px workspace; mobile retained the existing vertical order.
[Desktop screenshot](furnish-desktop-synthetic-2026-12-03.jpg) and
[mobile screenshot](furnish-mobile-synthetic-2026-12-03.jpg) contain visibly labelled synthetic
products/results. They were captured before the final offline-tested owned-palette drop protection, pending-Like race and
Review-copy corrections; those corrections do not change CSS or pane structure. The temporary
server/tab were stopped/closed. Python Playwright was unavailable, so Chrome MCP was used.

The check-llm-solver-split review followed generation → backend release and manual candidate →
trusted catalogue → independent checker → response → render. No new model tool, planning loop,
constraint relaxation or frontend verification authority was introduced. The browser's input
checks are defensive identity checks; backend status is the release authority.

## Remaining acceptance

This task did not run real PostgreSQL → planning HTTP → browser, a live provider, paid calls,
source-rights approval, human UAT, held-out evaluation, deployment, push or PR creation. Existing
catalogue photo rights remain unconfirmed. Default/example geometry is not evidence of measured
physical fit; the UI labels verification against current inputs and discloses example inputs.
This bounded UI supports one entrance door and delivery to the existing catalogue destination
80331; multiple-door entrance selection and destination controls remain outside this slice.
Free-text Ideas wishes must be interpreted through generation before a manual check can reuse
that profile; manual checks themselves make no model call. Trusted owned category/access facts
must be confirmed in Plan. B's stateless previous-plan/session limitations remain as documented
in manual-planning-check.md; no durable storage or new consent/session system was added.

Final handoff follow-up: generation also carries exact source IDs from the current manual draft,
including when ranking failed and Picks is empty. They remain soft wishes; explicit manual
checks enforce exact selections. An added draft/Picks regression brings the frontend total to
191 passed; build/lint and whitespace passed again. No new browser/provider/backend run was
needed for this request-data-only correction.
