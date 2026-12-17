---
subject: di-effect:decision:dr-0014:appendix
role: explanation
state: canonical
relations:
  part_of: ../../decisions/dr-0014-parallel-resolution.md
---

# DR-0014 Appendix

This page holds the decision tree, the boundary diagram and three sketches of
[DR-0014](../../decisions/dr-0014-parallel-resolution.md). They illustrate the decision and add nothing to it.
The code owns the sync path:
[`injector/resolve_ops/resolve.py`](../../../packages/di-effect-core/src/di_effect_core/injector/resolve_ops/resolve.py).

## Decision tree

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 Start([Need parallel?]) --> Q1{Async injector?}
 Q1 -->|Yes| A1["Use AsyncInjector"]
 Q1 -->|No| Q2{Move work outside?}
 Q2 -->|Yes| A2[Parallelize in app]
 Q2 -->|No| A3[Re-evaluate]
 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
 classDef terminal fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
 class A1,A2,A3 step
 class Q1,Q2 decision
 class AsyncInjector,Start terminal
```

## Architecture boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["Core"]
 direction TB
 Injector["Injector"]:::core
 Plan["ExecutionPlan"]:::core
 Injector --> Plan
 end
 subgraph User["User layer"]
 direction TB
 Sync["Sync workloads"]:::user
 Async["Async workloads"]:::user
 end
 Sync --> Injector
 Async --> Injector
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef user fill:#f1f5f9,stroke:#64748b,stroke-width:2px,color:#0f172a
```

## Sequential resolution sketch

Illustrative only. The kept path walks the plan's precompiled, lazy and dynamic lists; the sketch
uses a generic `steps` list.

```python
def resolve_sequential(plan, resolver):
    results = []
    for step in plan.steps:
        results.append(resolver(step))
    return results
```

Notes:

- The sync path remains deterministic and single-threaded.
- Parallelism is an explicit boundary decision outside the core.

## External parallelization boundary sketch

Illustrative only.

```python
from concurrent.futures import ThreadPoolExecutor


def resolve_in_app_boundary(steps, resolver, max_workers=4):
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = [pool.submit(resolver, step) for step in steps]
        return [f.result() for f in futures]
```

Notes:

- If parallelism is required, do it at the application boundary.
- For large pipelines, consider optional `joblib` (the `parallel` extra), not core changes.

## Rejected thread pool sketch

Illustrative only. This is the form the record rejected.

```python
from concurrent.futures import ThreadPoolExecutor


def resolve_parallel(dependencies, resolve):
    with ThreadPoolExecutor(max_workers=4) as pool:
        return list(pool.map(resolve, dependencies))
```

Notes:

- Rejected because of the GIL, the determinism risk and the overlap with `AsyncInjector`.
- If revisited, use standard-library executors or optional `joblib`.
