# ADR-013: Progressive Execution Plan Compilation

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P1
- **Status**: Accepted
- **Decision Date**: 2026-01-21
- **Updated**: 2026-01-31
- **Latest Version**: 2.4
- **Scope**: di-effect-core / Core
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [../guides/data-platform/00_INTRO/02_OVERVIEW.md](../guides/data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

> **Boundary Statement**: This ADR defines incremental update rules for execution plans; it does not alter execution semantics; it applies to di-effect-core.
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Versioned structures allow fast invalidation without full recompilation.

______________________________________________________________________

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
- [Version History](#version-history)

______________________________________________________________________

## Background

Rebuilding execution plans for every request is costly. A progressive approach can reuse stable structures and only rebuild when registry or graph versions change.

______________________________________________________________________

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
- Deterministic plan normalization for unordered inputs (ADR-001 A10).
- Retention-aware invalidation aligned with Scope version binding (ADR-001, ADR-005).
- Stable topological ordering for dependency graphs (stdlib or backport graphlib).

### Assumptions

- **Monotonic versions**: Registry and graph versions only increase.
- **Stable plans**: Execution plans are reused across many runs.
- **Immutable tokens**: Canonicalization yields hashable, stable tokens.

### Non-Goals

- **JIT compilation**: No bytecode generation or runtime code emission.
- **Cross-process cache**: Plan caching is process-local (ADR-016 is optional).
- **Heuristic invalidation**: No timestamp-based or probabilistic invalidation.

### Performance and Stability Targets

**Budget note**: Targets are centralized in `guides/perf/01_BENCHMARKS.md` (ADR Budget Targets). This ADR defines which budgets apply.

______________________________________________________________________

## Constraints

- **Immutability**: Core structures are immutable (ADR-001).
- **Hashability**: Execution plan tokens are canonical (ADR-001).
- **Compatibility**: Python 3.6-3.13; CI matrix SSOT in `tox.ini` `envlist` (see [tox.ini](../../../tox.ini)).
- **Backports**: Allowed; graphlib is imported via stdlib path (backport provides the same module path) per ADR-008/ADR-032.
- **Project Standard**: Use `di_effect_compat.attrs.frozen` for simple value objects; no dataclasses (see [guidelines.md](../../rules/guidelines.md)).
- **Dependency Versions**: Version ranges SSOT in [pyproject.toml](../../../pyproject.toml).
- **Dependency reuse**: Prefer stdlib/backports; avoid custom graph algorithms.

**Continued**:

- **SSOT**: Compatibility and dependency policy are referenced here, not duplicated.

______________________________________________________________________

## Decision

**Selected Approach**: Versioned registry/graph identifiers drive incremental compilation and cache reuse.

**Notes**:

- Plan compiler must canonicalize unordered inputs (maps/sets) to stable tokens before hashing.
- ExecutionPlan dependency tokens must be stable across backends and Python versions.
- Plan cache keys are process-local (comp_key) and not persisted; cross-process stability is a non-goal.
- Signature and dependency analysis are cached per callable; compilation reuses cached metadata.
- Plan cache is per-Injector by default; optional shared plan cache is allowed within a process when explicitly enabled.
- Shared plan cache requires a consistent maxsize across all Injectors in the process.
- ExecutionPlan pre-splits dependencies into `precompiled`, `lazy`, and `dynamic` lists.
- Precompiled entries store dependency keys/registrations to avoid registry lookups on hot paths.

### Key Properties Coverage

| Invariant      | How the design guarantees it               |
| -------------- | ------------------------------------------ |
| Consistency    | Plan stores the source version identifiers |
| Recoverability | Immutable versions allow safe rollback     |

______________________________________________________________________

## Rationale

### Hash-Only Diffing

- **Strengths**: Precise detection.
- **Constraints**: Higher compute cost and complex hashing rules.

### Versioned Incremental Compilation - Selected

- **Strengths**: Low overhead and simple invalidation logic.
- **Constraints**: Requires disciplined version increments.

______________________________________________________________________

## Selection Guidance

- Increment version on any registry/graph change.
- Reuse plans only when versions match exactly.
- Use shared plan cache only when Computation definitions are stable across Injectors (same callable).

### Derivation Steps - From Invariants to Design

1. Consistency -> plans tied to registry and graph versions.
1. Performance -> reuse cached plans when versions match.

______________________________________________________________________

## Architecture Boundary

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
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

**Isolation Mechanism**: Only the compiler constructs plans; user code consumes plans through Injector APIs.

______________________________________________________________________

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

No performance checks yet. Targets are defined in "Performance and Stability Targets" and enforced at implementation stage.

**Acceptance**: Implementation stage only.

1. Plan lookup, incremental compile, and full compile meet the defined targets on CI baselines.
1. Deterministic token generation is verified with property tests.
1. graphlib_backport path is exercised on Python < 3.9.

______________________________________________________________________

## Alternatives

| Option                 | Assessment          | Conclusion  |
| ---------------------- | ------------------- | ----------- |
| Content hashing        | Accurate but costly | Not adopted |
| Timestamp-based checks | Non-deterministic   | Not adopted |

______________________________________________________________________

## References

- **ADR-001**: Immutability for core data structures
- **ADR-016**: Global cache
- **ADR-008**: Backports integration
- **ADR-032**: Compatibility base boundary

______________________________________________________________________

## Appendix

### A. Design Prototypes - Representative Examples

#### A1. Plan Cache Sketch - Illustrative Only

```python
from typing import Dict, Tuple

class ExecutionPlan:
    def __init__(self, registry_version: int, graph_version: int) -> None:
        self.registry_version = registry_version
        self.graph_version = graph_version

class PlanCache:
    def __init__(self) -> None:
        self._cache: Dict[object, 'ExecutionPlan'] = {}

    def get(self, comp_key: object) -> 'ExecutionPlan':
        return self._cache[comp_key]

    def put(self, comp_key: object, plan: 'ExecutionPlan') -> None:
        self._cache[comp_key] = plan
```

#### A2. Canonicalization Sketch - Illustrative Only

```python
from typing import Any
def normalize_tokens(items: Any) -> Any:
    # Convert unordered inputs into deterministic tuples.
    return tuple(sorted(items))
```

Notes:

- Canonicalization happens before hashing or cache key generation.
- Cache is keyed by a stable computation key; plan validity uses registry/graph versions.

#### A3. Topological Ordering Sketch - Illustrative Only

```python
from typing import Any
from graphlib import TopologicalSorter

def topo_order(edges: Any) -> Any:
    graph = TopologicalSorter(edges)
    return tuple(graph.static_order())
```

Notes:

- Use stdlib graphlib when available; fall back to graphlib_backport with the same import path semantics.
- Topological order feeds canonicalization and cache keys.

______________________________________________________________________

## Version History

| Version | Date       | Change                                                       |
| ------- | ---------- | ------------------------------------------------------------ |
| 2.4     | 2026-01-31 | Clarify plan cache key is process-local and not persisted    |
| 2.3     | 2026-01-31 | Pre-split ExecutionPlan dependencies for hot-path resolution |
| 2.2     | 2026-01-27 | Allow precomputed dependency keys/registrations in plans     |
| 1.0     | 2026-01-21 | Initial versioned plan strategy                              |
