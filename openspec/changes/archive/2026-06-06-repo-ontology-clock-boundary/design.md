# Design: Repo Ontology Clock Boundary

---

## Decision

Repo ontology generation treats `generated_at_utc` as metadata for one derived artifact payload. The
CLI runtime boundary owns acquisition of that timestamp through a core `Clock`; the ontology payload
builder receives the formatted timestamp as data.

This keeps the boundary consistent with the existing control-plane audit, routing projection,
resource catalog, and quality-tool inventory clock convergence slices.

## Alternatives

- Keep `utc_now()` in the payload builder: rejected because projection helpers would keep a local
  wall-clock dependency.
- Add a repo ontology timestamp service: rejected because a single generated metadata value does not
  justify another abstraction.
- Move ontology loading or rendering into core runtime: rejected because those helpers are repo
  projections over ontology data, not substrate capabilities.
