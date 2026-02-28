# Impact Assessment

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../ADR-029-MAPBACKEND_STRATEGY.md](../ADR-029-MAPBACKEND_STRATEGY.md)

### Advantages

- **Performance**: Fast path when available.
- **Portability**: Safe fallback for environments without C extensions.
- **Observability**: Backend diagnostics detect drift across nodes.

### Risks and Mitigations

| Risk                       | Impact                                      | Level  | Mitigation                          |
| -------------------------- | ------------------------------------------- | ------ | ----------------------------------- |
| C extension unavailable    | Fast path unavailable or slower performance | High   | Auto fallback + CI wheel validation |
| Semantic drift             | Inconsistent behavior                       | Medium | Parity/property tests               |
| Backend drift across nodes | Performance variance                        | Medium | Diagnostics payload + startup logs  |

**Acceptance**: Implementation stage only.

1. Auto selection is cached and deterministic.
2. Parity tests cover MapBackend semantics.
3. Diagnostics payload is exposed in observability hooks.

---
