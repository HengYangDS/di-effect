# Foundations and Constraints

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [Data Platform Overview](../02_OVERVIEW.md)

Principles:

- Purity: Effect/Result semantics remain unchanged.
- Explicit boundaries: business errors live in Result; platform errors are exceptions.
- Determinism: the same spec produces the same graph order.
- Minimal surface: a small DSL with code-as-config defaults.
- Extensibility: metadata lives on Computation; adapters sit outside core.

Foundations:

- Result is a sum type.
- Effect composes explicit ctx + Result.
- Computation is a policy wrapper that holds metadata and delegates execution to Injector.

Constraints:

- Python 3.6-3.13 with TypeVar registry (ADR-009).
- Optional adapters keep core dependency-robust (ADR-020).
- Config is external and typed (ADR-021).
- Observability returns data; no printing (ADR-011).
- Async is opt-in; sync remains deterministic (ADR-010/014).
