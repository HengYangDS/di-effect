# 11.19 Spec Pack Builder - Pure Data

- **Status**: Active

- **Last Updated**: 2026-02-28

- **Reference map**:
  [../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md](../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md)

- **Example ID**: `APP-SPEC-PACK-001`

- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.19

```python
from typing import List
from di_effect_compat.attrs import frozen
from di_effect_core.registry.scope import Scope


@frozen
class ProviderSpec:
    key: object
    provider: object
    scope: Scope = Scope.SINGLETON
    override: bool = False


@frozen
class SystemSpec:
    providers: List[ProviderSpec]
    version: str = "v1"


def data_access_spec(dsn: str) -> SystemSpec:
    class Database:
        def __init__(self, dsn: str) -> None:
            self.dsn = dsn

    return SystemSpec(
        providers=[ProviderSpec(Database, lambda: Database(dsn), scope=Scope.SINGLETON)]
    )
```
