---
id: ADR-013-progressive-compilation
kind: ADR
status: accepted
owner: architecture-committee
date: 2026-01-21
decision_version: 2.4
decision_changed: 2026-01-31
record_reviewed: 2026-05-13
summary: Progressive Execution Plan Compilation
supersedes:
superseded_by:
links:
---

# ADR-013: Progressive Execution Plan Compilation

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P1
- **Status**: Accepted
- **Decision Date**: 2026-01-21
- **Decision Version**: 2.4
- **Decision Change Date**: 2026-01-31
- **Record Review Date**: 2026-05-13
- **Scope**: [di-effect-core](../../../../packages/di-effect-core/README.md) / Core
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [ADR Index](../adr-index.md)

> **Boundary Statement**: This ADR defines incremental update rules for execution plans; it does not
> alter execution semantics; it applies to
> [di-effect-core](../../../../packages/di-effect-core/README.md).
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Versioned structures allow fast invalidation without full recompilation.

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

Rebuilding execution plans for every request is costly. A progressive approach can reuse stable
structures and only rebuild when registry or graph versions change.

---

## Problem Statement

**Core Question**: How can execution plans be incrementally updated while guaranteeing consistency?

### First-Principles Requirements - Invariants

- **Consistency**: Plans reflect the exact registry/graph version they were compiled from.
- **Recoverability**: Old plans can be retained and discarded safely.

### Functional Requirements

- Fast change detection.
- Stable cache keys.
- Low overhead for high-frequency execution.
- Cached signature and dependency analysis to avoid repeated reflection.
- Deterministic plan normalization for unordered inputs ([ADR-001](adr-001-immutability.md)
  ExecutionPlan Canonicalization Contract).
- Retention-aware invalidation aligned with Scope version binding
  ([ADR-001](adr-001-immutability.md), [ADR-005](adr-005-scope-abstraction.md)).
- Stable topological ordering for dependency graphs using stdlib `graphlib`.

### Assumptions

- **Monotonic versions**: Registry and graph versions only increase.
- **Stable plans**: Execution plans are reused across many runs.
- **Immutable tokens**: Canonicalization yields hashable, stable tokens.

### Non-Goals

- **JIT compilation**: No bytecode generation or runtime code emission.
- **Cross-process cache**: Plan caching is process-local ([ADR-016](adr-016-global-cache.md) is
  optional).
- **Heuristic invalidation**: No timestamp-based or probabilistic invalidation.

### Performance and Stability Targets

**Budget note**: Targets are centralized in
[ADR Budget Targets](../../../guides/perf/benchmarks.md). This ADR defines which budgets apply.

---

## Constraints

- **Immutability**: Core structures are immutable ([ADR-001](adr-001-immutability.md)).
- **Hashability**: Execution plan tokens are canonical ([ADR-001](adr-001-immutability.md)).
- **Compatibility**: Python 3.12 runtime floor; Python 3.13/3.14 portability lanes in
  [Python portability authority][config-python-portability-authority-config]; CI matrices and
  [tox.ini](../../../../tox.ini) are projections.
- **Graph runtime**: Use Python 3.12 stdlib `graphlib`; do not add graphlib backport wrappers.
- **Project Standard**: Use [`attrs.frozen`][external-api] for simple value objects; no dataclasses
  ([Guidelines: Context + Rationale (Docs
  Mirror)][policy-context-rationale-attrs-reduce-boilerplate]).
- **Dependency Versions**: Version ranges are owned by [pyproject.toml](../../../../pyproject.toml).
- **Dependency reuse**: Prefer stdlib graph algorithms; avoid custom graph algorithms.

**Continued**:

- **Authority**: Compatibility and dependency policy are referenced here, not duplicated.

---

## Decision

**Selected Approach**: Versioned registry/graph identifiers drive incremental compilation and cache
reuse.

**Notes**:

- Plan compiler must canonicalize unordered inputs (maps/sets) to stable tokens before hashing.
- ExecutionPlan dependency tokens must be stable across backends and Python versions.
- Plan cache keys are process-local (comp_key) and not persisted; cross-process stability is a
  non-goal.
- Signature and dependency analysis are cached per callable; compilation reuses cached metadata.
- Plan cache is per-Injector by default; optional shared plan cache is allowed within a process when
  explicitly enabled.
- Shared plan cache requires a consistent maxsize across all Injectors in the process.
- ExecutionPlan pre-splits dependencies into `precompiled`, `lazy`, and `dynamic` lists.
- Precompiled entries store dependency keys/registrations to avoid registry lookups on hot paths.

### Key Properties Coverage

| Invariant      | How the design guarantees it               |
| -------------- | ------------------------------------------ |
| Consistency    | Plan stores the source version identifiers |
| Recoverability | Immutable versions allow safe rollback     |

---

## Rationale

### Hash-Only Diffing

- **Strengths**: Precise detection.
- **Constraints**: Higher compute cost and complex hashing rules.

### Versioned Incremental Compilation - Selected

- **Strengths**: Low overhead and simple invalidation logic.
- **Constraints**: Requires disciplined version increments.

---

## Selection Guidance

- Increment version on any registry/graph change.
- Reuse plans only when versions match exactly.
- Use shared plan cache only when Computation definitions are stable across Injectors (same
  callable).

