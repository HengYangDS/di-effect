# Testing Patterns

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../02_DEVELOPER_CHEATSHEET.md](../02_DEVELOPER_CHEATSHEET.md)

### Unit Test

```python
from typing import Any
from di_effect_core.injector.core import Injector


class Databasee:
    pass


def test_singleton() -> Any:
    injector = Injector()
    injector.register(Databasee, lambda: Databasee())

    db1 = injector.resolve(Databasee)
    db2 = injector.resolve(Databasee)

    assert db1 is db2  # Singleton
```

### Mock Injection

```python
from typing import Any
from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject


class Databasee:
    pass


class MockDatabasee(Databasee):
    pass


class UserService:
    def __init__(self, db: Inject[Databasee]) -> None:
        self.db = db


def test_with_mock() -> Any:
    injector = Injector()
    injector.register(Databasee, lambda: MockDatabasee())
    injector.register(UserService)

    service = injector.resolve(UserService)
    assert isinstance(service.db, MockDatabasee)
```

### Exception Test

```python
from typing import Any
import pytest
from di_effect_core.injector.core import Injector
from di_effect_core.exceptions.missing import DependencyNotFoundError


class NonExistent:
    pass


def test_not_found() -> Any:
    injector = Injector()

    with pytest.raises(DependencyNotFoundError) as exc:
        injector.resolve(NonExistent)

    assert "suggestions" in exc.value.context
```

---
