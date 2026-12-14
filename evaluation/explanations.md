# Code-owned explanation facts and development audit

Implemented A-side numeric rendering and an independent offline packet auditor. These
components use the shared room, plan, context and checker report. No model, agent tool or
application endpoint is added. **B integration and full-product explanation evaluation remain
pending.** Tests use authored synthetic inputs; no human or final KPI result is claimed.

## Render from exact checked inputs

`roomcraft_solver.explanations.render_verification_explanation` takes the exact `Room`,
`Plan`, `VerificationContext` and `CheckReport`. It revalidates inputs, checks identities
and independently recomputes the report before displaying facts. All report fields except
the observation timestamp must agree. Matching hashes alone cannot authenticate a report.

The returned frozen `Explanation`/`ExplanationFact` dataclasses are A-private output, not
a shared HTTP contract or permission to release a plan. Use `dataclasses.asdict` for local
serialization. The existing orchestrator/display gate still decides whether the current
candidate can be shown. These objects must not be accepted from a model/client as evidence.

| Source state | Facts panel |
| --- | --- |
| Complete, current independent pass | Verified total, formatted exactly from integer cents |
| Complete, current rejected candidate | Only diagnostics for this exact candidate; no accepted-plan total |
| Missing, stale, altered or malformed report | Static unavailable/outdated message, no facts |
| Incomplete check or trusted-input mismatch | Static incomplete message, no measurements |
| Checker error or unsupported amount semantics | Static unavailable message, no facts |

`render_solve_explanation` preserves infeasible, timeout, search-limit, invalid-input and
error states. Without a returned candidate it shows no numeric diagnostics from an earlier
failed attempt. A timeout is not a proof that the furniture cannot fit. Nonverified solve
statuses must come from the backend; structural validation does not authenticate them.

Every fact binds a code-defined template, total or exact violation index, code, item IDs,
target, integer value and unit. IDs are metadata; retailer names and free text never enter
the audited sentences. B can resolve escaped labels separately.

- Totals and budget excess use cents, with two decimal places and no floating-point money.
- Overlap diagnostics describe the checker's rounded-up minimum axis-aligned separation
  for that conflict. This is neither intersection width nor a recommended safe movement.
- Roof/installation deficits describe vertical height, never a horizontal movement.
- Operating-clearance amounts use the target's unambiguous identity to distinguish
  slope height from separation. Unidentified or ambiguous targets stay qualitative.
- Walkway/out-of-room/anchoring/missing-item findings do not invent measured distances.
  Required policy width is not a measurement of available width.

## Register and audit development packets

Keep exact inputs and outputs in ignored local artifacts. `ExplanationStudy` in
[explanations.py](explanations.py) contains `version: explanation-development-1`,
`partition: dev`, `purpose: authored_smoke` or `provided_development`, and up to 100 cases.
Each case has a unique `id` and the existing `room`, `plan`, `context`, `report` fields.
The report may be null to test safe handling of missing verification. A zero-case study
is allowed and reports no rate. Register cases before observing output.

`ExplanationPackets` contains `version: explanation-packets-1`, the SHA-256 of the exact
study file bytes, and `packets: [{case_id, packet}]`. The packet is the serialized renderer
output. Omit missing responses; they remain missing in the registered denominator. Null
or malformed packets are supplied failures, not missing cases. Duplicate or unregistered
case IDs and mismatched study hashes reject the batch. Do not add identifying room labels
or participant records to committed files.

```sh
uv run python -m evaluation.explanations \
  --study artifacts/explanations-dev/study.json \
  --packets artifacts/explanations-dev/packets.json
```

The CLI reads bounded regular JSON with duplicate-key/symlink protections and prints a
report without overwriting inputs. Keep the output with the unchanged source files.
It hashes both files and the auditor/checker/schema source identities. Hashes establish
byte consistency, not study registration timing, catalogue approval or producer identity.
Run in a fresh process; concurrent source changes invalidate aggregate positive credit.

The auditor imports no renderer or renderer helper. It freshly checks the raw inputs and
resolves every expected fact independently against a fixed template specification. It
compares exact packet identity, state, message, source field, code, item/target, value,
unit, formatting and full text. A number appearing somewhere in the report is insufficient.
Missing/duplicate/extra facts, swapped units, added prose, changed signs, word/Unicode-number
additions and wrong-item bindings fail. An incomplete packet earns no numeric credit.

The result separates all registered cases, exact packet matches, expected source states,
missing/mismatched/audit-error cases, and expected/matched numeric facts. Zero expected
numeric facts yields an undefined numeric-agreement rate. A missing/mismatched packet with
zero expected numbers also suppresses the aggregate rate: an invented number or missing
unavailable-state response cannot silently receive zero denominator weight. Exact-packet
agreement and all-packets-match coverage remain separate. Any reference-checker error also
suppresses the overall rate, retaining the failed case. Historical per-case observations
remain visible if a source-identity change invalidates aggregate credit.

This is an audit of the supported code-owned fact panel, **not arbitrary model prose**. B
must keep its prose from supplying numeric or fit/acceptance claims and integrate the
backend-owned panel. Removing digit characters cannot enforce that boundary. Application
explanations, real catalogue facts, human comprehension and final evaluation are unmeasured.

Boundary review owners: Nam Tran (A implementation), Luis Leutbecher (A reviewer), Ishani
Budhwar (B integration/reviewer). Reviews remain pending; this document records no sign-off.

## Retained synthetic smoke

`artifacts/evaluation/explanations-dev-20261128T223044553704Z` retains eight authored
cases: a verified total, an over-budget candidate, a roof conflict, stale/missing/forged
reports, a deliberately missing packet and deliberately altered explanation text. All
six ordinary renderer packets exactly matched; the missing and altered packets failed
as intended. The all-registered numeric rate is 6/8 (75%), including these two authored
failures. This is an adversarial tooling check, not a measured product explanation rate.
The manifest binds original study/output/result bytes, fixture and renderer hashes:
`sha256:34828158aa6c633885f1ee8530f6cf8075e1234aa29bb1f86b7febc2411ed687`.

After the peer-review fix for failed packets with zero expected numbers, an unchanged-input
replay at `artifacts/evaluation/explanations-reviewed-20261128T223246338889Z` retained
the same six matches and two failures. It separately reports exact-packet agreement 75%
and `all_registered_packets_match: false`. Manifest:
`sha256:2cee730b5686870cfa8e236e7aefe41aed95bea4d60ec73d840a859dbfd15c56`.
The original run is preserved. Additional mixed-batch regressions cover invented facts,
digit/word-number messages and missing packets in unavailable, stale, incomplete and
qualitative-only states; those failures now suppress a misleading aggregate numeric rate.
