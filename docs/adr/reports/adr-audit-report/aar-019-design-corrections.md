---
Status: stable
Date: 2026-04-14
---

# ADR Audit Report: Design Corrections

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [ADR: Audit Report - di-effect-core End State](../../adr-index.md)

1. Introduce a dependency identity SSOT to unify type-based DI and name-based string keys (ADR-030).
1. Absorb Field capabilities and remove facade/metaphor wrappers from core (ADR-031).
1. Clarify scope + lifecycle: SESSION scope, clear_session, explicit init/cleanup hooks (ADR-005).
1. Enforce reflection safety and signature caching for constructors and compilation (ADR-006/013).
1. Define DI error payload shape and run/resolve boundaries (ADR-007/028/004).
1. Formalize dependency cycle rules and Lazy semantics for deterministic cycle handling (ADR-033).
1. Clarify concurrency and thread-safety boundaries: no sync parallelism; AsyncInjector explicit;
   ThreadSafeInjector opt-in (ADR-010/014/012).

**Continued**: 8. Consolidate observability boundaries: hooks in core; exporters and OpenTelemetry
in extensions (ADR-011/015/027). 9. Preserve graph export fidelity with key metadata; keep
serialization separate (ADR-018/026). 10. Move compatibility foundations to `di-effect-compat` and
make it the public import path; core adds no forwarding-only public surfaces (ADR-032/008/029/025).
11\. Codify quality constraints: testability, minimal app surface, readability, maintainability,
flexibility, performance rigor (ADR-020). 12. Enforce FP boundary: Result/Effect only in core;
IO/State/Reader/Writer in extensions (ADR-003/017). 13. Anchor pipeline DSL + orchestration adapter
contracts with deterministic export ordering, precedence rules, runtime context normalization, and
parity tests (ADR-034/035). 14. Establish the policy registry
([`di_effect_data/pkgdata/policy/registry.toml`][ref-1]) as the metadata key SSOT with governance
keys (`audit.sink`, `ownership.team`) and strict CI validation (ADR-034/ADR-035 + policy registry
lint + optional exports); Policy DSL - Metadata Keys mirrors the registry. 15. Reaffirm curated
dependency reuse and remove any zero-dependency expectation; keep optional dependencies lazy and
extension-scoped (ADR-020/ADR-025/ADR-029).

[ref-1]: ../../../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml
