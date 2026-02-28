# Background

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../ADR-023-RESULT_TYPE_DEFINITION.md](../ADR-023-RESULT_TYPE_DEFINITION.md)

di-effect-core is a framework kernel that must keep failure semantics explicit, composable, and
auditable for enterprise use. Exceptions are not values and therefore do not compose; they are also
hard to analyze in static typing and hard to observe reliably in production.

A Result algebra turns failures into values, enabling deterministic composition, type-driven
reasoning, and structured observability. To preserve correctness, exception capture must be explicit
and separated from core composition.

---
