# Architecture Overview

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](../02_OVERVIEW.md)

Key takeaways:

- Application code builds specs; adapters export them.
- Core execution stays inside Injector/AsyncInjector.
- Orchestrators own scheduling and runtime.

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
graph LR
 subgraph App["App Layer"]
 direction LR
 DSL["Pipeline DSL"]
 Steps["Step Functions"]
 end

 subgraph Ext["Extensions"]
 direction LR
 Spec["Pipeline Spec"]
 Adapter["Orch Adapter"]
 end

 subgraph Core["Core"]
 direction LR
 Comp["Computation"]
 Inj["Injector/Async"]
 end

 subgraph Orch["Orchestrators"]
 direction LR
 AF["Airflow DAG"]
 DG["Dagster Job Assets"]
 PF["Prefect Flow"]
 DS["DolphinScheduler"]
 end

 DSL --> Spec
 Steps --> Spec
 Spec --> Adapter
 Spec --> Comp
 Comp --> Inj
 Adapter --> AF
 Adapter --> DG
 Adapter --> PF
 Adapter --> DS

 classDef layer1 fill:#fafafa,stroke:#424242,stroke-width:2px,color:#212121
 classDef layer2 fill:#f5f5f5,stroke:#616161,stroke-width:2px,color:#212121
 classDef layer3 fill:#eeeeee,stroke:#757575,stroke-width:2px,color:#212121
 class DSL,Steps layer3
 class Spec,Adapter,AF,DG,PF,DS layer2
 class Comp,Inj layer1
```
