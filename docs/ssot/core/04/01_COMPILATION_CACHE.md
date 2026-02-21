# 04.01 - Compilation Optimization and Caching

- **Document Series**: 04 Advanced Features (Part 1/2)
- **Previous**: [../03/05_TESTING.md](../03/05_TESTING.md)
- **Next**: [../04/02_LIFECYCLE_DIAGNOSTICS.md](../04/02_LIFECYCLE_DIAGNOSTICS.md)
- **Reading Time**: 20 minutes
- **Status**: Complete
- **Last Updated**: 2026-02-12
- **Reference map**: [../../guides/data-platform/00_INTRO/02_OVERVIEW.md](../../guides/data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

______________________________________________________________________

## This Document Covers

- Section 1. Progressive compilation
- Section 2. Global cache

______________________________________________________________________

## Target Audience

Developers focused on performance optimization who want to understand compilation and caching strategies.

______________________________________________________________________

## Prerequisites

- Read [../02/01_CORE_TYPES_SPEC.md](../02/01_CORE_TYPES_SPEC.md)

- Understand DI injector basics

- **Version**: 6.7 Final (based on 35 ADRs, including extension contracts)

______________________________________________________________________

## Document Notes

This document covers **performance optimization features** in the DI + Effect framework. All features are ADR-driven.

**ADRs covered**:

- ADR-013: Progressive Execution Plan Compilation
- ADR-016: Cross-Injector Global Cache Strategy

______________________________________________________________________

## 1. Progressive compilation

> **Section Goal**: Reduce repeated dependency analysis overhead through progressive compilation and meet targets in `guides/perf/01_BENCHMARKS.md`.

**ADR-013**: versioning + ExecutionPlan

### 1.1 Motivation

```python
# Problem: run() repeats dependency analysis every time
from di_effect_core.injector.core import Injector
from di_effect_core.result.core import Result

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
- High call counts amplify the cost; validate with `guides/perf/01_BENCHMARKS.md`.

**Solution (ADR-013)**:

- Calls 1-2: normal execution (collect profiling data)
- Call 3+: use compiled ExecutionPlan (speedup targets in `guides/perf/01_BENCHMARKS.md`)

### 1.2 Execution flow

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph P1["First call"]
 direction TB
 S1["Analyze deps"]
 S2["Record profiling"]
 S3["Normal execution"]
 S1 --> S2 --> S3
 end
 subgraph P2["Second call"]
 direction TB
 C1["Check counter"]
 C2["Threshold reached"]
 C3["Generate Plan"]
 C1 --> C2 --> C3
 end
 subgraph P3["P3"]
 direction TB
 F1["Validate version"]
 F2["Use compiled plan"]
 F3["Fast path (target)"]
 F1 --> F2 --> F3
 end
 P1 --> P2 --> P3
 classDef layer1 fill:#fafafa,stroke:#424242,stroke-width:2px,color:#212121
 classDef layer2 fill:#f5f5f5,stroke:#616161,stroke-width:2px,color:#212121
 classDef layer3 fill:#e8eaf6,stroke:#5c6bc0,stroke-width:2px,color:#212121
 class S1,S2,S3 layer1
 class C1,C2,C3 layer2
 class F1,F2,F3 layer3
```

### 1.3 Core implementation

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
from di_effect_core.result.core import Result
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
        getattr(computation, '_fn', computation),
        registry_token,
        registry_version,
        graph_token,
        graph_version,
    )

@frozen(slots=True)
class ExecutionPlan:
    """Compiled execution plan."""
    computation: Computation
    dependencies: Tuple['PlanDependency', ...]
    precompiled: Tuple[Tuple[str, DepKey, Registration], ...]
    lazy: Tuple[Tuple[str, DepKey], ...]
    dynamic: Tuple[Tuple[str, Any], ...]
    registry_version: int
    graph_version: int

    def is_valid(self, registry_version: int, graph_version: int) -> bool:
        return self.registry_version == registry_version and self.graph_version == graph_version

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
            resolved.update({name: resolve_dependency(dep_type) for name, dep_type in self.dynamic})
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
        if entry and entry.plan.is_valid(self._registry.get_global_version(), self._graph.get_version()):
            return entry.plan.run(self, overrides)  # fast path

        # Normal execution
        result = self._interpret(computation, **overrides)

        # Threshold reached -> compile
        if self._call_counts[comp_key] >= self._config.compile_threshold:
            compile_start = time.perf_counter()
            plan = self._compile(computation)
            compile_ms = (time.perf_counter() - compile_start) * 1000
            self._plan_cache[comp_key] = PlanCacheEntry(plan=plan, compile_ms=compile_ms)

        return result
