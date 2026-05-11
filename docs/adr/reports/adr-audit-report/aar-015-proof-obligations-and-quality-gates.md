---
Status: stable
Date: 2026-04-14
---

# ADR Audit Report: Proof Obligations and Quality Gates

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [ADR: Audit Report - di-effect-core End State](../../adr-index.md)

Obligations:

- Every invariant maps to exactly one primary SSOT ADR; secondary references must point to it.
- No Accepted ADR depends on a Draft ADR.
- Any gap marked **Partially resolved** must list an explicit Acceptance Gate; the gap remains open
  until the gate passes in CI or documented evidence.
- Minimal app workflow requires no extension packages.
- App-layer minimization patterns in [Enterprise Positioning][ref-1] and
  [Code Examples](../../../guides/usage/code-examples.md) must remain core-only and deterministic.
- Core does not depend on di-effect-stdlib or extensions; compat is the public import path; core
  adds no forwarding surfaces.
- Core API stays small and reviewable; no god objects or deep inheritance (per guidelines).
- Core behavior remains deterministic and testable without hidden global state.

**Continued**:

- Integrations are optional and lazy, with explicit error boundaries.
- Pipeline and adapter exports are deterministic, preserve metadata, and enforce precedence/conflict
  rules with parity tests against local runs.
- Metadata keys are stable and documented in the policy registry;
  [Policy DSL - Metadata Keys][ref-2] is the mirror. Validation is strict in CI; runtime warns and
  preserves unknown keys.
- Validation profiles are enforced in CI; default profile is base, governance profile requires
  `audit.sink` and `ownership.team` (with `ownership.contact` recommended).
- Performance claims are backed by performance checks and law checks across Python 3.6-3.13.
- Core exposes Result and Effect as the only FP abstractions; no extra FP runtime types or typeclass
  machinery in core.
- Core emits data-only diagnostics; no printing or side effects in core error paths.

Quantified gates:

- Coverage: line >= 95% and branch >= 90% for core business logic.
- Complexity: CCN \<= 10 for core functions; no core class > 10 methods or > 500 LOC.
- Hot-path overhead: resolve \<= 20% over direct factory call.
- Thread-safe overhead: ThreadSafeInjector \<= 10% over Injector.
- Concurrency correctness: sync, thread-safe, and async factories resolve without deadlocks or
  duplicate singleton instantiation.
- Compatibility: all [`tox.ini`](../../../../tox.ini) Python versions pass with the python
  portability package.
- Pipeline export: spec build/compile determinism and adapter export ordering meet ADR-034/ADR-035
  targets.

[ref-1]: ../../../guides/usage/enterprise-positioning.md#application-layer-minimization-patterns---ssot
[ref-2]: ../../../guides/data-platform/appendix.md#policy-dsl---metadata-keys
