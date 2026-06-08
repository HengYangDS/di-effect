---
Status: stable
Date: 2026-04-14
---

# Core Architecture Overview

- **Status**: Archived
- **Last Updated**: 2026-03-01
- **Reference map**: [Ecosystem Plan (Monorepo + Extensions)](../eco-001-ecosystem-plan.md)

Runtime layers:

- DSL layer (di.\*)
- Layer 0: Result[E, T]
- Layer 1: Effect[R, E, T]
- Layer 2: Computation[R, E, T]
- Layer 3: Dependency management (Registry + Scope)
- Layer 4: Injector (sync, thread-safe, async)

Core invariants:

- Immutability for core data structures
  ([ADR-001](../../../decisions/adr/accepted/adr-001-immutability.md)).
- Return data objects, do not print
  ([ADR-011](../../../decisions/adr/accepted/adr-011-observability-strategy.md)).
- No circular dependencies inside core.
- [TypeVar registry](../../../../packages/di-effect-core/src/di_effect_core/types.py) is centralized
  ([ADR-009](../../../decisions/adr/accepted/adr-009-type-variable-management.md)).
- Optional integrations are implemented as plugins, not hard deps
  ([ADR-015](../../../decisions/adr/accepted/adr-015-opentelemetry.md)).
