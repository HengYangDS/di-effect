---
Status: stable
Date: 2026-05-14
---

# Phase 3: Advanced Features Implementation - 8 Days

- **Status**: Active reference (historical roadmap provenance)
- **Last Updated**: 2026-05-14
- **Reference map**: [Implementation Roadmap and Optimization](../implementation-roadmap.md)
- **Back**: [Implementation Roadmap and Optimization](../implementation-roadmap.md)

## Phase 3: Advanced Features Implementation - 8 Days

- **Version**: 6.3 Final
- **Parent**: [Implementation Guide](../implementation-roadmap.md#implementation-guide)

### Navigation

- **Previous**: [Phase 2: Core Features Implementation - 15 Days][ref-1]
- **Next**: [Phase 4: Production Ready Implementation - 5 Days][ref-2]
- **Parent**: [Implementation Guide](../implementation-roadmap.md#implementation-guide)
- **Related**:

  - [ADR-013](../../adr/accepted/adr-013-progressive-compilation.md) - Progressive compilation
  - [ADR-016](../../adr/accepted/adr-016-global-cache.md) - Global cache
  - [ADR-006](../../adr/accepted/adr-006-constructor-injection.md) - Constructor injection
  - [ADR-033](../../adr/accepted/adr-033-dependency-cycle-policy.md) - Lazy resolution
  - [Benchmark Guide](../../guides/perf/benchmarks.md) - Performance targets

### Document Purpose

This document preserves the historical **Phase 3 Advanced Features implementation** plan, covering
performance optimization through progressive compilation and developer experience improvements
through constructor injection, lazy resolution, and lifecycle management. The 8-day estimate is
retained as provenance; current implementation truth lives in package sources and package READMEs.

### Section Goal

> Implement performance optimization (see [Benchmark Guide](../../guides/perf/benchmarks.md)) and
> developer experience improvements (constructor injection)

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph P["P"]
 direction TB
 C["Prog Compile 2d"]
 G["GlobalCache 1d"]
 end
 subgraph D["D"]
 direction TB
 I["Ctor Inject 1d"]
 L["Lazy[T] 2d"]
 H["Lifecycle+Diag 2d"]
 end
 P --> D
 classDef perf fill:#e8eaf6,stroke:#5c6bc0,stroke-width:2px,color:#212121
 classDef dev fill:#f5f5f5,stroke:#616161,stroke-width:2px,color:#212121
 class C,G perf
 class I,L,H dev
```

#### Diagram Key Points

1. **Dual track**: Performance optimization (compilation+cache) and developer experience
   (injection+Lazy+diagnostics)
1. **Performance goal**: compilation speedup targets in
   [Benchmark Guide](../../guides/perf/benchmarks.md) + optional GlobalCache cross-instance sharing
1. **Experience improvements**: Constructor injection, Lazy cycle breaking, lifecycle management
1. **8 days total**: 3 days performance + 5 days experience, full advanced feature coverage

**Key insight**: Balance performance and experience

### Scope

| Feature                 | ADR     | Effort |
| ----------------------- | ------- | ------ |
| Progressive compilation | 013     | 2 days |
| GlobalCache             | 016     | 1 day  |
| Constructor injection   | 006     | 1 day  |
| Lazy[T]                 | B-3     | 2 days |
| Lifecycle+Diagnostics   | B-5,B-6 | 2 days |

**Total**: 8 days

### Key Tasks

#### Track 1: Performance Optimization (3 days)

#### Day 1-2: Progressive Compilation (ADR-013)

**Purpose**: Automatically compile frequently-used computations for faster execution.

**Key concept**: Start with interpretation, compile after threshold is reached, cache compiled
plans.

```python
from typing import Any

from di_effect_compat.runtime.attrs import frozen
from di_effect_core.compiler.core import ExecutionPlan, compile_execution_plan


def _comp_key(comp) -> object:
    return getattr(comp, "_fn", comp)


@frozen(slots=True)
class PlanCacheEntry:
    plan: ExecutionPlan
    compile_ms: float


class Injector:
    def run(self, comp: Any, **overrides: Any) -> Any:
        comp_key = _comp_key(comp)
        self._call_counts[comp_key] += 1

        # Check compiled plan
        entry = self._plan_cache.get(comp_key)
        if entry and entry.plan.is_valid(
            self._registry.get_global_version(), self._graph.get_version()
        ):
            return entry.plan.run(self, overrides)  # [OK] Fast path

        result = self._interpret(comp, **overrides)

        # Reach threshold -> compile
        if (
            self._config.auto_compile
            and self._call_counts[comp_key] >= self._config.compile_threshold
        ):
            plan = compile_execution_plan(
                comp,
                registry=self._registry,
                registry_version=self._registry.get_global_version(),
                graph_version=self._graph.get_version(),
            )
            self._plan_cache.put(comp_key, PlanCacheEntry(plan=plan, compile_ms=0.0))

        return result
```

**Progressive compilation workflow**:

1. **First calls**: Interpret the computation (slow but flexible)
1. **Threshold reached**: Compile to execution plan (one-time cost)
1. **Subsequent calls**: Execute compiled plan (fast path)
1. **Invalidation**: Recompile when registry/graph versions change

**Performance targets**:

| Scenario | Interpretation | Compiled | Speedup |
| -------- | -------------- | -------- | ------- |
| Simple   | 100 µs         | 10 µs    | 10x     |
| Complex  | 500 µs         | 50 µs    | 10x     |
| Deep     | 1000 µs        | 100 µs   | 10x     |

**Acceptance criteria**:

- [OK] Compilation threshold configurable
- [OK] Plan invalidation on registry/graph changes
- [OK] Speedup meets performance targets
- [OK] Memory overhead acceptable (\<10% for typical workloads)

#### Day 3: GlobalCache (ADR-016)

**Purpose**: Share compiled plans across injector instances (optional optimization).

**Use case**: Multiple injector instances in same process (e.g., per-request injectors sharing
common plans).

```python
from typing import Any, Optional
import threading
from di_effect_compat.runtime.map_backend import map_backend


class GlobalCache:
    """Thread-safe global cache for sharing plans across injectors."""

    _instance: Optional["GlobalCache"] = None
    _lock = threading.Lock()

    def __new__(cls) -> "GlobalCache":
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._plans = map_backend()
                    cls._instance._stats = {"hits": 0, "misses": 0}
        return cls._instance

    def get(self, key: Any) -> Optional[Any]:
        with self._lock:
            entry = self._plans.get(key)
            if entry:
                self._stats["hits"] += 1
            else:
                self._stats["misses"] += 1
            return entry

    def put(self, key: Any, value: Any) -> None:
        with self._lock:
            self._plans = self._plans.set(key, value)

    def clear(self) -> None:
        with self._lock:
            self._plans = map_backend()
            self._stats = {"hits": 0, "misses": 0}
```

**Trade-offs**:

- **Pros**: Memory savings when multiple injectors share plans, faster warmup for new injectors
- **Cons**: Additional locking overhead, complexity in cache invalidation
- **Recommendation**: Optional feature, disabled by default, enable for specific use cases

**Acceptance criteria**:

- [OK] Thread-safe access
- [OK] Hit/miss statistics tracking
- [OK] Memory bounded (LRU eviction if the relevant scope requires it)
- [OK] Documented use cases and trade-offs

#### Track 2: Developer Experience (5 days)

#### Day 4: Constructor Injection (ADR-006)

**Purpose**: Enable automatic dependency injection from constructor type hints.

**Key feature**: Use `Inject[T]` marker to indicate injectable parameters.

```python
from di_effect_core.runtime.di import di
from di_effect_core.injector.variants.core import Injector
from di_effect_core.runtime.lazy import Lazy
from di_effect_core.markers.injection import Inject


class Database:
    pass


class Cache:
    pass


injector = Injector()
di = di.use(injector)


@di.register
class UserService:
    def __init__(self, db: Inject[Database], cache: Inject[Cache]) -> None:
        self.db = db
        self.cache = cache


## Automatic dependency resolution from type hints
service = injector.resolve(UserService)
_ = service


## Lazy[T] breaks cycles (ADR-033)
class OrderService:
    def __init__(self, user_service: Lazy[Inject["UserService"]]) -> None:
        self._user_service = user_service  # Not resolved yet
```

**Design decisions**:

1. **Explicit markers**: Use `Inject[T]` to distinguish injected from regular parameters
1. **Type hint extraction**: Use `inspect` and `get_type_hints` for parameter analysis
1. **Forward references**: Support string forward references for circular imports
1. **Lazy injection**: Combine with `Lazy[T]` for cycle breaking

**Acceptance criteria**:

- [OK] Type hints correctly extracted
- [OK] Forward references work
- [OK] Clear error messages for missing dependencies
- [OK] Integration with existing registration system

#### Day 5-6: Lazy[T] (ADR-033)

**Purpose**: Break circular dependencies with lazy resolution.

**Pattern**: Defer resolution until first access.

```python
from typing import Callable, Generic, Optional, TypeVar, Any

T = TypeVar("T")


class Lazy(Generic[T]):
    """Lazy wrapper for deferred resolution."""

    def __init__(self, factory: Callable[[], T]) -> None:
        self._factory = factory
        self._value: Optional[T] = None
        self._resolved = False

    def get(self) -> T:
        """Get the value, resolving if the relevant scope requires it."""
        if not self._resolved:
            self._value = self._factory()
            self._resolved = True
        return self._value

    def is_resolved(self) -> bool:
        """Check if value has been resolved."""
        return self._resolved

    def __repr__(self) -> str:
        status = "resolved" if self._resolved else "unresolved"
        return f"Lazy({status})"
```

**Usage patterns**:

```python
## Pattern 1: Break circular dependencies
class ServiceA:
    def __init__(self, b: Lazy[Inject["ServiceB"]]) -> None:
        self._b = b

    def use_b(self) -> None:
        b = self._b.get()  # Resolve on demand
        b.do_something()


class ServiceB:
    def __init__(self, a: Inject[ServiceA]) -> None:
        self._a = a


## Pattern 2: Defer expensive initialization
class HeavyService:
    def __init__(
        self, config: Inject[Config], analytics: Lazy[Inject[Analytics]]
    ) -> None:
        self._config = config
        self._analytics = analytics  # Not initialized yet

    def track_event(self, event: str) -> None:
        # Only initialize analytics when first needed
        self._analytics.get().track(event)
```

**Acceptance criteria**:

- [OK] Breaks circular dependencies
- [OK] Thread-safe resolution
- [OK] Clear debugging (resolved status visible)
- [OK] Integration with Inject[T] markers

#### Day 7-8: Lifecycle Hooks + Diagnostics (ADR-005, Bonus ADRs B-5, B-6)

**Purpose**: Manage object lifecycle and provide debugging support.

**Lifecycle hooks**:

```python
from typing import Any, Protocol


class Lifecycle(Protocol):
    """Protocol for lifecycle-aware objects."""

    def __post_init__(self) -> Any:
        """Called after dependency injection."""
        ...

    def __pre_destroy__(self) -> Any:
        """Called before object destruction."""
        ...


## Example: Database connection pool
class DatabasePool:
    def __init__(self, dsn: str) -> None:
        self.dsn = dsn
        self.connection = None

    def __post_init__(self) -> Any:
        """Connect to database after injection."""
        self.connection = self._connect()

    def __pre_destroy__(self) -> Any:
        """Close connection before destruction."""
        if self.connection:
            self.connection.close()

    def _connect(self) -> Any:
        # Connection logic
        return object()
```

**Diagnostics support**:

```python
from typing import Any, List
from dataclasses import dataclass


@dataclass
class ResolutionTrace:
    """Trace of dependency resolution."""

    dep_type: type
    scope: str
    duration_ms: float
    children: List["ResolutionTrace"]


class DiagnosticInjector(Injector):
    """Injector with diagnostic capabilities."""

    def resolve_with_trace(self, dep_type: Any) -> tuple[Any, ResolutionTrace]:
        """Resolve and return resolution trace."""
        import time

        start = time.perf_counter()

        children = []
        instance = self._resolve_with_children(dep_type, children)

        duration = (time.perf_counter() - start) * 1000
        trace = ResolutionTrace(
            dep_type=dep_type,
            scope=self._get_scope(dep_type),
            duration_ms=duration,
            children=children,
        )
        return instance, trace
```

**Acceptance criteria**:

- [OK] Lifecycle hooks called in correct order
- [OK] Async cleanup support
- [OK] Diagnostic traces capture full resolution tree
- [OK] Minimal overhead when diagnostics disabled

### Phase 3 Deliverables

| Deliverable          | Description                      |
| -------------------- | -------------------------------- |
| Performance features | Compilation + GlobalCache        |
| DX features          | Constructor injection + Lazy[T]  |
| Lifecycle management | Post-init and pre-destroy hooks  |
| Diagnostics          | Resolution tracing and debugging |
| Performance results  | Performance validation           |
| Examples             | examples/advanced/\*.py          |

### Performance Validation

After Phase 3 completion, validate against performance targets:

- Compilation speedup: 10x for hot paths
- Memory overhead: \<10% for typical workloads
- Async speedup: 2-3x for independent dependencies

### Summary

Phase 3 adds advanced capabilities:

- **Performance**: Progressive compilation achieves 10x speedup for hot paths
- **Global caching**: Optional cross-instance plan sharing
- **Constructor injection**: Type-hint-based automatic dependency injection
- **Lazy resolution**: Break circular dependencies and defer expensive initialization
- **Lifecycle management**: Structured object initialization and cleanup
- **Diagnostics**: Deep resolution tracing for debugging

This phase balances raw performance with developer experience, producing a feature-complete
framework in 8 days.

#### End of Phase 3 Implementation Guide

[ref-1]: phase-2-core-features-implementation.md
[ref-2]: phase-4-production-ready-implementation.md
