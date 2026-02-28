# Best Practices

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../02_MIGRATION_GUIDE.md](../02_MIGRATION_GUIDE.md)

### 1. Use type annotations

```python
# Best practices around registration
from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope


class Database:
    pass


di = Injector()

# Not recommended
di.register(Database, lambda: Database())

# Recommended (explicit scope)
di.register(Database, lambda: Database(), scope=Scope.SINGLETON)


# Best (with type annotations)
def create_database() -> Database:
    return Database()


di.register(Database, create_database, scope=Scope.SINGLETON)
```

### 2. Separate configuration

```python
# Not recommended (hard-coded)
from di_effect_core.injector.core import Injector


class Database:
    def __init__(self, host: str, port: int = 5432) -> None:
        self.host = host
        self.port = port


di = Injector()

di.register(Database, lambda: Database(host="localhost"))


# Recommended (separate config)
class Config:
    DB_HOST = "localhost"
    DB_PORT = 5432


di.register(Config, lambda: Config())
di.register(
    Database,
    lambda: Database(host=di.resolve(Config).DB_HOST, port=di.resolve(Config).DB_PORT),
)
```

### 3. Use Computation

```python
# Not recommended (manual resolve)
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

# Register dependencies for DI resolution
di.register(UserService, lambda: UserService())
di.register(Cache, lambda: Cache())


def get_user_manual(user_id: int) -> User:
    service = di.resolve(UserService)
    cache = di.resolve(Cache)
    cached = cache.get(f"user:{user_id}")
    if cached:
        return cached
    return service.get_user(user_id)


# Recommended (auto injection via Computation)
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


# Invoke
result = di.run(get_user_auto, user_id=123)
```

### 4. Test-first

```python
# Write tests first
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

---
