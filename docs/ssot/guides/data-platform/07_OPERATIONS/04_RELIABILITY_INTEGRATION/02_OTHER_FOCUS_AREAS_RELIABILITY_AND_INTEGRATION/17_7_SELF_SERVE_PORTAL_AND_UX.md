# Self-Serve Portal and UX

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Let users discover and operate data safely.

| Capability         | Audience | Notes               |
| ------------------ | -------- | ------------------- |
| Catalog + search   | analysts | powered by lineage  |
| Quality dashboards | owners   | show `quality.pass` |
| Access request     | all      | RBAC/ABAC workflow  |

Portal module map:

| Module             | Audience  | Guardrail             | Evidence       |
| ------------------ | --------- | --------------------- | -------------- |
| Catalog search     | analysts  | classification filter | access log     |
| Pipeline templates | engineers | policy lint           | run history    |
| Quality dashboard  | owners    | SLA/SLO view          | audit          |
| Lineage explorer   | all       | redaction             | lineage events |
| Access request     | all       | RBAC/ABAC             | approval trail |

Role capability matrix:

| Role     | Request | Run     | Approve | View raw |
| -------- | ------- | ------- | ------- | -------- |
| Analyst  | yes     | limited | no      | no       |
| Engineer | yes     | yes     | no      | scoped   |
| Owner    | yes     | yes     | yes     | scoped   |
| Admin    | yes     | yes     | yes     | yes      |

Self-serve flow:

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
graph LR
 subgraph Requester["Requester"]
 direction LR
 R["Request Dataset"]
 F["Fix Request"]
 end
 subgraph Platform["Platform"]
 direction LR
 V["Policy Validate"]
 A{Approve}
 P["Provision Access"]
 end
 subgraph Runtime["Runtime"]
 direction LR
 U["Run Pipeline"]
 M["Monitor Quality"]
 end

 R --> V --> A
 A -->|Yes| P --> U --> M
 A -->|No| F

 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
 class R,V,P,U,M,F step
 class A decision
```

Portal principles:

- Default to safe, least privilege.
- Template-first, config-not-code.
- Visible ownership and lineage.
- Auditable by default.
