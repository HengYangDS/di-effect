---
id: ADR-001-immutability
kind: ADR
status: accepted
owner: architecture-committee
date: 2026-01-23
decision_version: 2.12
decision_changed: 2026-03-01
record_reviewed: 2026-05-13
summary: Core Data Structure Immutability
supersedes:
superseded_by:
links:
---

# ADR-001: Core Data Structure Immutability

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P0
- **Status**: Accepted
- **Decision Date**: 2026-01-23
- **Decision Version**: 2.12
- **Decision Change Date**: 2026-03-01
- **Record Review Date**: 2026-05-13
- **Scope**: [di-effect-core](../../../packages/di-effect-core/README.md) / Core
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [ADR Index](../adr-index.md)

> **Boundary Statement**: This ADR constrains immutability to di-effect-core core data structures;
> business code, and plugins are out of scope; Scope is a runtime-store exception.
>
> **Ops Note**: See [Compatibility Strategy](#compatibility-strategy) (dual-path and soft
> dependency).
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Keep core data structures immutable; only `Scope` provides a mutable runtime store
> exception.

---

## Table of Contents

- [Background](#background)
- [Problem Statement](#problem-statement)
- [Constraints](#constraints)
- [Decision](#decision)
- [Rationale](#rationale)
- [Selection Guidance](#selection-guidance)
- [Architecture Boundary](#architecture-boundary)

**Continued**:

- [Impact Assessment](#impact-assessment)
- [Compatibility Strategy](#compatibility-strategy)
- [Alternatives](#alternatives)
- [References](#references)
- [Appendix](#appendix)
- [Decision Change Ledger](#decision-change-ledger)

---

## Background

di-effect-core manages the registry, dependency graph, execution plan, and Scope lifecycle. Core
data structures must satisfy **version semantics**, **concurrent reads**, and **cache-key
stability**, while supporting **long-term evolution (10 years)** and **canary/hot updates** in
enterprise contexts.

Immutable structures provide structural sharing, traceability, and concurrency safety, making them a
reasonable core foundation.

---

## Problem Statement

**Core Question**: How should the framework core choose data structures that meet performance
targets while supporting version management, concurrency safety, and deep immutability?

### First-Principles Requirements - Invariants

- **Version semantics**: Updates return a new version within the immutable boundary; old versions
  remain rollback-safe within a defined retention window (Scope is a runtime-store exception).
- **Retention policy**: Versioned structures expose explicit release and bounded retention to
  prevent unbounded memory growth.
- **Deep immutability**: Core structures are recursively immutable with structural sharing within
  the defined boundary.
- **Hashability**: ExecutionPlan dependency lists are canonical tokens (hashable and
  deterministically ordered); the compiler normalizes unordered inputs for stable cache keys across
  backends and Python versions.
- **Thread Safety**: Lock-free reads, controlled writes.

#### Functional Requirements

- **MapBackend usage**: Core hot-path maps use MapBackend; selection and diagnostics are defined in
  [ADR-029](adr-029-mapbackend-strategy.md).
- **Runtime store**: Scope supports concurrent reads and on-demand writes (Copy-on-Write).
- **Version lifecycle**: Default retention window is current + previous; configurable TTL/max
  generations; explicit release on version swap; Scope binds to version.
- **Deterministic plan normalization**: ExecutionPlan compiler canonicalizes unordered inputs
  (maps/sets) into stable, ordered tokens for cache keys.

#### Assumptions

- **Process-local storage**: Core structures are in-memory and process-local; cross-process sharing
  is out of scope.
- **Hashable keys**: Map keys are hashable (types or tokens), enabling stable hashing.

#### Non-Goals

- **Business-layer freedom**: User data structures are not forced to be immutable.
- **Optional extension**: C extensions are not mandatory; the fast path is optional.

#### Performance and Stability Targets

- **Budget note**: Targets are centralized in [ADR Budget Targets](../../guides/perf/benchmarks.md).
  This ADR defines which budgets apply.
- **Target applicability**: Targets are absolute per backend; CI gates each backend independently.

---

## Constraints

- **Compatibility**: Python 3.6-3.13; CI matrix SSOT in [`tox.ini`](../../../tox.ini) `envlist` (see
  [tox.ini](../../../tox.ini)).
- **Backports**: Allowed; typing-only backports use `typing_extensions`
  ([ADR-009](adr-009-type-variable-management.md)); runtime gaps use
  [ADR-008](adr-008-backports-integration.md).
- **Project Standard**: Simple value objects use
  [`di_effect_foundation.runtime.attrs.frozen`][ref-1] (wrapper with capability-driven slots guard
  for Generic + slots); **no dataclasses** ([Guidelines: Context + Rationale (Docs Mirror)][ref-2]).
- **Dependency Policy**: Immutability uses [`di_effect_foundation.runtime.attrs.frozen`][ref-3]

  - tuples for value objects; `pyrsistent` is used where structural sharing matters (graph).
    MapBackend selection is defined in [ADR-029](adr-029-mapbackend-strategy.md).

- **Dependency reuse**: Prefer mature packages in [`pyproject.toml`](../../../pyproject.toml); avoid
  bespoke frameworks.
- **Dependency Versions**: Minimums are attrs >= 22.2.0, pyrsistent >= 0.18; MapBackend backend
  versions (immutables) are defined in [ADR-029](adr-029-mapbackend-strategy.md); pins/ranges and
  env markers are SSOT in [pyproject.toml](../../../pyproject.toml); Python 3.6 uses pinned
  versions, Python 3.7+ uses compatible ranges.
- **SSOT**: Dependencies/compatibility/versions/CI are only referenced here, not duplicated.

---

## Decision

**Selected Approach**: `MapBackend`
([selection/diagnostics in ADR-029](adr-029-mapbackend-strategy.md)) for hot-path maps +
`pyrsistent` (graph structure) + [`di_effect_foundation.runtime.attrs.frozen`][ref-4]

- tuples for immutable value objects (ExecutionPlan, Computation, Registration).

### Key Properties Coverage

| Invariant         | How the design guarantees it                                                               |
| ----------------- | ------------------------------------------------------------------------------------------ |
| Version semantics | Persistent MapBackend + explicit version counters in mutable shells                        |
| Retention policy  | Bounded retention (current + previous) + explicit release + Scope version binding          |
| Deep immutability | attrs.frozen + tuples for value objects; pyrsistent for graph                              |
| Hashability       | ExecutionPlan dependency tuples are canonical tokens; compiler normalizes unordered inputs |
| Thread safety     | Lock-free reads; CoW + Scope lock for writes                                               |

#### Key Object Mapping - SSOT

| Component       | Data Structure                                                                                                                  | Rationale                                 |
| --------------- | ------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------- |
| Registry        | Mutable shell + `MapBackend`                                                                                                    | Version semantics + hot path performance  |
| DependencyGraph | `attrs.frozen` + `map_backend` + `pset`                                                                                         | Graph structure + structural sharing      |
| ExecutionPlan   | `attrs.frozen` + tuple                                                                                                          | Stable cache key + ordered access         |
| Registration    | `attrs.frozen`                                                                                                                  | Immutable record, minimal overhead        |
| Computation     | `attrs.frozen` + tuple + `MapBackend`                                                                                           | Immutable description + hot path metadata |
| Scope           | Mutable store + `MapBackend` + `Lock`                                                                                           | Copy-on-Write concurrent reads            |
| Config          | [`di_effect_foundation.runtime.attrs.frozen`](../../../packages/di-effect-foundation/src/di_effect_foundation/runtime/attrs.py) | Simple value object, uniform style        |
| Result          | See [ADR-023](adr-023-result-type-definition.md)                                                                                | Result semantics SSOT                     |

**Notes**:

- Scope is a runtime store: the store reference is mutable. Internally it uses `MapBackend` for safe
  concurrent reads; writes replace the internal `MapBackend` reference and do not return a new
  Scope.
- Scope is version-bound; switching registry versions requires a new Scope or an explicit reset to
  avoid mixed-version instances.
- ExecutionPlan compiler canonicalizes unordered inputs (maps/sets) into stable, ordered tokens; no
  iteration-order dependence.
- MapBackend selection, semantics, and diagnostics are defined in
  [ADR-029](adr-029-mapbackend-strategy.md); core components use MapBackend for hot-path maps.
- MapBackend remains a core abstraction; keep the interface minimal and selection centralized per
  [ADR-029](adr-029-mapbackend-strategy.md).

---

## Rationale

### MapBackend fast path - see ADR-029

See [ADR-029](adr-029-mapbackend-strategy.md).

MapBackend backend selection, immutables rationale, and diagnostics are defined in
[ADR-029](adr-029-mapbackend-strategy.md).

#### pyrsistent

- **Deep immutability**: attrs.frozen + tuples for value objects; pyrsistent map_backend/pset for
  graph structural sharing.
- **Expressiveness**: Higher-level abstractions and structural sharing.
- **Cross-platform**: Pure Python implementation, portable and stable.
- **Trade-off**: Slower on hot paths than immutables; use for deep immutability.

#### di_effect_foundation.runtime.attrs.frozen

See [`di_effect_foundation.runtime.attrs.frozen`][ref-8].

- **Simple value objects**: Shallow immutability is enough for \<5 fields without nested
  collections.
- **Uniform style**: Project standard uses attrs via [`di_effect_foundation.runtime.attrs`][ref-5]
  only, avoids dual stacks.
- **Decision note**: Compared with dataclasses, attrs is richer in Python 3.6 (no backport needed)
  and matches project standards.
- **Compatibility**: Use [`di_effect_foundation.runtime.attrs.frozen`][ref-6]; compat only disables
  slots for Generic classes when the runtime cannot support slots + Generic. `cached_property`
  relies on `__dict__` on older Python; avoid slots-only classes when using it.
- **Scope**: Shallow immutability only; nested collections should be persistent or frozen.

---

## Selection Guidance

### Decision Tree

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 Start([Component review]) --> Runtime{Runtime store?}
 Runtime -->|No| HotPath{Hot path? profiled}
 HotPath -->|No| Complex{Deep immutability?}
 Complex -->|No| Simple{Small value 5max}
 Simple -->|No| ReEval["Re-evaluate"]
 Runtime -->|Yes| MapBackendLock[MapBackend + Lock]
 HotPath -->|Yes| MapBackend[MapBackend auto]
 Complex -->|Yes| Pyrsistent[pyrsistent]
 Simple -->|Yes| Attrs[attrs.frozen]
 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
 classDef terminal fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
 class Attrs,MapBackend,MapBackendLock,Pyrsistent,ReEval step
 class Complex,HotPath,Runtime,Simple decision
 class Start terminal
```

#### Derivation Steps - From Invariants to Design

**Note**: "Hot path" refers to the profiling gate in guidelines (profiled, high-frequency maps; no
guesswork).

1. **Runtime store** -> `MapBackend + Lock` (auto prefers fast path, falls back on failure)
1. **Hot path map** -> `MapBackend` (auto prefers fast path, falls back on failure)
1. **Deep immutability** -> `pyrsistent`
1. **Simple value object** -> [`di_effect_foundation.runtime.attrs.frozen`][ref-7]

---

## Architecture Boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["Core"]
 direction TB
 Registry["Registry backend"]:::core
 Graph["Graph map_backend/pset"]:::core
 Plan["Plan tuple"]:::core
 Scope["Scope backend+lock"]:::runtime
 Registry --- Graph --- Plan --- Scope
 end
 subgraph Boundary["Boundary"]
 direction TB
 Effect["Effect (R,E,T)"]:::boundary
 Computation["Computation immut"]:::boundary
 Effect --- Computation
 end
 subgraph User["User"]
 direction TB
 Strategy["StrategyState dict"]:::user
 Factor["FactorData NumPy"]:::user
 Plugin["Plugin structure"]:::user
 Strategy --- Factor --- Plugin
 end
 Core --> Boundary --> User
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef boundary fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
 classDef user fill:#f1f5f9,stroke:#64748b,stroke-width:2px,color:#0f172a
 classDef runtime fill:#fff7ed,stroke:#f97316,stroke-width:2px,color:#7c2d12
 style Core fill:#f8fafc,stroke:#e2e8f0,stroke-width:1px,color:#0f172a
 style Boundary fill:#f5f3ff,stroke:#e9d5ff,stroke-width:1px,color:#0f172a
 style User fill:#f8fafc,stroke:#e2e8f0,stroke-width:1px,color:#0f172a
```

**Isolation Mechanism**: Effect is the only boundary; the framework manages Effect composition
without intruding on Effect internals or business data structures. The user layer remains
unconstrained.

---

## Impact Assessment

### Advantages

- **Version management**: Multi-version coexistence and rollback safety for canary releases.
- **Concurrency safety**: Lock-free reads with Copy-on-Write on writes.
- **Cache consistency**: Deep immutability guarantees stable cache keys.
- **Extension boundary**: Effect isolation keeps the business layer flexible.

#### Risks and Mitigations

| Risk                     | Impact                              | Level  | Mitigation                                          |
| ------------------------ | ----------------------------------- | ------ | --------------------------------------------------- |
| Unbounded retention      | Memory growth or rollback ambiguity | High   | Retention window + explicit release + Scope binding |
| Cache key nondeterminism | Cache misses or inconsistent plans  | Medium | Canonicalization rules + property tests             |
| Scope version mixing     | Cross-version instance leakage      | Medium | Scope binding + reset rules + tests                 |
| Learning curve           | Higher onboarding cost              | Medium | Documentation and public API wrappers               |
| Version drift            | Inconsistent dependencies           | Medium | Dependency locks + CI matrix verification           |

#### Performance Conclusion

MapBackend micro performance evidence is in [ADR-029](adr-029-mapbackend-strategy.md); system-level
targets are defined in Performance and Stability Targets and validated at implementation stage.

**Acceptance**: Implementation stage only.

1. CI install verification: [ENV-12](../../guides/reference/runbook-registry.md) covers Python 3.6
   and 3.7+ (dependencies constrained by [`pyproject.toml`](../../../pyproject.toml) markers).
1. Version retention test: after 100 generations and releasing all scopes, \<= 1 retained after GC;
   default retention window (current + previous) enforced.
1. Scope version binding test: Scope does not mix instances across registry versions; switching
   versions requires new Scope or explicit reset.
1. Deterministic plan normalization test: identical logical plan yields the same dependency token
   ordering across backends and Python versions (3.6-3.13).
1. MapBackend selection, parity, and diagnostics acceptance criteria are defined in
   [ADR-029](adr-029-mapbackend-strategy.md).

---

## Compatibility Strategy

MapBackend selection, semantics, and diagnostics are defined in
[ADR-029](adr-029-mapbackend-strategy.md). This ADR focuses on immutability semantics and version
retention.

---

## Alternatives

| Option          | Assessment                                                                      | Conclusion                               |
| --------------- | ------------------------------------------------------------------------------- | ---------------------------------------- |
| dataclasses     | Python 3.6 requires backport; shallow immutability; weaker ecosystem than attrs | Not adopted                              |
| Pure pyrsistent | Clear abstraction but slower on hot paths                                       | Use only off the hot path                |
| Pure immutables | Fast but low-level API                                                          | Not suitable for complex object modeling |
| Custom stores   | Controllable but high maintenance cost                                          | Not recommended                          |

---

## References

- **[ADR-012](adr-012-thread-safety.md)**: Thread safety strategy
- **[ADR-013](adr-013-progressive-compilation.md)**: Progressive compilation
- **[ADR-016](adr-016-global-cache.md)**: Global cache
- **[ADR-023](adr-023-result-type-definition.md)**: Result type definition
- **[ADR-029](adr-029-mapbackend-strategy.md)**: MapBackend strategy and diagnostics
- **[ADR-032](adr-032-python-portability-boundary.md)**: Python portability boundary
- immutables: <https://github.com/MagicStack/immutables>

**Continued**:

- pyrsistent: <https://pyrsistent.readthedocs.io/en/v0.21.0/>
- attrs: <https://www.attrs.org/en/stable/>
- Persistent data structures: <https://en.wikipedia.org/wiki/Persistent_data_structure>
- HAMT: <https://en.wikipedia.org/wiki/Hash_array_mapped_trie>

---

## Appendix

See the [ADR-001 appendix](adr-001-immutability/appendix.md) for representative examples, retention
sketches, and supplemental notes. This ADR remains the normative decision record; the appendix is
supporting material only.

---

## Decision Change Ledger

| Version | Date       | Change Class | Authority Delta                                                                      | Impact                                                             | Evidence                                                        |
| ------- | ---------- | ------------ | ------------------------------------------------------------------------------------ | ------------------------------------------------------------------ | --------------------------------------------------------------- |
| 2.12    | 2026-03-01 | Amended      | Move appendix content back to ADR-001 appendix file                                  | Changes active ruling while preserving the decision identity.      | [Appendix](#appendix)                                           |
| 2.11    | 2026-03-01 | Amended      | Inline ADR-001 appendix content into the main ADR                                    | Changes active ruling while preserving the decision identity.      | [Appendix](#appendix)                                           |
| 2.10    | 2026-02-20 | Amended      | Add explicit MapBackend selection to computation examples                            | Changes active ruling while preserving the decision identity.      | [Decision](#decision) + [Rationale](#rationale)                 |
| 2.9     | 2026-01-31 | Clarified    | Align canonicalization test wording with version-based stability                     | Narrows interpretation without expanding decision authority.       | [Decision](#decision) + [Rationale](#rationale)                 |
| 2.8     | 2026-01-31 | Clarified    | Clarify deterministic plan normalization acceptance criteria                         | Narrows interpretation without expanding decision authority.       | [Decision](#decision) + [Rationale](#rationale)                 |
| 2.7     | 2026-01-31 | Clarified    | Align immutability examples with attrs/tuples and graph map_backend/pset             | Narrows interpretation without expanding decision authority.       | [Decision](#decision) + [Rationale](#rationale)                 |
| 2.6     | 2026-01-28 | Clarified    | Clarify cached_property relies on **dict** on older Python                           | Narrows interpretation without expanding decision authority.       | [Decision](#decision) + [Rationale](#rationale)                 |
| 2.5     | 2026-01-26 | Amended      | Split MapBackend strategy/diagnostics into [ADR-029](adr-029-mapbackend-strategy.md) | Changes active ruling while preserving the decision identity.      | [Decision](#decision) + [Rationale](#rationale)                 |
| 1.0     | 2026-01-21 | Accepted     | Initial version, pyrsistent-only approach                                            | Establishes initial architecture authority for the declared scope. | [Problem Statement](#problem-statement) + [Decision](#decision) |

[ref-1]: ../../../packages/di-effect-foundation/src/di_effect_foundation/runtime/attrs.py
[ref-2]: ../../../rules/guidelines/context_rationale.md#attrs-reduce-boilerplate
[ref-3]: ../../../packages/di-effect-foundation/src/di_effect_foundation/runtime/attrs.py
[ref-4]: ../../../packages/di-effect-foundation/src/di_effect_foundation/runtime/attrs.py
[ref-5]: ../../../packages/di-effect-foundation/src/di_effect_foundation/runtime/attrs.py
[ref-6]: ../../../packages/di-effect-foundation/src/di_effect_foundation/runtime/attrs.py
[ref-7]: ../../../packages/di-effect-foundation/src/di_effect_foundation/runtime/attrs.py
[ref-8]: ../../../packages/di-effect-foundation/src/di_effect_foundation/runtime/attrs.py
