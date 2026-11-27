---
subject: di-effect:guides:reference:developer-cheatsheet
role: reference
state: active
relations:
  part_of: README.md
---

# Developer Cheat Sheet

**Quick reference** | Print this page for day-to-day development

## Core Concepts - 30-Second Version

```python
from di_effect_core.result.base import Result
from di_effect_core.runtime.effect import Effect
from di_effect_core.injector.variants.core import Injector


class Database:
    pass


## Result[E, T] - type-safe error handling
result = Result.success(42).map(lambda x: x * 2)  # Success(84)
result = Result.failure(ValueError("error")).map(
    lambda x: x * 2
)  # Failure(ValueError('error'))
## Result core: map/flat_map/map_error/or_else/fold + sequence/traverse
## Result extensions: di_effect_core.result.combinators (map_or/map_or_else, apply, zip/zip_with, swap, ensure)
## Result inspections: di_effect_core.result.inspectors (inspect_success/inspect_failure)

## Effect[R, E, T] - pure composition with explicit ctx + Result
effect = Effect.pure(42).flat_map(lambda x: Effect.pure(x * 2))
result = effect.run({})  # Result[Exception, int]
effect_message = result.fold(
    lambda error: f"Error: {error}",
    lambda value: f"Value: {value}",
)

## Injector - dependency injection
injector = Injector()
injector.register(Database, lambda: Database())
db = injector.resolve(Database)
```

---

## Module Imports

```python
## Exceptions
from di_effect_core.exceptions.base import Error
from di_effect_core.exceptions.resolution.missing import DependencyNotFoundError

## Result
from di_effect_core.result.base import Result

## Effect
from di_effect_core.runtime.effect import Effect

## Computation
from di_effect_core.computation.core import Computation

## Injector
from di_effect_core.injector.variants.core import Injector
from di_effect_core.registry.scope import Scope
from di_effect_core.injector.variants.threading import ThreadSafeInjector
from di_effect_core.injector.variants.asyncio import AsyncInjector

## Dependency graph
from di_effect_core.graph.core import DependencyGraph

## Lazy
from di_effect_core.runtime.lazy import Lazy

## Module namespaces
import di_effect_core.injector.variants.threading as threading_injector_module
import di_effect_core.runtime.lazy as lazy_module

## Keep symbols visible for quick reference tools.
_imports = (
    Error,
    DependencyNotFoundError,
    Result,
    Effect,
    Computation,
    Injector,
    Scope,
    ThreadSafeInjector,
    AsyncInjector,
    DependencyGraph,
    Lazy,
    threading_injector_module,
    lazy_module,
)
```

---

## Common Patterns

### Register Dependencies

```python
from di_effect_core.injector.variants.core import Injector
from di_effect_core.registry.scope import Scope


class Database:
    def __init__(self, conn: str) -> None:
        self.conn = conn


class Logger:
    pass


class RequestContext:
    pass


class TenantState:
    pass


## Create an Injector
injector = Injector()

## SINGLETON (default)
injector.register(Database, lambda: Database("conn"))

## TRANSIENT (new instance each time)
injector.register(Logger, lambda: Logger(), scope=Scope.TRANSIENT)

## REQUEST (request scope)
injector.register(RequestContext, lambda: RequestContext(), scope=Scope.REQUEST)

## SESSION (session scope)
injector.register(TenantState, lambda: TenantState(), scope=Scope.SESSION)
```

### Resolve Dependencies

```python
from typing import Any
from di_effect_core.injector.variants.core import Injector
from di_effect_core.markers.injection import Param
from di_effect_core.result.base import Result


class Database:
    pass


class Cache:
    pass


## Create an Injector
injector = Injector()
injector.register(Database)
injector.register(Cache)

## Resolve directly
db = injector.resolve(Database)

## Resolve in batch
resolved_dependencies = injector.resolve_all({"db": Database, "cache": Cache})

## Pass a call-time argument (use run)
test_config = object()


def handler(config: Param[Any]) -> Result[Exception, Any]:
    return Result.success(config)


result = injector.run(handler, config=test_config)
```

### Circular Dependencies

```python
from typing import Any
from di_effect_core.runtime.lazy import Lazy
from di_effect_core.markers.injection import Inject


## Incorrect: direct cycle
class A1:
    def __init__(self, b: Inject["B1"]) -> None:
        self.b = b


class B1:
    def __init__(self, a: Inject[A1]) -> None:
        self.a = a


## Correct: break the cycle with Lazy
class A:
    def __init__(self, b: Lazy[Inject["B"]]) -> None:
        self.b = b

    def use_b(self) -> Any:
        return self.b.get().method()  # deferred resolve


class B:
    def __init__(self, a: Inject[A]) -> None:
        self.a = a
```

---

## CLI Troubleshooting

