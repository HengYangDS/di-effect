# Migrating from dependency-injector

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


config = {"db": {"host": "localhost", "port": 5432}}

di = Injector()

# Singleton
di.register(
    Database,
    lambda: Database(host=config["db"]["host"], port=config["db"]["port"]),
    scope=Scope.SINGLETON,
)

# Factory (Transient)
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


config = {"db": {"host": "localhost", "port": 5432}}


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

# Register dependencies for DI resolution
di.register(UserService, lambda: UserService())


# Option 1: Use Computation (recommended)
@Computation.from_function
def get_user_via_computation(
    user_id: Param[int],
    service: Inject[UserService],
) -> Result[Exception, User]:
    return Result.success(service.get_user(user_id))


result = di.run(get_user_via_computation, user_id=123)


# Option 2: Manual resolve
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
# di-effect-core does not provide config management; use standard libraries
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
