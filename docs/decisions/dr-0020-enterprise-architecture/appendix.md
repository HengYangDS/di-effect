---
subject: di-effect:decision:dr-0020:appendix
role: explanation
state: canonical
relations:
  part_of: ../dr-0020-enterprise-architecture.md
---

# DR-0020 Appendix

This page holds the ecosystem layering diagram of [DR-0020](../dr-0020-enterprise-architecture.md).
It illustrates the decision and adds nothing to it. Two nodes carry package names,
`di-effect-core` and `di-effect-stdlib`, and [`packages/README.md`](../../../packages/README.md)
lists both. The other nodes carry capability or category labels.

## Architecture boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
subgraph Core["Core package"]
 direction TB
 Kernel["di-effect-core"]:::core
 end
 subgraph Stdlib["Stdlib package"]
 direction TB
 StdlibPkg["di-effect-stdlib"]:::boundary
 end
 subgraph Extensions["Extensions"]
 direction TB
 Obs["Observability"]:::boundary
 Perf["Performance"]:::boundary
 Orchestration["Orchestration"]:::boundary
 end
 subgraph Ecosystem["Ecosystem"]
 direction TB
 Vendors["Vendor adapters"]:::user
 Partners["Partner tooling"]:::user
 end
 Kernel --> StdlibPkg --> Extensions --> Ecosystem
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef boundary fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
 classDef user fill:#f1f5f9,stroke:#64748b,stroke-width:2px,color:#0f172a
```

The `Performance` node has no package today: `di-effect-perf` was removed on 2026-04-14
(`def127f50`).
