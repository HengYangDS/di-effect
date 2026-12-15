---
subject: di-effect:guides:reference:quick-reference
role: reference
state: active
relations:
  part_of: README.md
---

# DI+Effect Framework - Quick Reference

**5-minute overview** | [Full document](../../architecture/framework-overview.md)

## Core Concepts

### Five-Layer Effect Architecture

```python
from di_effect_core.effect.core import Effect
from di_effect_core.injector.variants.core import Injector
from di_effect_core.keys.core import TypeKey
from di_effect_core.registry.core import Registry
from di_effect_core.registry.scope import Scope
from di_effect_core.result.base import Result
from di_effect_core.scope.manager import ScopeManager
from di_effect_core.runtime.di import di
from di_effect_core.markers.injection import Inject, Param


class Database:
    def get_user(self, user_id: int) -> "User":
        return User(user_id)


class User:
    def __init__(self, user_id: int) -> None:
        self.id = user_id


## Layer 0: Result[E, T]
result = Result.success(42)

## Layer 1: Effect[R, E, T] - pure composition
effect = Effect.pure(42).map(lambda x: x * 2)
effect_result = effect.run({})  # Result[Exception, int]
effect_message = effect_result.fold(
    lambda error: f"Error: {error}",
    lambda value: f"Value: {value}",
)


## Layer 2: Computation[R, E, T] - a function with its Effect and dependency map
@di.injectable
def handler(db: Inject[Database], user_id: Param[int]) -> Result[Exception, User]:
    return Result.success(db.get_user(user_id))


## Layer 3: Dependency management (Registry/Scope) - inside Injector
registry = Registry()
db_key = TypeKey(Database)
registry.register(db_key, lambda: Database(), scope=Scope.SINGLETON)
reg = registry.get(db_key)
if reg is None:
    raise RuntimeError("Registration missing")
scope = ScopeManager(registry.get_global_version())
db = scope.get_instance(db_key, reg, reg.factory)

## Layer 4: Injector - orchestration
injector = Injector()
injector.register(Database, lambda: Database(), scope=Scope.SINGLETON)
result = injector.run(handler, user_id=123)
user_message = result.fold(
    lambda error: f"Error: {error}",
    lambda user: f"User: {user}",
)
```

**Note**: For pure functions that return a plain value, use `di.pure` or `Computation.from_pure` to
wrap into a Result.

### Result Monad

```python
## Type-safe error handling
from di_effect_core.result.base import Result


def parse_int(s: str) -> Result[ValueError, int]:
    try:
        return Result.success(int(s))
    except ValueError as exc:
        return Result.failure(exc)


result = Result.success("42").flat_map(parse_int)
## Success(value=42)

result = Result.success("bad").flat_map(parse_int)
## Failure(error=ValueError('Not a number'))
```

- **Result core combinators**: map/flat_map/map_error/or_else/fold + sequence/traverse (fail-fast).
- **Result extensions**: `di_effect_core.result.combinators` (map_or/map_or_else, apply,
  zip/zip_with, swap, ensure) +
  `di_effect_core.result.inspectors` (inspect_success/inspect_failure).

### Result vs Exception Boundaries

| Boundary                 | Use Result                                                 | Use Exceptions                                                    | Notes                                 |
| ------------------------ | ---------------------------------------------------------- | ----------------------------------------------------------------- | ------------------------------------- |
| Business/domain failures | expected validation errors, missing data, policy decisions | -                                                                 | Result carries business failures      |
| Platform/system failures | -                                                          | infra outages, adapter bugs, misconfiguration, programming errors | Exceptions bubble to failure boundary |
| Boundary crossing        | Result -> exception only at adapter boundaries             | Exception -> Failure only when explicitly captured                | Keep classification stable            |

### Dependency Injection

