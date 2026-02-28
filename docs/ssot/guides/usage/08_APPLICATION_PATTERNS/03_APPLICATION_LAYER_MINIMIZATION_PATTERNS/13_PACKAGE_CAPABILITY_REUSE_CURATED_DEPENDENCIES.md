# 11.13 Package Capability Reuse - Curated Dependencies

- **Status**: Active

- **Last Updated**: 2026-02-28

- **Reference map**:
  [../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md](../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md)

- **Example ID**: `APP-REUSE-001`

- **Document references**: guides/usage/03_ENTERPRISE_POSITIONING.md §9.13

```python
from cachetools import TTLCache, cached
from tenacity import retry, wait_fixed, stop_after_attempt
from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope

_cache = TTLCache(maxsize=256, ttl=30)


@retry(wait=wait_fixed(0.1), stop=stop_after_attempt(3))
@cached(_cache)
def fetch_user(user_id: int) -> dict:
    return {"id": user_id}


class UserService:
    def get_user(self, user_id: int) -> dict:
        return fetch_user(user_id)


injector = Injector()
injector.register(UserService, lambda: UserService(), scope=Scope.SINGLETON)
```
