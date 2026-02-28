# 11.14 Provider Manifest - Data-Driven Registration

- **Status**: Active

- **Last Updated**: 2026-02-28

- **Reference map**:
  [../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md](../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md)

- **Example ID**: `APP-MANIFEST-001`

- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.14

```python
from typing import Callable, Iterable
from di_effect_compat.attrs import frozen
from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope


@frozen
class ProviderSpec:
    key: object
    provider: Callable[[], object]
    scope: Scope = Scope.SINGLETON
    override: bool = False


def register_manifest(registry: Injector, specs: Iterable[ProviderSpec]) -> None:
    for spec in specs:
        registry.register(
            spec.key, spec.provider, scope=spec.scope, override=spec.override
        )


class Database:
    pass


class Cache:
    pass


manifest = [
    ProviderSpec(Database, lambda: Database(), scope=Scope.SINGLETON),
    ProviderSpec(Cache, lambda: Cache(), scope=Scope.TRANSIENT),
]

injector = Injector()
register_manifest(injector, manifest)
```
