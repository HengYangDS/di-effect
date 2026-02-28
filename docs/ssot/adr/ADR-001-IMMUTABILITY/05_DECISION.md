# Decision

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [ADR-001-IMMUTABILITY.md](ADR-001-IMMUTABILITY.md)

**Selected Approach**: `MapBackend` (selection/diagnostics in ADR-029) for hot-path maps +
`pyrsistent` (graph structure) + `di_effect_compat.attrs.frozen` + tuples for immutable value
objects (ExecutionPlan, Computation, Registration).

## Key Properties Coverage

| Invariant         | How the design guarantees it                                                               |
| ----------------- | ------------------------------------------------------------------------------------------ |
| Version semantics | Persistent MapBackend + explicit version counters in mutable shells                        |
| Retention policy  | Bounded retention (current + previous) + explicit release + Scope version binding          |
| Deep immutability | attrs.frozen + tuples for value objects; pyrsistent for graph                              |
| Hashability       | ExecutionPlan dependency tuples are canonical tokens; compiler normalizes unordered inputs |
| Thread safety     | Lock-free reads; CoW + Scope lock for writes                                               |

### Key Object Mapping - SSOT

| Component       | Data Structure                                                                     | Rationale                                 |
| --------------- | ---------------------------------------------------------------------------------- | ----------------------------------------- |
| Registry        | Mutable shell + `MapBackend`                                                       | Version semantics + hot path performance  |
| DependencyGraph | `attrs.frozen` + `pmap` + `pset`                                                   | Graph structure + structural sharing      |
| ExecutionPlan   | `attrs.frozen` + tuple                                                             | Stable cache key + ordered access         |
| Registration    | `attrs.frozen`                                                                     | Immutable record, minimal overhead        |
| Computation     | `attrs.frozen` + tuple + `MapBackend`                                              | Immutable description + hot path metadata |
| Scope           | Mutable store + `MapBackend` + `Lock`                                              | Copy-on-Write concurrent reads            |
| Config          | `di_effect_compat.attrs.frozen`                                                    | Simple value object, uniform style        |
| Result          | See [ADR-023](../ADR-023-RESULT_TYPE_DEFINITION/ADR-023-RESULT_TYPE_DEFINITION.md) | Result semantics SSOT                     |

**Notes**:

- Scope is a runtime store: the store reference is mutable. Internally it uses `MapBackend` for safe
  concurrent reads; writes replace the internal `MapBackend` reference and do not return a new
  Scope.
- Scope is version-bound; switching registry versions requires a new Scope or an explicit reset to
  avoid mixed-version instances.
- ExecutionPlan compiler canonicalizes unordered inputs (maps/sets) into stable, ordered tokens; no
  iteration-order dependence.
- MapBackend selection, semantics, and diagnostics are defined in ADR-029; core components use
  MapBackend for hot-path maps.
- MapBackend remains a core abstraction; keep the interface minimal and selection centralized per
  ADR-029.
