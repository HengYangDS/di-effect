# ADR-001: Core Data Structure Immutability

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P0
- **Status**: Accepted
- **Decision Date**: 2026-01-23
- **Updated**: 2026-02-20
- **Latest Version**: 2.10
- **Scope**: di-effect-core / Core
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [../guides/data-platform/00_INTRO/02_OVERVIEW.md](../guides/data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

> **Boundary Statement**: This ADR constrains immutability to di-effect-core core data structures; business code, and plugins are out of scope; Scope is a runtime-store exception.
>
> **Ops Note**: See [Compatibility Strategy](#compatibility-strategy) (dual-path and soft dependency).
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Keep core data structures immutable; only `Scope` provides a mutable runtime store exception.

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
- [Compatibility Strategy](#compatibility-strategy)
- [Alternatives](#alternatives)
- [References](#references)
- [Appendix](#appendix)
- [Version History](#version-history)

______________________________________________________________________

## Background

di-effect-core manages the registry, dependency graph, execution plan, and Scope lifecycle. Core data structures must satisfy **version semantics**, **concurrent reads**, and **cache-key stability**, while supporting **long-term evolution (10 years)** and **canary/hot updates** in enterprise contexts.

Immutable structures provide structural sharing, traceability, and concurrency safety, making them a reasonable core foundation.

______________________________________________________________________

## Problem Statement

**Core Question**: How should the framework core choose data structures that meet performance targets while supporting version management, concurrency safety, and deep immutability?

### First-Principles Requirements - Invariants

- **Version semantics**: Updates return a new version within the immutable boundary; old versions remain rollback-safe within a defined retention window (Scope is a runtime-store exception).
- **Retention policy**: Versioned structures expose explicit release and bounded retention to prevent unbounded memory growth.
- **Deep immutability**: Core structures are recursively immutable with structural sharing within the defined boundary.
- **Hashability**: ExecutionPlan dependency lists are canonical tokens (hashable and deterministically ordered); the compiler normalizes unordered inputs for stable cache keys across backends and Python versions.
- **Thread Safety**: Lock-free reads, controlled writes.

### Functional Requirements

- **MapBackend usage**: Core hot-path maps use MapBackend; selection and diagnostics are defined in ADR-029.
- **Runtime store**: Scope supports concurrent reads and on-demand writes (Copy-on-Write).
- **Version lifecycle**: Default retention window is current + previous; configurable TTL/max generations; explicit release on version swap; Scope binds to version.
- **Deterministic plan normalization**: ExecutionPlan compiler canonicalizes unordered inputs (maps/sets) into stable, ordered tokens for cache keys.

### Assumptions

- **Process-local storage**: Core structures are in-memory and process-local; cross-process sharing is out of scope.
- **Hashable keys**: Map keys are hashable (types or tokens), enabling stable hashing.

### Non-Goals

- **Business-layer freedom**: User data structures are not forced to be immutable.
- **Optional extension**: C extensions are not mandatory; the fast path is optional.

### Performance and Stability Targets

- **Budget note**: Targets are centralized in `guides/perf/01_BENCHMARKS.md` (ADR Budget Targets). This ADR defines which budgets apply.
- **Target applicability**: Targets are absolute per backend; CI gates each backend independently.

______________________________________________________________________

## Constraints

- **Compatibility**: Python 3.6-3.13; CI matrix SSOT in `tox.ini` `envlist` (see [tox.ini](../../../tox.ini)).
- **Backports**: Allowed; typing-only backports use `typing_extensions` (ADR-009); runtime gaps use ADR-008.
- **Project Standard**: Simple value objects use `di_effect_compat.attrs.frozen` (wrapper with capability-driven slots guard for Generic + slots); **no dataclasses** (see [guidelines.md](../../rules/guidelines.md)).
- **Dependency Policy**: Immutability uses `di_effect_compat.attrs.frozen` + tuples for value objects; `pyrsistent` is used where structural sharing matters (graph). MapBackend selection is defined in ADR-029.
- **Dependency reuse**: Prefer mature packages in `pyproject.toml`; avoid bespoke frameworks.
- **Dependency Versions**: Minimums are attrs >= 22.2.0, pyrsistent >= 0.18; MapBackend backend versions (immutables) are defined in ADR-029; pins/ranges and env markers are SSOT in [pyproject.toml](../../../pyproject.toml); Python 3.6 uses pinned versions, Python 3.7+ uses compatible ranges.
- **SSOT**: Dependencies/compatibility/versions/CI are only referenced here, not duplicated.

______________________________________________________________________

## Decision

**Selected Approach**: `MapBackend` (selection/diagnostics in ADR-029) for hot-path maps + `pyrsistent` (graph structure) + `di_effect_compat.attrs.frozen` + tuples for immutable value objects (ExecutionPlan, Computation, Registration).

### Key Properties Coverage

| Invariant         | How the design guarantees it                                                               |
| ----------------- | ------------------------------------------------------------------------------------------ |
| Version semantics | Persistent MapBackend + explicit version counters in mutable shells                        |
| Retention policy  | Bounded retention (current + previous) + explicit release + Scope version binding          |
| Deep immutability | attrs.frozen + tuples for value objects; pyrsistent for graph                              |
| Hashability       | ExecutionPlan dependency tuples are canonical tokens; compiler normalizes unordered inputs |
| Thread safety     | Lock-free reads; CoW + Scope lock for writes                                               |

### Key Object Mapping - SSOT

| Component       | Data Structure                                   | Rationale                                 |
| --------------- | ------------------------------------------------ | ----------------------------------------- |
| Registry        | Mutable shell + `MapBackend`                     | Version semantics + hot path performance  |
| DependencyGraph | `attrs.frozen` + `pmap` + `pset`                 | Graph structure + structural sharing      |
| ExecutionPlan   | `attrs.frozen` + tuple                           | Stable cache key + ordered access         |
| Registration    | `attrs.frozen`                                   | Immutable record, minimal overhead        |
| Computation     | `attrs.frozen` + tuple + `MapBackend`            | Immutable description + hot path metadata |
| Scope           | Mutable store + `MapBackend` + `Lock`            | Copy-on-Write concurrent reads            |
| Config          | `di_effect_compat.attrs.frozen`                  | Simple value object, uniform style        |
| Result          | See [ADR-023](ADR-023-RESULT_TYPE_DEFINITION.md) | Result semantics SSOT                     |

**Notes**:

- Scope is a runtime store: the store reference is mutable. Internally it uses `MapBackend` for safe concurrent reads; writes replace the internal `MapBackend` reference and do not return a new Scope.
- Scope is version-bound; switching registry versions requires a new Scope or an explicit reset to avoid mixed-version instances.
- ExecutionPlan compiler canonicalizes unordered inputs (maps/sets) into stable, ordered tokens; no iteration-order dependence.
- MapBackend selection, semantics, and diagnostics are defined in ADR-029; core components use MapBackend for hot-path maps.
- MapBackend remains a core abstraction; keep the interface minimal and selection centralized per ADR-029.

______________________________________________________________________

## Rationale

### MapBackend fast path - see ADR-029

MapBackend backend selection, immutables rationale, and diagnostics are defined in ADR-029.

### pyrsistent

- **Deep immutability**: attrs.frozen + tuples for value objects; pyrsistent pmap/pset for graph structural sharing.
- **Expressiveness**: Higher-level abstractions and structural sharing.
- **Cross-platform**: Pure Python implementation, portable and stable.
- **Trade-off**: Slower on hot paths than immutables; use for deep immutability.

### di_effect_compat.attrs.frozen

- **Simple value objects**: Shallow immutability is enough for \<5 fields without nested collections.
- **Uniform style**: Project standard uses attrs via `di_effect_compat.attrs` only, avoids dual stacks.
- **Decision note**: Compared with dataclasses, attrs is richer in Python 3.6 (no backport needed) and matches project standards.
- **Compatibility**: Use `di_effect_compat.attrs.frozen`; compat only disables slots for Generic classes when the runtime cannot support slots + Generic. `cached_property` relies on `__dict__` on older Python; avoid slots-only classes when using it.
- **Scope**: Shallow immutability only; nested collections should be persistent or frozen.

______________________________________________________________________

## Selection Guidance

### Decision Tree

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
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

### Derivation Steps - From Invariants to Design

**Note**: "Hot path" refers to the profiling gate in guidelines (profiled, high-frequency maps; no guesswork).

1. **Runtime store** -> `MapBackend + Lock` (auto prefers fast path, falls back on failure)
1. **Hot path map** -> `MapBackend` (auto prefers fast path, falls back on failure)
1. **Deep immutability** -> `pyrsistent`
1. **Simple value object** -> `di_effect_compat.attrs.frozen`

______________________________________________________________________

## Architecture Boundary

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["Core"]
 direction TB
 Registry["Registry backend"]:::core
 Graph["Graph pmap/pset"]:::core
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

**Isolation Mechanism**: Effect is the only boundary; the framework manages Effect composition without intruding on Effect internals or business data structures. The user layer remains unconstrained.

______________________________________________________________________

## Impact Assessment

### Advantages

- **Version management**: Multi-version coexistence and rollback safety for canary releases.
- **Concurrency safety**: Lock-free reads with Copy-on-Write on writes.
- **Cache consistency**: Deep immutability guarantees stable cache keys.
- **Extension boundary**: Effect isolation keeps the business layer flexible.

### Risks and Mitigations

| Risk                     | Impact                              | Level  | Mitigation                                          |
| ------------------------ | ----------------------------------- | ------ | --------------------------------------------------- |
| Unbounded retention      | Memory growth or rollback ambiguity | High   | Retention window + explicit release + Scope binding |
| Cache key nondeterminism | Cache misses or inconsistent plans  | Medium | Canonicalization rules + property tests             |
| Scope version mixing     | Cross-version instance leakage      | Medium | Scope binding + reset rules + tests                 |
| Learning curve           | Higher onboarding cost              | Medium | Documentation and public API wrappers               |
| Version drift            | Inconsistent dependencies           | Medium | Dependency locks + CI matrix verification           |

### Performance Conclusion

MapBackend micro performance evidence is in ADR-029; system-level targets are defined in Performance and Stability Targets and validated at implementation stage.

**Acceptance**: Implementation stage only.

1. CI install verification: ENV-12 covers Python 3.6 and 3.7+ (dependencies constrained by `pyproject.toml` markers).
1. Version retention test: after 100 generations and releasing all scopes, \<= 1 retained after GC; default retention window (current + previous) enforced.
1. Scope version binding test: Scope does not mix instances across registry versions; switching versions requires new Scope or explicit reset.
1. Deterministic plan normalization test: identical logical plan yields the same dependency token ordering across backends and Python versions (3.6-3.13).
1. MapBackend selection, parity, and diagnostics acceptance criteria are defined in ADR-029.

______________________________________________________________________

## Compatibility Strategy

MapBackend selection, semantics, and diagnostics are defined in ADR-029. This ADR focuses on immutability semantics and version retention.

______________________________________________________________________

## Alternatives

| Option          | Assessment                                                                      | Conclusion                               |
| --------------- | ------------------------------------------------------------------------------- | ---------------------------------------- |
| dataclasses     | Python 3.6 requires backport; shallow immutability; weaker ecosystem than attrs | Not adopted                              |
| Pure pyrsistent | Clear abstraction but slower on hot paths                                       | Use only off the hot path                |
| Pure immutables | Fast but low-level API                                                          | Not suitable for complex object modeling |
| Custom stores   | Controllable but high maintenance cost                                          | Not recommended                          |

______________________________________________________________________

## References

- **ADR-012**: Thread safety strategy
- **ADR-013**: Progressive compilation
- **ADR-016**: Global cache
- **ADR-023**: Result type definition
- **ADR-029**: MapBackend strategy and diagnostics
- **ADR-032**: Compatibility base boundary
- immutables: https://github.com/MagicStack/immutables

**Continued**:

- pyrsistent: https://pyrsistent.readthedocs.io/
- attrs: https://www.attrs.org/
- Persistent data structures: https://en.wikipedia.org/wiki/Persistent_data_structure
- HAMT: https://en.wikipedia.org/wiki/Hash_array_mapped_trie

______________________________________________________________________

## Appendix

### A. Design Prototypes - Representative Examples

**Notes**: A1-A5 use `MapBackend` as the map abstraction; selection and semantics are defined in ADR-029. Prototypes are illustrative only and do not override ADR requirements.

#### A1. Registry - Mutable shell + MapBackend

```python
from typing import Any, Callable, Type

from di_effect_compat.map_backend import MapBackend, MapBackendSelection, map_backend, select_map_backend

Provider = Callable[[], Any]

class Registry:
    def __init__(self) -> None:
        self.bindings: MapBackend = map_backend()
        self.version: int = 0

    def register(self, dep_type: Type, provider: 'Provider') -> None:
        self.bindings = self.bindings.set(dep_type, provider)
        self.version += 1

    def get(self, dep_type: Type) -> 'Provider':
        return self.bindings[dep_type]
```

#### A2. ExecutionPlan - attrs + tuple

```python
from typing import Tuple
from di_effect_compat.attrs import frozen

@frozen(slots=True)
class ExecutionPlan:
    precompiled: Tuple[object, ...] = ()
    lazy: Tuple[object, ...] = ()
    dynamic: Tuple[object, ...] = ()
    registry_version: int = 0
    graph_version: int = 0

    def is_valid(self, registry_version: int, graph_version: int) -> bool:
        return self.registry_version == registry_version and self.graph_version == graph_version
```

**Note**: dependency entries must be canonical tokens: hashable, deterministically ordered for mappings, and free of mutable objects. Normalization is owned by the ExecutionPlan compiler.

#### A3. Scope - Mutable store + CoW

```python
from threading import Lock
from typing import Any, Callable, Type

from di_effect_compat.map_backend import MapBackend, map_backend

class Scope:
    def __init__(self) -> None:
        self._instances: MapBackend = map_backend()
        self._lock = Lock()

    def get_or_create(self, typ: Type, factory: Callable[[], Any]) -> Any:
        if typ in self._instances:
            return self._instances[typ]

        with self._lock:
            if typ in self._instances:
                return self._instances[typ]
            instance = factory()
            self._instances = self._instances.set(typ, instance)
            return instance
```

#### A4. DependencyGraph - attrs + pmap/pset

```python
from pyrsistent import pmap, pset
from typing import Type

from di_effect_compat.attrs import frozen, field

@frozen(slots=True)
class DependencyGraph:
    nodes = field(factory=pset)
    edges = field(factory=pmap)

    def add_edge(self, from_type: Type, to_type: Type) -> 'DependencyGraph':
        current = self.edges.get(from_type, pset())
        return DependencyGraph(
            nodes=self.nodes.add(from_type).add(to_type),
            edges=self.edges.set(from_type, current.add(to_type)),
        )
```

#### A5. Registration / Computation - Deep immutability

```python
from typing import Any, Callable, Tuple

from di_effect_compat.attrs import frozen, field
from di_effect_compat.map_backend import MapBackend, map_backend
from di_effect_core.types import T

@frozen(slots=True)
class Registration:
    factory: Callable[[], T] = field()
    scope: str = field(default='singleton')
    version: int = field(default=0)

@frozen(slots=True)
class Computation:
    map_backend_selection: MapBackendSelection = field(
        factory=lambda: select_map_backend('auto'),
        kw_only=True,
        repr=False,
    )
    dep: MapBackend = field(factory=map_backend)
    metadata: MapBackend = field(factory=map_backend)
    hooks: Tuple[Any, ...] = ()
```

#### A6. Simple value objects - di_effect_compat.attrs.frozen

```python
from di_effect_compat.attrs import frozen

@frozen
class Config:
    name: str
    timeout_ms: int
```

#### A7. MapBackend Strategy - moved

MapBackend selection, implementation sketches, and diagnostics are defined in ADR-029.

#### A8. MapBackend Semantics - moved

MapBackend semantics contract and parity assertions are defined in ADR-029.

#### A9. Version Retention and Scope Binding - Enterprise Default

- Versioned core structures carry a monotonically increasing `version` (or `version_id`).
- Default retention window keeps current + previous versions (2) to support rollback without unbounded growth.
- For canary/hot updates, retention can be widened via config (max generations or TTL), with explicit release when a version is retired.
- Old versions are released when no active Scope references them; after release, GC should leave \<= 1 retained.
- Scope binds to a registry version; switching versions requires a new Scope or explicit reset/clear to avoid mixed-version instances.

#### A10. ExecutionPlan Canonicalization Contract

- Compiler must normalize unordered inputs (maps/sets) into stable, ordered representations (e.g., sorted tuples).
- Do not rely on dict insertion order (not guaranteed in Python 3.6).
- Tokens must be hashable and deterministic; no mutable objects or process-randomized identifiers.
- Canonicalization must be verified via property tests across backends and Python versions (3.6-3.13).

#### A11. Backend Diagnostics Payload - moved

Backend diagnostics payload is defined in ADR-029.

#### A12. Retention Configuration Sketch - Enterprise

```python
from di_effect_compat.attrs import frozen

@frozen(slots=True)
class RetentionPolicy:
    max_generations: int = 2
    ttl_seconds: int = 3600

policy = RetentionPolicy(max_generations=3, ttl_seconds=900)
```

Notes:

- Retention policy is applied during version swaps and scope release.
- Defaults remain current + previous to keep rollback safe.

### B. Performance and Test Results - moved

MapBackend microbench results are defined in ADR-029. System-level targets remain in "Performance and Stability Targets".

______________________________________________________________________

## Version History

| Version | Date       | Change                                                            |
| ------- | ---------- | ----------------------------------------------------------------- |
| 2.10    | 2026-02-20 | Add explicit MapBackend selection to computation examples         |
| 2.9     | 2026-01-31 | Align canonicalization test wording with version-based stability  |
| 2.8     | 2026-01-31 | Clarify deterministic plan normalization acceptance criteria      |
| 2.7     | 2026-01-31 | Align immutability examples with attrs/tuples and graph pmap/pset |
| 2.6     | 2026-01-28 | Clarify cached_property relies on __dict__ on older Python        |
| 2.5     | 2026-01-26 | Split MapBackend strategy/diagnostics into ADR-029                |
| 1.0     | 2026-01-21 | Initial version, pyrsistent-only approach                         |
