# DI+Effect Framework Migration Guide

- **P2-12 Fix**: Migrating from other DI frameworks to di-effect-core
- **Target readers**: Developers using dependency-injector, injector, or other Python DI frameworks
- **Estimated reading time**: 15 minutes
- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Usage Guides Index](README.md)

---

## Section Index

This document is split into focused sections:

- [Overview](02_MIGRATION_GUIDE/01_OVERVIEW.md)
- [Core migration deltas (0.3+)](02_MIGRATION_GUIDE/02_CORE_MIGRATION_DELTAS_0_3.md)
- [Migrating from dependency-injector](02_MIGRATION_GUIDE/03_MIGRATING_FROM_DEPENDENCY_INJECTOR.md)
- [Migrating from injector](02_MIGRATION_GUIDE/04_MIGRATING_FROM_INJECTOR.md)
- [Migrating from pinject](02_MIGRATION_GUIDE/05_MIGRATING_FROM_PINJECT.md)
- [Feature Comparison](02_MIGRATION_GUIDE/06_FEATURE_COMPARISON.md)
- [Advanced Migration](02_MIGRATION_GUIDE/07_ADVANCED_MIGRATION.md)
- [FAQ](02_MIGRATION_GUIDE/08_FAQ.md)
- [Migration Strategy](02_MIGRATION_GUIDE/09_MIGRATION_STRATEGY.md)
- [Enterprise Rollout Template](02_MIGRATION_GUIDE/10_ENTERPRISE_ROLLOUT_TEMPLATE.md)
- [Best Practices](02_MIGRATION_GUIDE/11_BEST_PRACTICES.md)
- [Troubleshooting](02_MIGRATION_GUIDE/12_TROUBLESHOOTING.md)
- [Next Steps](02_MIGRATION_GUIDE/13_NEXT_STEPS.md)
- [Get Help](02_MIGRATION_GUIDE/14_GET_HELP.md)

For cross-links and navigation, use the section index above.

## Overview

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework Migration Guide](../02_MIGRATION_GUIDE.md)

This guide helps you migrate from other Python DI frameworks to di-effect-core. We compare three
popular frameworks:

1. **dependency-injector** - the most popular Python DI framework
1. **injector** - Google-style DI
1. **pinject** - Pinterest's lightweight DI framework

## Why di-effect-core?

- **Type safety**: Full RUN-90 support
- **Effect system**: Functional programming support
- **Progressive concurrency**: Injector -> ThreadSafeInjector -> AsyncInjector
- **Observability**: OpenTelemetry integration (extension-only)
- **Performance**: Progressive compilation targets (see BENCHMARK_SPEC)

**Large codebases**: Prefer SystemSpec + spec packs to minimize boilerplate while keeping
registration explicit. See guides/usage/03_ENTERPRISE_POSITIONING.md Section 9 and
guides/usage/01_CODE_EXAMPLES.md Section 11.

## Core migration deltas (0.3+)

- **Status**: Active

- **Last Updated**: 2026-03-01

- **Reference map**: [DI+Effect Framework Migration Guide](../02_MIGRATION_GUIDE.md)

- **Explicit markers**: Use `Inject`, `Param`, `Value`, `ConfigKey` to mark dependencies and runtime

  params.

- **Result-only computations**: `Computation.from_function` requires `Result`; use
  `Computation.from_pure` or `di.pure` for pure functions.

- **Bound DI facade**: `di.use(Injector())` now returns a bound facade; assign it (e.g.,
  `di = di.use(Injector())`) before `@di.register`, `di.resolve`, or `di.run`.

- **Explicit MapBackend selection**: use `select_map_backend(...)` + `map_backend(selection=...)` or
  pass `map_backend_selection` to `Computation`.

- **Config sources are explicit**: stdlib config source registries were removed; pass sources
  directly or use `build_config_sources()`.

- **Config loaders are explicit**: build loader registries with `build_config_loaders()` and pass
  them to `load_config_file()`/`load_config()`.