- Plugin health: `di-effect doctor plugins --check` for a non-zero exit on failures.
- Plugin debug: `di-effect doctor plugins --verbose` or `--json` for structured output.
- Graph export: `di-effect doctor graph --strong-only` for strong edges only.
- Graph summary: `di-effect doctor graph --edges-summary` for strong/lazy counts.
- Plan cache: `di-effect doctor plan` (`--json`, `--check`, `--prune`, `--prune-strict`, `--filter`,
  `--export`, `--import`).
- Plugin scaffold: `di-effect init --plugin-name <name>`; add `--dry-run` to preview before
  writing; add `--force` to overwrite.

The [command reference](runbook-registry.md) lists every command.

---

## App-Layer Minimization - Quick Picks

**SSOT**: [Application-Layer Minimization Patterns - SSOT][guide-enterprise-positioning]

- **Module packs**: use `register_<domain>(registry)` functions for reusable registration bundles.
- **Typed config adapter**: inject a single `Config` object; avoid raw env dicts in app code.
- **DepKey alias map**: explicit TypeKey \<-> NameKey bridge to cut glue code.
- **Provider templates**: reuse lifecycle-aware providers (`__post_init__` / `__pre_destroy__`).
- **Result pipelines**: compose business flow with Result combinators, not try/except ladders.
- **Hooks diagnostics**: core emits data-only hooks; extensions format/export.
- **Registry overlays**: base + environment override packs with `override=True`.

**Continued**:

- **Optional adapters**: integrations live in extensions, lazy-loaded per
  [DR-0025](../../decisions/dr-0025-optional-dependencies.md).
- **Test harness packs**: shared `build_test_injector()` helpers with overrides.
- **Package reuse**: prefer cachetools/tenacity/structlog/toolz over bespoke utilities.
- **Provider manifests**: declare ProviderSpec lists and loop-register (data-driven, diff-friendly).
- **Hook packs**: aggregate hookimpls into one plugin and register once.
- **Bootstrap blueprint**: explicit build_injector(spec) for one-line app startup.
- **SystemSpec**: merge spec data, then compile to Injector (diffable composition root).

**Continued**:

- **Spec validation**: deterministic checks before compile to avoid runtime surprises.
- **Spec packs**: reusable SystemSpec builders for pure data composition.
- **Spec order**: merge base -> env -> test explicitly; use override=True for conflicts.
- **Spec fingerprint cache**: compute deterministic hash and reuse compiled injectors.

---

## Testing Patterns

### Unit Test

```python
from typing import Any
from di_effect_core.injector.variants.core import Injector


class Database:
    pass


def test_singleton() -> Any:
    injector = Injector()
    injector.register(Database, lambda: Database())

    db1 = injector.resolve(Database)
    db2 = injector.resolve(Database)

    assert db1 is db2  # Singleton
```

### Mock Injection

```python
from typing import Any
from di_effect_core.injector.variants.core import Injector
from di_effect_core.markers.injection import Inject


class Database:
    pass


class MockDatabase(Database):
    pass


class UserService:
    def __init__(self, db: Inject[Database]) -> None:
        self.db = db


def test_with_mock() -> Any:
    injector = Injector()
    injector.register(Database, lambda: MockDatabase())
    injector.register(UserService)

    service = injector.resolve(UserService)
    assert isinstance(service.db, MockDatabase)
```

### Exception Test

```python
from typing import Any
import pytest
from di_effect_core.injector.variants.core import Injector
from di_effect_core.exceptions.resolution.missing import DependencyNotFoundError


class NonExistent:
    pass


def test_not_found() -> Any:
    injector = Injector()

    with pytest.raises(DependencyNotFoundError) as exc:
        injector.resolve(NonExistent)

    assert "suggestions" in exc.value.context
```

---

## Integration Test Environment

Integration tests always run. By default the connector tests use deterministic stubs; set
`DI_EFFECT_IT_REAL=1` and provide env vars to enable real connectors.

