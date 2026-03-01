# Advanced Migration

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


# Register async dependency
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

# Register dependencies for DI resolution
di.register(UserService, lambda: UserService())
di.register(OrderService, lambda: OrderService())


# Pure functional style
@Computation.from_function
def get_user(
    user_id: Param[int],
    service: Inject[UserService],
) -> Result[Exception, User]:
    return Effect.pure(service.get_user(user_id)).run({})


# Compose Effects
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


# Thread-safe singleton (double-checked locking)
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
