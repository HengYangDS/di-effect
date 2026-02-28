# Rationale

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../ADR-001-IMMUTABILITY.md](../ADR-001-IMMUTABILITY.md)

### MapBackend fast path - see ADR-029

MapBackend backend selection, immutables rationale, and diagnostics are defined in ADR-029.

### pyrsistent

- **Deep immutability**: attrs.frozen + tuples for value objects; pyrsistent pmap/pset for graph
  structural sharing.
- **Expressiveness**: Higher-level abstractions and structural sharing.
- **Cross-platform**: Pure Python implementation, portable and stable.
- **Trade-off**: Slower on hot paths than immutables; use for deep immutability.

### di_effect_compat.attrs.frozen

- **Simple value objects**: Shallow immutability is enough for \<5 fields without nested
  collections.
- **Uniform style**: Project standard uses attrs via `di_effect_compat.attrs` only, avoids dual
  stacks.
- **Decision note**: Compared with dataclasses, attrs is richer in Python 3.6 (no backport needed)
  and matches project standards.
- **Compatibility**: Use `di_effect_compat.attrs.frozen`; compat only disables slots for Generic
  classes when the runtime cannot support slots + Generic. `cached_property` relies on `__dict__` on
  older Python; avoid slots-only classes when using it.
- **Scope**: Shallow immutability only; nested collections should be persistent or frozen.

---
