# Physical measurement comparison

Implemented offline arithmetic and validation for the [physical fit sheet](human-evaluation.md#3-physical-fit-sheet--five-preselected-rooms).
**No real measurements have been supplied.** This tool compares observations; it does not
run a physical study, approve furniture or certify K1. Five real rooms still need people.

## Register before measuring

Prepare a `PhysicalRegistration` JSON using the types in [physical.py](physical.py). Keep it,
the underlying plans and completed observations in private storage, outside Git. Use anonymous
codes; keep addresses, names, consent documents and the roster separately. The registration
contains evidence digests rather than personal details or file paths.

| Registration | Required content |
| --- | --- |
| Study | `version: physical-registration-1`, `purpose` (`development_pilot` or `final_reporting`), protocol SHA-256, registered opaque measurer IDs, rooms |
| Room | Unique opaque ID and source group; origin (`tape_measured`, `online_only`, `synthetic`, `unknown`); exact room, plan, checker-report and consent-evidence SHA-256 digests; registered claims |
| Claim | Unique ID within the room, target item/feature ID, feature, planned centimetres and predeclared tolerance |

A human must check the planned values against the exact room/plan/report and confirm that
the registration covers the physical protocol. The scorer does not load or authenticate the
referenced evidence, infer planned values or prove that registration preceded measurement.
Duplicate room IDs, source groups, room byte hashes or claim IDs cannot inflate coverage.
An empty registry is permitted for preparation and reports no measurements and no rate.

Features distinguish footprint x/y/width/depth, reserved use space, walkway width, ceiling
height, furniture height, door-swing space and furniture-operation travel. This is a measurement
inventory, not a second Room or Plan schema. Record all required corner/roof/route samples;
one matching scalar cannot establish a whole footprint, route or moving envelope.

## Collect observations

`PhysicalObservations` has `version: physical-observations-1`, the SHA-256 of the **exact
registration file bytes**, and an `observations` list. Changing even whitespace in the
registration changes that binding. Preserve earlier versions and failed measurements.

Each row identifies a registered room, claim and measurer. For `state: measured`, supply
`method` (`tape_marking`, `room_measurement` or `actual_furniture`), `measured_cm`,
`uncertainty_cm` and an evidence digest. For `state: not_checked`, give a reason
(`unavailable_item`, `no_access`, `not_safe`, `instrument_unavailable`, `not_attempted`)
and omit measurement fields. An absent row is reported separately as missing.

Lengths are decimal **strings**, e.g. `"50.2"`, with at most three fractional digits. No
float, boolean, exponent, NaN, infinity or comma notation is accepted. Only x/y coordinates
may be negative. Furniture width/depth/height must be positive; other space/height/travel
values must be nonnegative. Differences remain signed for every feature.
Tolerance and uncertainty must be nonnegative and explicit; there is no zero default.
Uncertainty is a conservative bound on the reported difference, not a statistical confidence
interval. Account for instrument and reference uncertainty as applicable.

Tape markings can measure only the declared two-dimensional footprint/reserved-space/route
features. They cannot establish height, door movement or drawer travel. Furniture height and
travel require `actual_furniture`; empty-room measurements cannot substitute. Method labels
remain collector assertions, so the human reviewer still needs the underlying evidence.

## Run and interpret

```bash
uv run python -m evaluation.physical \
  --registration /path/to/private/registration.json \
  --observations /path/to/private/observations.json
```

The command reads bounded regular JSON files, rejects duplicate keys/symlinks and prints a
summary containing input/scorer hashes. It makes no network call and writes no source file.
Validation errors print the exception type without echoing private input values. Keep the
output privately with the unchanged inputs; use a new filename for each correction/recheck.

Code computes `difference = measured − planned` using exact decimal arithmetic. Its interval
is `[difference − uncertainty, difference + uncertainty]`. A result is:

- **within tolerance** when the entire interval lies in `[−tolerance, +tolerance]`;
- **discrepancy** when the entire interval lies outside that band;
- **inconclusive** when uncertainty overlaps the boundary.

For illustration only: planned 50 cm, measured 51 cm, uncertainty 0.2 cm and tolerance 1 cm
gives `[0.8, 1.2]`, hence inconclusive. A zero-uncertainty difference exactly at tolerance
is within the band. A larger-than-planned walkway is a positive discrepancy, not automatically
an unsafe outcome. Geometry, causes and usability need separate interpretation.

Every registered claim and room remains in the report. It separates missing, explicitly
unchecked, measured, inconclusive and discrepant results, plus measurement methods and room
origins. The proportion within tolerance uses **all registered claims**, not only measurements
that happened to match. An empty denominator yields `null`. Room completeness refers only to
its registered claims; it is not proof that the protocol was complete.

`kpi_completion_certified` is always false. Hashes do not certify real rooms, consent, valid
software plans, suitable wall fixings or human usability. The scorer complements the independent
geometry checker and the five-room protocol; it does not replace either. Tests use explicitly
authored temporary values, never participants or frozen test rooms.

**GenAI acknowledgement:** Codex for Nam Tran (exact model ID unknown) drafted this workflow
and implemented the scorer. Team methodology review and actual human measurements remain pending.
