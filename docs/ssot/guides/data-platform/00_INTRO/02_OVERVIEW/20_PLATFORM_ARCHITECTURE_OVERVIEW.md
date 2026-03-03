# Platform Architecture - Overview

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](../02_OVERVIEW.md)

> **Goal**: Show the platform boundary and runtime dependencies.

Key takeaways:

- Specs and policies live in the platform layer.
- Execution lives in orchestrators and runtime systems.
- Governance surfaces through adapters, not core.

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
graph LR
 subgraph U["Users"]
 direction LR
 A["Analyst"]
 D["Developer"]
 end

 subgraph P["Platform"]
 direction LR
 S["Script Registry"]
 DSL["Pipeline DSL"]
 POL["Policy Meta"]
 AD["Adapters"]
 end

 subgraph R["Runtime"]
 direction LR
 OR["Orchestrators"]
 CP["Compute"]
 IO["IO Storage"]
 end

 subgraph G["Governance"]
 direction LR
 GOV["Access Control"]
 CAT["Catalog Lineage"]
 OBS["Observability"]
 end

 A --> S
 D --> DSL
 DSL --> AD
 POL --> AD
 S --> AD
 AD --> OR
 OR --> CP
 OR --> IO
 AD --> GOV
 AD --> CAT
 AD --> OBS

 classDef layer1 fill:#fafafa,stroke:#424242,stroke-width:2px,color:#212121
 classDef layer2 fill:#f5f5f5,stroke:#616161,stroke-width:2px,color:#212121
 classDef layer3 fill:#eeeeee,stroke:#757575,stroke-width:2px,color:#212121
 class A,D layer3
 class S,DSL,POL,AD layer1
 class OR,CP,IO,GOV,CAT,OBS layer2
```

Notes:

- The platform defines specs and policies.
- Runtime systems execute and store data.
- Adapters bridge both.
