# 4. Lazy[T] cycle handling

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../02_LIFECYCLE_DIAGNOSTICS.md](../02_LIFECYCLE_DIAGNOSTICS.md)

> **Section Goal**: Use Lazy[T] proxies to break dependency cycles and keep the graph acyclic.

**B-3 decision**: Lazy[T] breaks cycles

### 4.1 Problem

```python
# Circular dependency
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


# Resolution fails
injector.resolve(UserService)
# DependencyCycleError: UserService -> OrderService -> UserService
```

### 4.2 Lazy resolution flow

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph P1["Initialization"]
 direction TB
 I1["UserSvc.__init__"]
 I2["Needs Lazy[Order]"]
 I3["Create Lazy proxy"]
 I1 --> I2 --> I3
 end
 subgraph P2["P2"]
 direction TB
 D1["First .get()"]
 D2["Trigger resolver"]
 D3["Resolve OrderSvc"]
 D1 --> D2 --> D3
 end
 subgraph P3["Results"]
 direction TB
 R1["No cycles"]
 R2["On-demand loading"]
 R3["Transparent proxy"]
 end
 P1 --> P2 --> P3
 classDef layer1 fill:#fafafa,stroke:#424242,stroke-width:2px,color:#212121
 classDef layer2 fill:#f5f5f5,stroke:#616161,stroke-width:2px,color:#212121
 classDef layer3 fill:#e8eaf6,stroke:#5c6bc0,stroke-width:2px,color:#212121
 class I1,I2,I3 layer1
 class D1,D2,D3 layer2
 class R1,R2,R3 layer3
```

#### Diagram highlights (continued)

1. **Deferred resolution**: create Lazy proxy during init, resolve on first access.
2. **Cycle breaking**: UserService init does not trigger OrderService resolution.
3. **On-demand loading**: .get() or attribute access triggers resolver.
4. **Transparent proxy**: Lazy behaves like the real object.

**Key takeaway**: Lazy breaks cycles through deferred resolution.

### 4.3 Core implementation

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

### 4.4 Usage example

```python
# Break cycles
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


# Cycle detection
cycles = injector.dependency_graph.detect_cycles()
# Caller decides how to emit diagnostics; keep core side-effect free.
# Example: cycles == []
```

---
