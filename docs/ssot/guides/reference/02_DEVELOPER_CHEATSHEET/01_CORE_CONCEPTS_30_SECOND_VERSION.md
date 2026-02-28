# Core Concepts - 30-Second Version

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../02_DEVELOPER_CHEATSHEET.md](../02_DEVELOPER_CHEATSHEET.md)

```python
from di_effect_core.result.base import Result
from di_effect_core.runtime.effect import Effect
from di_effect_core.injector.core import Injector


class Databasee:
    pass


# 1. Result[E, T] - type-safe error handling
result = Result.success(42).map(lambda x: x * 2)  # Success(84)
result = Result.failure(ValueError("error")).map(
    lambda x: x * 2
)  # Failure(ValueError('error'))
# Result core: map/flat_map/map_error/or_else/fold + sequence/traverse
# Result extensions: di_effect_core.result.combinators (map_or/map_or_else, apply, zip/zip_with, swap (only when Success holds Exception), ensure)
# Result inspections: di_effect_core.result.inspectors (inspect_success/inspect_failure)

# 2. Effect[R, E, T] - pure composition with explicit ctx + Result
effect = Effect.pure(42).flat_map(lambda x: Effect.pure(x * 2))
result = effect.run({})  # Result[Exception, int]
effect_message = result.fold(
    lambda error: f"Error: {error}",
    lambda value: f"Value: {value}",
)

# 3. Injector - dependency injection
injector = Injector()
injector.register(Databasee, lambda: Databasee())
db = injector.resolve(Databasee)
```

---
