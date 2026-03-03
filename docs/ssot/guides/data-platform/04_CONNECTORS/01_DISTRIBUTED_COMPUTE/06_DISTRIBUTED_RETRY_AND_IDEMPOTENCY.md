# Distributed Retry and Idempotency

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Connectors and IO - Distributed
  Compute](../01_DISTRIBUTED_COMPUTE.md)

> **Goal**: Avoid duplicate side effects in distributed runs.

Key takeaways:

- Retries re-execute tasks; sinks must be idempotent.
- Idempotency keys combine run + step + partition.
- Storage boundaries enforce correctness, not the scheduler.

| Layer        | Strategy                   | Notes                   |
| ------------ | -------------------------- | ----------------------- |
| Step         | idempotency key            | `run_id:step:partition` |
| Storage      | upsert/merge               | deterministic writes    |
| Messaging    | commit after durable write | Kafka/RabbitMQ          |
| Orchestrator | retry policy               | backoff + max retries   |

Notes:

- For Dask/Ray, retries re-execute tasks.
- Sinks must be idempotent.
- Use `sink.mode=merge` where supported.

Retry budget (avoid double retry):

| Layer         | Scope        | Default | Rule                      |
| ------------- | ------------ | ------- | ------------------------- |
| Connector     | transient IO | 1-3     | small, fast               |
| Orchestrator  | step-level   | 0-1     | only if connector retries |
| Manual replay | window       | n/a     | use `backfill.*`          |

Notes:

- If connector retry profile is set, keep orchestrator retries low.
- Use `backfill.dedup_key` for safe replays.

Workload defaults (rule of thumb):

| Workload         | Connector retries | Orchestrator retries | Why                    |
| ---------------- | ----------------- | -------------------- | ---------------------- |
| Small API fetch  | 3                 | 0                    | avoid double retry     |
| Large batch ETL  | 1                 | 1                    | keep wall time bounded |
| ML feature build | 2                 | 0                    | idempotent at sink     |
| Critical finance | 1                 | 0                    | use manual replay      |

Retry budget balance (cost/latency):

| Priority | Budget      | SLA impact | Cost impact |
| -------- | ----------- | ---------- | ----------- |
| Low      | 0-1 retries | low        | low         |
| Medium   | 1-2 retries | medium     | medium      |
| High     | 2-3 retries | high       | high        |

Notes:

- Use low budget for strict SLAs.
- Use higher budget only with idempotent sinks.

Budget to max retries (rule of thumb):

| Budget | Connector retries | Orchestrator retries | Total | Use case     |
| ------ | ----------------- | -------------------- | ----- | ------------ |
| Low    | 1                 | 0                    | 1     | tight SLA    |
| Medium | 2                 | 0-1                  | 2-3   | balanced     |
| High   | 3                 | 0-1                  | 3-4   | non-critical |

SLA and cost guardrails:

| SLA tier | Cost cap | Budget | Action          |
| -------- | -------- | ------ | --------------- |
| Tight    | strict   | low    | disable retries |
| Standard | normal   | medium | limit retries   |
| Flexible | high     | high   | allow retries   |

Example (budget pinned):

```python
from di_effect_data.metadata_keys import SQL_PARAMS

pipeline_override = {
    "pipeline": {"metadata": {"sla.max_duration_s": 900}},
    "steps": [
        {
            "name": "extract_orders",
            "retries": 0,
            "metadata": {SQL_PARAMS: {"retry_profile": "fast"}},
        }
    ],
}
```

Retry budget decision (SLA vs cost):

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
graph LR
 subgraph Risk["Risk + Cost"]
 direction LR
 A{SLA Tight?}
 D{Cost Sensitive?}
 end
 subgraph Idem["Idempotency"]
 direction LR
 H{Idempotent?}
 end
 subgraph Budget["Budget"]
 direction LR
 L["Retry Budget Low"]
 M["Retry Budget Med"]
 N["Budget High"]
 end

 A -->|Yes| L
 A -->|No| D
 D -->|Yes| L
 D -->|No| M
 M --> H
 H -->|Yes| N
 H -->|No| L

classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
class L,M,N step
class A,D,H decision
```

Retry and checkpoint recovery flow:

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
graph LR
 subgraph Execution["Execution"]
 direction LR
 A["Step Failure"]
 B{Idempotent?}
 C["Retry in budget"]
 E["Fail Fast"]
 G["Write Sink"]
 end
 subgraph Checkpoint["Checkpoint"]
 direction LR
 D{Checkpoint OK?}
 F["Replay Window"]
 H["Checkpoint Advance"]
 end
 subgraph Quality["Quality"]
 direction LR
 I["Quality Check"]
 J{Pass}
 K["Accept Run"]
 L["Quarantine Window"]
 end

 A --> B
 B -->|Yes| C --> G
 B -->|No| D
 D -->|No| E
 D -->|Yes| F --> G
 G --> H --> I --> J
 J -->|Yes| K
 J -->|No| L

 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
 class A,C,E,F,G,H,I,K,L step
 class B,D,J decision
```
