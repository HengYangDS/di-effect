# Architecture Boundary

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../ADR-001-IMMUTABILITY.md](../ADR-001-IMMUTABILITY.md)

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["Core"]
 direction TB
 Registry["Registry backend"]:::core
 Graph["Graph pmap/pset"]:::core
 Plan["Plan tuple"]:::core
 Scope["Scope backend+lock"]:::runtime
 Registry --- Graph --- Plan --- Scope
 end
 subgraph Boundary["Boundary"]
 direction TB
 Effect["Effect (R,E,T)"]:::boundary
 Computation["Computation immut"]:::boundary
 Effect --- Computation
 end
 subgraph User["User"]
 direction TB
 Strategy["StrategyState dict"]:::user
 Factor["FactorData NumPy"]:::user
 Plugin["Plugin structure"]:::user
 Strategy --- Factor --- Plugin
 end
 Core --> Boundary --> User
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef boundary fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
 classDef user fill:#f1f5f9,stroke:#64748b,stroke-width:2px,color:#0f172a
 classDef runtime fill:#fff7ed,stroke:#f97316,stroke-width:2px,color:#7c2d12
 style Core fill:#f8fafc,stroke:#e2e8f0,stroke-width:1px,color:#0f172a
 style Boundary fill:#f5f3ff,stroke:#e9d5ff,stroke-width:1px,color:#0f172a
 style User fill:#f8fafc,stroke:#e2e8f0,stroke-width:1px,color:#0f172a
```

**Isolation Mechanism**: Effect is the only boundary; the framework manages Effect composition
without intruding on Effect internals or business data structures. The user layer remains
unconstrained.

---
