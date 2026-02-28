# 11.1 Registry Module Packs

- **Status**: Active

- **Last Updated**: 2026-02-28

- **Reference map**:
  [../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md](../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md)

- **Example ID**: `APP-MODULE-001`

- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.1

```python
from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope


class Database:
    def __init__(self, dsn: str) -> None:
        self.dsn = dsn


class UserRepo:
    def __init__(self, db: Database) -> None:
        self.db = db


def register_data_access(registry: Injector, dsn: str) -> None:
    registry.register(Database, lambda: Database(dsn), scope=Scope.SINGLETON)
    registry.register(
        UserRepo, lambda: UserRepo(registry.resolve(Database)), scope=Scope.TRANSIENT
    )


injector = Injector()
register_data_access(injector, dsn="postgresql://localhost")
```
