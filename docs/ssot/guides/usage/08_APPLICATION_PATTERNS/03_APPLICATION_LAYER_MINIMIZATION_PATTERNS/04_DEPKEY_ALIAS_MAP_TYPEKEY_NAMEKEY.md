# 11.4 DepKey Alias Map - TypeKey \<-> NameKey

- **Status**: Active

- **Last Updated**: 2026-02-28

- **Reference map**:
  [../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md](../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md)

- **Example ID**: `APP-ALIAS-001`

- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.3

```python
from typing import Dict, Any
from di_effect_core.injector.core import Injector
from di_effect_core.keys.core import DepKey
from di_effect_core.keys.core import NameKey
from di_effect_core.keys.core import TypeKey


class Database:
    def __init__(self, dsn: str) -> None:
        self.dsn = dsn


DB_KEY = NameKey("infra.db.primary")
alias_map: Dict[DepKey, DepKey] = {TypeKey(Database): DB_KEY}

injector = Injector()
injector.register(DB_KEY, lambda: Database("postgresql://localhost"))


def resolve_with_aliases(
    injector: Injector, key: DepKey, aliases: Dict[DepKey, DepKey]
) -> Any:
    return injector.resolve(aliases.get(key, key))


db = resolve_with_aliases(injector, TypeKey(Database), alias_map)
```
