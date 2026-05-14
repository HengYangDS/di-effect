---
Status: stable
Date: 2026-05-14
---

# Module Dependencies and Extensions

- **Status**: Active
- **Last Updated**: 2026-05-14
- **Reference map**: [Architecture Layers and Concurrency](../architecture-layers.md)
- **Back**: [Architecture Layers and Concurrency](../architecture-layers.md)

## Module Dependencies and Extensions

- **Document Series**: 01 Architecture (Part 2/2)
- **Previous**: [Architecture Overview](architecture-overview.md#architecture-overview)
- **Next**: [Core Type System Specification](../type-system.md)
- **Reading Time**: 20 minutes

### This Document Covers

- [Module Dependencies](#module-dependencies)
- [Extension Points](#extension-points)
- [Design Constraints](#design-constraints)

### Target Audience

Developers who need to understand the internal module layout and extension mechanisms.

### Prerequisites

- Read [Architecture Overview](architecture-overview.md#architecture-overview)
- Understand the five-layer architecture and concurrency model

### Module Dependencies

> **Section Goal**: Show internal module structure and external dependencies.

#### Internal module structure

**[`packages/di-effect-core/src/di_effect_core/`][ref-5]** modules:

- **`__init__.py`** - declaration-only package root; it exports no public API.
- Import concrete symbols from explicit submodules. Do not add package-root facades or
  caller-preservation aliases.
- TypeVars are imported from
  [`di_effect_core.types`](../../../packages/di-effect-core/src/di_effect_core/types.py)
  ([ADR-009](../../adr/accepted/adr-009-type-variable-management.md))
- [`types.py`](../../../packages/di-effect-core/src/di_effect_core/types.py) - core TypeVar registry
  ([ADR-009](../../adr/accepted/adr-009-type-variable-management.md))
- **[`typing/`](../../../packages/di-effect-core/src/di_effect_core/typing/)** - typing helpers (see
  [`typing/type_hints.py`][ref-2])
- **[`result/`](../../../packages/di-effect-core/src/di_effect_core/result/)** - Layer 0: Result\[E,
  T\]
- Modules: `base.py`, `safe.py`, `logging.py`, `combinators.py`, `outcomes.py`, `inspectors.py`,
  `predicates.py`
- Dependencies: [`di_effect_compat`](../../../packages/di-effect-compat/src/di_effect_compat/)
  (python portability modules), `pyrsistent`

**Continued**:

- **[`runtime/`](../../../packages/di-effect-core/src/di_effect_core/runtime/)** - Layer 1:
  Effect[R, E, T]
- Modules: `effect.py`, `di.py`, `lazy.py`, `wrapping.py`
- **[`computation/`](../../../packages/di-effect-core/src/di_effect_core/computation/)** - Layer 2:
  Computation[R, E, T]
- Module: `core.py`
- **[`registry/`](../../../packages/di-effect-core/src/di_effect_core/registry/)** - Layer 3:
  Registry metadata
- Modules: `core.py`, `builder.py`, `registration.py`, `scope.py`
- **[`scope/`](../../../packages/di-effect-core/src/di_effect_core/scope/)** - Layer 3: Scope
  lifecycle + context
- Modules: `manager.py`, `context.py`, `builder.py`, `sync_ops.py`, `async_ops.py`, `asyncio.py`
- Subpackage: `runtime/`

**Continued**:

- **[`injector/`](../../../packages/di-effect-core/src/di_effect_core/injector/)** - Layer 4:
  Injector
- Modules: `config.py`, `global_cache.py`, `metrics.py`, `protocols.py`, `resolution.py`,
  `resolution_metrics.py`, `scopes.py`
- Subpackages: [`plan_cache/`][ref-3],
  [`plan_ops/`](../../../packages/di-effect-core/src/di_effect_core/injector/plan_ops/),
  [`resolve_ops/`][ref-4], `services/`, `variants/`
- **[`graph/`](../../../packages/di-effect-core/src/di_effect_core/graph/)** - DependencyGraph
- Modules: `core.py`, `edge.py`, `lineage.py`, `stats.py`
- Subpackage: `kernel/`
- **[`exceptions/`](../../../packages/di-effect-core/src/di_effect_core/exceptions/)** - Exception
  system ([ADR-007](../../adr/accepted/adr-007-exceptions-implementation.md))
- Subpackages: `foundation/`, `resolution/`, `runtime/`, `configuration/`
- **[`compiler/`](../../../packages/di-effect-core/src/di_effect_core/compiler/)** - ExecutionPlan
  and spec plan ([ADR-013](../../adr/accepted/adr-013-progressive-compilation.md))
- Modules: `core.py`, `spec_plan.py`

**Support modules**:

- **[`hooks/`](../../../packages/di-effect-core/src/di_effect_core/hooks/)**,
  **[`keys/`](../../../packages/di-effect-core/src/di_effect_core/keys/)**,
  **[`policy/`](../../../packages/di-effect-core/src/di_effect_core/policy/)**,
  **[`config/`](../../../packages/di-effect-core/src/di_effect_core/config/)**,
  **[`diagnostics/`][ref-13]**,
  **[`serde/`](../../../packages/di-effect-core/src/di_effect_core/serde/)**,
  **[`optional/`](../../../packages/di-effect-core/src/di_effect_core/optional/)**,
  **[`concurrency/`][ref-14]**, **[`collections/`][ref-15]**,
  **[`markers/`](../../../packages/di-effect-core/src/di_effect_core/markers/)**,
  **[`normalize/`](../../../packages/di-effect-core/src/di_effect_core/normalize/)**,
  **[`events/`](../../../packages/di-effect-core/src/di_effect_core/events/)**
- **OpenTelemetry plugin** - extension-only
  `packages/di-effect-observability/src/di_effect_observability/plugins` `opentelemetry.py`
  ([source][ref-12])

#### Dependency graph

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 72.0, "padding": 14.0, "rankSpacing": 88.0}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph CoreLayers["Core Layers"]
 direction TB
 subgraph Layer0["Layer 0"]
 direction TB
 result_base["result/base.py"]
 end
 subgraph Layer1["Layer 1"]
 direction TB
 effect_runtime["runtime/effect.py"]
 end
 subgraph Layer2["Layer 2"]
 direction TB
 computation_core["comp/core.py"]
 end
 subgraph Layer3["Layer 3"]
 direction TB
 registry_core["registry/core.py"]
 scope_manager["scope/manager.py"]
 end
 subgraph Layer4["Layer 4"]
 direction TB
 injector_core["injector/variants/core.py"]
 compiler_core["compiler/core.py"]
 end
 end
 subgraph Support["Support"]
 direction TB
 graph_core["graph/core.py"]
 exceptions_base["exceptions/base.py"]
 end
 subgraph External["External"]
 direction TB
 compat_attrs["di_effect_compat"]
 pyrsistent["pyrsistent"]
 end
 result_base --> effect_runtime --> computation_core --> injector_core
 computation_core --> registry_core
 registry_core --> injector_core
 scope_manager --> injector_core
 graph_core --> injector_core
 exceptions_base --> injector_core
 effect_runtime --> compat_attrs
 result_base --> compat_attrs
 result_base --> pyrsistent
 graph_core --> pyrsistent
 classDef layer1 fill:#fafafa,stroke:#424242,stroke-width:2px,color:#212121
 classDef layer2 fill:#f5f5f5,stroke:#616161,stroke-width:2px,color:#212121
 classDef layer3 fill:#eeeeee,stroke:#757575,stroke-width:2px,color:#212121
 class result_base,effect_runtime,computation_core layer1
 class registry_core,scope_manager layer2
 class injector_core,compiler_core,graph_core,exceptions_base layer3
 class compat_attrs,pyrsistent layer3
```

Note: Lazy dependencies are recorded as edges but are excluded from topological sort and cycle
detection; graph exports do not annotate lazy edges.

#### External dependencies - [`pyproject.toml`](../../../pyproject.toml)

**Core dependencies** (design baseline):

| Package                                                                                                                             | Purpose                                           | ADR                                                                                                                    |
| ----------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------- |
| **attrs** (import via [`di_effect_compat.runtime.attrs`](../../../packages/di-effect-compat/src/di_effect_compat/runtime/attrs.py)) | frozen value object; faster than dataclasses      | [ADR-001](../../adr/accepted/adr-001-immutability.md)                                                                  |
| **pyrsistent**                                                                                                                      | immutable data structures (map_backend, pset)     | [ADR-001](../../adr/accepted/adr-001-immutability.md)                                                                  |
| **graphlib** (networkx optional)                                                                                                    | graph algorithms (topological_sort, cycles)       | [ADR-018](../../adr/accepted/adr-018-graph-persistence.md)                                                             |
| **lazy-object-proxy**                                                                                                               | lazy proxy (Lazy[T])                              | auto-accepted                                                                                                          |
| **wrapt**                                                                                                                           | decorator signature preservation                  | auto-accepted                                                                                                          |
| **makefun**                                                                                                                         | dynamic function creation (constructor injection) | [ADR-006](../../adr/accepted/adr-006-constructor-injection.md)                                                         |
| **cachetools**                                                                                                                      | global cache (TTLCache)                           | [ADR-016](../../adr/accepted/adr-016-global-cache.md)                                                                  |
| **pluggy**                                                                                                                          | hook system (event extension points)              | [ADR-011](../../adr/accepted/adr-011-observability-strategy.md)/[ADR-015](../../adr/accepted/adr-015-opentelemetry.md) |

> **Note**: graphlib is the default for topological sort and deterministic cycle detection; networkx
> is optional for advanced diagnostics (full cycle enumeration). graphlib uses the stdlib import
> path (older versions depend on graphlib_backport) and is not wrapped by python portability
> modules.

**Internal dependency example**:

```python
from di_effect_compat.runtime.cache import cache, cached_property  # ADR-008


class SignatureCache:
    @cached_property
    def signature(self) -> str:
        return "sig"


@cache
def normalize_name(name: str) -> str:
    return name.strip()
```

### Extension Points

> **Section Goal**: Explain how to extend the framework via Protocols, Hooks, and decorators.

#### Protocol-based extension

Users can extend functionality by implementing Protocols:

```python
from typing import Any
from typing_extensions import Protocol
from di_effect_core.keys.core import DepKey
from di_effect_core.computation.core import Computation
from di_effect_core.compiler.core import ExecutionPlan


## Custom scope strategy
class ScopeStrategy(Protocol):
    def get_instance(self, dep_key: DepKey) -> Any:
        raise NotImplementedError("ScopeStrategy.get_instance must be implemented")

    def cache_instance(self, dep_key: DepKey, instance: Any) -> None:
        raise NotImplementedError("ScopeStrategy.cache_instance must be implemented")


## Custom compiler
class Compiler(Protocol):
    def compile(self, computation: Computation) -> ExecutionPlan:
        raise NotImplementedError("Compiler.compile must be implemented")


## Custom resolver
class Resolver(Protocol):
    def can_resolve(self, dep_key: DepKey) -> bool:
        raise NotImplementedError("Resolver.can_resolve must be implemented")

    def resolve(self, dep_key: DepKey) -> Any:
        raise NotImplementedError("Resolver.resolve must be implemented")
```

#### Hook extension - ADR-027

```python
## Reuse di_effect_core hook system
from typing import Any
from di_effect_core.events.envelope import EventEnvelope
from di_effect_core.hooks.core import hookimpl


class TracingPlugin:
    @hookimpl
    def on_event(self, event: EventEnvelope) -> Any:
        if event.name != "di.resolve.error":
            return
        error_message = event.payload.get("error")
        if error_message:
            self.tracer.record_error(RuntimeError(str(error_message)))
```

#### Decorator extension

```python
from typing import Any
from di_effect_core.runtime.di import di
from di_effect_core.result.base import Result


def my_decorator(func: Any) -> Any:
    @di.injectable
    def wrapper(*args: Any, **kwargs: Any) -> Result[Exception, Any]:
        # Custom logic
        result = func(*args, **kwargs)
        return result

    return wrapper
```

### Design Constraints

#### Must-follow constraints

1. **Directional dependencies**: runtime layers depend downward; support modules keep explicit
   boundaries and must not introduce facade cycles
1. **Immutability**: Result/Effect/Computation are immutable
   ([`di_effect_compat.runtime.attrs.frozen`][ref-6])
1. **Type safety**: 100% [RUN-90](../../guides/reference/runbook-registry.md#code-quality-local)
1. **No exception leakage**: framework errors inherit from [`Error`][ref-7]

#### Performance constraints - ADR targets

| Metric               | Not compiled         | Compiled              | ADR                                                              |
| -------------------- | -------------------- | --------------------- | ---------------------------------------------------------------- |
| DI resolution        | Baseline             | BENCHMARK_SPEC target | [ADR-013](../../adr/accepted/adr-013-progressive-compilation.md) |
| Compilation overhead | -                    | Low (one-time)        | [ADR-013](../../adr/accepted/adr-013-progressive-compilation.md) |
| Memory growth        | < 5%                 | < 5%                  | [ADR-001](../../adr/accepted/adr-001-immutability.md)            |
| Startup time         | Lazy load, no impact | -                     | auto-accepted                                                    |

#### Compatibility constraints

1. **Python versions**: 3.6-3.13 (full support via python portability modules,
   [ADR-008](../../adr/accepted/adr-008-backports-integration.md))

- `graphlib` uses stdlib import path (older versions depend on graphlib_backport)
- [`run_sync_callable`][ref-8] uses a repo-owned core helper (not a compat shim surface)
- `@cached_property` -> [`di_effect_compat.runtime.cache.cached_property`][ref-9]
- `contextvars` uses same module name (3.6 uses backport)

1. **asyncio**: compatible with 3.6-3.13 event loops
   ([ADR-010](../../adr/accepted/adr-010-async-processing.md))
1. **typing**: use typing_extensions for generic support
1. **Exception boundary**: canonical exception modules are imported directly; do not add
   package-root facade aliases ([ADR-007](../../adr/accepted/adr-007-exceptions-implementation.md))

### Summary

This architecture summarizes accepted ADR decisions and current implementation boundaries:

1. **Five-layer architecture** ([ADR-002](../../adr/accepted/adr-002-effect-five-layer.md))

- Clear responsibility boundaries
- Composition semantics decoupled from runtime

1. **Three-tier concurrency** ([ADR-012](../../adr/accepted/adr-012-thread-safety.md),
   [ADR-010](../../adr/accepted/adr-010-async-processing.md))

- Injector -> ThreadSafeInjector -> AsyncInjector
- Progressive complexity

1. **Advanced features** ([ADR-013](../../adr/accepted/adr-013-progressive-compilation.md),
   [ADR-016](../../adr/accepted/adr-016-global-cache.md),
   [ADR-008](../../adr/accepted/adr-008-backports-integration.md),
   [ADR-007](../../adr/accepted/adr-007-exceptions-implementation.md))

- Progressive compilation (speedup targets in [Benchmark Guide](../../guides/perf/benchmarks.md))
- Optional global cache
- Framework errors inherit [`Error`][ref-10]
- Explicit `di_effect_compat` module import path

1. **Performance optimization**

- pyrsistent (immutability + structural sharing)
- lightweight graph algorithms (Kahn + DFS)
- cachetools (TTL cache)
- [`compat.cache.cache`][ref-11] (signature cache)

### Next Steps

Read [Core Type System Specification](../type-system.md) for full type definitions and monad laws.

- **Copyright**: (c) 2026 di-effect Project
- **License**: Apache 2.0
- **Maintenance**: Active Development

[ref-10]: ../../../packages/di-effect-core/src/di_effect_core/exceptions/foundation/base.py
[ref-11]: ../../../packages/di-effect-compat/src/di_effect_compat/runtime/cache.py
[ref-12]: ../../../packages/di-effect-observability/src/di_effect_observability/plugins/opentelemetry.py
[ref-13]: ../../../packages/di-effect-core/src/di_effect_core/diagnostics/
[ref-14]: ../../../packages/di-effect-core/src/di_effect_core/concurrency/
[ref-15]: ../../../packages/di-effect-core/src/di_effect_core/collections/
[ref-2]: ../../../packages/di-effect-core/src/di_effect_core/typing/type_hints.py
[ref-3]: ../../../packages/di-effect-core/src/di_effect_core/injector/plan_cache/
[ref-4]: ../../../packages/di-effect-core/src/di_effect_core/injector/resolve_ops/
[ref-5]: ../../../packages/di-effect-core/src/di_effect_core
[ref-6]: ../../../packages/di-effect-compat/src/di_effect_compat/runtime/attrs.py
[ref-7]: ../../../packages/di-effect-core/src/di_effect_core/exceptions/foundation/base.py
[ref-8]: ../../../packages/di-effect-core/src/di_effect_core/concurrency/asyncio.py
[ref-9]: ../../../packages/di-effect-compat/src/di_effect_compat/runtime/cache.py
