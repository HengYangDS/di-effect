# 11.5 Provider Template + Lifecycle Protocol

- **Status**: Active

- **Last Updated**: 2026-02-28

- **Reference map**:
  [../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md](../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md)

- **Example ID**: `APP-PROVIDER-001`

- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.4

```python
from typing import Any
from di_effect_compat.attrs import define, field
from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope


def connect(dsn: str) -> object:
    return object()


@define
class Database:
    dsn: str
    conn: object = field(init=False)

    def __post_init__(self) -> Any:
        self.conn = connect(self.dsn)

    def __pre_destroy__(self) -> Any:
        self.conn = None


injector = Injector()
injector.register(
    Database, lambda: Database("sqlite:///:memory:"), scope=Scope.SINGLETON
)
```
