# 02 Layer 2: Computation - policy wrapper over Effect + dependencies

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Core Type System Specification](../01_CORE_TYPES_SPEC.md)

> **Section Goal**: Add dependency metadata on top of Effect and implement lazy dependency analysis.

Computation is a policy wrapper over Effect, not an FP abstraction.

## Design principles - ADR-002

Computation is an **extension of Effect** with dependency metadata:

```python
from typing import Generic, Tuple, TypeVar

from di_effect_compat.map_backend import MapBackend, map_backend
from di_effect_core.runtime.effect import Effect

R = TypeVar("R")
E = TypeVar("E")
T = TypeVar("T")


class Computation(Generic[R, E, T]):
    """Effect + dependency metadata + extensions."""

    effect: Effect[R, E, T]
    dep: MapBackend
    extensions: Tuple[object, ...]

    def __init__(self, effect: Effect[R, E, T]) -> None:
        self.effect = effect
        self.dep = map_backend()
        self.extensions = ()
```

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph EffectLayer["Effect Layer"]
 direction TB
 E["Effect[R, E, T]"]
 end
 subgraph CompLayer["CompLayer"]
 direction TB
 C["Computation[R,E,T]"]
 Dep["dep: MapBackend"]
 Ext["extensions: meta"]
 end
 subgraph Analysis["Analysis"]
 direction TB
 Sig["inspect.signature"]
 Hints["get_type_hints"]
 Filter["filter primitives"]
 end
 E --> C
 C --> Dep
 C --> Ext
 Dep --> Sig
 Sig --> Hints
 Hints --> Filter
 classDef layer1 fill:#fafafa,stroke:#424242,stroke-width:2px,color:#212121
 classDef layer2 fill:#f5f5f5,stroke:#616161,stroke-width:2px,color:#212121
 classDef layer3 fill:#eeeeee,stroke:#757575,stroke-width:2px,color:#212121
 class E layer1
 class C,Dep,Ext layer2
 class Sig,Hints,Filter layer3
```

### Diagram highlights (continued)

1. **Composition pattern**: Computation wraps Effect and adds dependency metadata and extension
   hooks.
1. **Lazy analysis**: cached_property delays dependency analysis to avoid startup cost.
1. **Three-step extraction**: signature reflection -> type hints -> explicit marker parsing.
1. **Independence**: no Injector references, single responsibility.

**Key takeaway**: Effect is enhanced, not replaced.

**Key properties**:

| Property        | Implementation        | ADR     |
| --------------- | --------------------- | ------- |
| Effect wrapper  | Composition pattern   | ADR-002 |
| Lazy analysis   | cached_property       | ADR-008 |
| Independence    | No Injector reference | ADR-002 |
| Extension hooks | metadata/policy/hooks | ADR-002 |
| Composability   | map/flat_map          | ADR-002 |

### Full type definition

**Core components**:

| Component               | Type                                         | Responsibility                 |
| ----------------------- | -------------------------------------------- | ------------------------------ |
| `effect`                | `Effect[R, E, T]`                            | Underlying computation         |
| `dep`                   | `MapBackend`                                 | Dependency map (immutable)     |
| `metadata`              | `MapBackend`                                 | Extension metadata (immutable) |
| `map_backend_selection` | `MapBackendSelection`                        | Explicit backend selection     |
| `policies`              | `Tuple[Policy, ...]`                         | Policy hooks                   |
| `hooks`                 | `Tuple[Hook, ...]`                           | Hook hooks                     |
| `from_function`         | `Callable[..., Result[E, T]] -> Computation` | Factory                        |
| `from_pure`             | `Callable[..., T] -> Computation`            | Wrap pure function into Result |

**Computation implementation** (\<= 30 lines of core code):

```python
"""Computation[R, E, T] - policy wrapper over Effect + dep + extensions
ADR-002: separate Effect/Computation layers
ADR-008: compat.cache.cached_property
ADR-023: Result semantics
"""

from typing import Generic, Callable, Dict, Any, Tuple
import inspect
from di_effect_compat.attrs import frozen, field
from di_effect_compat.cache import cached_property
from di_effect_compat.map_backend import (
    MapBackend,
    MapBackendSelection,
    map_backend,
    select_map_backend,
)
from di_effect_core.runtime.effect import Effect
from di_effect_core.exceptions.contract import ContractError
from di_effect_core.markers.kinds import KIND_CONFIG, KIND_INJECT, KIND_VALUE
from di_effect_core.markers.spec import parse_param_annotation
from di_effect_core.result.base import Result
from di_effect_core.types import R, E, T


@frozen(slots=True)
class Computation(Generic[R, E, T]):
    """Policy wrapper over Effect + dependency metadata + extension hooks."""

    _fn: Callable[..., Result[E, T]]
    effect: Effect[R, E, T]
    map_backend_selection: MapBackendSelection = field(
        factory=lambda: select_map_backend("auto"),
        kw_only=True,
        repr=False,
    )
    metadata: MapBackend = field(factory=map_backend)
    policies: Tuple[Any, ...] = ()
    hooks: Tuple[Any, ...] = ()

    @classmethod
    def from_function(
        cls, fn: Callable[..., Result[E, T]]
    ) -> "Computation[Dict[str, Any], E, T]":
        """Create Computation from user function (must return Result)."""

        def _run(ctx: Dict[str, Any]) -> Result[E, T]:
            value = fn(**ctx)
            if not isinstance(value, Result):
                raise ContractError("Computation must return Result")
            return value

        return cls(_fn=fn, effect=Effect(_run))

    @cached_property
    def dep(self) -> MapBackend:
        """Lazy dependency analysis (explicit markers only)."""
        from typing import get_type_hints

        sig = inspect.signature(self._fn)
        hints = get_type_hints(self._fn)

        dep_map = map_backend(selection=self.map_backend_selection)
        for name, _param in sig.parameters.items():
            if name not in hints:
                continue
            spec = parse_param_annotation(name, hints[name])
            if (
                spec.kind in (KIND_INJECT, KIND_VALUE, KIND_CONFIG)
                and spec.target is not None
            ):
                dep_map = dep_map.set(name, spec.target)
        return dep_map
```

> **Tip**: The full implementation includes map, flat_map, hooks, and policies. See the source.
