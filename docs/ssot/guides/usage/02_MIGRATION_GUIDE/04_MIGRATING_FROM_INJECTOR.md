# Migrating from injector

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
        return Database(host="localhost")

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

# Singleton
di.register(Database, lambda: Database(host="localhost"), scope=Scope.SINGLETON)

# Transient (auto-inject dependencies)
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
# Auto-inject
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

# Register dependencies used by controllers
injector.register(UserService, lambda: UserService())

# Option 1: Manual registration of constructor
injector.register(
    UserController, lambda: UserController(service=injector.resolve(UserService))
)

controller = injector.resolve(UserController)


# Option 2: Use @di.register (ADR-006)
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
# di-effect-core uses lambda or plain functions
from di_effect_core.runtime.di import di
from di_effect_core.registry.scope import Scope


class Config:
    def __init__(self, db_host: str = "localhost", pool_size: int = 5) -> None:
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
