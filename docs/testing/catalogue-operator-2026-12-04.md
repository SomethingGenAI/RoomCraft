# Catalogue operator verification — 4 December 2026

Nam implemented the focused maintenance workflow from validated application PR48/a01d287.
The operator CLI supports current DB export, read-only due checks, saved-source metadata,
offline batches/resume, exact review, reviewed export and preview/explicit publication.
[Runbook](../catalogue-operator.md). No UI, public HTTP/schema, source catalogue, media,
vector, migration, provider configuration or lockfile changed.

## Local checks

- Full Python/PostgreSQL: 2,727 passed, no skips, 196.78 seconds. This collection preceded
  the last adversarial source case. Final operator suite after that change: 31 passed,
  including disposable PostgreSQL, 0.82 seconds. The prior full collection was 2,722;
  the subsequent five identity/two-product resume cases and adversarial case passed.
- Focused renewal/bundle/operator combination before those final six cases: 69 passed.
- Ruff, 248-file format check, settings JSON, whitespace and UV lock checks passed.
- Web, shared schema, migrations, source catalogue/media/vectors and dependency files
  are byte-identical to PR48/a01d287. Their prior Node22/generated-contract evidence
  remains scoped to those unchanged files; no frontend change/browser retest is claimed.
- Four changed/new source/test/runbook files matched zero configured credential patterns;
  no ignored environment, connection string, source cache or study record was staged.
- A separate AI code review reproduced an interrupted-final-file issue. Atomic exclusive
  output plus interruption/no-overwrite tests fixed it; final AI review found no blockers.
  That reviewer ran 24 offline cases before the last six additions, not the DB/full suite.

Cases cover changed price, unavailable/cached postcode stock, changed dimensions, failed/
tampered/future/incomplete capture, deep untrusted JSON, exact review identity, interrupted
result publication and two-product resume, read-only preview, atomic bundle publication,
stale expected heads and immutable rollback. Source pages/review assertions are authored
fixtures, not new retailer observations or actual human/source approval.

Configured Linux/PostgreSQL and native Windows CI are checked on the published head and
linked from the PR's final verification comment. Windows includes operator tests; its DB
case explicitly skips there because that smoke job has no PostgreSQL service.

## Operating limits and handoff

All 80 real products, observations, grants and original image vectors remain unchanged.
No source fetch, source renewal, live Neon mutation, embedding/model call, deployment or
held-out evaluation occurred. Source method/permission, actual source/use review, cadence
and image/motion/installation evidence remain human/source-owner work under ROO-35/106.
Luis retains existing coordination; any authorized teammate may operate the tool. Thanh
retains full embedding/retrieval lead. No recurring scheduler or live-stock assurance.
Passing software tests is implementation evidence; human acceptance and KPIs remain separate.

## Neon readback after Nam's database clarification

A subsequent read-only check of the configured Neon target succeeded with
transaction_read_only=on: 80 products, 80 media and 80 vectors; 78 eligible at 80331.
Catalogue and bundle IDs match the 3 December import in the live-catalogue runbook.
This confirms the existing store can read the main database; it performs no migration,
renewal or publication and does not identify the Neon branch as production/development.
The no-call statements in the earlier implementation record precede this later readback.
