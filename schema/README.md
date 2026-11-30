# schema

Shared room/plan shapes, defined once and imported by api, solver and web. Format (Pydantic vs JSON Schema, generation) is open: ROO-16.

The editor imports only the room types from ROO-16 at
`fbd6b805aee8361ee5f5e76f2cf4576f37097c2a` in `ts/roomcraft.ts`. Unused declarations
and generated comments were removed; retained type shapes are unchanged. The source
of truth is the Pydantic models on that branch. This type-only dependency
does not merge ROO-16 or provide runtime validation. Reconcile with the accepted schema
before backend integration; review contacts are Luis (A) and Ishani (B).
