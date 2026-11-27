---
subject: di-effect:guides:usage:migration-guide
role: how-to
state: active
relations:
  part_of: README.md
---

# Migration Guide

This guide shows how registrations and injection written for dependency-injector, injector or
pinject look in `di-effect-core`, and what changed inside di-effect since version 0.3. The snippets
for the other libraries illustrate their APIs; the di-effect snippets run as written.

## What di-effect-core Provides

- Explicit registration and three injector variants: `Injector`, `ThreadSafeInjector` and
  `AsyncInjector`.
- `Result` for expected failures and `Effect` for composition.
- Events through hooks. `di-effect-observability` has logging, metrics and OpenTelemetry plugins.
- Plan compilation: on the second run of a computation the injector compiles a plan for it, and
  later runs execute the cached plan
  ([DR-0013](../../decisions/dr-0013-progressive-compilation.md)).

For a large code base, [Application Patterns](application-patterns.md) shows how to keep the
registrations small and explicit.

## Changes Since 0.3

- **Explicit markers.** `Inject`, `Param`, `Value` and `ConfigKey` mark how a parameter is filled.
- **Result-only computations.** A function given to `Computation.from_function` returns a `Result`.
  Use `Computation.from_pure` or `di.pure` for a function that returns a plain value.
- **Bound DI facade.** `di.use(Injector())` returns a facade bound to that injector. Assign it, for
  example `bound = di.use(Injector())`, before `@bound.register`, `bound.resolve` or `bound.run`.
- **Explicit map backend.** Use `select_map_backend(...)` with `map_backend(selection=...)`, or pass
  `map_backend_selection` to `Computation`.
- **Explicit config sources.** Build the sources with `build_config_sources()` of
  `di_effect_stdlib.config.sources.core`.
- **Explicit config loaders.** Build the loaders with `build_config_loaders()` and pass them to
  `load_config_file()` or `load_config()`.
- **Plan cache policy.** `DIConfig(plan_cache_policy="valid")`, the default, prunes only invalid
  plans. `DIConfig(plan_cache_policy="compatible")` prunes every plan compiled under an older
  registry or graph version. With `DIConfig(plan_cache_auto_prune=True)` the injector prunes
  whenever `plan_cache_snapshot()` is taken, and it emits `di.plan.prune` when it removed a plan.
- **Plan check.** `di-effect doctor plan --factory module:attribute --check` takes that snapshot
  from the injector the factory returns and exits non-zero when a cached plan is incompatible.
- **Plugin manifests.** A hook plugin may expose `manifest()`. `HookManager.register` checks what
  it returns and raises `ContractError` for an invalid manifest. Build the manifest with
  `di_effect_core.hooks.plugins.Manifest`; its `validate()` returns the issues.
  `di-effect doctor plugins --check` exits non-zero when a CLI plugin fails to load or is invalid.

## From dependency-injector

### Registration

dependency-injector:

```python
from dependency_injector import containers, providers


class Database:
    def __init__(self, host: str, port: int) -> None:
        self.host = host
        self.port = port


class UserService:
    def __init__(self, db: Database) -> None:
        self.db = db


class Container(containers.DeclarativeContainer):
    config = providers.Configuration()

    database = providers.Singleton(Database, host=config.db.host, port=config.db.port)

    user_service = providers.Factory(UserService, db=database)
```

di-effect-core:

```python
from di_effect_core.injector.variants.core import Injector
from di_effect_core.registry.scope import Scope


class Database:
    def __init__(self, host: str, port: int) -> None:
        self.host = host
        self.port = port


class UserService:
    def __init__(self, db: Database) -> None:
        self.db = db


config = {"db": {"host": "host", "port": 5432}}

di = Injector()

# providers.Singleton
di.register(
    Database,
    lambda: Database(host=config["db"]["host"], port=config["db"]["port"]),
    scope=Scope.SINGLETON,
)

# providers.Factory
di.register(
    UserService, lambda: UserService(db=di.resolve(Database)), scope=Scope.TRANSIENT
)

assert di.resolve(UserService) is not di.resolve(UserService)
assert di.resolve(UserService).db is di.resolve(Database)
```

### Injection

dependency-injector, with the container above:

```python
from dependency_injector.wiring import Provide, inject


@inject
def get_user(
    user_id: int, service: UserService = Provide[Container.user_service]
) -> User:
    return service.get_user(user_id)
```

di-effect-core:

```python
from di_effect_core.computation.core import Computation
from di_effect_core.injector.variants.core import Injector
from di_effect_core.markers.injection import Inject, Param
from di_effect_core.result.base import Result


class User:
    def __init__(self, user_id: int) -> None:
        self.user_id = user_id


class UserService:
    def get_user(self, user_id: int) -> User:
        return User(user_id)


di = Injector()
di.register(UserService, lambda: UserService())


# Option 1: a Computation; the injector fills `service`, the caller passes `user_id`
@Computation.from_function
def get_user_via_computation(
    user_id: Param[int],
    service: Inject[UserService],
) -> Result[Exception, User]:
    return Result.success(service.get_user(user_id))


result = di.run(get_user_via_computation, user_id=123)
assert result.unwrap().user_id == 123


# Option 2: resolve by hand
def get_user_manual(user_id: int) -> User:
    service = di.resolve(UserService)
    return service.get_user(user_id)


assert get_user_manual(7).user_id == 7
```

