# 11.8 Registry Overlays - Environment/Test

- **Status**: Active

- **Last Updated**: 2026-02-28

- **Reference map**:
  [../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md](../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md)

- **Example ID**: `APP-OVERLAY-001`

- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.7

```python
from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope


class Database:
    def __init__(self) -> None:
        self.name = "prod"


class FakeDatabase(Database):
    def __init__(self) -> None:
        super().__init__()
        self.name = "fake"


def register_base(registry: Injector) -> None:
    registry.register(Database, lambda: Database(), scope=Scope.SINGLETON)


def register_test_overrides(registry: Injector) -> None:
    registry.register(
        Database, lambda: FakeDatabase(), scope=Scope.SINGLETON, override=True
    )


injector = Injector()
register_base(injector)
register_test_overrides(injector)
```
