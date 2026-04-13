# DI+Effect Framework Migration Guide

- **P2-12 Fix**: Migrating from other DI frameworks to di-effect-core
- **Target readers**: Developers using dependency-injector, injector, or other Python DI frameworks
- **Estimated reading time**: 15 minutes
- **Status**: Active
- **Last Updated**: 2026-04-02
- **Reference map**: [Usage Guides Index](README.md)

## Section Index

Use the section index below; the parent file keeps stable anchors and links to focused companion pages under the same-named section folder.

- [Overview](#overview)
- [Core migration deltas (0.3+)](#core-migration-deltas-03)
- [Compatibility removals (0.3+)](#compatibility-removals-03)
- [Migrating from dependency-injector](#migrating-from-dependency-injector)
- [Migrating from injector](#migrating-from-injector)
- [Migrating from pinject](#migrating-from-pinject)
- [Feature Comparison](#feature-comparison)
- [Advanced Migration](#advanced-migration)
- [FAQ](#faq)
- [Migration Strategy](#migration-strategy)
- [Enterprise Rollout Template](#enterprise-rollout-template)
- [Best Practices](#best-practices)
- [Troubleshooting](#troubleshooting)
- [Next Steps](#next-steps)
- [Get Help](#get-help)

For cross-links and navigation, use the section index above.

______________________________________________________________________

## Overview

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework Migration Guide](migration-guide.md)

This guide helps you migrate from other Python DI frameworks to di-effect-core. We compare three
popular frameworks:

1. **dependency-injector** - the most popular Python DI framework
1. **injector** - Google-style DI
1. **pinject** - Pinterest's lightweight DI framework

______________________________________________________________________

## Why di-effect-core?

- **Type safety**: Full RUN-90 support
- **Effect system**: Functional programming support
- **Progressive concurrency**: Injector -> ThreadSafeInjector -> AsyncInjector
- **Observability**: OpenTelemetry integration (extension-only)
- **Performance**: Progressive compilation targets (see BENCHMARK_SPEC)

**Large codebases**: Prefer SystemSpec + spec packs to minimize boilerplate while keeping
registration explicit. See
[Application-Layer Minimization Patterns - SSOT](enterprise-positioning.md#application-layer-minimization-patterns---ssot)
and [Core Code Examples - Application Patterns](application-patterns.md).

______________________________________________________________________

## Core migration deltas (0.3+)

- **Status**: Active

- **Last Updated**: 2026-03-01

- **Reference map**: [DI+Effect Framework Migration Guide](migration-guide.md)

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

______________________________________________________________________

## Compatibility removals (0.3+)

- **Status**: Active
- **Last Updated**: 2026-04-02
- **Reference map**: [DI+Effect Framework Migration Guide](migration-guide.md)
- `di_effect_dataeng.csv_utils` has been removed. Use `di_effect_dataeng.csv_io`.
- `di_effect_perf.async_utils` has been removed. Use `di_effect_perf.loop_resources`.
- `di_effect_tooling.work_tracking.env_contract.canonicalize_youtrack_env` has been removed.
- `di_effect_tooling.work_tracking.env_contract.apply_youtrack_mcp_fallbacks` has been removed.
- `di_effect_tooling.work_tracking.env_contract.derive_youtrack_base_url_from_mcp_url` has been
  removed.
- `di_effect_tooling.work_tracking.env_contract.derive_youtrack_mcp_url_from_base_url` has been
  removed.
- Migration action: update imports only. No compatibility forwarding layer remains.

### YouTrack env contract migration

- Use `di_effect_tooling.work_tracking.env_contract.resolve_youtrack_env_config()` as the only
  public YouTrack env parsing entrypoint.
- Replace multi-step normalize/fallback code with one typed config resolution step.
- Read resolved values from the returned config object:
  `base_url`, `mcp_url`, `auth_header`, `runtime_host`, `runtime_port`, `required_ready`,
  `missing_required_env`.

```python
from di_effect_tooling.work_tracking.env_contract import resolve_youtrack_env_config

config = resolve_youtrack_env_config(
    env_map,
    source_env=process_env,
    fallback_source_env=mcp_source_env,
    merge_source_env=False,
    use_token_fallback=True,
    use_url_fallback=True,
)

if not config.required_ready:
    raise RuntimeError(config.missing_required_env)

endpoint = config.mcp_url
auth_header = config.auth_header
port = config.runtime_port
```

______________________________________________________________________

## Migrating from dependency-injector

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework Migration Guide](migration-guide.md)

______________________________________________________________________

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

______________________________________________________________________

## Migrating from injector

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework Migration Guide](migration-guide.md)

______________________________________________________________________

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

______________________________________________________________________

## Migrating from pinject

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework Migration Guide](migration-guide.md)

______________________________________________________________________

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

______________________________________________________________________

## Feature Comparison

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework Migration Guide](migration-guide.md)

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

______________________________________________________________________

## Advanced Migration

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework Migration Guide](migration-guide.md)

______________________________________________________________________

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

______________________________________________________________________

## FAQ

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework Migration Guide](migration-guide.md)

______________________________________________________________________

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
guides/perf/benchmarks.md. Expect faster warm runs after initial compilation; actual gains depend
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

______________________________________________________________________

## Migration Strategy

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework Migration Guide](migration-guide.md)

______________________________________________________________________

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

______________________________________________________________________

## Enterprise Rollout Template

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework Migration Guide](migration-guide.md)

Use this template for production migrations. Maintain one copy per service or program.

______________________________________________________________________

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

______________________________________________________________________

## Best Practices

Complete section: [DI+Effect Migration Guide - Best Practices and Troubleshooting](migration-guide/best-practices-and-troubleshooting.md#best-practices).

______________________________________________________________________

## Troubleshooting

Complete section: [DI+Effect Migration Guide - Best Practices and Troubleshooting](migration-guide/best-practices-and-troubleshooting.md#troubleshooting).

______________________________________________________________________

## Next Steps

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework Migration Guide](migration-guide.md)

After migration, explore advanced features:

1. **Progressive compilation** ([ADR-013](../../adr/accepted/adr-013-progressive-compilation.md)):
   performance targets in BENCHMARK_SPEC
1. **Async DI** ([ADR-010](../../adr/accepted/adr-010-async-processing.md)): AsyncInjector support
1. **Observability** ([ADR-015](../../adr/accepted/adr-015-opentelemetry.md)):
   OpenTelemetry integration (extension-only)
1. **Effect composition**: functional programming patterns
1. **Lazy dependencies**: circular dependency resolution

See:

- [Lifecycle and Diagnostics](../../architecture/lifecycle-and-diagnostics.md)
- [Implementation Roadmap](../../architecture/implementation-roadmap.md)

______________________________________________________________________

## Get Help

- **Status**: Active

- **Last Updated**: 2026-03-01

- **Reference map**: [DI+Effect Framework Migration Guide](migration-guide.md)

- **Docs**: [Framework Overview](../../architecture/framework-overview.md)

- **API reference**: [Type System](../../architecture/type-system.md)

- **Implementation details**:

  [Implementation Reference](../../architecture/implementation-reference.md)

- **Issue tracking**: GitHub Issues (to be created)

- **Last Updated**: 2026-03-01

- **Contributors**: Submit your migration notes and best practices.
