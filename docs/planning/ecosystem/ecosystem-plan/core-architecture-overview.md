# Core Architecture Overview

- **Status**: Active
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

- Immutability for core data structures (ADR-001).
- Return data objects, do not print (ADR-011).
- No circular dependencies inside core.
- TypeVar registry is centralized (ADR-009).
- Optional integrations are implemented as plugins, not hard deps (ADR-015).
