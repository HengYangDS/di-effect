# Problem Statement

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../ADR-029-MAPBACKEND_STRATEGY.md](../ADR-029-MAPBACKEND_STRATEGY.md)

**Core Question**: How should di-effect-core select and govern MapBackend implementations while
ensuring stable semantics and diagnostics across environments?

### First-Principles Requirements - Invariants

- **Semantic invariant**: Map operations are consistent across backends.
- **Behavioral invariant**: Backend selection is deterministic and process-wide.

### Functional Requirements

- Auto-select a fast backend when available and fall back safely when not.
- Ensure consistent MapBackend semantics across backends.
- Expose backend selection diagnostics for observability.
- Keep selection logic minimal and cached.

### Assumptions

- **Fast path**: `immutables.Map` is available when the `immutables` extra is installed with a
  compatible wheel.
- **Fallback**: `pyrsistent.pmap` is always available (core dependency).

### Non-Goals

- Cross-process backend synchronization.
- Runtime hot-swapping of backend implementations.
- Exposing backend-specific APIs to user code.

### Performance and Stability Targets

**Budget note**: Targets are centralized in `guides/perf/01_BENCHMARKS.md` (ADR Budget Targets).
This ADR defines which budgets apply.

---