## Migrating from dependency-injector

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework Migration Guide](../02_MIGRATION_GUIDE.md)

## Basic registration

**dependency-injector**:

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

**di_effect_core**:

```python
from di_effect_core.injector.core import Injector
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

## Singleton
di.register(
    Database,
    lambda: Database(host=config["db"]["host"], port=config["db"]["port"]),
    scope=Scope.SINGLETON,
)

## Factory (Transient)
di.register(
    UserService, lambda: UserService(db=di.resolve(Database)), scope=Scope.TRANSIENT
)
```

### Module pack pattern - recommended

Group registrations into explicit module packs to reduce app-layer boilerplate:

```python
from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope


class Database:
    def __init__(self, host: str, port: int) -> None:
        self.host = host
        self.port = port


class UserService:
    def __init__(self, db: Database) -> None:
        self.db = db


config = {"db": {"host": "host", "port": 5432}}


def register_data_access(registry: Injector, config: dict) -> None:
    registry.register(
        Database,
        lambda: Database(host=config["db"]["host"], port=config["db"]["port"]),
        scope=Scope.SINGLETON,
    )
    registry.register(
        UserService,
        lambda: UserService(db=registry.resolve(Database)),
        scope=Scope.TRANSIENT,
    )


di = Injector()
register_data_access(di, config)
```

### Dependency injection

**dependency-injector**:

```python
from typing import Any
from dependency_injector.wiring import inject, Provide


class User:
    def __init__(self, user_id: int) -> None:
        self.user_id = user_id


class UserService:
    def get_user(self, user_id: int) -> User:
        return User(user_id)


class Container:
    user_service = object()


@inject
def get_user(
    user_id: int, service: UserService = Provide[Container.user_service]
) -> Any:
    return service.get_user(user_id)
```

**di_effect_core**:

```python
from di_effect_core.computation.core import Computation
from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject, Param
from di_effect_core.result.base import Result


class User:
    def __init__(self, user_id: int) -> None:
        self.user_id = user_id


class UserService:
    def get_user(self, user_id: int) -> User:
        return User(user_id)


di = Injector()

## Register dependencies for DI resolution
di.register(UserService, lambda: UserService())


## Option 1: Use Computation (recommended)
@Computation.from_function
def get_user_via_computation(
    user_id: Param[int],
    service: Inject[UserService],
) -> Result[Exception, User]:
    return Result.success(service.get_user(user_id))


result = di.run(get_user_via_computation, user_id=123)


## Option 2: Manual resolve
def get_user_manual(user_id: int) -> User:
    service = di.resolve(UserService)
    return service.get_user(user_id)
```

### Configuration management

**dependency-injector**:

```python
import yaml


class _Config:
    def __init__(self) -> None:
        self.data = {}

    def from_yaml(self, path: str) -> None:
        with open(path) as f:
            self.data = yaml.safe_load(f)


class Container:
    def __init__(self) -> None:
        self.config = _Config()


container = Container()
container.config.from_yaml("config.yml")
```

**di_effect_core**:

```python
## di-effect-core does not provide config management; use standard libraries
import yaml
from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope

di = Injector()

with open("config.yml") as f:
    config = yaml.safe_load(f)

    # Register config as a dependency
    di.register(dict, lambda: config, scope=Scope.SINGLETON)
```

### Migration checklist

- [ ] Replace Container classes with Injector instances
- [ ] Convert providers.Singleton -> register(..., scope=SINGLETON)
- [ ] Convert providers.Factory -> register(..., scope=TRANSIENT)
- [ ] Remove @inject; use Computation or manual resolve

### Plan cache policy + plugin manifests (v0.3.x+)

- If you rely on long-lived injectors, decide how aggressively to prune cached plans:
  - `DIConfig(plan_cache_policy='valid')` (default): prune only invalid plans (alias/registration
    drift).
  - `DIConfig(plan_cache_policy='compatible')`: prune any plan compiled under older registry/graph
    versions.
  - `DIConfig(plan_cache_auto_prune=True)` prunes on snapshot (`doctor plan`, diagnostics) and emits
    `di.plan.prune`.
