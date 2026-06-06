# Design: Compliance Diff Clock Boundary

---

## Decision

Compliance-diff generation treats `generated_at` as metadata for one derived report payload. The
runtime command boundary owns acquisition of that timestamp through a core `Clock`; the diff report
builder receives the formatted timestamp as data.

This keeps the boundary consistent with the existing control-plane audit, routing projection,
resource catalog, quality-tool inventory, and repo ontology clock convergence slices.

## Alternatives

- Keep `utc_now()` in the report builder: rejected because projection helpers would keep a local
  wall-clock dependency.
- Add a compliance timestamp service: rejected because a single generated metadata value does not
  justify another abstraction.
- Move compliance diff calculation into core runtime: rejected because compliance comparison is a
  governance projection, not a substrate capability.
