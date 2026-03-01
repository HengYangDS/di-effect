# Troubleshooting

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework Migration Guide](../02_MIGRATION_GUIDE.md)

## Issue: DependencyNotFoundError

```python
# Error
from di_effect_core.injector.core import Injector


class UserService:
    pass


di = Injector()

di.resolve(UserService)  # DependencyNotFoundError: Cannot resolve: UserService

# Cause: not registered
# Fix: register the dependency
di.register(UserService, lambda: UserService())
```

### Issue: Circular dependency

```python
# Error
# UserService -> OrderService -> UserService (cycle!)

# Fix: use Lazy[T] (ADR B-3, Phase 3 feature)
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
# Error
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


# Fix: add type annotations
def get_user_typed(user_id: int, service: UserService) -> User:
    return service.get_user(user_id)
```
