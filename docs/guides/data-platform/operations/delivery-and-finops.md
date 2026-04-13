# Data Platform - Operations Runbook - Delivery and FinOps

- **Status**: Active
- **Last Updated**: 2026-03-24
- **Index**: [Data Platform Guide](../README.md)
- **Reference map**: [Operations](../operations.md)
- **Back**: [Operations](../operations.md)

## Contents

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Delivery and
  FinOps](#data-platform---operations-runbook---delivery-and-finops)
- [Data Product Release Flow (L1/L2/L3)](#data-product-release-flow-l1l2l3)
- [Cost Controls and FinOps](#cost-controls-and-finops)
- [Monitoring Dashboard Layout (Minimum)](#monitoring-dashboard-layout-minimum)
- [Self-Serve Portal and UX](#self-serve-portal-and-ux)

______________________________________________________________________

## Automated Regression and Replay Testing

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Delivery and
  FinOps](#data-platform---operations-runbook---delivery-and-finops)

> **Goal**: Catch regressions before production runs.

| Test type      | Scope             | Trigger      | Output      |
| -------------- | ----------------- | ------------ | ----------- |
| Contract tests | schema + checks   | PR / release | pass/fail   |
| Replay tests   | `backfill.window` | nightly      | diff report |
| Lineage diff   | inputs/outputs    | release      | graph diff  |

Notes:

- Replays must pin `release.version`.
- Use deterministic seeds and fixed windows.

Replay testing profile:

| Profile | Window      | Scope | Output            |
| ------- | ----------- | ----- | ----------------- |
| Nightly | 24 hours    | full  | diff report       |
| Release | full window | full  | acceptance report |

Notes:

- Replay configs use policy registry
  ([packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml](../../../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml))
  keys (SSOT);
  [Policy DSL - Metadata Keys](../appendix.md#policy-dsl---metadata-keys) is the documentation
  mirror.

Required artifacts:

- replay config (window + params)
- expected metrics (`quality.pass`, `data.volume.rows`)
- diff report stored in audit sink

Notes:

- If replay diff exceeds threshold, block promotion.
- Always include `release.version` plus the script registry hash (`script.hash`) when available.

______________________________________________________________________

## Alerting Strategy and Tiering

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Delivery and
  FinOps](#data-platform---operations-runbook---delivery-and-finops)

> **Goal**: Reduce noise while keeping incidents actionable.

| Severity | Signal                 | Action          | TTL       |
| -------- | ---------------------- | --------------- | --------- |
| P1       | `pit.gap.count` > 0    | page + freeze   | immediate |
| P2       | `data.cdc.lag_s` > SLA | ticket + replay | 1 hour    |
| P3       | `quality.pass` warn    | notify owner    | 1 day     |

Notes:

- Include `release.version` and `ownership.team` in alerts.
- Suppress duplicates within the same window.

Alerting hygiene:

- Use a 10-15 min debounce window for flapping signals.
- Page only on P1/P2; P3 is async.
- Auto-close alerts when `pit.gap.count` is 0 for the window.

Escalation rules:

- P1: page SRE immediately, freeze compaction, open incident.
- P2: notify platform + schedule replay.
- P3: notify owner, track in weekly report.

Data map alert thresholds:

| Severity | Signal                   | Threshold | Action          | Notes                   |
| -------- | ------------------------ | --------- | --------------- | ----------------------- |
| P1       | `lineage.coverage_pct`   | < 0.95    | page + freeze   | gold tier only          |
| P1       | `lineage.gap.count`      | > 0       | page + replay   | break in expected edges |
| P2       | `lineage.refresh.lag_s`  | > SLA     | ticket + resync | refresh cadence breach  |
| P2       | `catalog.refresh.lag_s`  | > SLA     | ticket + resync | metadata staleness      |
| P3       | `data.map.index.lag_s`   | > SLA     | notify owner    | search/index lag        |
| P3       | `data.map.ui.error_rate` | > 1%      | notify owner    | UI reliability          |

______________________________________________________________________

## Integration Go-Live Checklist (Minimum)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Delivery and
  FinOps](#data-platform---operations-runbook---delivery-and-finops)

> **Goal**: Provide a minimal, repeatable go-live path for integrations.

| Step | Action                                  | Evidence                     |
| ---- | --------------------------------------- | ---------------------------- |
| 1    | register catalog + schema               | catalog entry visible        |
| 2    | enable lineage emit                     | lineage graph renders        |
| 3    | enable quality checks + thresholds      | quality report pass          |
| 4    | validate audit sink + access controls   | audit events received        |
| 5    | set SLOs (`obs.*`, `sla.*`)             | dashboard green              |
| 6    | run PIT/backfill replay (if applicable) | replay diff within threshold |

Notes:

- Use [Integration Acceptance Checklist
  (Minimum)](../appendix.md#integration-acceptance-checklist-minimum) for minimum acceptance
  evidence.
- Use [Signal Dictionary (Minimal)](../appendix.md#signal-dictionary-minimal) for signal
  dictionary.
- Keep a rollback plan and a single owner (`ownership.team`).
- Use [Canary and Rollback Template
  (Minimal)](../appendix.md#canary-and-rollback-template-minimal) for canary/rollback template.

______________________________________________________________________

## Canary and Rollback Template (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Delivery and
  FinOps](#data-platform---operations-runbook---delivery-and-finops)

> **Goal**: Provide a safe release pattern without heavyweight machinery.

| Phase    | Action                             | Success signal                    | Rollback trigger            |
| -------- | ---------------------------------- | --------------------------------- | --------------------------- |
| Canary   | route 5-10% of runs to new release | `quality.pass` + stable freshness | `quality.pass=false` or lag |
| Observe  | watch 1-3 cycles (per SLA)         | no drift in volume/latency        | `data.cdc.lag_s` > SLA      |
| Promote  | increase to 100%                   | SLO dashboards green              | any P1/P2 alert             |
| Rollback | restore prior `release.version`    | diff within threshold             | repeated failures           |

Notes:

- Keep canary duration aligned with `obs.freshness_sla_s`.
- Always retain prior script hashes for immediate rollback.
- Record canary decisions in the audit sink.

______________________________________________________________________

## Production Change Gate (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Delivery and
  FinOps](#data-platform---operations-runbook---delivery-and-finops)

> **Goal**: Provide a unified gate template for production changes.

Key takeaways:

- Use the same gate for pipeline changes and new dataset releases.
- Store gate evidence in the audit sink.
- Keep gate thresholds aligned with the hot path SLA runbook.

| Gate           | Minimum requirement                | Audit fields                             |
| -------------- | ---------------------------------- | ---------------------------------------- |
| Change request | impact assessment + replay window  | `release.version`, `ownership.team`      |
| Canary         | 5-10% traffic or 1-2 trading days  | `canary.percent`, `canary.window`        |
| Gate pass      | `quality.pass=true` + SLA met      | `obs.freshness_sla_s`, `quality.profile` |
| Rollback       | trigger condition + target version | `rollback.trigger`, `rollback.target`    |

Notes:

- High-impact changes must attach lineage diff and impact radius.
- Keep gate policy consistent with the hot path runbook.

______________________________________________________________________

## Change Impact Analysis (Minimal)

> **Goal**: Make change radius explicit before promotion.

Minimum fields:

| Field           | Description                     |
| --------------- | ------------------------------- |
| `dataset_id`    | primary change target           |
| `impact_radius` | downstream datasets + consumers |
| `lineage.diff`  | before/after lineage snapshot   |
| `sla_impact`    | expected SLA change             |
| `rollback_plan` | fallback version or recovery    |
| `owner`         | accountable team                |

Notes:

- Derive the downstream list from the data map.
- Store the report id in the audit sink.

### Release Freeze and Change Window (Minimal)

> **Goal**: Prevent high-risk releases during sensitive windows.

| Window    | Rule                                | Evidence             |
| --------- | ----------------------------------- | -------------------- |
| Standard  | release only inside approved window | `change_window_id`   |
| Freeze    | market open/close + major events    | `freeze.calendar`    |
| Emergency | P1-only + exec approval             | `freeze.override_id` |

Notes:

- Align windows with the trading calendar and L1 SLA windows.
- All overrides must be logged in the audit sink.

______________________________________________________________________

## Data Product Release Flow (L1/L2/L3)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Delivery and
  FinOps](#data-platform---operations-runbook---delivery-and-finops)

> **Goal**: Make L1/L2/L3 release expectations explicit.

L1 (hot):

- Publish minute_base v0 + patch first; protect latency.
- Health score and SLA snapshot must be visible.

L2 (warm):

- Enrich within 1-5 minutes; carry patch version metadata.
- Quality and lineage checks must be complete.

L3 (cold/PIT):

- Finalize at T+0/T+1 with PIT reconcile evidence.
- Provide replay window and consistency report.

Notes:

- Tighten thresholds for gold datasets via `catalog.tier`.
- Default to no-go on any active P1 incident.

______________________________________________________________________

## Responsibility Matrix (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Delivery and
  FinOps](#data-platform---operations-runbook---delivery-and-finops)

> **Goal**: Clarify ownership for L1/L2/L3 operations.

| Role              | L1                  | L2                      | L3                | Notes                     |
| ----------------- | ------------------- | ----------------------- | ----------------- | ------------------------- |
| Platform          | SLA/compute         | orchestration stability | archive/replay    | unified runbook ownership |
| Data engineering  | ingest/processing   | enrich/clean            | PIT/CDC           | data correctness          |
| Research/analysis | validation/feedback | quality acceptance      | factor validation | business sign-off         |
| Ops               | monitoring/alerts   | monitoring/alerts       | monitoring/alerts | on-call coverage          |

Notes:

- `ownership.team` is the operational owner; `catalog.owner` is the data product owner.
- Escalation uses the [incident template](incident-template.md) and audit events.

______________________________________________________________________

## Gray Release and Dual-Write Strategy (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Delivery and
  FinOps](#data-platform---operations-runbook---delivery-and-finops)

> **Goal**: Reduce release risk by running old and new paths in parallel.

Key takeaways:

- Use dual-write only for high-impact changes.
- Keep the window time-boxed and evidence-driven.
- Compare outputs before full promotion.

| Mode       | Use case             | Exit condition     | Evidence               |
| ---------- | -------------------- | ------------------ | ---------------------- |
| Shadow     | read-only comparison | diff \<= threshold | `diff_report.md`       |
| Dual-write | old + new outputs    | stable window      | `dual_write_report.md` |
| Cutover    | switch primary       | SLA stable         | `release.promoted`     |

Notes:

- Record `schema.version` and `release.version` for both paths.
- Dual-write costs must be time-bound and budgeted.

______________________________________________________________________

## Change Announcement and Subscriber Confirmation (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Delivery and
  FinOps](#data-platform---operations-runbook---delivery-and-finops)

> **Goal**: Ensure downstream consumers acknowledge high-impact changes.

| Stage     | Action                   | Evidence           |
| --------- | ------------------------ | ------------------ |
| Announce  | publish change notice    | `change_notice_id` |
| Confirm   | collect acknowledgements | `subscriber_ack`   |
| Release   | promote after window     | `release.version`  |
| Follow-up | post-release summary     | release report     |

Notes:

- Announcements must include `dataset_id`, `release.version`, and impact radius.
- Auto-notify on tier changes or SLA adjustments.

______________________________________________________________________

## Unified Response Matrix

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Delivery and
  FinOps](#data-platform---operations-runbook---delivery-and-finops)

> **Goal**: Standardize signals, actions, owners, and acceptance criteria.

| Signal                    | Action          | Owner    | Acceptance                 | Notes |
| ------------------------- | --------------- | -------- | -------------------------- | ----- |
| `pit.gap.count` > 0       | freeze + replay | platform | `quality.pass`             | P1    |
| `quality.pass=false`      | block publish   | owner    | `quality.pass=true`        | P3    |
| `data.cdc.lag_s` > SLA    | replay window   | ops      | `data.cdc.lag_s` \<= SLA   | P2    |
| `merge.conflict_pct` > 5% | quarantine      | owner    | conflict < 1%              | P2    |
| canary fail               | rollback        | platform | `release.version` restored | P1    |

______________________________________________________________________

## Cost Controls and FinOps

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Delivery and
  FinOps](#data-platform---operations-runbook---delivery-and-finops)

> **Goal**: Make cost visible and controllable.

| Tag              | Source   | Use             |
| ---------------- | -------- | --------------- |
| `ownership.team` | metadata | cost allocation |
| `catalog.tier`   | metadata | storage class   |
| `resource.queue` | metadata | pool budgeting  |

Guardrails:

- Cap `resource.concurrency` by tier.
- Enforce budget alerts on high-tier pipelines.
- Require `ownership.team` and `catalog.tier` for attribution.
- Block untagged pipelines in prod.

Cost model (minimal):

| Cost driver   | Meter                                              | Attribution      | Control            |
| ------------- | -------------------------------------------------- | ---------------- | ------------------ |
| Compute       | `resource.cpu`/`resource.memory_mb`/`resource.gpu` | `ownership.team` | queue caps         |
| Storage       | `catalog.tier`, `lifecycle.retention_days`         | `catalog.owner`  | retention/archival |
| Network       | cross-region `source.uri`/`sink.uri`               | platform         | locality policy    |
| Orchestration | run count + retries                                | platform         | retry caps         |

Budget enforcement tiers:

| Tier     | Trigger       | Action             | Notes    |
| -------- | ------------- | ------------------ | -------- |
| Warn     | >= 80% budget | notify owner       | no block |
| Throttle | >= 100%       | cap concurrency    | auto     |
| Freeze   | >= 120%       | block non-critical | approval |

Optimization levers:

- Partition sizing and compaction cadence.
- Compression and column pruning.
- Cache hot joins for repeatable windows.
- Reduce retries after deterministic failures.

______________________________________________________________________

## Resource Isolation and Quotas (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Delivery and
  FinOps](#data-platform---operations-runbook---delivery-and-finops)

> **Goal**: Protect L1 hot path from shared-resource contention.

Key takeaways:

- L1 workloads run in fixed resource pools and never share with batch jobs.
- Research queries use quotas and concurrency caps; throttling is automatic.
- Retention policy drives storage tiering and approval for overages.

Minimum rules:

- Keep 10-15% capacity headroom for backfill and incident recovery.
- Tag every pipeline with `ownership.team` and `catalog.tier`.
- Enforce `resource.queue` separation for L1/L2/L3 pools.

______________________________________________________________________

## Cost Anomaly Detection and Budget Alerts (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Delivery and
  FinOps](#data-platform---operations-runbook---delivery-and-finops)

> **Goal**: Detect unexpected cost spikes before they impact budgets.

| Signal                 | Trigger              | Action                   | Evidence      |
| ---------------------- | -------------------- | ------------------------ | ------------- |
| `cost.daily`           | > 1.2x baseline      | alert owner              | cost report   |
| `cost.variance_pct`    | > 30% week-over-week | investigate              | incident note |
| `budget.remaining_pct` | < 20%                | freeze non-critical runs | change log    |

Notes:

- Use `ownership.team` and `resource.queue` tags for attribution.
- Budget overrides require approval and audit log entry.

______________________________________________________________________

## Performance and Capacity Baseline

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Delivery and
  FinOps](#data-platform---operations-runbook---delivery-and-finops)

> **Goal**: Define minimal performance gates for production.

| Metric      | Baseline window | Target    | Action                      |
| ----------- | --------------- | --------- | --------------------------- |
| Throughput  | 7 days          | stable    | scale workers               |
| P95 latency | 7 days          | \<= SLA   | optimize                    |
| CPU usage   | 24 hours        | \<= 80%   | adjust `resource.cpu`       |
| Memory      | 24 hours        | \<= 80%   | adjust `resource.memory_mb` |
| Queue wait  | 24 hours        | \<= 5 min | rebalance `resource.queue`  |

Notes:

- Use p95 for latency and throughput.
- Collect baselines per `catalog.tier`.

Trigger actions (when breached):

| Condition          | Action                     | Owner    | Notes                   |
| ------------------ | -------------------------- | -------- | ----------------------- |
| P95 latency > SLA  | increase `resource.cpu`    | ops      | scale out               |
| Queue wait > 5 min | rebalance queues           | platform | adjust `resource.queue` |
| Memory > 80%       | raise `resource.memory_mb` | ops      | avoid OOM               |
| Throughput drop    | investigate                | owner    | check partitions        |

______________________________________________________________________

## Monitoring Dashboard Layout (Minimum)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Delivery and
  FinOps](#data-platform---operations-runbook---delivery-and-finops)

> **Goal**: Provide a baseline platform dashboard layout.

- Ingest: throughput, error rate, end-to-end latency.
- Stream: lag, backlog size, subscription success rate.
- Query: P50/P95/P99 latency, slow query ratio.
- Storage: partition sizes, DFS replica health.
- System: CPU, RAM, disk IO, network.

______________________________________________________________________

## Data Product Metrics

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Delivery and
  FinOps](#data-platform---operations-runbook---delivery-and-finops)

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
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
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

______________________________________________________________________

## Self-Serve Portal and UX

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Delivery and
  FinOps](#data-platform---operations-runbook---delivery-and-finops)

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
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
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
