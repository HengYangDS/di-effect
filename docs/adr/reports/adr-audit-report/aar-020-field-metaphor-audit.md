---
Status: stable
Date: 2026-04-14
---

# ADR Audit Report: Field Metaphor Audit

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [ADR: Audit Report - di-effect-core End State](../../adr-index.md)

Conclusion: metaphor-heavy wrappers are not necessary in core. They duplicate
Registry/Graph/Injector semantics, violate SSOT and MECE, and raise cognitive and testability costs.
Even under destructive changes, the optimal design is to remove the facade and absorb capabilities
into core contracts directly. Any prior naming can only exist outside core as an optional
compatibility layer and is not required under the accepted breaking change.

---

## Field Capability Coverage Map

| Field module        | Capability                                             | Core mapping                                | Decision                                                |
| ------------------- | ------------------------------------------------------ | ------------------------------------------- | ------------------------------------------------------- |
| `field/core.py`     | Field/Particle identity, metadata, scope, entanglement | Registry + DepKey + Scope + DependencyGraph | Absorb in core (ADR-031/030/005/018)                    |
| `field/entangle.py` | Dependency edge helpers                                | DependencyGraph edge APIs                   | Absorb in core (ADR-018)                                |
| `field/observe.py`  | Resolution order, cycle detection, scoped cache        | Injector + Cycle Policy + ScopedCache       | Absorb in core (ADR-033/005)                            |
| `field/path.py`     | Path monoid and canonical names                        | NameKey + Path                              | Absorb in core (ADR-030)                                |
| `field/scope.py`    | Scope enum + request/session/tenant context            | ScopeManager + contextvars                  | Absorb in core (ADR-005)                                |
| `field/cache.py`    | HybridCache performance layer                          | di-effect-core (dissolved) extension                    | Extension-only; optional and profiled (ADR-016)         |
| `field/safe.py`     | SafeField Result wrapper                               | di-effect-stdlib or di-effect-core (collections.fp)            | Extension-only; core uses Result directly (ADR-023/028) |
| `field/fluid.py`    | Operator DSL and fluent API                            | di-effect-core (collections.fp) or di-effect-data              | Extension-only; no new runtime semantics in core        |
| `field/free.py`     | Free monad                                             | di-effect-core (collections.fp)                                | Extension-only; not part of core FP boundary            |

Notes:

- Field metaphors are removed from core to reduce cognitive load and preserve SSOT.
- Any prior naming or convenience helpers must live outside core and remain thin.
