# Design

---

## Boundary

The registry should track the canonical example builder callable. Adding
`build_multi_sink_poc = build_multi_sink_spec` would create a caller-preservation alias and hide the
stale registry entry, so the registry is corrected directly.

## Proof

The focused pipeline specs policy test imports every registered builder and verifies the callable
exists.
