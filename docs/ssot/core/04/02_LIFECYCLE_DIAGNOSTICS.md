# 04.02 - Lifecycle and Diagnostics

- **Document Series**: 04 Advanced Features (Part 2/2)
- **Previous**: [../04/01_COMPILATION_CACHE.md](../04/01_COMPILATION_CACHE.md)
- **Next**: [../05/01_IMPLEMENTATION_GUIDE.md](../05/01_IMPLEMENTATION_GUIDE.md)
- **Reading Time**: 25 minutes
- **Status**: Complete
- **Last Updated**: 2026-02-12
- **Reference map**: [../../guides/data-platform/00_INTRO/02_OVERVIEW.md](../../guides/data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

______________________________________________________________________

## This Document Covers

- Section 3. Constructor injection
- Section 4. Lazy[T] cycle handling
- Section 5. Lifecycle protocol
- Section 6. Enhanced diagnostics (errors, marker validation, plan cache)
- Sections 7-9. Completeness checks and health monitoring

______________________________________________________________________

## Target Audience

Developers who need advanced DI features and production-readiness capabilities.

______________________________________________________________________

## Prerequisites

- Read [../04/01_COMPILATION_CACHE.md](../04/01_COMPILATION_CACHE.md)

- Understand DI fundamentals

- **Version**: 6.2 Final (based on 35 ADRs, including extension contracts)

______________________________________________________________________

## 3. Constructor injection

> **Section Goal**: Automatically resolve constructor dependencies via decorators and avoid manual registration.

**ADR-006**: @di.register class decorator

### 3.1 Motivation

```python
# Manual registration example
from di_effect_core.injector.core import Injector

class Database:
    pass

class Cache:
    pass

injector = Injector()

# Problem: manual registration is verbose
class UserService:
    def __init__(self, db: Database, cache: Cache) -> None:
        self.db = db
        self.cache = cache

# Manual wiring
injector.register(UserService, lambda: UserService(
    db=injector.resolve(Database),
    cache=injector.resolve(Cache),
))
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
1. **Automated injection**: analyze **__init__** signature and generate factory automatically
1. **Type extraction**: filter type hints for injectable dependencies
1. **Transparent return**: decorator returns the original class unchanged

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
            if name not in ('self', 'cls')
            and name in hints
            and hints[name] not in (int, str, float, bool)
        }

        def factory() -> Any:
            resolved_dependencies = {
                name: self.resolve(dep_type)
                for name, dep_type in dep.items()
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

# Use
user_service = injector.resolve(UserService) # db and cache injected automatically
```

______________________________________________________________________

## 4. Lazy[T] cycle handling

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
    def __init__(self, order_service: Inject['OrderService']) -> None: # depends on Order
        self.order_service = order_service

@di.register
class OrderService:
    def __init__(self, user_service: Inject[UserService]) -> None: # depends on User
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

#### Diagram highlights

1. **Deferred resolution**: create Lazy proxy during init, resolve on first access.
1. **Cycle breaking**: UserService init does not trigger OrderService resolution.
1. **On-demand loading**: .get() or attribute access triggers resolver.
1. **Transparent proxy**: Lazy behaves like the real object.

**Key takeaway**: Lazy breaks cycles through deferred resolution.

### 4.3 Core implementation

```python
"""Lazy[T] - deferred dependency (B-3)."""
from typing import Callable, Generic, Optional, Type, TypeVar, Any
from lazy_object_proxy import Proxy

T = TypeVar('T')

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
    def __init__(self, order_service: Lazy[Inject['OrderService']]) -> None:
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

______________________________________________________________________

## 5. Lifecycle protocol

> **Section Goal**: Provide lifecycle hooks for initialization and cleanup to ensure safe resource management.

**B-5 decision**: **__post_init__** and **__pre_destroy__**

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
 U2["Database queries"]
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

#### Diagram highlights

1. **Three phases**: create -> use -> destroy.
1. **Hook timing**: **__post_init__** after injection; **__pre_destroy__** before teardown.
1. **Resource management**: connect on create, release on destroy.
1. **Business isolation**: usage phase focuses on logic, lifecycle handled automatically.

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
        raise NotImplementedError('Lifecycle.__post_init__ must be implemented')

    def __pre_destroy__(self) -> None:
        """Pre-destroy cleanup callback."""
        raise NotImplementedError('Lifecycle.__pre_destroy__ must be implemented')
```

### 5.3 Core implementation

```python
"""Lifecycle protocol implementation (B-5)."""
from typing import Type, TypeVar, Any

from di_effect_core.exceptions.injection import InjectionError
from di_effect_core.exceptions.missing import DependencyNotFoundError
from di_effect_core.registry.scope import Scope
T = TypeVar('T')

class Injector:
    def resolve(self, dep_type: Type[T]) -> T:
        """Resolve + lifecycle."""
        reg = self._registry.get(dep_type)
        if reg is None:
            raise DependencyNotFoundError(f"Dependency not registered: {dep_type}")
        instance = reg.factory()

        if hasattr(instance, '__post_init__'):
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
                if hasattr(reg.instance, '__pre_destroy__'):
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

class Database:
    """Database connection with lifecycle hooks."""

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

db = injector.resolve(Database) # triggers __post_init__
injector.shutdown() # triggers __pre_destroy__
```

______________________________________________________________________

## 6. Enhanced error diagnostics

> **Section Goal**: Provide intelligent diagnostics including spell checks, dependency path tracing, and fix suggestions.

**B-6 decision**: spelling + full path + fix guidance

Diagnostics in v0.3.x are structured and composable:

- `DiagnosticsReport` carries a code/message/payload alongside errors and validation.
- `Injector.diagnostics()` emits a snapshot of graph, plan cache, config, and unresolved edges.
- `Injector.plan_cache_snapshot()` captures plan compatibility details for `doctor plan`.

### 6.1 Diagnostics flow

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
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

#### Diagram highlights

1. **Three-phase diagnostics**: detect -> analyze -> report.
1. **Path tracing**: record full dependency path for quick root cause.
1. **Smart suggestions**: spell + similarity recommendations reduce debug time.
1. **Registry snapshot**: show all registered types for troubleshooting.

**Key takeaway**: Intelligent diagnostics speed up root cause analysis.

### 6.2 Error message example

```python
# Example error
from di_effect_core.exceptions.missing import DependencyNotFoundError
from di_effect_core.injector.core import Injector

class Databas:
    pass

injector = Injector()

try:
    injector.resolve(Databas) # typo
except DependencyNotFoundError as e:
    error = e # caller decides how to format/emit
```

**Output**:

```text
Cannot resolve dependency: Databas

Dependency path: UserService -> OrderService -> Databas

Did you mean one of these?
 Database
 DataCache

Registered types (5):
- Database
- Cache
- DataCache
- UserService
- OrderService

Fix suggestions:
 1. Register Database (if the type name is intentional):
 injector.register(Database, lambda: Database("postgres://"))

 2. Or fix typo -> Database
```

### 6.3 Diagnostic features

| Feature             | Description                           | Example                                                        |
| ------------------- | ------------------------------------- | -------------------------------------------------------------- |
| Spell check         | similarity matching                   | `Databas` -> `Database`                                        |
| Dependency path     | full call chain                       | `A -> B -> C`                                                  |
| Fix suggestions     | registration snippet                  | `injector.register(Database, lambda: Database("postgres://"))` |
| Cycle detection     | Mermaid diagram                       | visualize cycles                                               |
| DiagnosticsReport   | structured payload attached to errors | `error.diagnostics.to_dict()`                                  |
| Plan cache snapshot | plan compatibility + cache stats      | `injector.plan_cache_snapshot()`                               |

### 6.4 DiagnosticsReport payloads

`DiagnosticsReport` turns diagnostics into a first-class data object.

```python
from di_effect_core.diagnostics.core import DiagnosticsReport
from di_effect_core.exceptions.contract import ContractError

report = DiagnosticsReport(code='DI-COMP-DEP', message='Marker coverage', payload={'coverage': 0.75})
raise ContractError('Marker validation failed', diagnostics=report)
```

### 6.5 Injector diagnostics and plan cache snapshots

```python
from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.core import Injector

injector = Injector(config=DIConfig(diagnostics_level='debug', plan_cache_auto_prune=True))
diagnostics = injector.diagnostics()
plan_snapshot = injector.plan_cache_snapshot()
```

- `diagnostics` includes graph stats, config, plan cache stats, unresolved edges.
- `plan_cache_snapshot()` includes plan compatibility and auto-prune results.
- `di-effect doctor plan --check` fails on incompatible plans; `--prune` applies the policy.

______________________________________________________________________

## 7. Completeness checks

> **Section Goal**: Confirm all advanced features are implemented and tested.

### 7.1 Feature checklist

| Feature                 | ADR | Status |
| ----------------------- | --- | ------ |
| Progressive compilation | 013 | Done   |
| GlobalCache             | 016 | Done   |
| Constructor injection   | 006 | Done   |
| Lazy[T]                 | B-3 | Done   |
| Lifecycle               | B-5 | Done   |

### 7.2 Test coverage

| Module                 | Tests                                         |
| ---------------------- | --------------------------------------------- |
| `test_compilation.py`  | compilation correctness, version invalidation |
| `test_global_cache.py` | TTL, maxsize, hit rate                        |
| `test_constructor.py`  | decorator, signature preservation             |
| `test_lazy.py`         | cycles, transparent proxy                     |
| `test_lifecycle.py`    | hook calls, exception handling                |

______________________________________________________________________

## 8. Health checks - P2-13

> **Section Goal**: Provide production health monitoring for DI injectors, supporting K8s probes and Prometheus metrics (optional observability extra).

**Implementation phase**: Phase 4 (production readiness)

### 8.1 Health state transitions

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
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

#### Diagram highlights

1. **Three-state model**: HEALTHY -> DEGRADED -> UNHEALTHY.
1. **Progressive degradation**: optional failure -> degraded, critical failure -> unhealthy.
1. **Recoverability**: both degraded and unhealthy can return to healthy.
1. **Color semantics**: green healthy, yellow warning, red failure.

**Key takeaway**: staged health states support graceful degradation.

### 8.2 Core implementation

```python
"""Health checks (P2-13)."""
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

            if result['status'] != 'pass':
                if dep_type in self._critical_dependencies:
                    critical_failed = True
                elif dep_type in self._optional_dependencies:
                    optional_failed = True

        status = self._determine_status(critical_failed, optional_failed)
        return {'status': status, 'checks': checks}
```

### 8.3 K8s integration

| Probe     | Path            | Purpose               | Failure action            |
| --------- | --------------- | --------------------- | ------------------------- |
| Liveness  | `/health/live`  | process liveness      | restart pod               |
| Readiness | `/health/ready` | readiness for traffic | remove from load balancer |

______________________________________________________________________

## Next Steps

Read [../05/01_IMPLEMENTATION_GUIDE.md](../05/01_IMPLEMENTATION_GUIDE.md) for the phased implementation plan.

- **Copyright**: (c) 2026 di-effect-core Project
- **License**: Apache 2.0
- **Maintenance**: Active Development
