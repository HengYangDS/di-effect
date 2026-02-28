# 03.02 - Dependency Injection System Implementation

- **Document Series**: 03 Implementation Guide (Part 2/5)
- **Previous**: [../03/01_CORE_TYPES_IMPLEMENTATION.md](../03/01_CORE_TYPES_IMPLEMENTATION.md)
- **Next**: [../03/03_UTILITIES.md](../03/03_UTILITIES.md)
- **Reading Time**: 35 minutes
- **Status**: Complete
- **Last Updated**: 2026-02-28
- **Reference map**:
  [../../guides/data-platform/00_INTRO/02_OVERVIEW.md](../../guides/data-platform/00_INTRO/02_OVERVIEW.md)
  (Dao -> Fa -> Shu -> Yong)

---

## Document Notes

This document is Part 2 of the 03 series and focuses on **dependency injection system**
implementation:

- **DependencyGraph**: graph construction, topological sort, cycle detection, visualization (Mermaid
  \+ JSON)
- **Injector**: core injector (Layer 4), supports Singleton/Transient/Request/Session scopes
- **ThreadSafeInjector**: thread-safe injector with lock-free reads and locked Scope writes
- **AsyncInjector**: async injector using asyncio.gather for concurrent resolution
- **Dependency markers**: Inject/Value/ConfigKey are required for dependency discovery; unmarked
  params are runtime-only

**Related document**:

- [../03/01_CORE_TYPES_IMPLEMENTATION.md](../03/01_CORE_TYPES_IMPLEMENTATION.md) - core type
  definitions (Effect, Result, Computation)

**Key ADRs applied**:

- ADR-004: Injector.run Return Semantics - returns Result[E, T]
- ADR-012: Thread Safety Strategy - ThreadSafeInjector lock-free reads + Scope writes locked
- ADR-010: Async Injector Architecture - AsyncInjector uses asyncio.gather
- ADR-018: Dependency Graph Export Format - Mermaid + JSON export + statistics output
- ADR-014: Synchronous Parallel Dependency Resolution - no sync parallel; use AsyncInjector instead
- ADR-011: Observability Strategy - return data objects instead of printing
- ADR-003: Core Effect Type Standardization - Computation is a policy wrapper over Effect (not an FP
  abstraction)

---

## Table of Contents