| Env var                         | Purpose                                                 | Example                                                                             |
| ------------------------------- | ------------------------------------------------------- | ----------------------------------------------------------------------------------- |
| DI_EFFECT_IT_REAL               | Enable real integration connectors (default uses stubs) | 1                                                                                   |
| DI_EFFECT_IT_POSTGRES_DSN       | PostgreSQL DSN                                          | postgres://admin:SET_ME@localhost:5432/db                                           |
| DI_EFFECT_IT_MYSQL_HOST         | MySQL host                                              | localhost                                                                           |
| DI_EFFECT_IT_MYSQL_USER         | MySQL user                                              | admin                                                                               |
| DI_EFFECT_IT_MYSQL_PASSWORD     | MySQL password                                          | SET_ME                                                                              |
| DI_EFFECT_IT_MYSQL_DATABASE     | MySQL database                                          | app_db                                                                              |
| DI_EFFECT_IT_MYSQL_PORT         | MySQL port                                              | 3306                                                                                |
| DI_EFFECT_IT_MSSQL_DSN          | MSSQL DSN                                               | Driver=ODBC Driver 17 for SQL Server;Server=localhost;Database=db;UID=sa;PWD=SET_ME |
| DI_EFFECT_IT_DUCKDB_PATH        | DuckDB file path                                        | ./var/data/duckdb/warehouse.duckdb                                                  |
| DI_EFFECT_IT_REDIS_URL          | Redis URL                                               | redis://localhost:6379/0                                                            |
| DI_EFFECT_IT_KAFKA_BOOTSTRAP    | Kafka bootstrap                                         | localhost:9092                                                                      |
| DI_EFFECT_IT_RABBITMQ_URL       | RabbitMQ URL                                            | amqp://admin:SET_ME@localhost:5672                                                  |
| DI_EFFECT_IT_DOLPHINDB_URL      | DolphinDB URL                                           | localhost:8848                                                                      |
| DI_EFFECT_IT_DOLPHINDB_USER     | DolphinDB user                                          | admin                                                                               |
| DI_EFFECT_IT_DOLPHINDB_PASSWORD | DolphinDB password                                      | SET_ME                                                                              |

Notes:

- Stubs are used unless `DI_EFFECT_IT_REAL=1` is set. A connector test skips only when its
  `DI_EFFECT_IT_SKIP_*` variable is set.
- E2E tests are deselected unless `DI_EFFECT_IT_REAL=1` and required service env vars are set.
- Optional dependencies must be installed for the corresponding connector.
- Redis URL can target Redis-protocol engines (for example, Dragonfly).
- See [`tools/integration/integration.env`][config-env-integration-example] for the local values
  of the integration stack.

---

## Debugging Tips

### Inspect Dependency Graph

```python
from di_effect_core.injector.variants.core import Injector

## Create an Injector
injector = Injector()

## Statistics (Return, Don't Print)
stats = injector.dependency_graph.get_statistics()
stats_snapshot = stats.to_dict()

## Export Mermaid/JSON
mermaid = injector.dependency_graph.to_mermaid(include_lazy=False)
graph_json = injector.dependency_graph.to_json(include_lazy=True)
```

### Detect Cycles

```python
from di_effect_core.injector.variants.core import Injector

## Create an Injector
injector = Injector()

cycles = injector.dependency_graph.detect_cycles()
if cycles:
    cycle_count = len(cycles)
    cycle_summaries = [" -> ".join(t.__name__ for t in cycle) for cycle in cycles]
```

### Error Diagnostics

```python
from di_effect_core.injector.variants.core import Injector
from di_effect_core.exceptions.resolution.missing import DependencyNotFoundError


class DatabaseService:
    pass


class Database:
    pass


## Create an Injector
injector = Injector()
injector.register(DatabaseService, lambda: DatabaseService())

try:
    injector.resolve(Database)  # missing registration with a close registered key
except DependencyNotFoundError as e:
    error_message = e.message
    suggestions = e.context.get("suggestions", [])
    # Output: Did you mean: ['DatabaseService']
```

---

## Performance Tuning

### Progressive Compilation

```python
from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.variants.core import Injector
from di_effect_core.result.base import Result

## DR-0013: progressive compilation targets (see Benchmark Guide)
injector = Injector(config=DIConfig(auto_compile=True))


def handler() -> Result[Exception, int]:
    return Result.success(1)


## Call 1-2: interpreted (cold)
injector.run(handler).fold(lambda error: None, lambda value: None)

## Call 3+: compiled (warm)
injector.run(handler).fold(lambda error: None, lambda value: None)
```

### Async Concurrency

```python
from typing import Any
from di_effect_core.injector.variants.asyncio import AsyncInjector
from di_effect_core.runtime.di import di
from di_effect_core.markers.injection import Inject
from di_effect_core.registry.scope import Scope
from di_effect_core.result.base import Result


class Database:
    pass


class Cache:
    pass


## DR-0010: asyncio.gather for concurrent resolution
async_injector = AsyncInjector()
async_injector.register(Database, lambda: Database(), scope=Scope.SINGLETON)
async_injector.register(Cache, lambda: Cache(), scope=Scope.SINGLETON)


@di.injectable
async def handler(db: Inject[Database], cache: Inject[Cache]) -> Result[Exception, str]:
    _ = cache
    return Result.success(f"ready:{db.__class__.__name__}")


async def run_request() -> Any:
    # db and cache resolved concurrently
    result = await async_injector.run(handler)
    result.fold(lambda error: None, lambda value: None)
```

---

## Concurrency Safety

### Single-threaded - default

```python
from di_effect_core.injector.variants.core import Injector

injector = Injector()  # no locks, fastest
```

### Multi-threaded