- Validate cached plans in CI: `di-effect doctor plan --check` (fails if any plan is incompatible).
- Plugins should expose a manifest compatible with the core schema:
  - Prefer `di_effect_core.hooks.plugins.Manifest` (or `manifest().to_dict()`).
  - Validate via `python -m scripts.checks.check_plugin_manifest_schema` or
    `doctor plugins --check`.
- [ ] Group registrations into module packs (register\_`domain`)
- [ ] Move configuration management to a separate module
- [ ] Update tests

## Migrating from injector

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework Migration Guide](../02_MIGRATION_GUIDE.md)

## Basic registration (continued)

**injector**:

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

**di_effect_core**:

```python
from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope


class Database:
    def __init__(self, host: str) -> None:
        self.host = host


class UserService:
    def __init__(self, db: Database) -> None:
        self.db = db


di = Injector()

## Singleton
di.register(Database, lambda: Database(host="host"), scope=Scope.SINGLETON)

## Transient (auto-inject dependencies)
di.register(
    UserService, lambda: UserService(db=di.resolve(Database)), scope=Scope.TRANSIENT
)
```

### Dependency injection (continued)

**injector**:

```python
from injector import inject, Injector


class UserService:
    pass


class UserController:
    @inject
    def __init__(self, service: UserService) -> None:
        self.service = service


injector = Injector()
## Auto-inject
controller = injector.get(UserController)
```

**di_effect_core**:

```python
from di_effect_core.runtime.di import di
from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject


class UserService:
    pass


class UserController:
    def __init__(self, service: Inject[UserService]) -> None:
        self.service = service


injector = Injector()
di = di.use(injector)

## Register dependencies used by controllers
injector.register(UserService, lambda: UserService())

## Option 1: Manual registration of constructor
injector.register(
    UserController, lambda: UserController(service=injector.resolve(UserService))
)

controller = injector.resolve(UserController)


## Option 2: Use @di.register (ADR-006)
@di.register
class UserControllerRegistered:
    def __init__(self, service: Inject[UserService]) -> None:
        self.service = service


controller_registered = injector.resolve(UserControllerRegistered)
```

### Provider methods

**injector**:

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

**di_effect_core**:

```python
## di-effect-core uses lambda or plain functions
from di_effect_core.runtime.di import di
from di_effect_core.registry.scope import Scope


class Config:
    def __init__(self, db_host: str = "host", pool_size: int = 5) -> None:
        self.db_host = db_host
        self.pool_size = pool_size


class Database:
    def __init__(self, host: str, pool_size: int) -> None:
        self.host = host
        self.pool_size = pool_size


def create_database(config: Config) -> Database:
    return Database(host=config.db_host, pool_size=config.pool_size)


def load_config() -> Config:
    return Config()


di.register(Config, lambda: load_config())
di.register(
    Database, lambda: create_database(di.resolve(Config)), scope=Scope.SINGLETON
)
```

### Migration checklist (continued)

- [ ] Convert Module classes to register() calls
- [ ] Remove @provider and @inject decorators
- [ ] Replace provider methods with lambdas or functions
- [ ] Replace @singleton with scope=SINGLETON
- [ ] Update get() calls to resolve()
- [ ] Test DI behavior

## Migrating from pinject

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework Migration Guide](../02_MIGRATION_GUIDE.md)

## Basic binding

**pinject**:

```python
from typing import Any
import pinject


class Database:
    pass


class DatabaseSpec(pinject.BindingSpec):
    def configure(self, register: Any) -> Any:
        register("database", to_class=Database, in_scope=pinject.SINGLETON)


obj_graph = pinject.new_object_graph(binding_specs=[DatabaseSpec()])
```

**di_effect_core**:

```python
from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope


class Database:
    pass


di = Injector()

di.register(Database, lambda: Database(), scope=Scope.SINGLETON)
```

### Implicit binding

**pinject**:

```python
## pinject auto-discovers dependencies
from typing import Any
import pinject

obj_graph = pinject.new_object_graph()


class UserService:
    def __init__(self, database: Any) -> None:  # auto-injected
        self.database = database


service = obj_graph.provide(UserService)
```

**di_effect_core**:

```python
## di-effect-core requires explicit registration (safer)
from di_effect_core.injector.core import Injector


class Database:
    pass


class UserService:
    def __init__(self, database: Database) -> None:
        self.database = database


di = Injector()

di.register(Database, lambda: Database())
di.register(UserService, lambda: UserService(database=di.resolve(Database)))

service = di.resolve(UserService)
```

### Migration checklist (continued 3)

- [ ] Convert BindingSpec to register() calls
- [ ] Declare all dependencies explicitly (pinject implicit -> di-effect-core explicit)
- [ ] Convert in_scope=SINGLETON -> scope=SINGLETON
- [ ] Replace provide() with resolve()
- [ ] Add type annotations (required by di-effect-core)

## Feature Comparison

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework Migration Guide](../02_MIGRATION_GUIDE.md)

| Feature                  | dependency-injector | injector    | pinject | **di-effect-core**                            |
| ------------------------ | ------------------- | ----------- | ------- | --------------------------------------------- |
| Type safety              | Partial             | Full        | None    | Full (RUN-90)                                 |
| Declarative config       | Yes                 | No          | Yes     | Partial (imperative)                          |
| Async support            | No                  | No          | No      | AsyncInjector                                 |
| Performance optimization | Manual              | Cache-based | No      | Progressive compilation (performance targets) |
| Effect system            | No                  | No          | No      | Monad support                                 |
| Observability            | No                  | No          | No      | OpenTelemetry (extension-only)                |
| Learning curve           | Medium              | Low         | Low     | Medium-high (FP concepts)                     |
| Community support        | Large               | Medium      | Small   | New framework                                 |

## Advanced Migration

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework Migration Guide](../02_MIGRATION_GUIDE.md)

## Async Support

**Existing frameworks**: typically no async DI support

**di_effect_core**:

```python
import asyncio
from typing import Any
from di_effect_core.injector.asyncio import AsyncInjector
from di_effect_core.registry.scope import Scope


class Database:
    def __init__(self) -> None:
        self.connected = False

    async def connect(self) -> None:
        await asyncio.sleep(0)
        self.connected = True


## Register async dependency
async def create_async_db() -> Database:
    db = Database()
    await db.connect()
    return db


async def run_async_flow() -> Any:
    di = AsyncInjector()
    di.register(Database, create_async_db, scope=Scope.SINGLETON)

    # Async resolve
    db = await di.resolve(Database)
    return db
```

### Effect System

**Existing frameworks**: no Effect support

**di_effect_core**:

```python
from typing import List, Tuple
from di_effect_core.runtime.effect import Effect
from di_effect_core.computation.core import Computation
from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject, Param
from di_effect_core.result.base import Result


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
    def get_orders(self, user_id: int) -> List[Order]:
        return []


di = Injector()

## Register dependencies for DI resolution
di.register(UserService, lambda: UserService())
di.register(OrderService, lambda: OrderService())


## Pure functional style
@Computation.from_function
def get_user(
    user_id: Param[int],
    service: Inject[UserService],
) -> Result[Exception, User]:
    return Effect.pure(service.get_user(user_id)).run({})


## Compose Effects
@Computation.from_function
def get_user_with_orders(
    user_id: Param[int],
    user_service: Inject[UserService],
    order_service: Inject[OrderService],
) -> Result[Exception, Tuple[User, List[Order]]]:
    user_effect = Effect.pure(user_service.get_user(user_id))
    composed = user_effect.flat_map(
        lambda user: Effect.pure(order_service.get_orders(user.id)).map(
            lambda orders: (user, orders)
        )
    )
    return composed.run({})


result = di.run(get_user_with_orders, user_id=123)
```

