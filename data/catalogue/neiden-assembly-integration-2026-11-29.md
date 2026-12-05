# Complete NEIDEN recipe stored as an unapproved candidate

The [NEIDEN candidate](candidates/ikea_40395245.json) now contains its exact additional
purchases: one LURÖY 90160211 and one ÅGOTNES 00480858. The frame remains EUR 70,
the parts EUR 25 and EUR 40, giving **EUR 135 before delivery**. The alternative shop
combination 59248612 corroborates compatibility; it is not purchased or counted again.

The recipe stores a **94 × 205 × 79 cm conservative enclosing volume**, retaining the
original frame's 94 × 205 × 65 cm source dimensions separately. The 79 cm bound comes
from the supported stacking relationship: the frame's support plane cannot exceed its
65 cm maximum height, then the 4 cm base and 10 cm expanded mattress are added. This
is not a measured sleeping-surface height, comfort assessment or human headroom claim.
The full derivation and original source hashes are embedded in the assembly evidence.

The [original research](neiden-assembly-research-2026-11-28.md) and historical JSON remain
unchanged. Integration reused and hash-checked retained product pages, manufacturer
combination, frame manual and mattress care document. Independent AI source review also
re-extracted all three exact products and the manufacturer combination, checked the earlier
frame/slat observations, and inspected the 16-page frame manual and support/slat details.
That review supports storing this recipe; it is separate from human review and approval.

The candidate records freestanding construction and zero mechanical operating extension
on all four sides for this fixed configuration. These are labelled source interpretations.
They exclude access by a person, bed-making, cleaning, assembly and sitting or standing
under a roof. Required access sides remain unset. Structural completeness means the
configured frame/base/mattress, excluding bedding, toppers, risers, storage and assembly
tools/services. Selecting any of those additions requires revisiting cost and geometry.

## Partial recipes remain ineligible

AssemblyPart.delivery_rule_id can now be missing or null in research candidates, as it
already could for the base product. The real compiler emits a separate MISSING issue
for each unknown part. It cannot inherit a base tariff, treat shipping as free, or produce
a trusted product snapshot after approving otherwise incomplete metadata. Known different
service groups remain unsupported. Complete existing recipe hashes are unchanged.

This bed keeps approval=null, unset delivery for all three purchases, no chosen access
side and no selected attribute tags. The real validator still releases **zero snapshots**.
The [integration record](neiden-assembly-integration-2026-11-29.json) retains input/output
hashes, source receipts, exact changed/preserved fields and dated validator results.
Original price, dimensions, image, stock and package observations keep their dates.
Separate component records were not modified, and no new source request was made.

Validation for the schema/compiler change: 330 focused Python tests, generated-schema
consistency, TypeScript, frontend build/lint and two frontend tests passed. Tests cover
null and omitted part tariffs, multiple missing parts, missing base tariff, mismatched
known services, outdated/current approvals, valid completion and historical identities.

Boundary review owners: Nam/Luis (A), Ishani (B); human review remains pending. Actual
delivery terms, accepted access/freshness/tag policies, content-bound product review and
physical usability evidence remain separate tasks.
