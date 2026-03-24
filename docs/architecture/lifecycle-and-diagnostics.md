# Lifecycle, Compilation, and Diagnostics

- **Last Updated**: 2026-03-23
- **Status**: Active

Compilation optimization and caching, constructor injection, Lazy[T], lifecycle protocol, error diagnostics, and health checks.

---

## 04 Compilation Optimization and Caching

- **Document Series**: 04 Advanced Features (Part 1/2)
- **Previous**: [Testing and Acceptance Standards](implementation-reference.md#03-testing-and-acceptance-standards)
- **Next**: [Lifecycle and Diagnostics](#04-lifecycle-and-diagnostics)
- **Reading Time**: 20 minutes

---

## This Document Covers

- Section 1. Progressive compilation
- Section 2. Global cache

---

## Target Audience

Developers focused on performance optimization who want to understand compilation and caching
strategies.

---

## Prerequisites

- Read [Core Type System Specification](type-system.md)

- Understand DI injector basics

- **Version**: 6.7 Final (based on 35 ADRs, including extension contracts)

---

## Document Notes

This document covers **performance optimization features** in the DI + Effect framework. All
features are ADR-driven.

**ADRs covered**:

- ADR-013: Progressive Execution Plan Compilation
- ADR-016: Cross-Injector Global Cache Strategy

---

## Progressive compilation

> **Section Goal**: Reduce repeated dependency analysis overhead through progressive compilation and
> meet targets in `guides/perf/benchmarks.md`.

**ADR-013**: versioning + ExecutionPlan

### Motivation

```python
# Problem: run() repeats dependency analysis every time
from di_effect_core.injector.core import Injector
from di_effect_core.result.base import Result


def handler(user_id: int) -> Result[Exception, int]:
    return Result.success(user_id)


injector = Injector()

for i in range(1000):
    result = injector.run(handler, user_id=i)
    result.fold(lambda error: None, lambda value: None)
    # Each time: inspect.signature -> get_type_hints -> resolve
```

**Performance bottlenecks**:

- `inspect.signature` and `get_type_hints` dominate reflective overhead.
- High call counts amplify the cost; validate with `guides/perf/benchmarks.md`.

**Solution (ADR-013)**:

- Calls 1-2: normal execution (collect profiling data)
- Call 3+: use compiled ExecutionPlan (speedup targets in `guides/perf/benchmarks.md`)

### Execution flow

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph FirstCall["First call"]
 direction TB
 S1["Analyze deps"]
 S2["Record profiling"]
 S3["Normal execution"]
 S1 --> S2 --> S3
 end
 subgraph SecondCall["Second call"]
 direction TB
 C1["Check counter"]
 C2["Threshold reached"]
 C3["Generate Plan"]
 C1 --> C2 --> C3
 end
 subgraph CompiledPath["Compiled path"]
 direction TB
 F1["Validate version"]
 F2["Use compiled plan"]
 F3["Fast path (target)"]
 F1 --> F2 --> F3
 end
 FirstCall --> SecondCall --> CompiledPath
 classDef layer1 fill:#fafafa,stroke:#424242,stroke-width:2px,color:#212121
 classDef layer2 fill:#f5f5f5,stroke:#616161,stroke-width:2px,color:#212121
 classDef layer3 fill:#e8eaf6,stroke:#5c6bc0,stroke-width:2px,color:#212121
 class S1,S2,S3 layer1
 class C1,C2,C3 layer2
 class F1,F2,F3 layer3
```

### Progressive compilation implementation

```python
"""Progressive compilation (ADR-013)."""

from cachetools import LRUCache
import time

from di_effect_compat.attrs import frozen
from typing import Any, Optional, Tuple

from di_effect_core.computation.core import Computation
from di_effect_core.injector.core import Injector
from di_effect_core.keys.core import DepKey
from di_effect_core.registry.registration import Registration
from di_effect_core.result.base import Result
from di_effect_core.types import R, E, T


def _comp_key(
    computation: Computation,
    *,
    registry_token: int,
    graph_token: int,
    registry_version: int,
    graph_version: int,
) -> object:
    return (
        getattr(computation, "_fn", computation),
        registry_token,
        registry_version,
        graph_token,
        graph_version,
    )


@frozen(slots=True)
class ExecutionPlan:
    """Compiled execution plan."""

    computation: Computation
    dependencies: Tuple["PlanDependency", ...]
    precompiled: Tuple[Tuple[str, DepKey, Registration], ...]
    lazy: Tuple[Tuple[str, DepKey], ...]
    dynamic: Tuple[Tuple[str, Any], ...]
    registry_version: int
    graph_version: int

    def is_valid(self, registry_version: int, graph_version: int) -> bool:
        return (
            self.registry_version == registry_version
            and self.graph_version == graph_version
        )

    def run(self, injector: Injector, overrides: dict) -> Result:
        resolve_precompiled = injector._resolve_precompiled
        resolve_dependency = injector._resolve_dependency
        make_lazy = injector._make_lazy

        if overrides:
            resolved = {}
            for name, dep_key, reg in self.precompiled:
                if name in overrides:
                    continue
                resolved[name] = resolve_precompiled(dep_key, reg)
            for name, dep_key in self.lazy:
                if name in overrides:
                    continue
                resolved[name] = make_lazy(dep_key)
            for name, dep_type in self.dynamic:
                if name in overrides:
                    continue
                resolved[name] = resolve_dependency(dep_type)
            resolved.update(overrides)
            return self.computation.effect.run(resolved)

        resolved = {
            name: resolve_precompiled(dep_key, reg)
            for name, dep_key, reg in self.precompiled
        }
        if self.lazy:
            resolved.update({name: make_lazy(dep_key) for name, dep_key in self.lazy})
        if self.dynamic:
            resolved.update(
                {name: resolve_dependency(dep_type) for name, dep_type in self.dynamic}
            )
        return self.computation.effect.run(resolved)


@frozen(slots=True)
class PlanDependency:
    name: str
    dep_type: Any
    dep_key: Optional[DepKey]
    reg: Optional[Registration]
    is_lazy: bool = False


@frozen(slots=True)
class PlanCacheEntry:
    plan: ExecutionPlan
    compile_ms: float


class Injector:
    """Default injector with built-in progressive compilation."""

    def __init__(self) -> None:
        self._plan_cache = LRUCache(maxsize=self._config.compile_cache_size)

    def run(self, computation: Computation[R, E, T], **overrides) -> Result[E, T]:
        comp_key = _comp_key(
            computation,
            registry_token=id(self._registry),
            graph_token=id(self._graph),
            registry_version=self._registry.get_global_version(),
            graph_version=self._graph.get_version(),
        )
        self._call_counts[comp_key] = self._call_counts.get(comp_key, 0) + 1

        # Use compiled plan (if present and valid)
        entry = self._plan_cache.get(comp_key)
        if entry and entry.plan.is_valid(
            self._registry.get_global_version(), self._graph.get_version()
        ):
            return entry.plan.run(self, overrides)  # fast path

        # Normal execution
        result = self._interpret(computation, **overrides)

        # Threshold reached -> compile
        if self._call_counts[comp_key] >= self._config.compile_threshold:
            compile_start = time.perf_counter()
            plan = self._compile(computation)
            compile_ms = (time.perf_counter() - compile_start) * 1000
            self._plan_cache[comp_key] = PlanCacheEntry(
                plan=plan, compile_ms=compile_ms
            )

        return result
```

**Plan cache behavior**:

- LRU cache with `compile_cache_size` bound.
- Optional shared plan cache across Injectors (`share_plan_cache=True`) uses a process-local cache
  and requires consistent `compile_cache_size`.
- Plan cache stats (hits/misses/evictions) are exposed via `Injector.plan_cache_stats()` for
  diagnostics.
- Plan cache maintenance: `Injector.plan_cache_prune(strict=False)` removes invalid plans
  (alias/registration drift). Use `strict=True` to prune version-incompatible plans;
  `di-effect doctor plan --prune` exposes the same behavior.
- Plan cache policy: set `DIConfig.plan_cache_policy` to `valid` (default) or `compatible` to choose
  the default prune mode; `DIConfig.plan_cache_auto_prune=True` prunes on snapshot/diagnostics and
  emits `di.plan.prune`.
- Cache keys include registry/graph identity + versions to avoid reusing stale plans after registry
  or graph mutations.
- ExecutionPlan snapshots alias resolution + registration versions to detect incompatible plan
  reuse.
- ExecutionPlan exposes a deterministic `plan_id` fingerprint plus `to_dict()`/`to_json()` schema
  snapshots for diagnostics.
- ExecutionPlan pre-splits dependencies into `precompiled`, `lazy`, `dynamic` lists; hot path uses
  precomputed keys/registrations and avoids per-dependency branching. Overrides are skipped once per
  list.
- `Injector.run_plan(plan, strict=True)` validates plan compatibility and raises `ContractError`
  with version/mismatch details; `mismatch_samples` includes a small alias/registration sample for
  debugging. Pass `strict=False` only for controlled migrations or testing.

### Progressive compilation performance comparison

| Phase                    | Time per call              | Target                         |
| ------------------------ | -------------------------- | ------------------------------ |
| Not compiled (1-2 calls) | Baseline                   | Baseline                       |
| Compiled (3+ calls)      | Faster                     | See`guides/perf/benchmarks.md` |
| Overhead saved           | Depends on dependency size | -                              |

---

## Global cache

> **Section Goal**: Describe the optional cross-injector cache, reduce expensive external calls, and
> improve hot-path performance.

**ADR-016**: optional GlobalCache + TTL

**Notes**:

- ScopedCache remains managed by ScopeManager by default; GlobalCache is an optional overlay, not a
  replacement.
- Cache entries must include scope identifiers to avoid cross-scope pollution.

### Usage scenario

```python
# Scenario: expensive external call
import requests


class Weather(dict):
    pass


class WeatherService:
    def get_weather(self, city: str) -> Weather:
        # Slow and costly API call every time
        return requests.get(f"https://api.weather.com/{city}").json()


# Solution: GlobalCache (shared across injectors)
```

### Cache architecture

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 56.0, "padding": 12.0, "rankSpacing": 68.0}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph L1["Request layer"]
 direction TB
 R1["Request A"]
 R2["Request B"]
 R3["Request C"]
 end
 subgraph L2["Cache layer"]
 direction TB
 C1["TTLCache"]
 C2["maxsize=128"]
 C3["ttl=600s"]
 C1 --- C2 --- C3
 end
 subgraph L3["L3"]
 direction TB
 S1["WeatherAPI"]
 S2["DatabaseAPI"]
 S3["ThirdPartyAPI"]
 end
 R1 --> C1
 R2 --> C1
 R3 --> C1
 C1 -->|miss| S1
 C1 -->|miss| S2
 C1 -->|miss| S3
 classDef layer1 fill:#fafafa,stroke:#424242,stroke-width:2px,color:#212121
 classDef layer2 fill:#e8eaf6,stroke:#5c6bc0,stroke-width:2px,color:#212121
 classDef layer3 fill:#f5f5f5,stroke:#616161,stroke-width:2px,color:#212121
 class R1,R2,R3 layer1
 class C1,C2,C3 layer2
 class S1,S2,S3 layer3
```

### Global cache implementation

```python
"""GlobalCache (ADR-016)."""

from cachetools import TTLCache
from di_effect_compat.attrs import frozen
from typing import Any, Callable, Type

from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope
from di_effect_core.types import T


@frozen(slots=True)
class DIConfig:
    """DI configuration."""

    use_global_cache: bool = False
    cache_ttl: int = 3600
    cache_maxsize: int = 128


class CachingInjector(Injector):
    """Injector with GlobalCache support."""

    def __init__(self, config: DIConfig = None) -> None:
        super().__init__()
        self._config = config or DIConfig()
        if self._config.use_global_cache:
            self._global_cache = TTLCache(
                maxsize=self._config.cache_maxsize,
                ttl=self._config.cache_ttl,
            )
        else:
            self._global_cache = {}

    def register_cached(
        self,
        dep_type: Type[T],
        factory: Callable[[], T],
        cache_key: Callable[[Any], str] = None,
    ):
        """Register a cached dependency."""

        def cached_factory(*args: Any, **kwargs: Any) -> Any:
            key = cache_key(*args, **kwargs) if cache_key else f"{dep_type.__name__}"

            if key in self._global_cache:
                return self._global_cache[key]  # cache hit

            instance = factory(*args, **kwargs)
            self._global_cache[key] = instance
            return instance

        self.register(dep_type, cached_factory, Scope.TRANSIENT)
```

### Global cache performance comparison

| Scenario   | Time      | Savings             |
| ---------- | --------- | ------------------- |
| No cache   | Baseline  | -                   |
| Cache miss | Baseline  | 0%                  |
| Cache hit  | Near O(1) | Depends on I/O cost |

---

## Performance optimization summary

> **Section Goal**: Summarize compilation and caching optimizations.

**Note**: Performance targets and validation live in `guides/perf/benchmarks.md`. This section is
descriptive only.

### Optimization checklist

| Optimization            | ADR | Target                | Overhead |
| ----------------------- | --- | --------------------- | -------- |
| Signature cache         | B-1 | BENCHMARK_SPEC target | Memory   |
| Progressive compilation | 013 | BENCHMARK_SPEC target | Memory   |
| GlobalCache             | 016 | Depends on I/O        | Memory   |

### Performance checks

| Scenario                  | Time          | Target                |
| ------------------------- | ------------- | --------------------- |
| Base Injector             | Baseline      | Baseline              |
| + Signature cache         | Faster        | BENCHMARK_SPEC target |
| + Progressive compilation | Faster        | BENCHMARK_SPEC target |
| + GlobalCache             | Fast hit path | Depends on I/O        |
| AsyncInjector             | I/O benefit   | BENCHMARK_SPEC target |

### Recommended configuration

| Environment    | Config                        | Reason                   |
| -------------- | ----------------------------- | ------------------------ |
| Development    | `Injector()`                  | Simple and fast          |
| Testing        | `Injector()`                  | Deterministic            |
| Production     | `Injector(auto_compile=True)` | Best performance         |
| Multi-threaded | `ThreadSafeInjector()`        | Thread safety            |
| Async          | `AsyncInjector()`             | Concurrency optimization |

---

## Next Steps

Read [Lifecycle and Diagnostics](#04-lifecycle-and-diagnostics) for:

- Constructor injection

- Lazy[T] cycle handling

- Lifecycle protocols

- Error diagnostics enhancements

- **Copyright**: (c) 2026 di-effect Project

- **License**: Apache 2.0

- **Maintenance**: Active Development

---

## 04 This Document Covers

- Section 3. Constructor injection

- Section 4. Lazy[T] cycle handling

- Section 5. Lifecycle protocol

- Section 6. Enhanced diagnostics (errors, marker validation, plan cache)

- Sections 7-9. Completeness checks and health monitoring

---

## 04 Constructor injection

> **Section Goal**: Automatically resolve constructor dependencies via decorators and avoid manual
> registration.

**ADR-006**: @di.register class decorator

### Motivation

```python
## Manual registration example
from di_effect_core.injector.core import Injector


class Databasee:
    pass


class Cache:
    pass


injector = Injector()


## Problem: manual registration is verbose
class UserService:
    def __init__(self, db: Databasee, cache: Cache) -> None:
        self.db = db
        self.cache = cache


## Manual wiring
injector.register(
    UserService,
    lambda: UserService(
        db=injector.resolve(Databasee),
        cache=injector.resolve(Cache),
    ),
)
```

#### Automatic injection flow

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph L1["L1"]
 direction TB
 D1["@di.register"]
 D2["Analyze __init__"]
 D3["Extract type hints"]
 D1 --> D2 --> D3
 end
 subgraph L2["L2"]
 direction TB
 R1["Generate factory"]
 R2["Register injector"]
 R3["Return class"]
 R1 --> R2 --> R3
 end
 subgraph L3["L3"]
 direction TB
 S1["resolve(UserSvc)"]
 S2["Call factory"]
 S3["Inject deps"]
 S1 --> S2 --> S3
 end
 L1 --> L2 --> L3
 classDef layer1 fill:#fafafa,stroke:#424242,stroke-width:2px,color:#212121
 classDef layer2 fill:#f5f5f5,stroke:#616161,stroke-width:2px,color:#212121
 classDef layer3 fill:#e8eaf6,stroke:#5c6bc0,stroke-width:2px,color:#212121
 class D1,D2,D3 layer1
 class R1,R2,R3 layer2
 class S1,S2,S3 layer3
```

##### Diagram highlights

1. **Three-phase flow**: decorate analysis -> register factory -> resolve dependencies
1. **Automated injection**: analyze ****init**** signature and generate factory automatically
1. **Type extraction**: filter type hints for injectable dependencies
1. **Transparent return**: decorator returns the original class unchanged

**Constraints**:

- Signatures are analyzed and cached at registration time to avoid runtime reflection.
- Dependency inference ignores private/dunder params and `*args/**kwargs`.

**Key takeaway**: constructor dependencies are injected automatically.

#### Core implementation

```python
"""Constructor injection (ADR-006)."""

import inspect
from typing import Callable, Type, get_type_hints, Any

from di_effect_core.registry.scope import Scope
from di_effect_core.types import T


class Injector:
    def register(
        self,
        dep_type: Type[T] = None,
        factory: Callable[[], T] = None,
        *,
        scope: Scope = Scope.SINGLETON,
        override: bool = False,
    ):
        """Register dependency: supports class decorators and factory registration."""
        if dep_type is None:

            def decorator(cls: Type[T]) -> Type[T]:
                return self.register(cls, scope=scope, override=override)

            return decorator

        if factory is None:
            factory = self._build_ctor_factory(dep_type)

        self._registry.register(dep_type, factory, scope=scope, override=override)
        return dep_type

    def _build_ctor_factory(self, cls: Type[T]) -> Callable[[], T]:
        init_sig = inspect.signature(cls.__init__)
        hints = get_type_hints(cls.__init__)

        dep = {
            name: hints[name]
            for name, param in init_sig.parameters.items()
            if name not in ("self", "cls")
            and name in hints
            and hints[name] not in (int, str, float, bool)
        }

        def factory() -> Any:
            resolved_dependencies = {
                name: self.resolve(dep_type) for name, dep_type in dep.items()
            }
            return cls(**resolved_dependencies)

        return factory
```

#### Usage example

```python
## Automatic constructor injection
from di_effect_core.injector.core import Injector
from di_effect_core.runtime.di import di
from di_effect_core.markers.injection import Inject


class Databasee:
    pass


class Cache:
    pass


injector = Injector()
di = di.use(injector)


@di.register
class UserService:
    def __init__(self, db: Inject[Databasee], cache: Inject[Cache]) -> None:
        self.db = db
        self.cache = cache


## Use
user_service = injector.resolve(UserService)  # db and cache injected automatically
```

---

## 04 Lazy[T] cycle handling

> **Section Goal**: Use Lazy[T] proxies to break dependency cycles and keep the graph acyclic.

**B-3 decision**: Lazy[T] breaks cycles

### Problem

```python
## Circular dependency
from di_effect_core.injector.core import Injector
from di_effect_core.runtime.di import di
from di_effect_core.markers.injection import Inject

injector = Injector()
di = di.use(injector)


@di.register
class UserService:
    def __init__(
        self, order_service: Inject["OrderService"]
    ) -> None:  # depends on Order
        self.order_service = order_service


@di.register
class OrderService:
    def __init__(self, user_service: Inject[UserService]) -> None:  # depends on User
        self.user_service = user_service


## Resolution fails
injector.resolve(UserService)
## DependencyCycleError: UserService -> OrderService -> UserService
```

#### Lazy resolution flow

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Init["Initialization"]
 direction TB
 I1["UserSvc.__init__"]
 I2["Needs Lazy[Order]"]
 I3["Create Lazy proxy"]
 I1 --> I2 --> I3
 end
 subgraph Deferred["Deferred resolve"]
 direction TB
 D1["First .get()"]
 D2["Trigger resolver"]
 D3["Resolve OrderSvc"]
 D1 --> D2 --> D3
 end
 subgraph Outcome["Results"]
 direction TB
 R1["No cycles"]
 R2["On-demand loading"]
 R3["Transparent proxy"]
 end
 FirstCall --> SecondCall --> CompiledPath
 classDef layer1 fill:#fafafa,stroke:#424242,stroke-width:2px,color:#212121
 classDef layer2 fill:#f5f5f5,stroke:#616161,stroke-width:2px,color:#212121
 classDef layer3 fill:#e8eaf6,stroke:#5c6bc0,stroke-width:2px,color:#212121
 class I1,I2,I3 layer1
 class D1,D2,D3 layer2
 class R1,R2,R3 layer3
```

##### Diagram highlights (continued)

1. **Deferred resolution**: create Lazy proxy during init, resolve on first access.
1. **Cycle breaking**: UserService init does not trigger OrderService resolution.
1. **On-demand loading**: .get() or attribute access triggers resolver.
1. **Transparent proxy**: Lazy behaves like the real object.

**Key takeaway**: Lazy breaks cycles through deferred resolution.

#### Core implementation

```python
"""Lazy[T] - deferred dependency (B-3)."""

from typing import Callable, Generic, Optional, Type, TypeVar, Any
from lazy_object_proxy import Proxy

T = TypeVar("T")


class Lazy(Generic[T]):
    """Deferred dependency proxy."""

    def __init__(self, dep_type: Type[T], resolver: Callable[[], T]) -> None:
        self._dep_type = dep_type
        self._resolver = resolver
        self._instance: Optional[T] = None
        self._proxy: Optional[Proxy] = None

    def __getattr__(self, name: str) -> Any:
        """Transparent proxy."""
        if self._proxy is None:
            self._proxy = Proxy(self.get)
        return getattr(self._proxy, name)

    def get(self) -> T:
        """Explicitly get instance."""
        if self._instance is None:
            self._instance = self._resolver()
        return self._instance
```

#### Usage example

```python
## Break cycles
from typing import Any
from di_effect_core.injector.core import Injector
from di_effect_core.runtime.lazy import Lazy
from di_effect_core.markers.injection import Inject

injector = Injector()


class UserService:
    def __init__(self, order_service: Lazy[Inject["OrderService"]]) -> None:
        self.order_service = order_service

    def get_orders(self, user_id: int) -> Any:
        return self.order_service.get().find_by_user(user_id)


class OrderService:
    def __init__(self, user_service: Inject[UserService]) -> None:
        self.user_service = user_service


## Cycle detection
cycles = injector.dependency_graph.detect_cycles()
## Caller decides how to emit diagnostics; keep core side-effect free.
## Example: cycles == []
```

---

## 04 Lifecycle protocol

> **Section Goal**: Provide lifecycle hooks for initialization and cleanup to ensure safe resource
> management.

### B-5 decision\*\*: ****post_init**** and \*\***pre_destroy**

#### Lifecycle flow

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph L1["Creation"]
 direction TB
 C1["__init__"]
 C2["Inject deps"]
 C3["__post_init__"]
 C1 --> C2 --> C3
 end
 subgraph L2["Usage"]
 direction TB
 U1["Business logic"]
 U2["Databasee queries"]
 U3["API calls"]
 U1 --- U2 --- U3
 end
 subgraph L3["Destruction"]
 direction TB
 D1["__pre_destroy__"]
 D2["Close connections"]
 D3["Release resources"]
 D1 --> D2 --> D3
 end
 L1 --> L2 --> L3
 classDef layer1 fill:#fafafa,stroke:#424242,stroke-width:2px,color:#212121
 classDef layer2 fill:#f5f5f5,stroke:#616161,stroke-width:2px,color:#212121
 classDef layer3 fill:#e8eaf6,stroke:#5c6bc0,stroke-width:2px,color:#212121
 class C1,C2,C3 layer1
 class U1,U2,U3 layer2
 class D1,D2,D3 layer3
```

##### Diagram highlights (continued 3)

1. **Three phases**: create -> use -> destroy.
1. **Hook timing**: ****post_init**** after injection; ****pre_destroy**** before teardown.
1. **Resource management**: connect on create, release on destroy.
1. **Business isolation**: usage phase focuses on logic, lifecycle handled automatically.

**Key takeaway**: Lifecycle hooks manage resources reliably.

#### Protocol definition

```python
"""Lifecycle protocol (B-5)."""

from typing_extensions import Protocol


class Lifecycle(Protocol):
    """Lifecycle protocol.

    Methods:
    __post_init__: called after dependency injection (connect, preload, start tasks)
    __pre_destroy__: called before teardown (close connections, flush cache, stop tasks)
    """

    def __post_init__(self) -> None:
        """Post-init callback."""
        raise NotImplementedError("Lifecycle.__post_init__ must be implemented")

    def __pre_destroy__(self) -> None:
        """Pre-destroy cleanup callback."""
        raise NotImplementedError("Lifecycle.__pre_destroy__ must be implemented")
```

#### Core implementation

```python
"""Lifecycle protocol implementation (B-5)."""

from typing import Type, TypeVar, Any

from di_effect_core.exceptions.injection import InjectionError
from di_effect_core.exceptions.missing import DependencyNotFoundError
from di_effect_core.registry.scope import Scope

T = TypeVar("T")


class Injector:
    def resolve(self, dep_type: Type[T]) -> T:
        """Resolve + lifecycle."""
        reg = self._registry.get(dep_type)
        if reg is None:
            raise DependencyNotFoundError(f"Dependency not registered: {dep_type}")
        instance = reg.factory()

        if hasattr(instance, "__post_init__"):
            try:
                instance.__post_init__()
            except Exception as e:
                raise InjectionError(
                    f"__post_init__ failed for {dep_type.__name__}",
                    original_error=str(e),
                )

        return instance

    def shutdown(self) -> Any:
        """Shut down all SINGLETON dependencies."""
        for dep_type, reg in self._registry.items():
            if reg.scope == Scope.SINGLETON and reg.instance:
                if hasattr(reg.instance, "__pre_destroy__"):
                    reg.instance.__pre_destroy__()
```

#### Usage example

```python
from typing import Any
from di_effect_core.injector.core import Injector

injector = Injector()


class Connection:
    def __init__(self, connection_string: str) -> None:
        self.connection_string = connection_string
        self.closed = False

    def close(self) -> None:
        self.closed = True


def create_connection(connection_string: str) -> Connection:
    return Connection(connection_string)


class Databasee:
    """Databasee connection with lifecycle hooks."""

    def __init__(self, connection_string: str) -> None:
        self.connection_string = connection_string
        self.conn = None

    def __post_init__(self) -> Any:
        """Establish connection."""
        self.conn = create_connection(self.connection_string)

    def __pre_destroy__(self) -> Any:
        """Close connection."""
        if self.conn:
            self.conn.close()


## Lifecycle hooks are called automatically

db = injector.resolve(Databasee)  # triggers __post_init__
injector.shutdown()  # triggers __pre_destroy__
```

---

## 04 Enhanced error diagnostics

> **Section Goal**: Provide intelligent diagnostics including spell checks, dependency path tracing,
> and fix suggestions.

**B-6 decision**: spelling + full path + fix guidance

Diagnostics in v0.3.x are structured and composable:

- `DiagnosticsReport` carries a code/message/payload alongside errors and validation.
- `Injector.diagnostics()` emits a snapshot of graph, plan cache, config, and unresolved edges.
- `Injector.plan_cache_snapshot()` captures plan compatibility details for `doctor plan`.

### Diagnostics flow

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph E1["E1"]
 direction TB
 D1["Resolve failure"]
 D2["Record dep path"]
 D3["Capture exception"]
 D1 --> D2 --> D3
 end
 subgraph E2["E2"]
 direction TB
 A1["Spell check"]
 A2["Similarity match"]
 A3["Generate tips"]
 A1 --> A2 --> A3
 end
 subgraph E3["Error report"]
 direction TB
 R1["Full path"]
 R2["Fix suggestions"]
 R3["Registry snapshot"]
 R1 --> R2 --> R3
 end
 E1 --> E2 --> E3
 classDef layer1 fill:#fff8e1,stroke:#ffa000,stroke-width:2px,color:#212121
 classDef layer2 fill:#f5f5f5,stroke:#616161,stroke-width:2px,color:#212121
 classDef layer3 fill:#e8eaf6,stroke:#5c6bc0,stroke-width:2px,color:#212121
 class D1,D2,D3 layer1
 class A1,A2,A3 layer2
 class R1,R2,R3 layer3
```

#### Diagram highlights (continued 4)

1. **Three-phase diagnostics**: detect -> analyze -> report.
1. **Path tracing**: record full dependency path for quick root cause.
1. **Smart suggestions**: spell + similarity recommendations reduce debug time.
1. **Registry snapshot**: show all registered types for troubleshooting.

**Key takeaway**: Intelligent diagnostics speed up root cause analysis.

#### Error message example

```python
## Example error
from di_effect_core.exceptions.missing import DependencyNotFoundError
from di_effect_core.injector.core import Injector


class Database:
    pass


injector = Injector()

try:
    injector.resolve(Database)  # typo
except DependencyNotFoundError as e:
    error = e  # caller decides how to format/emit
```

**Output**:

```text
Cannot resolve dependency: Database

Dependency path: UserService -> OrderService -> Database

Did you mean one of these?
 Databasee
 DataCache

Registered types (5):
- Databasee
- Cache
- DataCache
- UserService
- OrderService

Fix suggestions:
 1. Register Databasee (if the type name is intentional):
 injector.register(Databasee, lambda: Databasee("postgres://"))

 2. Or fix typo -> Databasee
```

#### Diagnostic features

| Feature             | Description                           | Example                                                          |
| ------------------- | ------------------------------------- | ---------------------------------------------------------------- |
| Spell check         | similarity matching                   | `Database` -> `Databasee`                                        |
| Dependency path     | full call chain                       | `A -> B -> C`                                                    |
| Fix suggestions     | registration snippet                  | `injector.register(Databasee, lambda: Databasee("postgres://"))` |
| Cycle detection     | Mermaid diagram                       | visualize cycles                                                 |
| DiagnosticsReport   | structured payload attached to errors | `error.diagnostics.to_dict()`                                    |
| Plan cache snapshot | plan compatibility + cache stats      | `injector.plan_cache_snapshot()`                                 |

#### DiagnosticsReport payloads

`DiagnosticsReport` turns diagnostics into a first-class data object.

```python
from di_effect_core.diagnostics.core import DiagnosticsReport
from di_effect_core.exceptions.contract import ContractError

report = DiagnosticsReport(
    code="DI-COMP-DEP", message="Marker coverage", payload={"coverage": 0.75}
)
raise ContractError("Marker validation failed", diagnostics=report)
```

#### Injector diagnostics and plan cache snapshots

```python
from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.core import Injector

injector = Injector(
    config=DIConfig(diagnostics_level="debug", plan_cache_auto_prune=True)
)
diagnostics = injector.diagnostics()
plan_snapshot = injector.plan_cache_snapshot()
```

- `diagnostics` includes graph stats, config, plan cache stats, unresolved edges.
- `plan_cache_snapshot()` includes plan compatibility and auto-prune results.
- `di-effect doctor plan --check` fails on incompatible plans; `--prune` applies the policy.

---

## 04 Completeness checks

> **Section Goal**: Confirm all advanced features are implemented and tested.

### Feature checklist

| Feature                 | ADR | Status |
| ----------------------- | --- | ------ |
| Progressive compilation | 013 | Done   |
| GlobalCache             | 016 | Done   |
| Constructor injection   | 006 | Done   |
| Lazy[T]                 | B-3 | Done   |
| Lifecycle               | B-5 | Done   |

#### Test coverage

| Module                 | Tests                                         |
| ---------------------- | --------------------------------------------- |
| `test_compilation.py`  | compilation correctness, version invalidation |
| `test_global_cache.py` | TTL, maxsize, hit rate                        |
| `test_constructor.py`  | decorator, signature preservation             |
| `test_lazy.py`         | cycles, transparent proxy                     |
| `test_lifecycle.py`    | hook calls, exception handling                |

---

## 04 Health checks - Runtime tiers

> **Section Goal**: Provide production health monitoring for DI injectors, supporting K8s probes and
> Prometheus metrics (optional observability extra).

**Implementation phase**: Phase 4 (production readiness)

### Health state transitions

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph S1["Healthy"]
 direction TB
 H1["HEALTHY"]
 H2["All deps available"]
 end
 subgraph S2["Degraded"]
 direction TB
 D1["DEGRADED"]
 D2["Optional dep fail"]
 end
 subgraph S3["Unhealthy"]
 direction TB
 U1["UNHEALTHY"]
 U2["Critical dep fail"]
 end
 S1 -->|optional failure| S2
 S2 -->|critical failure| S3
 S2 -->|recovery| S1
 S3 -->|recovery| S1
 classDef layer1 fill:#e8f5e9,stroke:#4caf50,stroke-width:2px,color:#212121
 classDef layer2 fill:#fff8e1,stroke:#ffa000,stroke-width:2px,color:#212121
 classDef layer3 fill:#ffebee,stroke:#f44336,stroke-width:2px,color:#212121
 class H1,H2 layer1
 class D1,D2 layer2
 class U1,U2 layer3
```

#### Diagram highlights (continued 5)

1. **Three-state model**: HEALTHY -> DEGRADED -> UNHEALTHY.
1. **Progressive degradation**: optional failure -> degraded, critical failure -> unhealthy.
1. **Recoverability**: both degraded and unhealthy can return to healthy.
1. **Color semantics**: green healthy, yellow warning, red failure.

**Key takeaway**: staged health states support graceful degradation.

#### Core implementation

```python
"""Health checks (runtime tiers)."""

from typing import Any, Dict


class HealthCheck:
    """DI injector health check."""

    def check(self) -> Dict[str, Any]:
        """Run health check."""
        checks = {}
        critical_failed = False
        optional_failed = False

        for dep_type in self.injector._registry.all_types():
            result = self._check_dependency(dep_type)
            checks[dep_type.__name__] = result

            if result["status"] != "pass":
                if dep_type in self._critical_dependencies:
                    critical_failed = True
                elif dep_type in self._optional_dependencies:
                    optional_failed = True

        status = self._determine_status(critical_failed, optional_failed)
        return {"status": status, "checks": checks}
```

#### K8s integration

| Probe     | Path            | Purpose               | Failure action            |
| --------- | --------------- | --------------------- | ------------------------- |
| Liveness  | `/health/live`  | process liveness      | restart pod               |
| Readiness | `/health/ready` | readiness for traffic | remove from load balancer |

---

## 04 Lifecycle and Diagnostics

- **Document Series**: 04 Advanced Features (Part 2/2)
- **Previous**: [Compilation Optimization and Caching](#04-compilation-optimization-and-caching)
- **Next**: [Implementation Guide](implementation-roadmap.md)
- **Reading Time**: 25 minutes

### Section Index

This document is split into focused sections:

- This Document Covers
- Target Audience
- Prerequisites
- Constructor injection
- Lazy[T] cycle handling (see section below)
- Lifecycle protocol
- Enhanced error diagnostics (see section below)
- Completeness checks
- Health checks - Runtime tiers
- Next Steps

For cross-links and navigation, use the section index above.
