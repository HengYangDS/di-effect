---
Status: stable
Date: 2026-05-14
---

# Dependency Injection System Implementation

- **Status**: Active
- **Last Updated**: 2026-05-14
- **Reference map**: [Implementation Reference](../implementation-reference.md)
- **Back**: [Implementation Reference](../implementation-reference.md)
- **Document Series**: 03 Implementation Guide (Part 2/5)
- **Previous**: [Core Type Implementation](core-type-implementation.md)
- **Next**: [Utility Implementations](utility-implementations.md)
- **Reading Time**: 35 minutes

## Document Notes

This document is Part 2 of the 03 series and focuses on **dependency injection system**
implementation:

- **DependencyGraph**: graph construction, topological sort, cycle detection, visualization (Mermaid
  \+ JSON)
- **Injector**: core injector (Layer 4), supports Singleton/Transient/Request/Session scopes
- **ThreadSafeInjector**: thread-safe injector with lock-free reads and locked Scope writes
- **AsyncInjector**: async injector using asyncio.gather for concurrent resolution
- **Dependency markers**: Inject/Value/ConfigKey mark DI dependencies; Param marks explicit runtime
  inputs. Unmarked params are ignored by the dependency scanner.

**Related document**:

- [Core Type Implementation](core-type-implementation.md) - core type definitions (Effect, Result,
  Computation)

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

1. [Module structure](#module-structure)
1. [graph/core.py](#graphcorepy) - dependency graph (ADR-018)
1. [injector/variants/core.py](#injectorvariantscorepy) - base injector
1. [injector/variants/threading.py](#injectorvariantsthreadingpy) - thread safety (ADR-012)
1. [injector/variants/asyncio.py](#injectorvariantsasynciopy) - async injection (ADR-010)

---

## Module structure

> **Section Goal**: Show where DI system modules sit in the framework, clarify responsibilities, and
> dependencies.

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart TB
  Root["di_effect_core"]
  Root --> Graph["graph/"]
  Root --> Registry["registry/"]
  Root --> Injector["injector/"]
  Root --> Compiler["compiler/"]
  Root --> Scope["scope/"]
  Root --> Hooks["hooks/"]
  Root --> Policy["policy/"]
  Root --> Keys["keys/"]
  Root --> Markers["markers/"]
  Root --> Diagnostics["diagnostics/"]
  Root --> Exceptions["exceptions/"]

  Graph --> GraphCore["core.py graph"]
  Graph --> GraphStats["stats.py"]
  Graph --> GraphKernel["kernel/"]

  Registry --> RegStore["core.py"]
  Registry --> RegBuilder["builder.py"]
  Registry --> RegScope["scope.py"]
  Registry --> RegRegistration["registration.py"]

  Injector --> InjVariants["variants/"]
  InjVariants --> InjCore["core.py"]
  InjVariants --> InjThread["threading.py"]
  InjVariants --> InjAsync["asyncio.py"]
  Injector --> InjResolution["resolution.py"]
  Injector --> InjConfig["config.py"]
  Injector --> InjMetrics["metrics.py"]
  Injector --> InjServices["services/"]
  Injector --> InjPlanCache["plan_cache/"]
  Injector --> InjPlanOps["plan_ops/"]
  Injector --> InjResolveOps["resolve_ops/"]

  Compiler --> CompCore["core.py plan"]
  Compiler --> CompSpec["spec_plan.py"]

  Scope --> ScopeManager["manager.py"]
  Scope --> ScopeBuilder["builder.py"]

  Hooks --> HooksCore["core.py hooks"]
  Hooks --> HooksPlugins["plugins.py"]

  Markers --> MarkersInjection["injection.py"]
  Markers --> MarkersValues["values.py"]
  Markers --> MarkersSpec["spec.py"]
```

DI system spans graph/registry/injector/compiler/scope/hook modules. See 03.01 for Result/Effect.

**Dependency chain**:

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
  Comp["computation/core"] --> InjCore["injector/variants/core.py"]
  InjCore --> InjThread["injector/variants/threading.py"]
  InjCore --> InjAsync["injector/variants/asyncio.py"]
  Graph["graph/core.py"] --> InjCore
  Registry["registry/core.py"] --> InjCore
  ScopeMgr["scope/manager.py"] --> InjCore
```

---

## graph/core.py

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

import di_effect_compat.runtime.attrs as attrs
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

## injector/variants/core.py

> **Section Goal**: Provide the primary DI facade responsible for resolution orchestration, plan
> compilation, and hook emission.

```python
from typing import Optional

from di_effect_core.graph.core import DependencyGraph
from di_effect_core.hooks.core import HookManager
from di_effect_core.injector.config import DIConfig
from di_effect_core.registry.core import Registry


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

## injector/variants/threading.py

> **Section Goal**: Provide a thread-safe injector with scoped locking for cache writes.

```python
from typing import Optional

from di_effect_core.graph.core import DependencyGraph
from di_effect_core.hooks.core import HookManager
from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.variants.core import Injector
from di_effect_core.registry.core import Registry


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

## injector/variants/asyncio.py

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

Key module entrypoints:

- [`graph/core.py`](../../../packages/di-effect-core/src/di_effect_core/graph/core.py)
- [`injector/variants/core.py`][ref-1]
- [`registry/registration.py`][ref-2]
- [`compiler/core.py`][ref-3]
- [`scope/manager.py`][ref-4]

```text
Module Path Purpose
graph/ Dependency graph + Mermaid/JSON + statistics
injector/ Core injector + thread/async variants + services
registry/ Registration and scope metadata
compiler/ ExecutionPlan and spec plan support
scope/ Scope manager + helpers
Line counts are tracked via `di-effect docs check quality doc-metrics`.
```

---

## Test Coverage Requirements

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart TB
  Tests["tests/"]
  Tests --> Unit["unit/"]
  Unit --> UnitCore["di_effect_core"]
  Tests --> Integration["integration/"]
  Integration --> IntCore["di_effect_core"]
  Tests --> Property["property/"]
  Property --> PropCore["di_effect_core"]
```

Coverage target: Line >=95%, Branch >=90% Critical paths: 100% Failure path coverage: >80%

---

## Next Steps

Read [Utility Implementations](utility-implementations.md) for:

- Scope/Lazy/Registry utilities
- Hooks/Plugins extension mechanisms
- Testing standards (failure scenarios, performance checks)
- Completeness checks (ADR coverage, code stats)

[ref-1]: ../../../packages/di-effect-core/src/di_effect_core/injector/variants/core.py
[ref-2]: ../../../packages/di-effect-core/src/di_effect_core/registry/registration.py
[ref-3]: ../../../packages/di-effect-core/src/di_effect_core/compiler/core.py
[ref-4]: ../../../packages/di-effect-core/src/di_effect_core/scope/manager.py
