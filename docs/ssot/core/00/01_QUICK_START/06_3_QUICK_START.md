# 3. Quick Start

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../01_QUICK_START.md](../01_QUICK_START.md)

> **Section Goal**: Get up and running with DI + Effect in 5 minutes.

### 3.1 Install

```bash
# The framework is implemented in di-effect-core
# Dependency versions in pyproject.toml are the SSOT
ENV-10

# Optional capabilities (examples)
# ENV-11
```

### 3.2 Hello World - DI

```python
from di_effect_core.injector.core import Injector
from di_effect_core.runtime.di import di
from di_effect_core.markers.injection import Inject, Param
from di_effect_core.registry.scope import Scope
from di_effect_core.result.base import Result

# 1. Create injector
injector = Injector()


# 2. Register dependencies
class Database:
    def query(self, sql: str) -> str:
        return f"Result of {sql}"


injector.register(Database, lambda: Database(), Scope.SINGLETON)


# 3. Declare dependency function
@di.injectable
def get_users(db: Inject[Database], limit: Param[int] = 10) -> Result[Exception, str]:
    return Result.success(db.query(f"SELECT * FROM users LIMIT {limit}"))


# 4. Execute (db is injected automatically)
result = injector.run(get_users, limit=5)
query_result = (
    result.unwrap()
)  # Example output; in production use logger.info('query_result', result=result)
```

### 3.3 Hello World - Effect

```python
from di_effect_core.runtime.effect import Effect

# 1. Create Effect
effect = (
    Effect.pure(10)
    .map(lambda x: x * 2)  # 20
    .map(lambda x: x + 5)  # 25
    .map(lambda x: f"Result: {x}")
)

# 2. Execute (lazy evaluation)
result = effect.run({})
value_or_error = result.fold(lambda error: f"Error: {error}", lambda value: value)
```

### 3.4 DI + Effect Composition

```python
from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject, Param
from di_effect_core.result.base import Result
from di_effect_core.runtime.di import di

injector = Injector()


# Example service
class UserService:
    def get(self, user_id: int) -> Result[ValueError, dict]:
        if user_id > 0:
            return Result.success({"id": user_id, "name": "Alice"})
        return Result.failure(ValueError("Invalid user_id"))


injector.register(UserService, lambda: UserService())


# Business logic (Result + DI)
@di.injectable
def process_user(
    user_service: Inject[UserService],
    user_id: Param[int],
) -> Result[ValueError, str]:
    result = user_service.get(user_id)

    if result.is_success():
        user = result.value
        return Result.success(f"Hello, {user['name']}")
    else:
        return Result.failure(result.error)


# Execute
result = injector.run(process_user, user_id=1)
success_value = result.value  # Example: success case

result = injector.run(process_user, user_id=-1)
failure_error = result.error  # Example: error case
```

---