### Concurrency Safety

**Existing frameworks**: you manage thread safety manually

**di_effect_core**:

```python
from typing import Any
from di_effect_core.injector.threading import ThreadSafeInjector
from di_effect_core.registry.scope import Scope
import threading


class Database:
    pass


## Thread-safe singleton (double-checked locking)
di = ThreadSafeInjector()

di.register(Database, lambda: Database(), scope=Scope.SINGLETON)


def worker() -> Any:
    db = di.resolve(Database)  # thread-safe
    _ = db


threads = [threading.Thread(target=worker) for _ in range(10)]
for t in threads:
    t.start()
for t in threads:
    t.join()
```

## FAQ

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework Migration Guide](../02_MIGRATION_GUIDE.md)

## Q: Do I have to use Effect?

**A**: No. Effect is optional. You can use only Injector, similar to other DI frameworks:

```python
## Simple mode (like other frameworks)
from di_effect_core.injector.core import Injector
from di_effect_core.computation.core import Computation
from di_effect_core.runtime.effect import Effect
from di_effect_core.markers.injection import Inject
from di_effect_core.result.base import Result


class UserService:
    def hello(self) -> str:
        return "ok"


di = Injector()
di.register(UserService, lambda: UserService())
service = di.resolve(UserService)


## Effect mode (functional programming)
@Computation.from_function
def handler(service: Inject[UserService]) -> Result[Exception, str]:
    effect = Effect.pure(service.hello())
    return effect.run({})
```

### Q: How is performance?

**A**: di-effect-core uses progressive compilation; targets and measurements live in
guides/perf/01_BENCHMARKS.md. Expect faster warm runs after initial compilation; actual gains depend
on workload and environment.

See the P1-6 performance targets.

### Q: How do I test?

**A**: Use test doubles:

```python
## Production code
from typing import Any
from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject


class Database:
    pass


class ProductionDatabase(Database):
    pass


class MockDatabase(Database):
    pass


class UserService:
    def __init__(self, db: Inject[Database]) -> None:
        self.db = db

    def get_user(self, user_id: int) -> object:
        return {"id": user_id}


di = Injector()
di.register(Database, lambda: ProductionDatabase())

## Test code
test_di = Injector()
test_di.register(Database, lambda: MockDatabase())
test_di.register(UserService)


## Use test_di in tests
def test_user_service() -> Any:
    service = test_di.resolve(UserService)
    assert service.get_user(1) is not None
```

### Q: How long does migration take?

**A**: It depends on project size:

- **Small** (\<1000 LOC): 1-2 days
- **Medium** (1000-10000 LOC): 1-2 weeks
- **Large** (>10000 LOC): 2-4 weeks

Recommended staged migration:

1. New features use di-effect-core
1. Migrate prior modules gradually
1. Run both frameworks in parallel for a while

## Migration Strategy

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework Migration Guide](../02_MIGRATION_GUIDE.md)

## Progressive Migration - recommended

```python
## Phase 1: coexist
from dependency_injector import containers
from di_effect_core.injector.core import Injector

## Old container
old_container = containers.DynamicContainer()

## New injector
new_di = Injector()

## Phase 2: migrate modules incrementally
## - Week 1: migrate UserService module
## - Week 2: migrate OrderService module
## - Week 3: migrate PaymentService module

## Phase 3: remove old framework
## - Verify all functionality migrated
## - Remove dependency-injector dependency
## - Clean up old code
```

### Big-Bang Migration - not recommended

Only for:

- Very small projects (\<500 LOC)
- Meets SSOT coverage targets (line >=95%, branch >=90%, critical paths 100%)
- Can tolerate short interruptions

## Enterprise Rollout Template

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework Migration Guide](../02_MIGRATION_GUIDE.md)

