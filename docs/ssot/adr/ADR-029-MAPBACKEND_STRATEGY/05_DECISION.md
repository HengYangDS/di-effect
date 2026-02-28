# Decision

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../ADR-029-MAPBACKEND_STRATEGY.md](../ADR-029-MAPBACKEND_STRATEGY.md)

**Selected Approach**: MapBackend uses a unified interface with auto selection (immutables fast
path, pyrsistent fallback) and a strict semantics contract.

**Notes**:

- Selection logic is implemented in `di_effect_compat.map_backend` (ADR-032).
- Core code imports the compat selector directly; compat is the public import path.

### Key Properties Coverage

| Invariant            | How the design guarantees it                          |
| -------------------- | ----------------------------------------------------- |
| Stable semantics     | Shared contract + parity tests (Appendix A2)          |
| Deterministic choice | Cached selection per process (Compatibility Strategy) |

### Key Object Mapping - SSOT

| Component      | Data Structure               | Rationale                                |
| -------------- | ---------------------------- | ---------------------------------------- |
| MapBackend API | Protocol + Mapping interface | Consistent map semantics across backends |
| Fast path      | `immutables.Map`             | High-performance HAMT map                |
| Fallback       | `pyrsistent.pmap`            | Pure-Python deterministic fallback       |
| Diagnostics    | MapBackend payload           | Detect backend drift across nodes        |

---
