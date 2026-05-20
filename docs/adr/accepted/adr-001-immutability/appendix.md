---
Status: stable
Date: 2026-04-14
---

# ADR-001 Appendix

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [ADR-001](../adr-001-immutability.md)

---

## Design Prototypes - Representative Examples

**Notes**: Registry, ExecutionPlan, Scope, DependencyGraph, and Registration/Computation use
[`MapBackend`][ref-1] as the map abstraction; selection and semantics are defined in
[ADR-029](../adr-029-mapbackend-strategy.md). Prototypes are illustrative only and do not override
ADR requirements.

### Registry - Mutable shell + MapBackend

```python
from typing import Any, Callable, Type

from di_effect_foundation.runtime.map_backend import (
    MapBackend,
    MapBackendSelection,
    map_backend,
    select_map_backend,
)

Provider = Callable[[], Any]


class Registry:
    def __init__(self) -> None:
        self.bindings: MapBackend = map_backend()
        self.version: int = 0

    def register(self, dep_type: Type, provider: "Provider") -> None:
        self.bindings = self.bindings.set(dep_type, provider)
        self.version += 1

    def get(self, dep_type: Type) -> "Provider":
        return self.bindings[dep_type]
```

#### ExecutionPlan - attrs + tuple

```python
from typing import Tuple
from di_effect_foundation.runtime.attrs import frozen


@frozen(slots=True)
class ExecutionPlan:
    precompiled: Tuple[object, ...] = ()
    lazy: Tuple[object, ...] = ()
    dynamic: Tuple[object, ...] = ()
    registry_version: int = 0
    graph_version: int = 0

    def is_valid(self, registry_version: int, graph_version: int) -> bool:
        return (
            self.registry_version == registry_version
            and self.graph_version == graph_version
        )
```

**Note**: dependency entries must be canonical tokens: hashable, deterministically ordered for
mappings, and free of mutable objects. Normalization is owned by the ExecutionPlan compiler.

#### Scope - Mutable store + CoW

```python
from threading import Lock
from typing import Any, Callable, Type

from di_effect_foundation.runtime.map_backend import MapBackend, map_backend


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

#### DependencyGraph - attrs + map_backend/pset

```python
from di_effect_foundation.runtime.map_backend import map_backend
from pyrsistent import pset
from typing import Type

from di_effect_foundation.runtime.attrs import frozen, field


@frozen(slots=True)
class DependencyGraph:
    nodes = field(factory=pset)
    edges = field(factory=map_backend)

    def add_edge(self, from_type: Type, to_type: Type) -> "DependencyGraph":
        current = self.edges.get(from_type, pset())
        return DependencyGraph(
            nodes=self.nodes.add(from_type).add(to_type),
            edges=self.edges.set(from_type, current.add(to_type)),
        )
```

#### Registration / Computation - Deep immutability

```python
from typing import Any, Callable, Tuple

from di_effect_foundation.runtime.attrs import frozen, field
from di_effect_foundation.runtime.map_backend import MapBackend, map_backend
from di_effect_core.types import T


@frozen(slots=True)
class Registration:
    factory: Callable[[], T] = field()
    scope: str = field(default="singleton")
    version: int = field(default=0)


@frozen(slots=True)
class Computation:
    map_backend_selection: MapBackendSelection = field(
        factory=lambda: select_map_backend("auto"),
        kw_only=True,
        repr=False,
    )
    dep: MapBackend = field(factory=map_backend)
    metadata: MapBackend = field(factory=map_backend)
    hooks: Tuple[Any, ...] = ()
```

#### Simple value objects - di_effect_foundation.runtime.attrs.frozen

See [`di_effect_foundation.runtime.attrs.frozen`][ref-2].

```python
from di_effect_foundation.runtime.attrs import frozen


@frozen
class Config:
    name: str
    timeout_ms: int
```

#### MapBackend Strategy - moved

MapBackend selection, implementation sketches, and diagnostics are defined in
[ADR-029](../adr-029-mapbackend-strategy.md).

#### MapBackend Semantics - moved

MapBackend semantics contract and parity assertions are defined in
[ADR-029](../adr-029-mapbackend-strategy.md).

#### Version Retention and Scope Binding - Enterprise Default

- Versioned core structures carry a monotonically increasing `version` (or `version_id`).
- Default retention window keeps current + previous versions (2) to support rollback without
  unbounded growth.
- For canary/hot updates, retention can be widened via config (max generations or TTL), with
  explicit release when a version is retired.
- Old versions are released when no active Scope references them; after release, GC should leave \<=
  1 retained.
- Scope binds to a registry version; switching versions requires a new Scope or explicit reset/clear
  to avoid mixed-version instances.

#### ExecutionPlan Canonicalization Contract

- Compiler must normalize unordered inputs (maps/sets) into stable, ordered representations (e.g.,
  sorted tuples).
- Do not rely on incidental dict insertion ordering for cross-runtime stability.
- Tokens must be hashable and deterministic; no mutable objects or process-randomized identifiers.
- Canonicalization must be verified via property tests across backends and Python versions
  (3.12-3.14).

#### Backend Diagnostics Payload - moved

Backend diagnostics payload is defined in [ADR-029](../adr-029-mapbackend-strategy.md).

#### Retention Configuration Sketch - Enterprise

```python
from di_effect_foundation.runtime.attrs import frozen


@frozen(slots=True)
class RetentionPolicy:
    max_generations: int = 2
    ttl_seconds: int = 3600


policy = RetentionPolicy(max_generations=3, ttl_seconds=900)
```

Notes:

- Retention policy is applied during version swaps and scope release.
- Defaults remain current + previous to keep rollback safe.

### Performance and Test Results - moved

MapBackend microbench results are defined in [ADR-029](../adr-029-mapbackend-strategy.md).
System-level targets remain in "Performance and Stability Targets".

[ref-1]: ../../../../packages/di-effect-foundation/src/di_effect_foundation/runtime/map_backend.py
[ref-2]: ../../../../packages/di-effect-foundation/src/di_effect_foundation/runtime/attrs.py