### Configuration

The core has no counterpart of `providers.Configuration`. `di-effect-stdlib` has a typed
configuration class and a loader: see "Layered BaseConfig Loader" in
[Application Patterns](application-patterns.md). Register the loaded object like any other
dependency.

### What Changes

- A container class becomes an `Injector` instance.
- `providers.Singleton` becomes `register(..., scope=Scope.SINGLETON)`.
- `providers.Factory` becomes `register(..., scope=Scope.TRANSIENT)`.
- `@inject` goes: use a `Computation`, or resolve by hand.

## From injector

### Registration And Constructor Injection

injector:

```python
from injector import Injector, singleton, provider, Module


class Database:
    def __init__(self, host: str) -> None:
        self.host = host


class UserService:
    def __init__(self, db: Database) -> None:
        self.db = db


class AppModule(Module):
    @singleton
    @provider
    def provide_database(self) -> Database:
        return Database(host="host")

    @provider
    def provide_user_service(self, db: Database) -> UserService:
        return UserService(db=db)


injector = Injector([AppModule()])
```

```python
from injector import inject, Injector


class UserService:
    pass


class UserController:
    @inject
    def __init__(self, service: UserService) -> None:
        self.service = service


injector = Injector()
# Auto-inject
controller = injector.get(UserController)
```

di-effect-core:

```python
from di_effect_core.injector.variants.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.registry.scope import Scope
from di_effect_core.runtime.di import di


class Database:
    def __init__(self, host: str) -> None:
        self.host = host


class UserService:
    def __init__(self, db: Inject[Database]) -> None:
        self.db = db


injector = Injector()

# @singleton @provider
injector.register(Database, lambda: Database(host="host"), scope=Scope.SINGLETON)

# A class registered without a factory is built through its constructor;
# the injector fills the parameters marked Inject[...].
injector.register(UserService, scope=Scope.TRANSIENT)

service = injector.resolve(UserService)
assert service.db is injector.resolve(Database)


# The same registration as a class decorator, through the bound facade
bound = di.use(injector)


@bound.register
class UserController:
    def __init__(self, service: Inject[UserService]) -> None:
        self.service = service


controller = injector.resolve(UserController)
assert isinstance(controller.service, UserService)
```

A constructor parameter without a marker is not filled.

### Provider Methods

injector:

```python
from injector import Module, provider, singleton


class Config:
    def __init__(self, db_host: str, pool_size: int) -> None:
        self.db_host = db_host
        self.pool_size = pool_size


class Database:
    def __init__(self, host: str, pool_size: int) -> None:
        self.host = host
        self.pool_size = pool_size


class DatabaseModule(Module):
    @singleton
    @provider
    def provide_database(self, config: Config) -> Database:
        return Database(host=config.db_host, pool_size=config.pool_size)
```

di-effect-core, where a provider is a function and the injector fills its marked parameters:

```python
from di_effect_core.injector.variants.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.registry.scope import Scope


class Config:
    def __init__(self, db_host: str = "host", pool_size: int = 5) -> None:
        self.db_host = db_host
        self.pool_size = pool_size


class Database:
    def __init__(self, host: str, pool_size: int) -> None:
        self.host = host
        self.pool_size = pool_size


def create_database(config: Inject[Config]) -> Database:
    return Database(host=config.db_host, pool_size=config.pool_size)


di = Injector()
di.register(Config, lambda: Config())
di.register(Database, create_database, scope=Scope.SINGLETON)

assert di.resolve(Database).pool_size == 5
```

### What Changes

- A `Module` class becomes `register()` calls.
- `@provider` and `@inject` go; a provider method becomes a function or a lambda.
- `@singleton` becomes `scope=Scope.SINGLETON`.
- `injector.get(...)` becomes `resolve(...)`.

## From pinject

### Binding

pinject:

```python
import pinject


class Database:
    pass


class DatabaseSpec(pinject.BindingSpec):
    def configure(self, bind):
        bind("database", to_class=Database, in_scope=pinject.SINGLETON)


obj_graph = pinject.new_object_graph(binding_specs=[DatabaseSpec()])
```

di-effect-core:

```python
from di_effect_core.injector.variants.core import Injector
from di_effect_core.registry.scope import Scope


class Database:
    pass


di = Injector()
di.register(Database, scope=Scope.SINGLETON)
assert di.resolve(Database) is di.resolve(Database)
```

### Implicit Binding