```python
from typing import Any
from di_effect_core.injector.variants.core import Injector
from di_effect_core.markers.injection import Inject, Param
from di_effect_core.result.base import Result
from di_effect_core.registry.scope import Scope
from di_effect_core.runtime.di import di


class Database:
    def __init__(self, dsn: str) -> None:
        self.dsn = dsn

    def save(self, order: "Order") -> None:
        _ = order
        return None


class Cache:
    def invalidate(self, key: str) -> None:
        _ = key
        return None


class Order:
    def __init__(self, order_id: int) -> None:
        self.id = order_id


injector = Injector()

## Register
injector.register(Database, lambda: Database("conn"), scope=Scope.SINGLETON)
injector.register(Cache, lambda: Cache(), scope=Scope.TRANSIENT)

## Resolve
db = injector.resolve(Database)


## Auto-inject
@di.injectable
def create_order(
    db: Inject[Database],
    cache: Inject[Cache],
    data: Param[dict],
) -> Result[Exception, Order]:
    order = Order(**data)
    db.save(order)
    cache.invalidate(f"order:{order.id}")
    return Result.success(order)


result = injector.run(create_order, data={"order_id": 1})
order_message = result.fold(
    lambda error: f"Error: {error}",
    lambda order: f"Order: {order}",
)
```

**Note**: Bare Python types are shorthand for `TypeKey`. Use `NameKey` for named/config
dependencies; no implicit type/name conversion. **Note**: `@injector.register` registers a class
as a decorator.

---

## Example Workflows

- [`examples/core/dependency_injection/injector_basics.py`][implementation-injector-basics]
- [`examples/core/dependency_injection/injector_async.py`][implementation-injector-async]
- Full list: [`examples/README.md`](../../../examples/README.md)

---

## DR At-a-Glance

- Current records and statuses derive from the [Decision Records](../../decisions/README.md); this
  page does not retain a manual count.
- Key decisions:
  - [DR-0001 immutability](../../decisions/dr-0001-immutability.md)
  - [DR-0002 five-layer architecture][decision-effect-five-layer]
  - [DR-0004 Injector.run returns Result][decision-di-run-return]
  - [DR-0009 TypeVar registry][decision-type-variable-management]
  - [DR-0020 enterprise architecture][decision-020-enterprise-architecture]
  - [DR-0023 Result definition][decision-result-type-definition]
  - [DR-0028 error channel strategy][decision-error-channel-policy]
  - [DR-0029 MapBackend](../../decisions/dr-0029-mapbackend-strategy.md)
  - [DR-0030 DepKey policy][decision-dependency-key-policy]
  - [DR-0031 Field capability absorption (no facade)][decision-031-field-capability-absorption]
  - [DR-0032 Python-portability boundary][decision-032-python-portability-boundary]
  - [DR-0033 cycle policy][decision-dependency-cycle-policy]
  - [DR-0040 package topology][decision-package-topology]
  - [DR-0041 package
    ontology](../../decisions/dr-0041-mece-package-ontology-and-extension-modes.md)

---

## Code Quick Lookup

### Exception Handling

```python
## DR-0007: inherit from Error
from di_effect_core.injector.variants.core import Injector
from di_effect_core.exceptions.base import Error
from di_effect_core.exceptions.resolution.missing import DependencyNotFoundError


class Database:
    pass


injector = Injector()

try:
    injector.resolve(Database)  # missing registration
except DependencyNotFoundError as e:
    assert isinstance(e, Error)
    suggestions = e.context.get("suggestions", [])
```

### Registry Utilities

```python
from di_effect_core.keys.core import TypeKey
from di_effect_core.registry.builder import RegistryBuilder
from di_effect_core.registry.scope import Scope


class Database:
    pass


builder = RegistryBuilder()
builder.register(TypeKey(Database), lambda: Database(), scope=Scope.SINGLETON)
registry = builder.freeze()  # prevent further mutation
```

### Diagnostics and Plan Cache

