# Selection Guidance

- **Status**: Active

- **Last Updated**: 2026-02-28

- **Reference map**: [../ADR-029-MAPBACKEND_STRATEGY.md](../ADR-029-MAPBACKEND_STRATEGY.md)

- Use `map_backend()` for all core maps; never instantiate backend classes directly.

- Do not rely on iteration order; sort when deterministic output is needed.

- Use `select_map_backend()` to pin a backend explicitly and pass the selection into
  `map_backend()`/`map_backend_info()`; global selection is removed.

### Derivation Steps - From Invariants to Design

1. Deterministic choice -> explicit selection per injector or call.
2. Semantics parity -> shared contract + property tests.

---
