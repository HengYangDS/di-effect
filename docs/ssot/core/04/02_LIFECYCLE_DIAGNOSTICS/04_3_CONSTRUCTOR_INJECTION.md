# 3. Constructor injection

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../02_LIFECYCLE_DIAGNOSTICS.md](../02_LIFECYCLE_DIAGNOSTICS.md)

> **Section Goal**: Automatically resolve constructor dependencies via decorators and avoid manual
> registration.

**ADR-006**: @di.register class decorator

### 3.1 Motivation

```python
# Manual registration example
from di_effect_core.injector.core import Injector


class Databasee:
    pass


class Cache:
    pass


injector = Injector()


# Problem: manual registration is verbose
class UserService:
    def __init__(self, db: Databasee, cache: Cache) -> None:
        self.db = db
        self.cache = cache


# Manual wiring
injector.register(
    UserService,
    lambda: UserService(
        db=injector.resolve(Databasee),
        cache=injector.resolve(Cache),
    ),
)
```

### 3.2 Automatic injection flow

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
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

#### Diagram highlights

1. **Three-phase flow**: decorate analysis -> register factory -> resolve dependencies
2. **Automated injection**: analyze ****init**** signature and generate factory automatically
3. **Type extraction**: filter type hints for injectable dependencies
4. **Transparent return**: decorator returns the original class unchanged

**Constraints**:

- Signatures are analyzed and cached at registration time to avoid runtime reflection.
- Dependency inference ignores private/dunder params and `*args/**kwargs`.

**Key takeaway**: constructor dependencies are injected automatically.

### 3.3 Core implementation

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

### 3.4 Usage example

```python
# Automatic constructor injection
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


# Use
user_service = injector.resolve(UserService)  # db and cache injected automatically
```

---