```

**Plan cache behavior**:

- LRU cache with `compile_cache_size` bound.
- Optional shared plan cache across Injectors (`share_plan_cache=True`) uses a process-local cache and requires consistent `compile_cache_size`.
- Plan cache stats (hits/misses/evictions) are exposed via `Injector.plan_cache_stats()` for diagnostics.
- Plan cache maintenance: `Injector.plan_cache_prune(strict=False)` removes invalid plans (alias/registration drift). Use `strict=True` to prune version-incompatible plans; `di-effect doctor plan --prune` exposes the same behavior.
- Plan cache policy: set `DIConfig.plan_cache_policy` to `valid` (default) or `compatible` to choose the default prune mode; `DIConfig.plan_cache_auto_prune=True` prunes on snapshot/diagnostics and emits `di.plan.prune`.
- Cache keys include registry/graph identity + versions to avoid reusing stale plans after registry or graph mutations.
- ExecutionPlan snapshots alias resolution + registration versions to detect incompatible plan reuse.
- ExecutionPlan exposes a deterministic `plan_id` fingerprint plus `to_dict()`/`to_json()` schema snapshots for diagnostics.
- ExecutionPlan pre-splits dependencies into `precompiled`, `lazy`, `dynamic` lists; hot path uses precomputed keys/registrations and avoids per-dependency branching. Overrides are skipped once per list.
- `Injector.run_plan(plan, strict=True)` validates plan compatibility and raises `ContractError` with version/mismatch details; `mismatch_samples` includes a small alias/registration sample for debugging. Pass `strict=False` only for controlled migrations or testing.

### 1.4 Performance comparison

| Phase                    | Time per call              | Target                            |
| ------------------------ | -------------------------- | --------------------------------- |
| Not compiled (1-2 calls) | Baseline                   | Baseline                          |
| Compiled (3+ calls)      | Faster                     | See`guides/perf/01_BENCHMARKS.md` |
| Overhead saved           | Depends on dependency size | -                                 |

______________________________________________________________________

## 2. Global cache

> **Section Goal**: Describe the optional cross-injector cache, reduce expensive external calls, and improve hot-path performance.

**ADR-016**: optional GlobalCache + TTL

**Notes**:

- ScopedCache remains managed by ScopeManager by default; GlobalCache is an optional overlay, not a replacement.
- Cache entries must include scope identifiers to avoid cross-scope pollution.

### 2.1 Usage scenario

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

### 2.2 Cache architecture

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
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

### 2.3 Core implementation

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
                return self._global_cache[key] # cache hit

            instance = factory(*args, **kwargs)
            self._global_cache[key] = instance
            return instance

        self.register(dep_type, cached_factory, Scope.TRANSIENT)
```

### 2.4 Performance comparison

| Scenario   | Time      | Savings             |
| ---------- | --------- | ------------------- |
| No cache   | Baseline  | -                   |
| Cache miss | Baseline  | 0%                  |
| Cache hit  | Near O(1) | Depends on I/O cost |

______________________________________________________________________

## Performance optimization summary

> **Section Goal**: Summarize compilation and caching optimizations.

**Note**: Performance targets and validation live in `guides/perf/01_BENCHMARKS.md`. This section is descriptive only.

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

______________________________________________________________________

## Next Steps

Read [../04/02_LIFECYCLE_DIAGNOSTICS.md](../04/02_LIFECYCLE_DIAGNOSTICS.md) for:

- Constructor injection

- Lazy[T] cycle handling

- Lifecycle protocols

- Error diagnostics enhancements

- **Copyright**: (c) 2026 di-effect-core Project

- **License**: Apache 2.0

- **Maintenance**: Active Development
