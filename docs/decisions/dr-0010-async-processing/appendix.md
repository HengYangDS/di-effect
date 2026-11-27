---
subject: di-effect:decision:dr-0010:appendix
role: explanation
state: canonical
relations:
  part_of: ../dr-0010-async-processing.md
---

# DR-0010 Appendix

This page holds the boundary diagram of [DR-0010](../dr-0010-async-processing.md). It illustrates
the decision and adds nothing to it. The code owns the real types: `AsyncInjector` in
[`injector/variants/asyncio.py`](../../../packages/di-effect-core/src/di_effect_core/injector/variants/asyncio.py)
and `run_sync_callable` in
[`concurrency/asyncio.py`](../../../packages/di-effect-core/src/di_effect_core/concurrency/asyncio.py).

## Architecture boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["Core"]
 direction TB
 AsyncInjector["AsyncInjector"]:::core
 RunSyncCallable["run_sync_callable helper"]:::core
 AsyncInjector --> RunSyncCallable
 end
 subgraph User["User layer"]
 direction TB
 AsyncProviders["Async providers"]:::user
 SyncProviders["Sync providers"]:::user
 end
 AsyncProviders --> AsyncInjector
 SyncProviders --> ToThread
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef user fill:#f1f5f9,stroke:#64748b,stroke-width:2px,color:#0f172a
```

The diagram refers to a `ToThread` node that it does not define. The sync bridge it stands for is
the `run_sync_callable` helper above.
