---
subject: di-effect:decision:dr-0016:appendix
role: explanation
state: canonical
relations:
  part_of: ../../decisions/dr-0016-global-cache.md
---

# DR-0016 Appendix

This page holds the boundary diagram and two sketches of [DR-0016](../../decisions/dr-0016-global-cache.md). They
illustrate the decision and add nothing to it. The code owns the cache:
[`injector/global_cache.py`](../../../packages/di-effect-core/src/di_effect_core/injector/global_cache.py).

## Architecture boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["Core"]
 direction TB
 Injector["Injector"]:::core
 GlobalCache["GlobalCache opt"]:::core
 Injector --> GlobalCache
 end
 subgraph User["User layer"]
 direction TB
 Shared["Shared resources"]:::user
 Isolated["Isolated resources"]:::user
 end
 Shared --> GlobalCache
 Isolated --> Injector
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef user fill:#f1f5f9,stroke:#64748b,stroke-width:2px,color:#0f172a
```

## GlobalCache sketch

Illustrative only. The kept class is the same shape with one addition: a miss returns a private
sentinel that `is_missing` recognizes, not `None`.

```python
from threading import Lock

from cachetools import TTLCache


class GlobalCache:
    def __init__(self, maxsize: int, ttl_s: int) -> None:
        self._cache = TTLCache(maxsize=maxsize, ttl=ttl_s)
        self._lock = Lock()

    def get(self, key: object) -> object:
        with self._lock:
            return self._cache.get(key)

    def set(self, key: object, value: object) -> None:
        with self._lock:
            self._cache[key] = value
```

Notes:

- Keys should include registry and graph version identifiers.
- Cleanup is explicit; caches are process-local only.

## Cache key sketch

Illustrative only. The kept key is built in
[`registration.py`](../../../packages/di-effect-core/src/di_effect_core/injector/services/sync/registration.py).

```python
registry_version = 42
graph_version = 7
provider_id = "type:app.Service"
scope_name = "singleton"

key = (
    registry_version,
    graph_version,
    provider_id,
    scope_name,
)
```

Notes:

- Keep keys low-cardinality to avoid cache blowups.
- Include the scope name only when scope affects instance identity.
