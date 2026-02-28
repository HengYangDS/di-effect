# Rationale

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../ADR-023-RESULT_TYPE_DEFINITION.md](../ADR-023-RESULT_TYPE_DEFINITION.md)

### Exceptions Only

- **Strengths**: Minimal API surface.
- **Constraints**: Not composable, not type-directed, hard to audit and test.

### Implicit Exception Capture in map/flat_map

- **Strengths**: Convenience for callers.
- **Constraints**: Breaks algebraic transparency and hides error boundaries.

### Schema-Driven Serialization - pydantic/marshmallow

- **Strengths**: Strong validation and rich ecosystems.
- **Constraints**: Heavy dependency footprint and not aligned with lightweight log safety; pydantic
  v2 does not support Python 3.6.

### Typing.Union as Result Definition

- **Strengths**: Short annotations and convenient narrowing.
- **Constraints**: Lacks constructor control and disjoint-tag semantics; cannot serve as the
  algebraic definition.

### Short Aliases - ok/err

- **Strengths**: Concise call sites.
- **Constraints**: Implicit semantics in enterprise code review; reduced searchability and higher
  onboarding cost.

### Explicit Result Core + Safe API + Safe Encoder - Selected

- **Strengths**: Clear boundaries, composability, safe observability, and stable enterprise audit
  paths.
- **Constraints**: Requires explicit opt-in when capturing exceptions; schema validation stays at
  the boundary.
- **Serde module**: Safe encoder contract lives in ADR-026 and is used by Result logging.

---
