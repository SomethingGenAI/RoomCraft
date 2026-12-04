# Catalogue expiry during planning — development regression

The production planning service captured the source-check time before provider calls.
Four offline reproductions released a verified plan even after catalogue evidence expired
during the initial style embedding, search embedding, generation, or placement search.
All four failed before the fix; no provider was called.

The application now passes a live clock to search, reassesses the immutable request
catalogue before constructing each agent selection and its solve context, and resolves
recovery/release delivery from a current assessment. After independent verification,
release also checks that selected products and the identical delivery authority remain
eligible. Manual checks use the same final gate. A later release failure cannot retain
an explanation saying the plan is verified.

Seven new fake-clock regressions cover the four slow-request phases and manual release
one microsecond before, exactly at, and one microsecond after the price-age cutoff.
The existing policy allows evidence exactly at its maximum age and excludes older
observations. No source dates, approvals, prices or policy thresholds were renewed.

The request keeps one immutable database snapshot. A changed snapshot or quote cannot
replace the facts underneath an earlier verification; it requires a fresh request.
This does not establish human source approval, live stock, or final KPI performance.

Boundary owners: Nam (A); Zishan and Ishani (B). The optional current-assessment callback
is backend-owned PlanningInputs metadata; no agent tool or frontend schema was added.
Final combined checks and reviewer acceptance are recorded in the subsequent PR handoff.
