---
id: ADR-016-global-cache
kind: ADR
status: accepted
owner: architecture-committee
date: 2026-01-21
decision_version: 2.2
decision_changed: 2026-01-26
record_reviewed: 2026-05-13
summary: Cross-Injector Global Cache Strategy
supersedes:
superseded_by:
links:
---

# ADR-016: Cross-Injector Global Cache Strategy

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P2
- **Status**: Accepted
- **Decision Date**: 2026-01-21
- **Decision Version**: 2.2
- **Decision Change Date**: 2026-01-26
- **Record Review Date**: 2026-05-13
- **Scope**: [di-effect-core](../../../../packages/di-effect-core/README.md) / Core
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [ADR Index](../adr-index.md)

> **Boundary Statement**: This ADR defines optional cross-Injector caching; default Injector
> isolation remains unchanged; it applies to
> [di-effect-core](../../../../packages/di-effect-core/README.md).
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Opt into the global cache only for explicitly shareable resources; default per-Injector
> isolation remains unchanged.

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
- [Alternatives](#alternatives)
- [References](#references)
- [Appendix](#appendix)
- [Decision Change Ledger](#decision-change-ledger)

---

## Background

Some resources are expensive to create and can be shared across Injectors within a process. A global
cache may reduce overhead while keeping default isolation intact.

---

## Problem Statement

**Core Question**: Should the framework provide an optional GlobalCache to reuse resources across
Injectors?

### First-Principles Requirements - Invariants

- **Isolation by default**: No implicit global sharing.
- **Explicit opt-in**: Global cache use is a conscious decision.

### Functional Requirements

- Optional activation.
- Thread-safe access.
- Explicit lifecycle and cleanup.
- Version-aware keys to avoid mixed registry/graph versions.
- Reuse cachetools for LRU/TTL policies when enabled.
- Low-cardinality key structure for observability and debugability.
- ScopedCache remains the default per Scope; GlobalCache is a separate opt-in layer.

### Assumptions

- **Process-local**: Global cache lives within a process only.
- **Explicit opt-in**: Users enable the cache for known shareable resources.
- **Versioned keys**: Registry and graph versions are always available.

### Non-Goals

- **Distributed cache**: No cross-process or remote caching.
- **Implicit sharing**: No automatic cache enablement.
- **Cache-as-state**: Cache entries are not used as a persistence layer.

### Performance and Stability Targets

**Budget note**: Targets are centralized in
[ADR Budget Targets](../../../guides/perf/benchmarks.md). This ADR defines which budgets apply.

---

## Constraints

- **Isolation**: Default Injector maintains independent caches.
- **Thread Safety**: Global cache must be concurrency safe.
- **Compatibility**: Python 3.12 runtime floor; Python 3.13/3.14 portability lanes in
  [Python portability authority][config-python-portability-authority-config]; CI matrices and
  [tox.ini](../../../../tox.ini) are projections.
- **Dependency reuse**: Prefer `cachetools` (pyproject) for eviction strategies.
- **Typing portability**: Use stdlib typing surfaces directly; future typing-backport use requires a
  new governed Python portability contract; runtime backport wrappers are retired.
- **Project Standard**: Use [`attrs.frozen`][external-api] for simple value objects; no dataclasses
  ([Guidelines: Context + Rationale (Docs
  Mirror)][policy-context-rationale-attrs-reduce-boilerplate]).
- **Dependency Versions**: Version ranges SSOT in [pyproject.toml](../../../../pyproject.toml).

**Continued**:

- **SSOT**: Compatibility and dependency policy are referenced here, not duplicated.

---

## Decision

**Selected Approach**: Provide an optional
[`GlobalCache`][implementation-global-cache-implementation], disabled by default.

**Notes**:

- GlobalCache is process-local; no cross-process sharing.
- Cache keys must include version identifiers to avoid mixed-version instances.
- Cache entries must include a scope identifier when used for scoped providers.
- ScopedCache is always used by [`ScopeManager`][implementation-manager-implementation];
  [`GlobalCache`][implementation-global-cache-implementation] is an optional overlay, not a
  replacement.
- HybridCache (global + scoped) is optional and belongs in adapter space
  ([`di-effect-adapters`](../../../../packages/di-effect-adapters/README.md)), not core.

---

## Rationale

### Per-Injector Cache Only

- **Strengths**: Clear isolation.
- **Constraints**: Resource duplication across Injectors.

### Optional Global Cache - Selected

- **Strengths**: Reuse expensive resources when desired.
- **Constraints**: Requires explicit cleanup to avoid leaks.

---

## Selection Guidance

- Enable GlobalCache only for shared, expensive resources.
- Keep default Injector behavior unchanged.

### Derivation Steps - From Invariants to Design

1. Isolation by default -> GlobalCache is opt-in.
1. Lifecycle safety -> explicit cleanup APIs.

---

## Architecture Boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["Core"]
 direction TB
 Injector["Injector"]:::core
 GlobalCache["GlobalCache opt"]:::core
 Injector --> GlobalCache
 end
 subgraph User["User layer"]
 direction TB
 Shared["Shared resources"]:::user
 Isolated["Isolated resources"]:::user
 end
 Shared --> GlobalCache
 Isolated --> Injector
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef user fill:#f1f5f9,stroke:#64748b,stroke-width:2px,color:#0f172a
```

**Isolation Mechanism**: GlobalCache is opt-in and process-local; default Injector isolation remains
unchanged.

---

## Impact Assessment

### Advantages

- **Efficiency**: Reduces duplicate resource creation.
- **Control**: Opt-in preserves default isolation.

### Risks and Mitigations

| Risk            | Impact             | Level  | Mitigation                              |
| --------------- | ------------------ | ------ | --------------------------------------- |
| Lifecycle leaks | Resource retention | Medium | Provide explicit close and cleanup APIs |

---

## Alternatives

| Option             | Assessment                    | Conclusion  |
| ------------------ | ----------------------------- | ----------- |
| Always global      | Breaks isolation              | Not adopted |
| User-managed cache | Boilerplate and inconsistency | Not adopted |

---

## References

- **[ADR-005](adr-005-scope-abstraction.md)**: Scope abstraction
- **[ADR-013](adr-013-progressive-compilation.md)**: Progressive compilation
- cachetools: <https://pypi.org/project/cachetools/>

---

## Appendix

### Design Prototypes - Representative Examples

#### GlobalCache Sketch - Illustrative Only

```python
from typing import Any
from threading import Lock
from cachetools import TTLCache


class GlobalCache:
    def __init__(self, maxsize: int, ttl_s: int) -> None:
        self._cache = TTLCache(maxsize=maxsize, ttl=ttl_s)
        self._lock = Lock()

    def get(self, key: Any) -> Any:
        with self._lock:
            return self._cache.get(key)

    def set(self, key: Any, value: Any) -> Any:
        with self._lock:
            self._cache[key] = value
```

Notes:

- Keys should include registry and graph version identifiers.
- Cleanup is explicit; caches are process-local only.

#### Cache Key Sketch - Illustrative Only

```python
registry_version = 42
graph_version = 7
provider_id = "type:app.Service"
scope_name = "singleton"

key = (
    registry_version,
    graph_version,
    provider_id,
    scope_name,
)
```

Notes:

- Keep keys low-cardinality to avoid cache blowups.
- Include scope name only when scope affects instance identity.

---

## Decision Change Ledger

| Version | Date       | Change Class | Authority Delta                                 | Impact                                                        | Evidence                                                                |
| ------- | ---------- | ------------ | ----------------------------------------------- | ------------------------------------------------------------- | ----------------------------------------------------------------------- |
| 2.2     | 2026-01-26 | Amended      | Centralize ADR budget targets in BENCHMARK_SPEC | Changes active ruling while preserving the decision identity. | [Performance and Stability Targets](#performance-and-stability-targets) |
| 1.0     | 2026-01-21 | Amended      | Global cache proposal                           | Changes active ruling while preserving the decision identity. | [Decision](#decision) + [Rationale](#rationale)                         |

[config-python-portability-authority-config]: ../../../../.config/tooling/repo/python_portability_authority.toml
[external-api]: https://www.attrs.org/en/stable/api.html
[implementation-global-cache-implementation]: ../../../../packages/di-effect-core/src/di_effect_core/injector/global_cache.py
[implementation-manager-implementation]: ../../../../packages/di-effect-core/src/di_effect_core/scope/manager.py
[policy-context-rationale-attrs-reduce-boilerplate]: ../../../../rules/guidelines/decision/context-rationale.md#attrs-reduce-boilerplate
