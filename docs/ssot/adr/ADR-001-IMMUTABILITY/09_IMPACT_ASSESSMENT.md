# Impact Assessment

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../ADR-001-IMMUTABILITY.md](../ADR-001-IMMUTABILITY.md)

### Advantages

- **Version management**: Multi-version coexistence and rollback safety for canary releases.
- **Concurrency safety**: Lock-free reads with Copy-on-Write on writes.
- **Cache consistency**: Deep immutability guarantees stable cache keys.
- **Extension boundary**: Effect isolation keeps the business layer flexible.

### Risks and Mitigations

| Risk                     | Impact                              | Level  | Mitigation                                          |
| ------------------------ | ----------------------------------- | ------ | --------------------------------------------------- |
| Unbounded retention      | Memory growth or rollback ambiguity | High   | Retention window + explicit release + Scope binding |
| Cache key nondeterminism | Cache misses or inconsistent plans  | Medium | Canonicalization rules + property tests             |
| Scope version mixing     | Cross-version instance leakage      | Medium | Scope binding + reset rules + tests                 |
| Learning curve           | Higher onboarding cost              | Medium | Documentation and public API wrappers               |
| Version drift            | Inconsistent dependencies           | Medium | Dependency locks + CI matrix verification           |

### Performance Conclusion

MapBackend micro performance evidence is in ADR-029; system-level targets are defined in Performance
and Stability Targets and validated at implementation stage.

**Acceptance**: Implementation stage only.

1. CI install verification: ENV-12 covers Python 3.6 and 3.7+ (dependencies constrained by
   `pyproject.toml` markers).
2. Version retention test: after 100 generations and releasing all scopes, \<= 1 retained after GC;
   default retention window (current + previous) enforced.
3. Scope version binding test: Scope does not mix instances across registry versions; switching
   versions requires new Scope or explicit reset.
4. Deterministic plan normalization test: identical logical plan yields the same dependency token
   ordering across backends and Python versions (3.6-3.13).
5. MapBackend selection, parity, and diagnostics acceptance criteria are defined in ADR-029.

---
