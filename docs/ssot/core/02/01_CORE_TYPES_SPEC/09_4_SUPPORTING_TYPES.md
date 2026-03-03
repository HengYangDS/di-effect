# 02 Supporting Types

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Core Type System Specification](../01_CORE_TYPES_SPEC.md)

> **Section Goal**: Define supporting types such as config, lazy loading, and execution plans.

## DIConfig - ADR-013, ADR-016, ADR-036

**Configuration categories**:

| Category        | Option                  | Default                     | ADR     |
| --------------- | ----------------------- | --------------------------- | ------- |
| Compilation     | `auto_compile`          | `True`                      | ADR-013 |
| Compilation     | `compile_threshold`     | `2`                         | ADR-013 |
| Compilation     | `compile_cache_size`    | `1000`                      | ADR-013 |
| Compilation     | `plan_cache_policy`     | `'valid'`                   | ADR-013 |
| Compilation     | `plan_cache_auto_prune` | `False`                     | ADR-013 |
| Compilation     | `share_plan_cache`      | `False`                     | ADR-013 |
| Cache           | `use_global_cache`      | `False`                     | ADR-016 |
| Cache           | `cache_maxsize`         | `128`                       | ADR-016 |
| Cache           | `cache_ttl`             | `3600`                      | ADR-016 |
| Validation      | `strict_markers`        | `True` / `'warn'` / `False` | ADR-006 |
| Diagnostics     | `diagnostics_level`     | `'summary'`                 | ADR-007 |
| Compat          | `map_backend_mode`      | `None`                      | ADR-029 |
| Resource limits | `limits`                | `ResourceLimits()`          | ADR-036 |

```python
"""DIConfig - injector configuration (ADR-013, ADR-016, ADR-036)."""

from typing import Optional, Union

from di_effect_compat.attrs import frozen


@frozen(slots=True)
class ResourceLimits:
    """Resource limit settings (ADR-036)."""

    max_resolution_depth: Optional[int] = 100
    max_graph_size: Optional[int] = 10000
    max_singletons: Optional[int] = 10000
    resolution_timeout_ms: Optional[int] = 30000
    factory_timeout_ms: Optional[int] = 5000


@frozen(slots=True)
class DIConfig:
    """Injector configuration."""

    # Compilation config (ADR-013)
    auto_compile: bool = True
    compile_threshold: int = 2
    compile_cache_size: int = 1000
    plan_cache_policy: str = "valid"
    plan_cache_auto_prune: bool = False
    share_plan_cache: bool = False

    # Cache config (ADR-016)
    use_global_cache: bool = False
    cache_maxsize: int = 128
    cache_ttl: int = 3600

    # Validation/diagnostics config
    strict_markers: Union[bool, str] = True  # True / False / 'warn'
    diagnostics_level: str = "summary"
    map_backend_mode: Optional[str] = None

    # Resource limits (ADR-036)
    limits: ResourceLimits = ResourceLimits()
```

Note: when `diagnostics_level='debug'`, marker diagnostics include coverage stats (`total`,
`marked`, `unmarked`, `missing`, `coverage`). `plan_cache_policy='valid'` prunes alias/registration
drift only; `'compatible'` also prunes registry/graph version drift. `plan_cache_auto_prune=True`
applies this policy during plan snapshots. `map_backend_mode` overrides the default MapBackend
selection for the process; use with care when multiple injectors share a runtime. Resource limits
accept `None` in `DIConfig.limits` to disable enforcement; timeout values are guidance only unless
enforced by wrappers.

### Lazy[T] - break cycles

**Purpose**: Break bidirectional cycles.

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 A["ClassA"] -->|direct dependency| B["ClassB"]
 B -.lazy dependency.-> A
 classDef layer1 fill:#fafafa,stroke:#424242,stroke-width:2px,color:#212121
 classDef warning fill:#fff8e1,stroke:#ffa000,stroke-width:2px,color:#212121
 class A,B layer1
```

#### Diagram highlights (continued 4)

1. **Break cycles**: ClassA directly depends on B, B lazily depends on A.
1. **Dependency distinction**: solid edge is direct, dashed edge is Lazy.
1. **Bidirectional reference**: Lazy enables two-way references without cycles.

**Key takeaway**: Lazy is the standard way to break dependency cycles.

```python
"""Lazy[T] - lazy proxy (dependency: lazy-object-proxy)."""

from typing import Callable, Generic, Optional, Type, TypeVar, Any
from lazy_object_proxy import Proxy
from di_effect_core.markers.injection import Inject

T = TypeVar("T")


class Lazy(Generic[T]):
    """Create a lazy proxy to break cycles.

    Example:
    class A:
        def __init__(self, b: Inject['B']) -> None:
            self.b = b

    class B:
        def __init__(self, a: Lazy[Inject[A]]) -> None: # Lazy breaks the cycle
            self.a = a
    """

    def __init__(self, dep_type: Type[T], resolver: Callable[[], T]) -> None:
        self._dep_type = dep_type
        self._resolver = resolver
        self._instance: Optional[T] = None
        self._proxy: Optional[Proxy] = None

    def get(self) -> T:
        if self._instance is None:
            self._instance = self._resolver()
        return self._instance

    def __getattr__(self, name: str) -> Any:
        if self._proxy is None:
            self._proxy = Proxy(self.get)
        return getattr(self._proxy, name)
```

### ExecutionPlan - ADR-013 compiler

**Performance target**: see `guides/perf/01_BENCHMARKS.md` (precompiled dependency resolution
order). **ExecutionPlan structure**:

- Stores the Computation and a stable tuple of dependency descriptors.
- Pre-splits dependencies into `precompiled`, `lazy`, and `dynamic` lists for hot-path execution.
- Validity is based on registry and graph versions.
- `run()` resolves dependencies via Injector; precompiled keys/registrations are used when
  available.

```python
"""ExecutionPlan - compiled execution plan (ADR-013)."""

from typing import Any, Optional, Tuple

from di_effect_compat.attrs import frozen
from di_effect_core.computation.core import Computation
from di_effect_core.injector.core import Injector
from di_effect_core.keys.core import DepKey
from di_effect_core.registry.registration import Registration
from di_effect_core.result.base import Result


@frozen(slots=True)
class ExecutionPlan:
    """Compiled execution plan (immutable)."""

    computation: Computation
    dependencies: Tuple["PlanDependency", ...]
    precompiled: Tuple[Tuple[str, DepKey, Registration], ...]
    lazy: Tuple[Tuple[str, DepKey], ...]
    dynamic: Tuple[Tuple[str, Any], ...]
    registry_version: int
    graph_version: int

    def is_valid(self, registry_version: int, graph_version: int) -> bool:
        """Check plan validity (version match)."""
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
```

> **Note**: Sync parallel resolution is not in 1.x (ADR-014). ExecutionPlan only defines a stable
> resolve-and-call order.
>
> **Tip**: The execute method is described in the compiler section of ../04/01_COMPILATION_CACHE.md.