Use this template for production migrations. Maintain one copy per service or program.

## Template Fields

| Field          | Description                          | Example                           |
| -------------- | ------------------------------------ | --------------------------------- |
| Program        | Program or initiative name           | DI Core Adoption 2026Q1           |
| Owners         | Accountable owners (tech + business) | Platform Eng, Data Lead           |
| Scope          | Services or domains in scope         | pricing-api, risk-engine          |
| Risk level     | Low, medium, high                    | Medium                            |
| Change window  | Approved cutover window              | 2026-03-15 02:00-04:00 UTC        |
| Rollback owner | Responsible rollback lead            | SRE on-call                       |
| Evidence path  | Evidence directory                   | var/evidence/2026-03-15_migration |

### Rollout Phases

| Phase              | Goal                                  | Exit criteria                    | Required evidence                 | Rollback trigger                |
| ------------------ | ------------------------------------- | -------------------------------- | --------------------------------- | ------------------------------- |
| Phase 0: Inventory | Map dependencies and blast radius     | Dependency map signed off        | ADR references, registry snapshot | Unknown dependencies discovered |
| Phase 1: Dual-run  | Run old and new in parallel           | Metrics parity for agreed window | RUN-70 policy + RUN-71 tests      | SLA or error budget breach      |
| Phase 2: Cutover   | Switch primary traffic to new runtime | 24-72h stable window             | Production dashboards, logs       | Latency or error regression     |
| Phase 3: Cleanup   | Retire prior DI usage                 | No prior imports for 2 releases  | Lint checks, dependency audit     | Prior imports still present     |

Notes:

- Store logs and reports under the evidence path.
- Use RUN-70 and RUN-71 as the minimum proof gates for cutover.
- Capture a rollback script and validated restore steps before Phase 2.

## Best Practices

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework Migration Guide](../02_MIGRATION_GUIDE.md)

## Use type annotations

```python
## Best practices around registration
from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope


class Database:
    pass


di = Injector()

## Not recommended
di.register(Database, lambda: Database())

## Recommended (explicit scope)
di.register(Database, lambda: Database(), scope=Scope.SINGLETON)


## Best (with type annotations)
def create_database() -> Database:
    return Database()


di.register(Database, create_database, scope=Scope.SINGLETON)
```

### Separate configuration

```python
## Not recommended (hard-coded)
from di_effect_core.injector.core import Injector


class Database:
    def __init__(self, host: str, port: int = 5432) -> None:
        self.host = host
        self.port = port


di = Injector()

di.register(Database, lambda: Database(host="host"))


## Recommended (separate config)
class Config:
    DB_HOST = "host"
    DB_PORT = 5432


di.register(Config, lambda: Config())
di.register(
    Database,
    lambda: Database(host=di.resolve(Config).DB_HOST, port=di.resolve(Config).DB_PORT),
)
```

### Use Computation

```python
## Not recommended (manual resolve)
from typing import Any
from di_effect_core.computation.core import Computation
from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject, Param
from di_effect_core.result.base import Result


class User:
    def __init__(self, user_id: int) -> None:
        self.id = user_id


class UserService:
    def get_user(self, user_id: int) -> User:
        return User(user_id)


class Cache:
    def __init__(self) -> None:
        self._store = {}

    def get(self, key: str) -> Any:
        return self._store.get(key)

    def set(self, key: str, value: object) -> None:
        self._store[key] = value


di = Injector()

## Register dependencies for DI resolution
di.register(UserService, lambda: UserService())
di.register(Cache, lambda: Cache())


def get_user_manual(user_id: int) -> User:
    service = di.resolve(UserService)
    cache = di.resolve(Cache)
    cached = cache.get(f"user:{user_id}")
    if cached:
        return cached
    return service.get_user(user_id)


## Recommended (auto injection via Computation)
@Computation.from_function
def get_user_auto(
    user_id: Param[int],
    service: Inject[UserService],
    cache: Inject[Cache],
) -> Result[Exception, User]:
    cached = cache.get(f"user:{user_id}")
    if cached:
        return Result.success(cached)

    user = service.get_user(user_id)
    cache.set(f"user:{user_id}", user)
    return Result.success(user)


## Invoke
result = di.run(get_user_auto, user_id=123)
```

