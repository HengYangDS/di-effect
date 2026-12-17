---
subject: di-effect:decision:dr-0035:appendix
role: explanation
state: canonical
relations:
  part_of: ../../decisions/dr-0035-orchestration-adapter-contract.md
---

# DR-0035 Appendix

This page holds two diagrams of [DR-0035](../../decisions/dr-0035-orchestration-adapter-contract.md). They
illustrate the decision and add nothing to it. The code owns the real surfaces:
`OrchestrationAdapter` in
[`contracts/adapters.py`](../../../packages/di-effect-orchestration/src/di_effect_orchestration/contracts/adapters.py),
`compile_orchestration_source` in
[`runtime/compilation.py`](../../../packages/di-effect-orchestration/src/di_effect_orchestration/runtime/compilation.py)
and the four platform adapters in
[`platforms/airflow.py`](../../../packages/di-effect-orchestration/src/di_effect_orchestration/platforms/airflow.py)
and its siblings in the same directory.

## Decision tree

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 Start([Need orches]) --> Q1{Multi-orch?}
 Q1 -->|Yes| A1[Adapter contract]
 Q1 -->|No| Q2{Local only?}
 Q2 -->|Yes| A2[Local PipelineSpec]
 Q2 -->|No| A3[Re-evaluate]
 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
 classDef terminal fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
 class A1,A2,A3 step
 class Q1,Q2 decision
 class Start terminal
```

## Architecture boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Ext["Ext"]
 direction TB
 Spec["PipelineSpec"]:::boundary
 Adapter["OrchAdapter"]:::boundary
 Spec --> Adapter
 end
 subgraph Core["Core runtime"]
 direction TB
 Inj["Injector/Async"]:::core
 end
 subgraph Orch["Orchestrators"]
 direction TB
 AF["Airflow"]:::user
 DG["Dagster"]:::user
 PF["Prefect"]:::user
 DS["DolphinScheduler"]:::user
 end
 Adapter --> AF
 Adapter --> DG
 Adapter --> PF
 Adapter --> DS
 Spec --> Inj
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef boundary fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
 classDef user fill:#f1f5f9,stroke:#64748b,stroke-width:2px,color:#0f172a
```