```python
from typing import Any
from di_effect_core.injector.variants.threading import ThreadSafeInjector
from di_effect_core.registry.scope import Scope
import threading


class Database:
    pass


## DR-0012: lock-free reads + scope write locks
injector = ThreadSafeInjector()

injector.register(Database, lambda: Database(), scope=Scope.SINGLETON)


def worker() -> Any:
    db = injector.resolve(Database)
    _ = db


threads = [threading.Thread(target=worker) for _ in range(4)]
for t in threads:
    t.start()
for t in threads:
    t.join()
```

### Async

```text
## DR-0010: AsyncInjector + ScopeManager + contextvars
async_injector = AsyncInjector()
result = await async_injector.run(handler)
```

---

## DR Quick Index

| DR  | Decision                    | Code Surface                         |
| --- | --------------------------- | ------------------------------------ |
| 001 | Immutability                | `attrs.frozen`                       |
| 002 | Five-layer architecture     | effect/computation/injector layering |
| 003 | Effect standardization      | Result + Effect + Computation        |
| 004 | Injector.run returns Result | `def run() -> Result[E, T]`          |
| 005 | Scope management            | Scope/ScopeManager                   |
| 010 | AsyncInjector               | `asyncio.gather`                     |
| 012 | ThreadSafeInjector          | lock-free reads + scope write locks  |
| 013 | Progressive compilation     | `DIConfig.compile_threshold`         |
| 018 | Mermaid + JSON              | `to_mermaid()`, `to_json()`          |

---

## Common Pitfalls

### Incorrect flat_map Return Type

```python
from typing import Callable, Any
from di_effect_core.runtime.effect import Effect


## Incorrect: returns Result instead of Effect
def flat_map_incorrect(effect: Effect, f: Callable) -> Any:
    ctx = {}
    return effect._fn(ctx).map(
        lambda value: f(value)._fn(ctx)
    )  # loses Effect structure


## Correct: returns Effect[R, E, U]
def flat_map_correct(effect: Effect, f: Callable) -> Effect:
    def _chained(ctx: Any) -> Any:
        result = effect._fn(ctx)
        if result.is_success():
            return f(result.value)._fn(ctx)
        return result

    return Effect(_chained)
```

### Forgot to Cache Signatures

```python
from typing import Any
import inspect
from functools import cache


## Incorrect: reflect every time (slow)
def analyze_uncached(fn: Any) -> Any:
    return inspect.signature(fn)


## Correct: cached
@cache
def analyze(fn: Any) -> Any:
    return inspect.signature(fn)  # cached (see Benchmark Guide)
```

### REQUEST Dependency Leakage

```python
import asyncio
from typing import Any
from di_effect_core.injector.variants.asyncio import AsyncInjector
from di_effect_core.registry.scope import Scope


class UserService:
    def __init__(self) -> None:
        self.calls = 0

    async def do_something(self) -> None:
        await asyncio.sleep(0)
        self.calls += 1


## Incorrect: use REQUEST outside scope
async def run_request_flow() -> Any:
    async_injector = AsyncInjector()
    async_injector.register(UserService, lambda: UserService(), scope=Scope.REQUEST)

    async with async_injector.scope(user_id=123):
        service = await async_injector.resolve(UserService)

    # Outside scope (incorrect)
    # await service.do_something() # user_id already invalid

    # Correct: complete work inside scope
    async with async_injector.scope(user_id=123):
        service = await async_injector.resolve(UserService)
        await service.do_something()
```

---

## Coding Conventions

### Naming

```python
from typing import Any
from di_effect_core.types import R, E, T

## Type variables
## R/E/T use centralized registry (import from di_effect_core.types)
TypeVars = (R, E, T)


## Private methods
def _cached_signature() -> Any:  # underscore prefix
    return None


## Magic methods
def __post_init__() -> Any:  # lifecycle
    return None


def __pre_destroy__() -> Any:
    return None
```

### Docstring Format

```python
from typing import Type, TypeVar

T = TypeVar("T")


def resolve(self, dep_type: Type[T]) -> T:
    """Resolve a dependency.

    Args:
        dep_type: Dependency type.

    Returns:
        T: Dependency instance.

    Raises:
        DependencyNotFoundError: Dependency not registered.

    Example:
        >>> db = injector.resolve(Database)
    """
```

The `lint` session checks docstrings against the Google convention (`[lint.pydocstyle]` in
`.config/checks/ruff/ruff.toml`).

---

## Quick Links

- **Docs**: [Documentation index](../../README.md)
- **Overview**: [Framework overview](../../architecture/framework-overview.md)
- **Implementation**: [Core Type Implementation](../../architecture/implementation-reference.md)
- **DR decisions**: [Decision Records](../../decisions/README.md)

[config-env-integration-example]: ../../../tools/integration/integration.env
[guide-enterprise-positioning]: ../usage/enterprise-positioning.md