### Test-first

```python
## Write tests first
from typing import Any
from di_effect_core.injector.core import Injector


class Database:
    pass


class MockDatabase(Database):
    pass


class User:
    def __init__(self, user_id: int, name: str) -> None:
        self.id = user_id
        self.name = name


class UserService:
    def __init__(self, db: Database) -> None:
        self.db = db

    def get_user(self, user_id: int) -> User:
        return User(user_id, "Test User")


def test_user_service() -> Any:
    test_di = Injector()
    test_di.register(Database, lambda: MockDatabase())
    test_di.register(UserService, lambda: UserService(db=test_di.resolve(Database)))

    service = test_di.resolve(UserService)
    user = service.get_user(1)

    assert user.id == 1
    assert user.name == "Test User"

    # Then migrate production code
```

## Troubleshooting

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework Migration Guide](../02_MIGRATION_GUIDE.md)

## Issue: DependencyNotFoundError

```python
## Error
from di_effect_core.injector.core import Injector


class UserService:
    pass


di = Injector()

di.resolve(UserService)  # DependencyNotFoundError: Cannot resolve: UserService

## Cause: not registered
## Fix: register the dependency
di.register(UserService, lambda: UserService())
```

### Issue: Circular dependency

```python
## Error
## UserService -> OrderService -> UserService (cycle!)

## Fix: use Lazy[T] (ADR B-3, Phase 3 feature)
from di_effect_core.runtime.lazy import Lazy
from di_effect_core.markers.injection import Inject


class UserService:
    def __init__(self, order_service: Lazy[Inject["OrderService"]]) -> None:
        self.order_service = order_service  # deferred resolution


class OrderService:
    def __init__(self, user_service: Lazy[Inject["UserService"]]) -> None:
        self.user_service = user_service
```

### Issue: Type checking fails

```python
## Error
from typing import Any


class User:
    def __init__(self, user_id: int) -> None:
        self.id = user_id


class UserService:
    def get_user(self, user_id: int) -> User:
        return User(user_id)


def get_user_untyped(user_id: int, service: Any) -> Any:  # Missing type annotation
    return service.get_user(user_id)

    # mypy: error: Need type annotation for 'service'


## Fix: add type annotations
def get_user_typed(user_id: int, service: UserService) -> User:
    return service.get_user(user_id)
```

## Next Steps

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework Migration Guide](../02_MIGRATION_GUIDE.md)

After migration, explore advanced features:

1. **Progressive compilation** (ADR-013): performance targets in BENCHMARK_SPEC
1. **Async DI** (ADR-010): AsyncInjector support
1. **Observability** (ADR-015): OpenTelemetry integration (extension-only)
1. **Effect composition**: functional programming patterns
1. **Lazy dependencies**: circular dependency resolution

See:

- [Compilation Optimization and Caching](../../../core/04/01_COMPILATION_CACHE.md)
- [Implementation Guide](../../../core/05/01_IMPLEMENTATION_GUIDE.md)

## Get Help

- **Status**: Active

- **Last Updated**: 2026-03-01

- **Reference map**: [DI+Effect Framework Migration Guide](../02_MIGRATION_GUIDE.md)

- **Docs**: [Quick Start Guide](../../../core/00/01_QUICK_START.md)

- **API reference**: [Core Type System Specification](../../../core/02/01_CORE_TYPES_SPEC.md)

- **Implementation details**:

  [Core Type Implementation](../../../core/03/01_CORE_TYPES_IMPLEMENTATION.md)

- **Issue tracking**: GitHub Issues (to be created)

- **Last Updated**: 2026-03-01

- **Contributors**: Submit your migration notes and best practices.
