# 11.9 Test Harness Pack

- **Status**: Active

- **Last Updated**: 2026-02-28

- **Reference map**:
  [../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md](../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md)

- **Example ID**: `APP-TEST-001`

- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.11

```python
from typing import Callable, Dict
from di_effect_core.injector.core import Injector


class Database:
    def __init__(self, dsn: str) -> None:
        self.dsn = dsn


def register_base(injector: Injector) -> None:
    injector.register(Database, lambda: Database("sqlite://"))


def build_test_injector(overrides: Dict[object, Callable[[], object]]) -> Injector:
    injector = Injector()
    register_base(injector)
    for key, provider in overrides.items():
        injector.register(key, provider, override=True)
    return injector
```
