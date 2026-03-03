# Data Product Metrics

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Track product health and adoption.

| Metric    | Signal             | Use            |
| --------- | ------------------ | -------------- |
| Freshness | `data.freshness.s` | SLA compliance |
| Quality   | `quality.pass`     | trust score    |
| Usage     | query counts       | adoption       |

Metric families (minimal):

| Metric          | Definition            | SLO target     | Action         |
| --------------- | --------------------- | -------------- | -------------- |
| Freshness       | event-to-availability | \<= SLA        | alert + replay |
| Completeness    | volume bounds         | within min/max | block publish  |
| Accuracy        | rule-based checks     | `quality.pass` | fail or warn   |
| Reliability     | success rate          | >= 99%         | retry/fix      |
| Usability       | active consumers      | growth         | outreach       |
| Cost efficiency | cost per row          | within budget  | optimize       |

Health score (example): `health_score = 0.4*freshness + 0.3*quality + 0.2*reliability + 0.1*usage`

Metric ownership:

- `catalog.owner` defines product owner.
- `ownership.team` defines ops owner.
- Quality owner signs off on `quality.pass`.

Data product dashboard (minimal):

| Panel     | Metric             | Target        | Action        |
| --------- | ------------------ | ------------- | ------------- |
| Freshness | `data.freshness.s` | \<= SLA       | replay        |
| Quality   | `quality.pass`     | true          | block publish |
| Usage     | query count        | growth        | outreach      |
| Cost      | cost per row       | within budget | optimize      |

Data product SLO template (minimal):

| SLO          | Signal             | Target        | Notes       |
| ------------ | ------------------ | ------------- | ----------- |
| Freshness    | `data.freshness.s` | \<= SLA       | per tier    |
| Quality      | `quality.pass`     | true          | fail blocks |
| Availability | success rate       | >= 99%        | per week    |
| Cost         | cost per row       | within budget | per tier    |

PIT/CDC metrics (product view):

| Metric       | Signal             | Target  | Alert        |
| ------------ | ------------------ | ------- | ------------ |
| CDC lag      | `data.cdc.lag_s`   | \<= SLA | P2 if > SLA  |
| PIT coverage | `pit.coverage_pct` | >= 0.99 | P1 if < 0.95 |
| Gap count    | `pit.gap.count`    | 0       | P1 if > 0    |

Notes:

- Signal names are metrics, not metadata keys.
- Use `pit.gap.count` > 0 to trigger freeze + replay.

PIT/CDC action map:

| Condition                 | Action            | Owner    | Notes         |
| ------------------------- | ----------------- | -------- | ------------- |
| `data.cdc.lag_s` > SLA    | schedule replay   | ops      | warn P2       |
| `pit.coverage_pct` < 0.95 | freeze + backfill | platform | P1            |
| `pit.gap.count` > 0       | quarantine window | owner    | block publish |

Unified PIT/CDC recovery map:

| Signal                    | Action          | Owner    | Recovery point    |
| ------------------------- | --------------- | -------- | ----------------- |
| `pit.gap.count` > 0       | freeze + replay | platform | last checkpoint   |
| `data.cdc.lag_s` > SLA    | replay window   | ops      | checkpoint window |
| `pit.coverage_pct` < 0.95 | backfill        | owner    | snapshot boundary |

Alert threshold map:

| Severity | Signal           | Threshold | Action          |
| -------- | ---------------- | --------- | --------------- |
| P1       | `pit.gap.count`  | > 0       | freeze + replay |
| P2       | `data.cdc.lag_s` | > SLA     | ticket + replay |
| P3       | `quality.pass`   | false     | notify owner    |

PIT/CDC recovery runbook (compact):

| Step      | Action              | Signal             | Exit     |
| --------- | ------------------- | ------------------ | -------- |
| Detect    | `pit.gap.count` > 0 | P1 alert           | freeze   |
| Stabilize | pause compaction    | `audit.degraded=0` | healthy  |
| Backfill  | replay window       | `backfill.window`  | complete |
| Validate  | checksum + quality  | `quality.pass`     | pass     |
| Restore   | lift freeze         | `pit.coverage_pct` | >= 0.99  |

PIT/CDC recovery flow:

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 30, "padding": 4, "rankSpacing": 36}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
graph LR
 subgraph Ops["Ops"]
 direction LR
 A["Gap Detected"]
 B["Freeze Compaction"]
 end
 subgraph Platform["Platform"]
 direction LR
 C["Replay Window"]
 D["Validate Quality"]
 E{Pass}
 end
 subgraph Owner["Owner"]
 direction LR
 F["Restore Service"]
 G["Quarantine Window"]
 end

 A --> B --> C --> D --> E
 E -->|Yes| F
 E -->|No| G

 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
 class A,B,C,D,F,G step
 class E decision
```
