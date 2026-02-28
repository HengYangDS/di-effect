# 11.16 Bootstrap Blueprint - Explicit Assembly

- **Status**: Active

- **Last Updated**: 2026-02-28

- **Reference map**:
  [../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md](../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md)

- **Example ID**: `APP-BOOT-001`

- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.16

```python
from typing import Iterable
from di_effect_compat.attrs import frozen
from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope
from di_effect_core.hooks.core import get_global_hooks


@frozen
class ProviderSpec:
    key: object
    provider: object
    scope: Scope = Scope.SINGLETON
    override: bool = False


@frozen
class BootSpec:
    providers: Iterable[ProviderSpec]
    hooks: Iterable[object]


def build_injector(spec: BootSpec) -> Injector:
    injector = Injector()
    for item in spec.providers:
        injector.register(
            item.key, item.provider, scope=item.scope, override=item.override
        )
    for hook in spec.hooks:
        get_global_hooks().register(hook)
    return injector


class Database:
    pass


spec = BootSpec(
    providers=[ProviderSpec(Database, lambda: Database(), scope=Scope.SINGLETON)],
    hooks=[],
)

injector = build_injector(spec)
```
