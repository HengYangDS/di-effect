# Data Carrier Patterns - Quick

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Connectors and IO - Distributed
  Compute](../01_DISTRIBUTED_COMPUTE.md)

> **Goal**: Choose the safest data passing mode per runtime boundary.

| Mode        | Carrier             | Best for             | Boundary         |
| ----------- | ------------------- | -------------------- | ---------------- |
| In-memory   | Python objects      | local unit tests     | same process     |
| Remote refs | futures/object refs | distributed compute  | cross worker     |
| Dataset ids | `inputs/outputs`    | large data + lineage | storage boundary |

Decision rules (object ref vs dataset id):

| If data                | Choose     | Reason            | Example                 |
| ---------------------- | ---------- | ----------------- | ----------------------- |
| < 10 MB, stable schema | object ref | low overhead      | Ray object ref          |
| >= 10 MB or unknown    | dataset id | safe boundary     | `ds://curated/features` |
| Needs lineage/audit    | dataset id | explicit tracking | `inputs/outputs`        |
| Cross cluster/env      | dataset id | durable storage   | S3 path                 |

Observability impact:

| Carrier    | Lineage | Quality       | Audit        |
| ---------- | ------- | ------------- | ------------ |
| In-memory  | limited | local only    | minimal      |
| Remote ref | partial | task-level    | adapter logs |
| Dataset id | full    | dataset-level | audit sink   |

Hook trigger map:

| Carrier    | Trigger point | Hook/Signal                       | Notes                        |
| ---------- | ------------- | --------------------------------- | ---------------------------- |
| In-memory  | step end      | `quality.pass` (local)            | no external audit            |
| Remote ref | task end      | `task.failed`/`task.success`      | no dataset lineage           |
| Dataset id | after write   | `lineage.emitted`, `quality.pass` | requires `lineage.emit=true` |

Carrier guardrails:

| Anti-pattern               | Risk           | Rule                      | Fix                      |
| -------------------------- | -------------- | ------------------------- | ------------------------ |
| Large payload in `Result`  | memory blowup  | disallow in prod          | use dataset id           |
| Remote ref across env      | lost artifacts | block                     | persist to storage       |
| In-memory for prod lineage | missing audit  | block                     | declare `inputs/outputs` |
| Missing `audit.sink`       | trace gap      | warn in dev, fail in prod | set pipeline metadata    |

Closed-loop example (carrier + governance):

```yaml
pipeline:
  metadata:
    audit.sink: openlineage
    lineage.emit: true
    quality.profile: standard
    governance.classification: pii
steps:
  - name: extract_orders
    outputs: [ds://raw/orders]
  - name: build_features
    inputs: [ds://raw/orders]
    outputs: [ds://curated/features]
    metadata:
      quality.checks: [row_count, schema]
      quality.severity: fail
```

Notes:

- Use dataset ids for anything crossing process or cluster boundaries.
- Remote refs should point to persisted data when size is uncertain.
- In-memory mode should be limited to small fixtures.

Example (dataset ids for lineage):

```yaml
steps:
  - name: extract_orders
    outputs: [ds://raw/orders]
  - name: build_features
    inputs: [ds://raw/orders]
    outputs: [ds://curated/features]
```

Data carrier flow (lineage + quality):

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
graph LR
 subgraph Compute["Compute"]
 direction LR
 A["Step Output"]
 B{Carrier}
 C["Local Test"]
 end
 subgraph Storage["Storage"]
 direction LR
 D["Ref Store"]
 E["Dataset Write"]
 end
 subgraph Governance["Governance"]
 direction LR
 F["Lineage Emit"]
 G["Quality Check"]
 end

 A --> B
 B -->|In-memory| C
 B -->|Remote ref| D
 B -->|Dataset id| E
 D --> E
 C --> F
 E --> F
 E --> G

classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
class A,C,D,E,F,G step
class B decision
```
