---
subject: di-effect:guides:usage:migration-guide:best-practices-and-troubleshooting
role: how-to
state: canonical
relations:
  part_of: ../migration-guide.md
---

# Migration Guide - Best Practices and Troubleshooting

Registration practices, a test setup and three common errors, continuing the
[Migration Guide](../migration-guide.md). Every snippet runs as written.

## Best Practices

### Name The Scope And Type The Factory

The default scope of `register` is `Scope.SINGLETON`. Naming it shows the intent, and a named
factory with a return annotation reads better than a lambda.

```python
from di_effect_core.injector.variants.core import Injector
from di_effect_core.registry.scope import Scope


class Database:
    pass


def create_database() -> Database:
    return Database()


di = Injector()
di.register(Database, create_database, scope=Scope.SINGLETON)
assert di.resolve(Database) is di.resolve(Database)
```

### Keep Configuration In One Object

Register the configuration once and let factories receive it through a marker.

```python
from di_effect_core.injector.variants.core import Injector
from di_effect_core.markers.injection import Inject


class Config:
    DB_HOST = "host"
    DB_PORT = 5432


class Database:
    def __init__(self, host: str, port: int = 5432) -> None:
        self.host = host
        self.port = port


def create_database(config: Inject[Config]) -> Database:
    return Database(host=config.DB_HOST, port=config.DB_PORT)


di = Injector()
di.register(Config, lambda: Config())
di.register(Database, create_database)
assert di.resolve(Database).port == 5432
```

### Test With A Fresh Injector

Build an injector inside the test and register the test doubles there.

```python
from di_effect_core.injector.variants.core import Injector
from di_effect_core.markers.injection import Inject


class Database:
    pass


class MockDatabase(Database):
    pass


class UserService:
    def __init__(self, db: Inject[Database]) -> None:
        self.db = db


def test_user_service() -> None:
    test_di = Injector()
    test_di.register(Database, lambda: MockDatabase())
    test_di.register(UserService)

    service = test_di.resolve(UserService)

    assert isinstance(service.db, MockDatabase)
```

## Troubleshooting

### DependencyNotFoundError

The key is not registered. Register it before the first resolve.

```python
from di_effect_core.exceptions.resolution.missing import DependencyNotFoundError
from di_effect_core.injector.variants.core import Injector


class UserService:
    pass


di = Injector()

try:
    di.resolve(UserService)
except DependencyNotFoundError as exc:
    assert str(exc).startswith("Cannot resolve: UserService")

di.register(UserService, lambda: UserService())
assert isinstance(di.resolve(UserService), UserService)
```

### Circular Dependency

Two classes that inject each other raise `DependencyCycleError`. Mark one side `Lazy`: it resolves
on first use, through `get()` ([DR-0033](../../../decisions/dr-0033-dependency-cycle-policy.md)).

```python
from di_effect_core.injector.variants.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.runtime.lazy import Lazy


class UserService:
    def __init__(self, order_service: "Lazy[Inject[OrderService]]") -> None:
        self.order_service = order_service  # resolved on first use


class OrderService:
    def __init__(self, user_service: Inject[UserService]) -> None:
        self.user_service = user_service


di = Injector()
di.register(UserService)
di.register(OrderService)

users = di.resolve(UserService)
orders = users.order_service.get()
assert orders.user_service is users
```

### A Constructor Parameter Is Not Filled

The injector fills only parameters marked `Inject`, `Value` or `ConfigKey`. A parameter with a plain
annotation is left out, and the constructor call fails with `TypeError`.

```python
from di_effect_core.injector.variants.core import Injector
from di_effect_core.markers.injection import Inject


class Database:
    pass


class Unmarked:
    def __init__(self, db: Database) -> None:
        self.db = db


class Marked:
    def __init__(self, db: Inject[Database]) -> None:
        self.db = db


di = Injector()
di.register(Database)
di.register(Unmarked)
di.register(Marked)

try:
    di.resolve(Unmarked)
except TypeError as exc:
    assert "missing 1 required positional argument: 'db'" in str(exc)

assert isinstance(di.resolve(Marked).db, Database)
```
