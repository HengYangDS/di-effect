# Problem Statement

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../ADR-001-IMMUTABILITY.md](../ADR-001-IMMUTABILITY.md)

**Core Question**: How should the framework core choose data structures that meet performance
targets while supporting version management, concurrency safety, and deep immutability?

### First-Principles Requirements - Invariants

- **Version semantics**: Updates return a new version within the immutable boundary; old versions
  remain rollback-safe within a defined retention window (Scope is a runtime-store exception).
- **Retention policy**: Versioned structures expose explicit release and bounded retention to
  prevent unbounded memory growth.
- **Deep immutability**: Core structures are recursively immutable with structural sharing within
  the defined boundary.
- **Hashability**: ExecutionPlan dependency lists are canonical tokens (hashable and
  deterministically ordered); the compiler normalizes unordered inputs for stable cache keys across
  backends and Python versions.
- **Thread Safety**: Lock-free reads, controlled writes.

### Functional Requirements

- **MapBackend usage**: Core hot-path maps use MapBackend; selection and diagnostics are defined in
  ADR-029.
- **Runtime store**: Scope supports concurrent reads and on-demand writes (Copy-on-Write).
- **Version lifecycle**: Default retention window is current + previous; configurable TTL/max
  generations; explicit release on version swap; Scope binds to version.
- **Deterministic plan normalization**: ExecutionPlan compiler canonicalizes unordered inputs
  (maps/sets) into stable, ordered tokens for cache keys.

### Assumptions

- **Process-local storage**: Core structures are in-memory and process-local; cross-process sharing
  is out of scope.
- **Hashable keys**: Map keys are hashable (types or tokens), enabling stable hashing.

### Non-Goals

- **Business-layer freedom**: User data structures are not forced to be immutable.
- **Optional extension**: C extensions are not mandatory; the fast path is optional.

### Performance and Stability Targets

- **Budget note**: Targets are centralized in `guides/perf/01_BENCHMARKS.md` (ADR Budget Targets).
  This ADR defines which budgets apply.
- **Target applicability**: Targets are absolute per backend; CI gates each backend independently.

---