pinject:

```python
import pinject


class Database:
    pass


class UserService:
    def __init__(self, database):  # pinject matches the argument name to the class
        self.database = database


obj_graph = pinject.new_object_graph()
service = obj_graph.provide(UserService)
```

di-effect-core registers every class and marks every injected parameter. Resolving a class whose
dependency is not registered raises `DependencyNotFoundError`:

```python
from di_effect_core.exceptions.resolution.missing import DependencyNotFoundError
from di_effect_core.injector.variants.core import Injector
from di_effect_core.markers.injection import Inject


class Database:
    pass


class UserService:
    def __init__(self, database: Inject[Database]) -> None:
        self.database = database


di = Injector()
di.register(UserService)

try:
    di.resolve(UserService)
except DependencyNotFoundError as exc:
    assert "Database" in str(exc)

di.register(Database)
service = di.resolve(UserService)
assert isinstance(service.database, Database)
```

### What Changes

- A `BindingSpec` becomes `register()` calls.
- Every dependency is declared: a registration for the class, a marker on the parameter.
- `in_scope=pinject.SINGLETON` becomes `scope=Scope.SINGLETON`.
- `provide(...)` becomes `resolve(...)`.

## Async, Effects And Threads

### Async

`AsyncInjector` accepts a coroutine function as a factory, and its `resolve` is a coroutine
([DR-0010](../../decisions/dr-0010-async-processing.md)).

```python
import asyncio

from di_effect_core.injector.variants.asyncio import AsyncInjector
from di_effect_core.registry.scope import Scope


class Database:
    def __init__(self) -> None:
        self.connected = False

    async def connect(self) -> None:
        await asyncio.sleep(0)
        self.connected = True


async def create_async_db() -> Database:
    db = Database()
    await db.connect()
    return db


async def run_async_flow() -> Database:
    di = AsyncInjector()
    di.register(Database, create_async_db, scope=Scope.SINGLETON)
    return await di.resolve(Database)


assert asyncio.run(run_async_flow()).connected
```

### Effects

Effects are optional: an application can use the injector alone. A computation can compose effects
and return the result of running them.

```python
from di_effect_core.computation.core import Computation
from di_effect_core.injector.variants.core import Injector
from di_effect_core.markers.injection import Inject, Param
from di_effect_core.result.base import Result
from di_effect_core.runtime.effect import Effect


class User:
    def __init__(self, user_id: int) -> None:
        self.id = user_id


class Order:
    def __init__(self, order_id: int) -> None:
        self.order_id = order_id


class UserService:
    def get_user(self, user_id: int) -> User:
        return User(user_id)


class OrderService:
    def get_orders(self, user_id: int) -> list[Order]:
        return [Order(1)]


di = Injector()
di.register(UserService, lambda: UserService())
di.register(OrderService, lambda: OrderService())


@Computation.from_function
def get_user_with_orders(
    user_id: Param[int],
    user_service: Inject[UserService],
    order_service: Inject[OrderService],
) -> Result[Exception, tuple[User, list[Order]]]:
    user_effect = Effect.pure(user_service.get_user(user_id))
    composed = user_effect.flat_map(
        lambda user: Effect.pure(order_service.get_orders(user.id)).map(
            lambda orders: (user, orders)
        )
    )
    return composed.run({})


user, orders = di.run(get_user_with_orders, user_id=123).unwrap()
assert user.id == 123 and len(orders) == 1
```

### Threads

`ThreadSafeInjector` takes a lock for scope writes, so threads that resolve a singleton receive one
instance ([DR-0012](../../decisions/dr-0012-thread-safety.md)).

```python
import threading

from di_effect_core.injector.variants.threading import ThreadSafeInjector
from di_effect_core.registry.scope import Scope


class Database:
    pass


di = ThreadSafeInjector()
di.register(Database, lambda: Database(), scope=Scope.SINGLETON)

seen: list[Database] = []


def worker() -> None:
    seen.append(di.resolve(Database))


threads = [threading.Thread(target=worker) for _ in range(10)]
for t in threads:
    t.start()
for t in threads:
    t.join()

assert len({id(db) for db in seen}) == 1
```

## Migration Strategy

Migrate in stages:

1. Write new features against di-effect-core while the old container keeps serving the rest.
1. Move one module at a time and run its tests after each move.
1. Remove the old library when no module imports it.

Replacing everything at once suits only a small project that can tolerate an interruption.

## See Also

- [Best Practices and Troubleshooting](migration-guide/best-practices-and-troubleshooting.md):
  registration practices, a test setup and three common errors.
- [Lifecycle and Diagnostics](../../architecture/lifecycle-and-diagnostics.md): scopes, the plan
  cache and diagnostics.
- [Type System](../../architecture/type-system.md): `Result`, `Effect`, `Computation`, keys and
  markers.
- [Benchmark Guide](../perf/benchmarks.md): how to run the benchmarks.
