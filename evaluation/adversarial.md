# Authored geometry stress benchmark

Run `uv run python -m evaluation.adversarial` for eight authored development rooms at
EUR 250, 500 and 900, using the existing explicitly synthetic furniture profile. This
extends the dataset benchmark without changing its 60 cases or reading any held-out data.
It calls the actual protected recovery flow and independently checks every released plan.

| Room variant | Expected behaviour |
| --- | --- |
| L-shaped outline | Place the required selection inside the concave outline. |
| L-shaped outline with inner-wall roof slope | Respect the slope across the full furniture/use envelope. |
| Opposing roof slopes | Respect both low sides of the roof. |
| Directional use space | Preserve the chair's 60 cm rear allowance and wardrobe side allowances. |
| Entrance exactly 60 cm | Find a plan under the explicit 60 cm walkway policy. |
| Entrance 59 cm | Never release a plan through the undersized entrance. |
| Divider opening exactly 60 cm | Reach a required chair pinned across the divider. |
| Divider opening 59 cm | Never release a plan with that unreachable pinned chair. |

The eight source groups are `authored_*`; they are not measured or dataset-derived rooms.
Prices, delivery fees, policy and furniture use allowances are authored test values,
not real product evidence. The low budget exercises removal of the optional wardrobe;
bed, desk and chair remain required. These cases do not test human standing headroom,
ergonomics, assembly safety, live catalogue eligibility, model calls or application latency.

The six deliberately impossible passage cases remain in the all-request denominator.
Their solver outcome is preserved: withholding a plan after `search_limit` is a safety
observation, not an infeasibility proof. Regression tests also take a genuinely verified
60 cm layout and reduce only the room passage by 1 cm; the independent checker reports
`NO_WALKWAY`, with no identity mismatch. This supplies direct boundary evidence.

Each run writes original room/selection/context/limits, per-request results, summary and
an exact-byte manifest to a new ignored directory. Input mutation or relevant source-code
changes invalidate `positive_results_usable` and cause command failure. Consumers must
respect this flag; retained diagnostic counts do not override it. Runtime versions and
profile/source hashes are retained. No successful result is substituted for a failure.
`--time-limit` and `--max-candidates` explicitly control the shared per-request limits.

Measured development run: `artifacts/evaluation/adversarial-dev-20261128T225634526126Z`.

- 24/24 requests recorded; all 18 intended capability cases released and independently passed.
- Six undersized-passage requests stayed blocked, all with `search_limit`; zero unsafe releases.
- No mutated inputs or source changes during the run; positive results usable.
- Median engine time 0.321 s; nearest-rank p95 1.460 s, including the blocked requests.
- No model calls. These timings exclude API/UI, database, embeddings and any planning agent.

Eight focused regression tests pass, including mutation invalidation. An AI peer separately
reconstructed all 24 saved input hashes and independently rechecked all 18 released plans in the earlier retained
`adversarial-dev-20261128T225330918031Z` run. That older run predates the mutation/runtime
manifest hardening; it remains unchanged. The peer also demonstrated that an injected
input mutation makes the current runner fail and invalidate positive results. Human
review and physical validation remain pending. These are development observations, not KPIs.
