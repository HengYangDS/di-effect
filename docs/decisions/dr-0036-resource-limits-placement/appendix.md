---
subject: di-effect:decision:dr-0036:appendix
role: explanation
state: canonical
relations:
  part_of: ../dr-0036-resource-limits-placement.md
---

# DR-0036 Appendix

This page holds the architecture boundary diagram of
[DR-0036](../dr-0036-resource-limits-placement.md). It illustrates the decision and adds nothing to
it. The `Perf Package` node names `di-effect-perf`, which was removed on 2026-04-14 (`def127f50`).
The circuit breaker, the retry, the timeout wrapper and the guard are in
[`runtime/resilience.py`](../../../packages/di-effect-core/src/di_effect_core/runtime/resilience.py)
and the bulkhead is in
[`concurrency/asyncio.py`](../../../packages/di-effect-core/src/di_effect_core/concurrency/asyncio.py),
both in the core.

## Architecture boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 56.0, "padding": 12.0, "rankSpacing": 68.0}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart TB
 subgraph Core["Core Package"]
   direction TB
   CoreLimits["Resource Limits"]
   CoreExceptions["Resource Errors"]
   CoreValidation["Contract Checks"]
 end
 subgraph Perf["Perf Package"]
   direction TB
   PerfResilience["Resilience"]
   PerfOptimization["Performance"]
 end
 subgraph Obs["Observability"]
   direction TB
   ObsMetrics["Metrics"]
   ObsLogging["Logging"]
   ObsResources["Resource Mon"]
 end
 Core --> Perf
 Core --> Obs
 Perf -.-> Obs
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef extension fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
 class Core core
 class Perf,Obs extension
```
