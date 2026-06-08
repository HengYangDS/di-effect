# Design: Handoff Recovery Clock Boundary

---

## Decision

Handoff recovery reporting treats `generated_at_utc` as metadata for one derived control-plane
contract artifact. The CLI runtime boundary owns acquisition of that timestamp through a core
`Clock`; the contract builder receives the formatted timestamp as data.

This keeps the boundary consistent with the existing control-plane audit, routing projection,
resource catalog, quality-tool inventory, repo ontology, and compliance-diff clock convergence
slices.

## Alternatives

- Keep `utc_now()` in the contract builder: rejected because projection helpers would keep a local
  wall-clock dependency.
- Add a handoff recovery timestamp service: rejected because a single generated metadata value does
  not justify another abstraction.
- Move handoff recovery validation or signal extraction into core runtime: rejected because those
  helpers are control-plane projections, not substrate capabilities.
