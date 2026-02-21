# 01.02 - Module Dependencies and Extensions

- **Document Series**: 01 Architecture (Part 2/2)
- **Previous**: [../01/01_LAYERS_DSL.md](../01/01_LAYERS_DSL.md)
- **Next**: [../02/01_CORE_TYPES_SPEC.md](../02/01_CORE_TYPES_SPEC.md)
- **Reading Time**: 20 minutes
- **Status**: Complete
- **Last Updated**: 2026-02-08
- **Reference map**: [../../guides/data-platform/00_INTRO/02_OVERVIEW.md](../../guides/data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

______________________________________________________________________

## This Document Covers

- Section 6. Module dependencies
- Section 7. Extension points
- Section 8. Design constraints

______________________________________________________________________

## Target Audience

Developers who need to understand the internal module layout and extension mechanisms.

______________________________________________________________________

## Prerequisites

- Read [../01/01_LAYERS_DSL.md](../01/01_LAYERS_DSL.md)
- Understand the five-layer architecture and concurrency model

______________________________________________________________________

## 6. Module Dependencies

> **Section Goal**: Show internal module structure and external dependencies.

### 6.1 Internal module structure

**`di_effect_core/`** modules:

- **`__init__.py`** - public API exports
- Exports: `Result`, `Effect`, `Computation`, `Injector`, `ThreadSafeInjector`, `AsyncInjector`, `Scope`, `Error`, `Lazy`
- TypeVars are **not** re-exported; import from `di_effect_core.types` (ADR-009)
- **`types.py`** - core TypeVar registry (ADR-009)
- **`result/`** - Layer 0: Result[E, T]
- Modules: `core.py`, `safe.py`, `logging.py`, `extensions.py`
- Dependencies: `di_effect_compat` (compat modules), `pyrsistent`

**Continued**:

- **`effect.py`** - Layer 1: Effect[R, E, T]
- Class: `Effect`
- Dependencies: `di_effect_compat` (compat modules)
- **`computation.py`** - Layer 2: Computation[R, E, T]
- Class: `Computation`
- Dependencies: `effect.py`, `compat.cache.cached_property`
- **`registry.py`** + **`scope.py`** - Layer 3: Registry/Scope

**Continued**:

- Dependency management, lifecycle strategy, version tracking
- **`injector.py`** - Layer 4: Injector
- Class: `Injector`
- Dependencies: `computation.py`, `graph.py`, `registry.py`, `scope.py`, `exceptions`
- **`injector/threading.py`** - Thread-safe injector
- Class: `ThreadSafeInjector` (lock-free reads, locked Scope writes)
- **`injector/asyncio.py`** - Async injector

**Continued**:

- Class: `AsyncInjector` (run is awaitable)
- **`graph.py`** - DependencyGraph
- Class: `DependencyGraph`
- Dependencies: `pyrsistent` (pmap, pset)
- **`exceptions.py`** - Exception system (ADR-007)
- Definitions: `Error`, `DependencyNotFoundError`, `DependencyCycleError`, `InvalidScopeError`
  -- **`compiler.py`** - ExecutionPlan (ADR-013)

**Continued**:

- Class: `ExecutionPlan`
- Dependencies: `computation.py`, `keys.py`, `lazy.py`, `registry.py`, `result/core.py`
- **`hooks.py`** - Hook system
- **`lazy.py`** - Lazy[T]
- **`types.py`** - shared types (TypeVars, Protocols)
- **OpenTelemetry plugin** - extension-only (di-effect-observability)

### 6.2 Dependency graph

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph CoreLayers["Core Layers"]
 direction TB
 subgraph Layer0["Layer 0"]
 direction TB
 result_core["result/ core.py"]
 end
 subgraph Layer1["Layer 1"]
 direction TB
 effect["effect.py"]
 end
 subgraph Layer2["Layer 2"]
 direction TB
 computation["computation.py"]
 end
 subgraph Layer3["Layer 3"]
 direction TB
 registry["registry.py"]
 scope["scope.py"]
 end
 subgraph Layer4["Layer 4"]
 direction TB
 injector["injector.py"]
 compiler["compiler.py"]
 end
 end
 subgraph Support["Support"]
 direction TB
 graph_mod["graph.py"]
 exceptions["exceptions.py"]
 end
 subgraph External["External"]
 direction TB
 compat_attrs["compat attrs"]
 pyrsistent["pyrsistent"]
 end
 result_core --> effect --> computation --> injector
 computation --> registry
 registry --> injector
 scope --> injector
 graph_mod --> injector
 exceptions --> injector
 effect --> compat_attrs
 result_core --> compat_attrs
 result_core --> pyrsistent
 graph_mod --> pyrsistent
 classDef layer1 fill:#fafafa,stroke:#424242,stroke-width:2px,color:#212121
 classDef layer2 fill:#f5f5f5,stroke:#616161,stroke-width:2px,color:#212121
 classDef layer3 fill:#eeeeee,stroke:#757575,stroke-width:2px,color:#212121
 class result_core,effect,computation layer1
 class registry,scope layer2
 class injector,compiler,graph_mod,exceptions layer3
 class compat_attrs,pyrsistent layer3
```

Note: Lazy dependencies are recorded as edges but are excluded from topological sort and cycle detection; graph exports do not annotate lazy edges.

### 6.3 External dependencies - pyproject.toml

**Core dependencies** (design baseline):

| Package                                       | Purpose                                           | ADR             |
| --------------------------------------------- | ------------------------------------------------- | --------------- |
| **attrs** (import via di_effect_compat.attrs) | frozen value object; faster than dataclasses      | ADR-001         |
| **pyrsistent**                                | immutable data structures (pmap, pset)            | ADR-001         |
| **graphlib** (networkx optional)              | graph algorithms (topological_sort, cycles)       | ADR-018         |
| **lazy-object-proxy**                         | lazy proxy (Lazy[T])                              | auto-accepted   |
| **wrapt**                                     | decorator signature preservation                  | auto-accepted   |
| **makefun**                                   | dynamic function creation (constructor injection) | ADR-006         |
| **cachetools**                                | global cache (TTLCache)                           | ADR-016         |
| **pluggy**                                    | hook system (event extension points)              | ADR-011/ADR-015 |

> **Note**: graphlib is the default for topological sort and deterministic cycle detection; networkx is optional for advanced diagnostics (full cycle enumeration). graphlib uses the stdlib import path (older versions depend on graphlib_backport) and is not wrapped by compat modules.

**Internal dependency example**:

```python
from di_effect_compat.cache import cache, cached_property # ADR-008

class SignatureCache:
    @cached_property
    def signature(self) -> str:
        return 'sig'

@cache
def normalize_name(name: str) -> str:
    return name.strip()
```

______________________________________________________________________

## 7. Extension Points

> **Section Goal**: Explain how to extend the framework via Protocols, Hooks, and decorators.

### 7.1 Protocol-based extension

Users can extend functionality by implementing Protocols:

```python
from typing import Any
from typing_extensions import Protocol
from di_effect_core.keys.core import DepKey
from di_effect_core.computation.core import Computation
from di_effect_core.compiler.core import ExecutionPlan

# Custom scope strategy
class ScopeStrategy(Protocol):
    def get_instance(self, dep_key: DepKey) -> Any:
        raise NotImplementedError('ScopeStrategy.get_instance must be implemented')

    def cache_instance(self, dep_key: DepKey, instance: Any) -> None:
        raise NotImplementedError('ScopeStrategy.cache_instance must be implemented')

# Custom compiler
class Compiler(Protocol):
    def compile(self, computation: Computation) -> ExecutionPlan:
        raise NotImplementedError('Compiler.compile must be implemented')

# Custom resolver
class Resolver(Protocol):
    def can_resolve(self, dep_key: DepKey) -> bool:
        raise NotImplementedError('Resolver.can_resolve must be implemented')

    def resolve(self, dep_key: DepKey) -> Any:
        raise NotImplementedError('Resolver.resolve must be implemented')
```

### 7.2 Hook extension - ADR-027

```python
# Reuse di_effect_core hook system
from typing import Any
from di_effect_core.events.envelope import EventEnvelope
from di_effect_core.hooks.core import hookimpl

class TracingPlugin:
    @hookimpl
    def on_event(self, event: EventEnvelope) -> Any:
        if event.name != 'di.resolve.error':
            return
        error_message = event.payload.get('error')
        if error_message:
            self.tracer.record_error(RuntimeError(str(error_message)))
```

### 7.3 Decorator extension

```python
from typing import Any
from di_effect_core.runtime.di import di
from di_effect_core.result.core import Result

def my_decorator(func: Any) -> Any:
    @di.injectable
    def wrapper(*args: Any, **kwargs: Any) -> Result[Exception, Any]:
        # Custom logic
        result = func(*args, **kwargs)
        return result
    return wrapper
```

______________________________________________________________________

## 8. Design Constraints

### 8.1 Must-follow constraints

1. **One-way dependencies**: Layer N can only depend on Layer N-1
1. **Immutability**: Result/Effect/Computation are immutable (di_effect_compat.attrs.frozen)
1. **Type safety**: 100% RUN-90
1. **No exception leakage**: framework errors inherit from Error

### 8.2 Performance constraints - ADR targets

| Metric               | Not compiled         | Compiled              | ADR           |
| -------------------- | -------------------- | --------------------- | ------------- |
| DI resolution        | Baseline             | BENCHMARK_SPEC target | ADR-013       |
| Compilation overhead | -                    | Low (one-time)        | ADR-013       |
| Memory growth        | < 5%                 | < 5%                  | ADR-001       |
| Startup time         | Lazy load, no impact | -                     | auto-accepted |

### 8.3 Compatibility constraints

1. **Python versions**: 3.6-3.13 (full support via compat modules, ADR-008)

- `graphlib` uses stdlib import path (older versions depend on graphlib_backport)
- `asyncio.to_thread` uses a local shim (not in compat modules)
- `@cached_property` -> `di_effect_compat.cache.cached_property`
- `contextvars` uses same module name (3.6 uses backport)

2. **asyncio**: compatible with 3.6-3.13 event loops (ADR-010)
1. **typing**: use typing_extensions for generic support
1. **Backward compatibility**: existing exceptions API preserved (ADR-007)

______________________________________________________________________

## Summary

This architecture fully implements the ADR decisions:

1. **Five-layer architecture** (ADR-002)

- Clear responsibility boundaries
- Composition semantics decoupled from runtime

2. **Three-tier concurrency** (ADR-012, ADR-010)

- Injector -> ThreadSafeInjector -> AsyncInjector
- Progressive complexity

3. **Advanced features** (ADR-013, ADR-016, ADR-008, ADR-007)

- Progressive compilation (speedup targets in `guides/perf/01_BENCHMARKS.md`)
- Optional global cache
- Framework errors inherit Error
- Unified compat module import path

4. **Performance optimization**

- pyrsistent (immutability + structural sharing)
- lightweight graph algorithms (Kahn + DFS)
- cachetools (TTL cache)
- compat.cache.cache (signature cache)

______________________________________________________________________

## Next Steps

Read [../02/01_CORE_TYPES_SPEC.md](../02/01_CORE_TYPES_SPEC.md) for full type definitions and monad laws.

- **Copyright**: (c) 2026 di-effect-core Project
- **License**: Apache 2.0
- **Maintenance**: Active Development
