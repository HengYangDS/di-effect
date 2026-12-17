---
subject: di-effect:decision:dr-0013:appendix
role: explanation
state: canonical
relations:
  part_of: ../../decisions/dr-0013-progressive-compilation.md
---

# DR-0013 Appendix

This page holds the boundary diagram and two sketches of
[DR-0013](../../decisions/dr-0013-progressive-compilation.md). They illustrate the decision and add nothing to
it. The code owns the real types: `ExecutionPlan` and `compile_execution_plan` in
[`compiler/core.py`](../../../packages/di-effect-core/src/di_effect_core/compiler/core.py).

## Architecture boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["Core"]
 direction TB
 Compiler["Plan compiler"]:::core
 Plan["ExecutionPlan"]:::core
 Cache["Plan cache"]:::core
 Compiler --> Plan
 Plan --> Cache
 end
 subgraph User["User layer"]
 direction TB
 Runs["Injector runs"]:::user
 Changes["Registry changes"]:::user
 end
 Changes --> Compiler
 Cache --> Runs
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef user fill:#f1f5f9,stroke:#64748b,stroke-width:2px,color:#0f172a
```

## Plan cache sketch

Illustrative only. The kept cache is an LRU cache in `injector/plan_cache/core.py`, and its key
comes from `injector/plan_ops/cache.py`.

```python
from typing import Dict, Tuple


class ExecutionPlan:
    def __init__(self, registry_version: int, graph_version: int) -> None:
        self.registry_version = registry_version
        self.graph_version = graph_version


class PlanCache:
    def __init__(self) -> None:
        self._cache: Dict[object, "ExecutionPlan"] = {}

    def get(self, comp_key: object) -> "ExecutionPlan":
        return self._cache[comp_key]

    def put(self, comp_key: object, plan: "ExecutionPlan") -> None:
        self._cache[comp_key] = plan
```

## Canonicalization sketch

Illustrative only.

```python
def normalize_tokens(items):
    # Convert unordered inputs into deterministic tuples.
    return tuple(sorted(items))
```

Notes:

- Canonicalization happens before hashing or cache key generation.
- The cache is keyed by a stable computation key; plan validity uses the registry and graph
  versions.

## Topological ordering sketch

Illustrative only. The kept use of `graphlib.TopologicalSorter` is in `graph/core.py`.

```python
from graphlib import TopologicalSorter


def topo_order(edges):
    graph = TopologicalSorter(edges)
    return tuple(graph.static_order())
```

Notes:

- Use the standard-library `graphlib.TopologicalSorter`.
- The topological order feeds canonicalization and cache keys.
