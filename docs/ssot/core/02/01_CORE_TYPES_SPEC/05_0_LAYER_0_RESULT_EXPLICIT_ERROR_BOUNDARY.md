# 02 Layer 0: Result - explicit error boundary

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [02 Core Type System Specification](../01_CORE_TYPES_SPEC.md)

> **Section Goal**: Define Result as the explicit error boundary so business failures are composable
> and exception boundaries are auditable.

**Core constraints**:

- Success/Failure are the only constructors.
- Combinators do not capture exceptions (Safe API is the explicit boundary).
- Metadata is immutable (consistent observability).