### Derivation Steps - From Invariants to Design

1. Consistency -> plans tied to registry and graph versions.
1. Performance -> reuse cached plans when versions match.

---

## Architecture Boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["Core"]
 direction TB
 Compiler["Plan compiler"]:::core
 Plan["ExecutionPlan"]:::core
 Cache["Plan cache"]:::core
 Compiler --> Plan
 Plan --> Cache
 end
 subgraph User["User layer"]
 direction TB
 Runs["Injector runs"]:::user
 Changes["Registry changes"]:::user
 end
 Changes --> Compiler
 Cache --> Runs
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef user fill:#f1f5f9,stroke:#64748b,stroke-width:2px,color:#0f172a
```

**Isolation Mechanism**: Only the compiler constructs plans; user code consumes plans through
Injector APIs.

---

## Impact Assessment

### Advantages

- **Performance**: Avoids unnecessary plan rebuilds.
- **Predictability**: Version checks are deterministic.

### Risks and Mitigations

| Risk                     | Impact       | Level  | Mitigation                              |
| ------------------------ | ------------ | ------ | --------------------------------------- |
| Frequent version changes | Cache misses | Medium | Document expected usage patterns        |
| Non-deterministic tokens | Cache churn  | Medium | Canonicalization rules + property tests |

### Performance Conclusion

No performance checks yet. Targets are defined in "Performance and Stability Targets" and enforced
at implementation stage.

**Acceptance**: Implementation stage only.

1. Plan lookup, incremental compile, and full compile meet the defined targets on CI baselines.
1. Deterministic token generation is verified with property tests.
1. stdlib `graphlib.TopologicalSorter` path is exercised.

---

## Alternatives

| Option                 | Assessment          | Conclusion  |
| ---------------------- | ------------------- | ----------- |
| Content hashing        | Accurate but costly | Not adopted |
| Timestamp-based checks | Non-deterministic   | Not adopted |

---

## References

- **[ADR-001](adr-001-immutability.md)**: Immutability for core data structures
- **[ADR-016](adr-016-global-cache.md)**: Global cache
- **[ADR-008](adr-008-backports-integration.md)**: Retired runtime-backport boundary
- **[ADR-032](adr-032-python-portability-boundary.md)**: Python portability boundary

---

## Appendix

### Design Prototypes - Representative Examples

#### Plan Cache Sketch - Illustrative Only

```python
from typing import Dict, Tuple


class ExecutionPlan:
    def __init__(self, registry_version: int, graph_version: int) -> None:
        self.registry_version = registry_version
        self.graph_version = graph_version


class PlanCache:
    def __init__(self) -> None:
        self._cache: Dict[object, "ExecutionPlan"] = {}

    def get(self, comp_key: object) -> "ExecutionPlan":
        return self._cache[comp_key]

    def put(self, comp_key: object, plan: "ExecutionPlan") -> None:
        self._cache[comp_key] = plan
```

#### Canonicalization Sketch - Illustrative Only

```python
from typing import Any


def normalize_tokens(items: Any) -> Any:
    # Convert unordered inputs into deterministic tuples.
    return tuple(sorted(items))
```

Notes:

- Canonicalization happens before hashing or cache key generation.
- Cache is keyed by a stable computation key; plan validity uses registry/graph versions.

#### Topological Ordering Sketch - Illustrative Only

```python
from typing import Any
from graphlib import TopologicalSorter


def topo_order(edges: Any) -> Any:
    graph = TopologicalSorter(edges)
    return tuple(graph.static_order())
```

Notes:

- Use stdlib `graphlib.TopologicalSorter`.
- Topological order feeds canonicalization and cache keys.

---

## Decision Change Ledger

| Version | Date       | Change Class | Authority Delta                                              | Impact                                                             | Evidence                                                                |
| ------- | ---------- | ------------ | ------------------------------------------------------------ | ------------------------------------------------------------------ | ----------------------------------------------------------------------- |
| 2.4     | 2026-01-31 | Clarified    | Clarify plan cache key is process-local and not persisted    | Narrows interpretation without expanding decision authority.       | [Decision](#decision) + [Rationale](#rationale)                         |
| 2.3     | 2026-01-31 | Amended      | Pre-split ExecutionPlan dependencies for hot-path resolution | Changes active ruling while preserving the decision identity.      | [Decision](#decision) + [Architecture Boundary](#architecture-boundary) |
| 2.2     | 2026-01-27 | Amended      | Allow precomputed dependency keys/registrations in plans     | Changes active ruling while preserving the decision identity.      | [Decision](#decision) + [Rationale](#rationale)                         |
| 1.0     | 2026-01-21 | Accepted     | Initial versioned plan strategy                              | Establishes initial architecture authority for the declared scope. | [Problem Statement](#problem-statement) + [Decision](#decision)         |

[config-python-portability-authority-config]: ../../../../.config/tooling/repo/python_portability_authority.toml
[external-api]: https://www.attrs.org/en/stable/api.html
[policy-context-rationale-attrs-reduce-boilerplate]: ../../../../rules/guidelines/decision/context-rationale.md#attrs-reduce-boilerplate
