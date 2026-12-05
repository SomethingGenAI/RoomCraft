# Gated frozen explanation and cheaper-alternative checks

Implemented engineering-library tooling. **No actual held-out inputs were opened or run while
building it.** Tests use temporary authored seals, invented product approvals and vectors,
the actual engine and services, and the existing independent auditors. This does not establish
physical fit, real product approval, production-agent behavior or completed human evaluation.

## Register before freezing

Keep the existing [freeze inventory](freeze.md) and the room's
[engine-room-expectations-1](final.md) expected_path contract. Add an internal_checks object to
the room's provenance_path JSON. The generic freeze already seals these bytes; no inventory or
shared-schema change is needed. Review the complete registration before freezing. Never reopen
a seal to add settings or results.

The object must match FrozenInternalRoom in [final_internal.py](final_internal.py):

- version: frozen-internal-checks-1; purpose: authored_smoke or provided_evidence; provenance:
  a truthful account of where the source inputs came from.
- source_limits: every SolveLimits field, including defaults, with no unknown fields. Runtime
  defaults or environment settings cannot fill omissions in a frozen run.
- requests: exactly three distinct budgets matching the inventory and engine requests. Each
  supplies budget_cents and an explicit alternative_targets list of selection item IDs. An
  empty list explicitly opts that budget out of alternative checks; it proves no coverage.
- alternatives: null when there are no targets, or a complete FrozenAlternativeConfiguration:
  the shared catalogue, VectorBundle, timezone-aware as_of and complete AlternativeSearchLimits
  with all nested SolveLimits fields. max_results must be 3. Catalogue facts, approvals, image
  hashes, vector model/recipe identities and values therefore belong to the seal.

There are at most 100 rooms and 30 alternative targets per room-budget. The same product in
multiple budgets counts as one distinct source product, not several. Missing/malformed settings
retain all three room-budget slots; any independently valid target registration is retained too.
Unknown or ambiguous target lists are reported as unknown coverage, never silently treated as
an empty successful study. Invalid ranking sources retain their service failures.

## Run only for an authorized final evaluation

The team request is a recorded assertion, not an authentication mechanism or permission grant.
The independent digest must match the manifest before any frozen case is captured. All cases
must pass byte-integrity checks before engine execution. After that gate, the runner consumes
only captured bytes, including original files retained in its output.

~~~sh
uv run python -m evaluation.final_internal \
  --root docs/private/held-out \
  --manifest docs/private/held-out/freeze-manifest.json \
  --expected-sha256 'sha256:<independently recorded digest>' \
  --final-evaluation-request '<reference to the actual team request>' \
  --output artifacts/evaluation/final-internal-001
~~~

The command makes no model or network calls. Output must be a new nonsymlink directory;
repository output must be ignored. An interrupted directory without its final manifest is
incomplete and cannot be reused. Do not remove failed evidence to rerun into the same directory.

For every sealed source selection the existing final engine runner solves and independently
rechecks it. Only an exact, current released source proceeds to downstream checks. The actual
code-owned explanation renderer receives copied inputs; its packet is saved before the
independent explanation auditor reconstructs checker facts. The actual find_similar_for_less
service then runs for each target; its input and raw result are retained before the existing
alternative auditor rechecks authority, ranking, selection preservation, fit and delivered
savings. Service input mutation invalidates its offer credit. A renderer failure does not skip
alternative checks, and a service failure does not erase the explanation result.

## Evidence and limitations

Output contains the seal and captured originals, exact derived engine inputs/results, bound
explanation studies/packets/grades, alternative inputs/raw results/grades, one JSONL row per
room-budget, summary, runtime/source identities and a final manifest of file hashes. No exception
message text is logged; exception types and raw service outputs remain available for diagnosis.

All results retain partition=held_out. The development explanation reader and grader still
reject final studies. Trusted Python adapter types allow code reuse; JSON cannot select a
Python type to bypass the gate. Runtime source changes invalidate positive summary credit.

Every room-budget remains in the explanation denominator. A failed or missing source layout
is unavailable, not a successful conflict explanation. Numeric agreement is unset when any
registered case is unavailable, its independent audit errors, or a failed packet has no numeric
reference. Exact packet agreement and coverage remain separate. This adapter currently audits
rendered successful source plans; it does not grade arbitrary model prose or claim coverage of
all conflict explanations.

Alternative counts preserve known registered targets, service errors, limited searches, distinct
source products and missing style ratings. Empty results do not demonstrate a verified top
three. The command exits nonzero for invalidated evidence, unavailable/mismatched explanations,
failed target audits, or service invalid_input/error states. An honestly limited search can be a
valid observation with fewer than three offers; its coverage remains explicit.

Non-room inventory IDs are listed as unevaluated by this adapter; saved wish/edit grading has
its own final adapter. No B integration, live agent, physical measurement, human style rating,
SUS, twenty-product study completion or production K6 certification is supplied here. Historical
catalogue approval assertions and vectors neither refresh retailer facts nor authorize products.
Tests are software evidence only, not a completed frozen study or course KPI result.
