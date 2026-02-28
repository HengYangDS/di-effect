# 11.2 Typed Config Adapter Boundary

- **Status**: Active

- **Last Updated**: 2026-02-28

- **Reference map**:
  [../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md](../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md)

- **Example ID**: `APP-CONFIG-001`

- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.2

```python
import os
from di_effect_compat.attrs import frozen
from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope


@frozen
class AppConfig:
    dsn: str
    timeout_seconds: int


def load_config() -> AppConfig:
    return AppConfig(
        dsn=os.environ.get("DB_DSN", "sqlite:///:memory:"),
        timeout_seconds=int(os.environ.get("DB_TIMEOUT", "30")),
    )


injector = Injector()
injector.register(AppConfig, load_config, scope=Scope.SINGLETON)
```
