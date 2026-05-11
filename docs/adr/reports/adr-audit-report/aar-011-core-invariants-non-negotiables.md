---
Status: stable
Date: 2026-04-14
---

# ADR Audit Report: Core Invariants - Non-Negotiables

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [ADR: Audit Report - di-effect-core End State](../../adr-index.md)

1. **Single runtime engine**: five-layer architecture remains the only runtime engine.
1. **Explicit error boundaries**: Result is the business failure channel; framework failures are
   exceptions.
1. **Immutable core structures**: deterministic behavior, safe concurrency, stable cache keys.
1. **Thread safety is explicit**: ThreadSafeInjector is opt-in with bounded overhead; default
   Injector remains single-threaded.
1. **Concurrency is explicit**: no implicit sync parallelism; async resolution is explicit and
   isolated.
1. **Extensibility via hooks**: core emits hooks; extensions implement exporters and integrations.
1. **Minimal core dependencies**: no heavy optional runtime dependencies in core; optional features
   remain lazy; zero-dependency is not a requirement when mature packages reduce risk.

**Continued**: 8. **Reuse-first**: prefer mature packages listed in
[`pyproject.toml`](../../../../pyproject.toml); avoid bespoke core frameworks. 9. **Keying
consistency**: identity for dependencies must be deterministic and collision-safe. 10. **Scope
correctness**: lifecycle semantics must be explicit and audit-friendly. 11. **Testability**: core
behavior must be deterministic, observable, and straightforward to test in isolation. 12.
**Application simplicity**: the default usage path must be minimal and intuitive for app developers.
13\. **Readability and maintainability**: designs must be straightforward to understand, change, and
audit. 14. **Flexibility and extensibility**: core stays small while enabling unlimited growth via
extensions.

**Continued**: 15. **Integration readiness**: core contracts enable adapters to mature Python and
data frameworks. 16. **Performance and rigor**: algebraic laws are explicit and testable; no hidden
overhead in hot paths. 17. **Compatibility**: Python 3.6-3.13 support with stable backports and
predictable dependency policy. 18. **No orchestration runtime in core**: pipeline DSL and
orchestration adapters remain extensions and compile to core constructs. 19. **Deterministic
compilation**: the same inputs produce the same plan and graph outputs. 20. **Pipeline graph
separation**: pipeline edges are not DI dependencies; adapters preserve both graphs distinctly. 21.
**No duplicate runtime surfaces**: facades that duplicate core semantics are not part of core.

**Continued**: 22. **Deterministic adapter exports**: orchestration adapters export stable
identifiers and ordering with parity tests against local Injector runs. 23. **Policy clarity**:
metadata schema and validation are extension-owned (ADR-034/ADR-035); the policy registry
([`di_effect_data/pkgdata/policy/registry.toml`][ref-1]) is the key-level SSOT;
[Policy DSL - Metadata Keys][ref-2] is the documentation mirror. Registry format is TOML SSOT; JSON
exports are derived; YAML is config-only. Optional machine-readable exports are derived from the
policy registry. Precedence and conflict rules are explicit; CI validates strictly; runtime warns
and preserves unknown keys. 24. **Observability data-only**: core returns structured payloads and
emits hooks; no printing or side effects in core diagnostics. 25. **No extra FP runtime**: core
exposes Result and Effect as the only FP abstractions; IO/State/Reader/Writer live in extensions; no
HKT or typeclass machinery in core. 26. **Curated dependencies, not zero-dependency**: reuse mature
packages when they reduce risk; keep dependencies explicit and minimal, but do not sacrifice
correctness for zero-dep purity. 27. **App-layer minimization**: explicit registration packs, typed
config boundaries, and minimal bootstrap patterns are mandatory and must remain extension-free by
default. 28. **Design clarity**: new contributors should understand core flow in under 30 minutes;
changes must be localized and reviewable.

[ref-1]: ../../../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml
[ref-2]: ../../../guides/data-platform/appendix.md#policy-dsl---metadata-keys
