# 11.20 Spec Composition Order - Base -> Env -> Test

- **Status**: Active

- **Last Updated**: 2026-02-28

- **Reference map**:
  [../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md](../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md)

- **Example ID**: `APP-SPEC-MERGE-001`

- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.20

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


def merge_in_order(specs: List[SystemSpec]) -> SystemSpec:
    providers: List[ProviderSpec] = []
    for spec in specs:
        providers.extend(spec.providers)
    version = specs[0].version if specs else "v1"
    return SystemSpec(providers=providers, version=version)


base = SystemSpec(providers=[ProviderSpec("db", lambda: "prod")])
env = SystemSpec(providers=[ProviderSpec("db", lambda: "staging", override=True)])
test = SystemSpec(providers=[ProviderSpec("db", lambda: "test", override=True)])

final_spec = merge_in_order([base, env, test])  # base -> env -> test
```
