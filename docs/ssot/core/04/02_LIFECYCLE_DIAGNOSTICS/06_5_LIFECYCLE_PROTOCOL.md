# 5. Lifecycle protocol

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../02_LIFECYCLE_DIAGNOSTICS.md](../02_LIFECYCLE_DIAGNOSTICS.md)

> **Section Goal**: Provide lifecycle hooks for initialization and cleanup to ensure safe resource
> management.

### B-5 decision\*\*: ****post_init**** and \*\***pre_destroy**

### 5.1 Lifecycle flow

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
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

#### Diagram highlights (continued 3)

1. **Three phases**: create -> use -> destroy.
2. **Hook timing**: ****post_init**** after injection; ****pre_destroy**** before teardown.
3. **Resource management**: connect on create, release on destroy.
4. **Business isolation**: usage phase focuses on logic, lifecycle handled automatically.

**Key takeaway**: Lifecycle hooks manage resources reliably.

### 5.2 Protocol definition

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

### 5.3 Core implementation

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

### 5.4 Usage example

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


# Lifecycle hooks are called automatically

db = injector.resolve(Databasee)  # triggers __post_init__
injector.shutdown()  # triggers __pre_destroy__
```

---