```python
from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.variants.core import Injector

config = DIConfig(plan_cache_policy="compatible", plan_cache_auto_prune=True)
injector = Injector(config=config)
stats = injector.plan_cache_stats()
pruned = injector.plan_cache_prune()
injector.plan_cache_clear()
snapshot = injector.diagnostics()
plan_snapshot = injector.plan_cache_snapshot()
```

```text
di-effect doctor graph --factory module:build_injector
di-effect doctor graph --mermaid -
di-effect doctor graph --graph-json build/artifacts/graph.json --strong-only
di-effect doctor graph --edges-summary
di-effect doctor plan
di-effect doctor plan --json
di-effect doctor plan --check
di-effect doctor plan --prune
di-effect doctor plan --prune-strict
di-effect doctor plan --filter incompatible
di-effect doctor plan --export build/runtime/tool-cache/di-effect/plan_cache.json
di-effect doctor plan --import build/runtime/tool-cache/di-effect/plan_cache.json
```

### Dependency Annotation Validation

```python
from di_effect_core.computation.core import Computation
from di_effect_core.markers.injection import Inject, Param
from di_effect_core.result.base import Result


class Repo:
    pass


def handler(repo: Inject[Repo], limit: Param[int], missing) -> Result[Exception, str]:
    _ = missing
    return Result.success("ok")


report = Computation.from_function(handler, strict=False).validate_dependencies()
assert report.ok is False
```

### Circular Dependencies

```python
## B-3: Lazy[T]
from typing import Any
from di_effect_core.runtime.lazy import Lazy
from di_effect_core.markers.injection import Inject


class OrderService:
    def find_by_user(self, user_id: int) -> Any:
        return []


class UserService:
    def __init__(self, order_service: Lazy[Inject["OrderService"]]) -> None:
        self.order_service = order_service  # deferred resolution

    def get_orders(self, user_id: Any) -> Any:
        return self.order_service.get().find_by_user(user_id)
```

### Lifecycle

```python
## B-5: Lifecycle hooks
from typing import Any


def create_connection(*_args: Any, **_kwargs: Any) -> Any:
    class _Conn:
        def __init__(self) -> None:
            self.closed = False

        def close(self) -> Any:
            self.closed = True

    return _Conn()


class Database:
    def __post_init__(self) -> Any:
        """Called after injection."""
        self.conn = create_connection("postgres://")

    def __pre_destroy__(self) -> Any:
        """Cleanup before disposal."""
        self.conn.close()
```

### Visualization

```python
from di_effect_core.injector.variants.core import Injector


class TextFormatter:
    def format(self, stats) -> str:
        return (
            "Dependency Graph Statistics:\n"
            f"Nodes: {stats.node_count}\n"
            f"Edges: {stats.edge_count}\n"
            f"DAG: {stats.is_dag}"
        )


injector = Injector()

## DR-0018: Mermaid/JSON
mermaid = injector.dependency_graph.to_mermaid(include_lazy=False)
graph_json = injector.dependency_graph.to_json(include_lazy=True)

## DR-0018: Graph statistics (Return, Don't Print)
stats = injector.dependency_graph.get_statistics()
## User-side formatting/output (core returns data only)
formatted = TextFormatter().format(stats)
```

### Monitoring

```python
## DR-0015: OpenTelemetry (extension-only)
from di_effect_core.hooks.core import HookManager
from di_effect_core.injector.variants.core import Injector
from di_effect_observability.plugins.opentelemetry import OpenTelemetryPlugin

hooks = HookManager()
hooks.register(OpenTelemetryPlugin(service_name="my-app"))
injector = Injector(hooks=hooks)
## -> the injector's resolutions are traced
```

---

## Concurrency Model

### Single-threaded - default

```python
from di_effect_core.injector.variants.core import Injector

injector = Injector()  # no locks, fastest
```

### Multi-threaded

```python
from di_effect_core.injector.variants.threading import ThreadSafeInjector

injector = ThreadSafeInjector()  # DR-0012: lock-free reads + scope write locks
```

