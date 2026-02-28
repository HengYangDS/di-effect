# Compatibility Strategy

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../ADR-029-MAPBACKEND_STRATEGY.md](../ADR-029-MAPBACKEND_STRATEGY.md)

**Dual-path strategy**:

- **Fast path**: `immutables.Map` when installed via extras.
- **Fallback path**: `pyrsistent.pmap` when the C extension is unavailable.
- **Fail-fast rule**: `pyrsistent` and `pyrsistent.typing` are required; missing them is a hard
  error.
- **Unified interface**: `MapBackend` Protocol with consistent semantics (Appendix A2).
- **Selection rule**: Auto selection happens per call; explicit selection passed in to avoid global
  state.
- **Compat location**: Selector implementation lives in `di_effect_compat.map_backend`; core imports
  compat directly.

---