1. [Module structure](#1-module-structure)
2. [graph/core.py](#2-graphcorepy) - dependency graph (ADR-018)
3. [injector/core.py](#3-injectorcorepy) - base injector
4. [injector/threading.py](#4-injectorthreadingpy) - thread safety (ADR-012)
5. [injector/asyncio.py](#5-injectorasynciopy) - async injection (ADR-010)

---

## 1. Module structure

> **Section Goal**: Show where DI system modules sit in the framework, clarify responsibilities, and
> dependencies.

```text
packages/di-effect-core/src/di_effect_core/
|-- graph/
| |-- core.py # DependencyGraph + exports
| |-- models.py # GraphStatistics, DependencyEdge
|-- registry/
| |-- registry.py # Registry storage
| |-- builder.py # RegistryBuilder
| |-- scope.py # Scope enum + helpers
|-- injector/
| |-- core.py # Injector facade
| |-- threading.py # ThreadSafeInjector
| |-- asyncio.py # AsyncInjector
| |-- resolution.py # Resolution helpers
| |-- config.py # DIConfig, limits
| |-- metrics.py # Resolution metrics
| |-- services/ # RegistryOps/Resolver/Executor/Scopes
| |-- plan_cache/ # plan caching
| |-- plan_ops/ # plan execution
| +-- resolve_ops/ # resolution primitives
|-- compiler/
| |-- core.py # ExecutionPlan
| +-- spec_plan.py # SpecPlan runner
|-- scope/
| |-- manager.py # ScopeManager
| +-- builder.py # scope builders
|-- hooks/
| |-- core.py # HookManager
| +-- plugins.py # hook plugin helpers
|-- policy/ # resolution policies
|-- keys/ # DepKey, NameKey, TypeKey
|-- diagnostics/ # diagnostics payloads
|-- exceptions/ # DI error taxonomy
```

DI system spans graph/registry/injector/compiler/scope/hook modules. See 03.01 for Result/Effect.

**Dependency chain**:

```text
computation/core.py -> injector/core.py -> injector/threading.py
                                     -> injector/asyncio.py

graph/core.py + registry/registry.py + scope/manager.py are used by injector/core.py
```

---

## 2. graph/core.py

> **Section Goal**: Implement dependency graph analysis tooling: topological sort, cycle detection,
> Mermaid visualization, JSON export, and statistics output.

**ADR-018**: Mermaid + JSON export + statistics output, **ADR-011**: return statistics data objects

**Note**: Prefer `graphlib`/`graphlib_backport` for the minimal core path. `networkx` is optional
and used only for advanced analysis or richer diagnostics; do not make it a hard dependency for
export or topological sorting.

```python
from typing import Dict
from typing import Optional
from typing import Tuple

from di_effect_compat import attrs
from di_effect_core.keys.core import DepKey


@attrs.frozen
class GraphStatistics:
    """Dependency graph statistics data object."""

    node_count: int
    edge_count: int
    scope_distribution: Dict[str, int]
    is_dag: bool
    avg_dependencies: float
    max_dependencies: Optional[Tuple[str, str, int]]

    def to_dict(self) -> dict:
        return {
            "node_count": self.node_count,
            "edge_count": self.edge_count,
            "scope_distribution": self.scope_distribution,
            "is_dag": self.is_dag,
            "avg_dependencies": self.avg_dependencies,
            "max_dependencies": (
                {
                    "id": self.max_dependencies[0],
                    "name": self.max_dependencies[1],
                    "count": self.max_dependencies[2],
                }
                if self.max_dependencies
                else None
            ),
        }
```

`DependencyGraph` is implemented in `graph/core.py` and owns the node/edge registry, export helpers
(`to_mermaid`, `to_json`), and statistics computation (`get_statistics`).

---

## 3. injector/core.py

> **Section Goal**: Provide the primary DI facade responsible for resolution orchestration, plan
> compilation, and hook emission.

```python
from typing import Optional

from di_effect_core.graph.core import DependencyGraph
from di_effect_core.hooks.core import HookManager
from di_effect_core.injector.config import DIConfig
from di_effect_core.registry.registry import Registry


class Injector:
    """Resolve and execute dependency graphs (single-thread)."""

    def __init__(
        self,
        registry: Optional[Registry] = None,
        graph: Optional[DependencyGraph] = None,
        hooks: Optional[HookManager] = None,
        config: Optional[DIConfig] = None,
    ) -> None: ...
```

Injector delegates work to internal services (registry ops, resolver, executor, scopes) and keeps
policy/config enforcement centralized.

---

## 4. injector/threading.py

> **Section Goal**: Provide a thread-safe injector with scoped locking for cache writes.

```python
from typing import Optional

from di_effect_core.graph.core import DependencyGraph
from di_effect_core.hooks.core import HookManager
from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.core import Injector
from di_effect_core.registry.registry import Registry


class ThreadSafeInjector(Injector):
    """Read path lock-free, scope writes locked."""

    def __init__(
        self,
        config: Optional[DIConfig] = None,
        *,
        registry: Optional[Registry] = None,
        graph: Optional[DependencyGraph] = None,
        hooks: Optional[HookManager] = None,
    ) -> None: ...
```

---

## 5. injector/asyncio.py

> **Section Goal**: Provide an async injector with concurrent resolution and async scopes.

```python
from typing import Optional

from di_effect_core.injector.config import DIConfig


class AsyncInjector:
    """Async injector with asyncio.gather resolution."""

    def __init__(self, config: Optional[DIConfig] = None) -> None: ...
```

---

## Code Statistics

```text
Module Path Purpose
---
graph/ Dependency graph + Mermaid/JSON + statistics
injector/ Core injector + thread/async variants + services
registry/ Registration and scope metadata
compiler/ ExecutionPlan and spec plan support
scope/ Scope manager + helpers
---
Line counts are tracked via `python -m scripts.checks.check_doc_metrics`.
```

---

## Test Coverage Requirements

```text
tests/
|-- unit/di_effect_core/ # injector/graph/policy/async unit coverage
|-- integration/di_effect_core/ # DI flow + async flow integration
+-- property/di_effect_core/ # opt-in property tests

Coverage target: Line >=95%, Branch >=90%
Critical paths: 100%
Failure path coverage: >80%
```

---

## Next Steps

Read [../03/03_UTILITIES.md](../03/03_UTILITIES.md) for:

- Scope/Lazy/Registry utilities
- Hooks/Plugins extension mechanisms
- Testing standards (failure scenarios, performance checks)
- Completeness checks (ADR coverage, code stats)