### Async

```python
from typing import Any
from di_effect_core.injector.variants.asyncio import AsyncInjector
from di_effect_core.runtime.di import di
from di_effect_core.markers.injection import Inject
from di_effect_core.result.base import Result
from di_effect_core.registry.scope import Scope


class Database:
    pass


class Cache:
    pass


async_injector = AsyncInjector()  # DR-0010
async_injector.register(Database, lambda: Database(), scope=Scope.SINGLETON)
async_injector.register(Cache, lambda: Cache(), scope=Scope.SINGLETON)


@di.injectable
async def handler(db: Inject[Database], cache: Inject[Cache]) -> Result[Exception, str]:
    _ = cache
    return Result.success(f"ready:{db.__class__.__name__}")


async def run_async() -> Any:
    result = await async_injector.run(handler)
    async_message = result.fold(
        lambda error: f"Error: {error}",
        lambda value: f"Value: {value}",
    )
    # db, cache resolved concurrently (asyncio.gather)
    _ = async_message
```

---

## Performance Notes

| Optimization            | Notes                                                                         |
| ----------------------- | ----------------------------------------------------------------------------- |
| Signature cache         | Cached signature analysis (DR-0006; [Benchmark Guide](../perf/benchmarks.md)) |
| Progressive compilation | Plan reuse (DR-0013; [Benchmark Guide](../perf/benchmarks.md))                |
| GlobalCache (optional)  | Cross-injector reuse (DR-0016)                                                |
| Async concurrency       | I/O-bound overlap via AsyncInjector (DR-0010)                                 |

---

## Quick Navigation

| Need              | Document                                                                                |
| ----------------- | --------------------------------------------------------------------------------------- |
| Quick start       | [Framework overview](../../architecture/framework-overview.md)                          |
| Architecture      | [Architecture Layers and DSL](../../architecture/architecture-layers.md)                |
| Type system       | [Core Type System Specification](../../architecture/type-system.md)                     |
| Implementation    | [Core Type Implementation](../../architecture/implementation-reference.md)              |
| Advanced features | [Compilation Optimization and Caching](../../architecture/lifecycle-and-diagnostics.md) |
| Commands          | [Command reference](runbook-registry.md)                                                |
| DR decisions      | [Decision Records](../../decisions/README.md)                                           |

- **App-layer minimization**: see [Enterprise positioning](../usage/enterprise-positioning.md) and
  [Core Code Examples - Application Patterns](../usage/application-patterns.md).
- **Spec pipeline** (an application-level pattern, not a package API): SystemSpec -> validate ->
  compile; see
  [SystemSpec and Pipeline Patterns](../usage/application-patterns/system-spec-and-pipeline-patterns.md).

[decision-dependency-cycle-policy]: ../../decisions/dr-0033-dependency-cycle-policy.md
[decision-dependency-key-policy]: ../../decisions/dr-0030-dependency-key-policy.md
[decision-di-run-return]: ../../decisions/dr-0004-di-run-return.md
[decision-effect-five-layer]: ../../decisions/dr-0002-effect-five-layer.md
[decision-error-channel-policy]: ../../decisions/dr-0028-error-channel-policy.md
[decision-package-topology]: ../../decisions/dr-0040-package-topology-and-canonical-host-convergence.md
[decision-result-type-definition]: ../../decisions/dr-0023-result-type-definition.md
[decision-type-variable-management]: ../../decisions/dr-0009-type-variable-management.md
[decision-020-enterprise-architecture]: ../../decisions/dr-0020-enterprise-architecture.md
[decision-031-field-capability-absorption]: ../../decisions/dr-0031-field-capability-absorption.md
[decision-032-python-portability-boundary]: ../../decisions/dr-0032-python-portability-boundary.md
[implementation-injector-async]: ../../../examples/core/dependency_injection/injector_async.py
[implementation-injector-basics]: ../../../examples/core/dependency_injection/injector_basics.py
