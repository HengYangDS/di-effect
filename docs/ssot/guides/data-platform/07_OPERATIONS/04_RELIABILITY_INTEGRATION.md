# Data Platform - Operations Runbook - Reliability and Integration

- **Index**: [../README.md](../README.md)
- **Section Index**: [README.md](README.md)
- **Back**: [../../README.md](../../README.md)
- **Spec/Plan/Runner**: [../13_SPEC_PLAN_RUNNER.md](../13_SPEC_PLAN_RUNNER.md)
- **Status**: Active
- **Last Updated**: 2026-02-10
- **Reference map**: [../00_INTRO/02_OVERVIEW.md](../00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu ->
  Yong)

---

## Contents

- [Other Focus Areas - Reliability and Integration](#other-focus-areas---reliability-and-integration)
- [Data Map Operations - Refresh, Gap Detection, Ownership Sync](#data-map-operations---refresh-gap-detection-ownership-sync)

---

## Other Focus Areas - Reliability and Integration

### 1. Automated Regression and Replay Testing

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

- Replay configs use policy registry (`di_effect_data/policy/registry.toml`) keys (SSOT); Appendix A
  is the documentation mirror (see
  [../90_APPENDIX.md](../90_APPENDIX.md#appendix-a-policy-dsl---metadata-keys)).

Required artifacts:

- replay config (window + params)
- expected metrics (`quality.pass`, `data.volume.rows`)
- diff report stored in audit sink

Notes:

- If replay diff exceeds threshold, block promotion.
- Always include `release.version` plus the script registry hash (`script.hash`) when available.

### 2. Alerting Strategy and Tiering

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

### 3. Integration Go-Live Checklist (Minimum)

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

- Use Appendix Q for minimum acceptance evidence (see
  [../90_APPENDIX.md](../90_APPENDIX.md#appendix-q-integration-acceptance-checklist-minimum)).
- Use Appendix Q.1 for signal dictionary (see
  [../90_APPENDIX.md](../90_APPENDIX.md#appendix-q1-signal-dictionary-minimal)).
- Keep a rollback plan and a single owner (`ownership.team`).
- Use Appendix R for canary/rollback template (see
  [../90_APPENDIX.md](../90_APPENDIX.md#appendix-r-canary-and-rollback-template-minimal)).

### 3.1 Canary and Rollback Template (Minimal)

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

### 3.2 Production Change Gate (Minimal)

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

#### Change Impact Analysis (Minimal)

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

#### Release Freeze and Change Window (Minimal)

> **Goal**: Prevent high-risk releases during sensitive windows.

| Window    | Rule                                | Evidence             |
| --------- | ----------------------------------- | -------------------- |
| Standard  | release only inside approved window | `change_window_id`   |
| Freeze    | market open/close + major events    | `freeze.calendar`    |
| Emergency | P1-only + exec approval             | `freeze.override_id` |

Notes:

- Align windows with the trading calendar and L1 SLA windows.
- All overrides must be logged in the audit sink.

### 3.3 Data Product Release Flow (L1/L2/L3)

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

### 3.4 Responsibility Matrix (Minimal)

> **Goal**: Clarify ownership for L1/L2/L3 operations.

| Role              | L1                  | L2                      | L3                | Notes                     |
| ----------------- | ------------------- | ----------------------- | ----------------- | ------------------------- |
| Platform          | SLA/compute         | orchestration stability | archive/replay    | unified runbook ownership |
| Data engineering  | ingest/processing   | enrich/clean            | PIT/CDC           | data correctness          |
| Research/analysis | validation/feedback | quality acceptance      | factor validation | business sign-off         |
| Ops               | monitoring/alerts   | monitoring/alerts       | monitoring/alerts | on-call coverage          |

Notes:

- `ownership.team` is the operational owner; `catalog.owner` is the data product owner.
- Escalation uses the incident template and audit events.

### 3.5 Gray Release and Dual-Write Strategy (Minimal)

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

### 3.6 Change Announcement and Subscriber Confirmation (Minimal)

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

### 4. Unified Response Matrix

> **Goal**: Standardize signals, actions, owners, and acceptance criteria.

| Signal                    | Action          | Owner    | Acceptance                 | Notes |
| ------------------------- | --------------- | -------- | -------------------------- | ----- |
| `pit.gap.count` > 0       | freeze + replay | platform | `quality.pass`             | P1    |
| `quality.pass=false`      | block publish   | owner    | `quality.pass=true`        | P3    |
| `data.cdc.lag_s` > SLA    | replay window   | ops      | `data.cdc.lag_s` \<= SLA   | P2    |
| `merge.conflict_pct` > 5% | quarantine      | owner    | conflict < 1%              | P2    |
| canary fail               | rollback        | platform | `release.version` restored | P1    |

### 4. Cost Controls and FinOps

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

### 4.1 Resource Isolation and Quotas (Minimal)

> **Goal**: Protect L1 hot path from shared-resource contention.

Key takeaways:

- L1 workloads run in fixed resource pools and never share with batch jobs.
- Research queries use quotas and concurrency caps; throttling is automatic.
- Retention policy drives storage tiering and approval for overages.

Minimum rules:

- Keep 10-15% capacity headroom for backfill and incident recovery.
- Tag every pipeline with `ownership.team` and `catalog.tier`.
- Enforce `resource.queue` separation for L1/L2/L3 pools.

### 4.2 Cost Anomaly Detection and Budget Alerts (Minimal)

> **Goal**: Detect unexpected cost spikes before they impact budgets.

| Signal                 | Trigger              | Action                   | Evidence      |
| ---------------------- | -------------------- | ------------------------ | ------------- |
| `cost.daily`           | > 1.2x baseline      | alert owner              | cost report   |
| `cost.variance_pct`    | > 30% week-over-week | investigate              | incident note |
| `budget.remaining_pct` | < 20%                | freeze non-critical runs | change log    |

Notes:

- Use `ownership.team` and `resource.queue` tags for attribution.
- Budget overrides require approval and audit log entry.

### 5. Performance and Capacity Baseline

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

### 5.1 Monitoring Dashboard Layout (Minimum)

> **Goal**: Provide a baseline platform dashboard layout.

- Ingest: throughput, error rate, end-to-end latency.
- Stream: lag, backlog size, subscription success rate.
- Query: P50/P95/P99 latency, slow query ratio.
- Storage: partition sizes, DFS replica health.
- System: CPU, RAM, disk IO, network.

### 6. Data Product Metrics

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
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 30, "rankSpacing": 36, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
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

### 7. Self-Serve Portal and UX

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
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 30, "rankSpacing": 36, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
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

### 8. Connector Consistency Standard

> **Goal**: Keep connectors behaviorally consistent.

| Aspect      | Standard           | Notes              |
| ----------- | ------------------ | ------------------ |
| Errors      | classify by type   | retry vs fail      |
| Idempotency | required for sinks | use `sink.mode`    |
| Timeouts    | explicit           | no hidden defaults |

### 8.1 Source Failover and Degradation (Minimal)

> **Goal**: Keep pipelines available without hiding data risk.

Key takeaways:

- Primary/secondary is explicit and ordered.
- Failover is adapter-owned and audit-visible.
- Degradation is time-bounded and never silent.

Minimal policy keys (see Appendix A):

- `source.candidates`, `source.failover.mode`
- `source.degrade.policy`, `source.degrade.max_staleness_s`

Operational rules (minimal):

| Trigger                       | Action                        | Evidence                    |
| ----------------------------- | ----------------------------- | --------------------------- |
| primary unhealthy             | failover to next candidate    | audit event + source used   |
| no healthy candidates         | degrade if allowed, else fail | audit event + degraded=true |
| degraded output age too large | fail fast + page              | freshness breach            |

Notes:

- Use `source.failover.mode=manual` for regulated datasets.
- Degraded runs should lower `quality.severity` to warn unless explicitly approved.
- The failover flow is defined in
  [02_SCHEMA_CHECKPOINT.md](../04_CONNECTORS/02_SCHEMA_CHECKPOINT.md#multi-source-failover-and-degradation-minimal).

### 8.2 Failover/Degrade Runbook (Minimal)

> **Goal**: Provide a short, repeatable response when primary sources fail.

Triggers:

- `source.failover.count` > 0
- `source.degraded=true`
- `data.freshness.s` > `obs.freshness_sla_s`

Runbook (minimal):

| Step | Action                                  | Evidence                            | Exit criteria               |
| ---- | --------------------------------------- | ----------------------------------- | --------------------------- |
| 1    | confirm primary outage                  | source health check logs            | issue confirmed             |
| 2    | fail over to next candidate             | audit event with chosen source      | data available              |
| 3    | if no candidates, enable degradation    | audit event + staleness window      | output within max staleness |
| 4    | run quality + volume checks             | `quality.pass`, `data.volume.rows`  | within bounds               |
| 5    | notify owners + open incident           | ticket + `ownership.team`           | tracking created            |
| 6    | restore primary and disable degradation | audit event + freshness back to SLA | `source.degraded=false`     |

Notes:

- Use `source.failover.mode=manual` for critical datasets; require approval before step 2.
- If `source.degrade.max_staleness_s` is breached, fail fast and page.

### 8.3 Failover Drill Plan (Quarterly, Minimal)

> **Goal**: Validate failover behavior before an incident.

Plan (minimal):

| Step | Action                              | Evidence                              |
| ---- | ----------------------------------- | ------------------------------------- |
| 1    | choose a representative pipeline    | drill ticket                          |
| 2    | simulate primary outage             | source health check log               |
| 3    | verify auto/manual failover         | audit event + `source.failover.count` |
| 4    | validate freshness + quality bounds | `data.freshness.s`, `quality.pass`    |
| 5    | restore primary and clear degrade   | `source.degraded=false`               |

Notes:

- Run drills on non-peak windows.
- Record results in the audit sink and attach to the drill ticket.

### 8.4 Failover Alerting Policy (Env + Tier, Minimal)

> **Goal**: Keep failover noise low while preserving safety.

| Signal/Condition                           | Dev              | Test             | Prod (Gold/Silver/Bronze)    |
| ------------------------------------------ | ---------------- | ---------------- | ---------------------------- |
| `source.failover.count` > 0                | warn             | ticket           | page / ticket / warn         |
| `source.degraded=true`                     | warn             | ticket           | page / ticket / warn         |
| `data.freshness.s` > `obs.freshness_sla_s` | warn             | ticket           | page / ticket / warn         |
| `staleness_s` > `source.degrade.max_*`     | fail fast + page | fail fast + page | fail fast + page (all tiers) |

Notes:

- Gold tier pages on any failover/degrade event; Silver is ticket; Bronze is warn.
- Use Appendix Q.2/Q.3 for default thresholds and tier overrides.

### 8.5 Source Failover Dashboard (Minimal)

> **Goal**: Make failover/degradation visible at a glance.

Panels (minimal):

| Panel                  | Signal(s)                                              | Target           | Notes                          |
| ---------------------- | ------------------------------------------------------ | ---------------- | ------------------------------ |
| Failover count         | `source.failover.count`                                | 0 in prod (gold) | group by dataset + tier        |
| Active degradation     | `source.degraded`                                      | false            | show active degraded datasets  |
| Freshness vs max stale | `data.freshness.s` vs `source.degrade.max_staleness_s` | \<= 100%         | for degraded outputs only      |
| Freshness lag          | `data.freshness.s` vs `obs.freshness_sla_s`            | \<= SLA          | overlay SLA band               |
| Quality signal         | `quality.pass`                                         | true             | correlate with failover events |

Notes:

- Filter by `catalog.tier`, `ownership.team`, and `release.version`.
- Annotate with audit events (`source.failover`, `source.degraded`) for context.
- Incident template: [06_INCIDENT_TEMPLATE.md](06_INCIDENT_TEMPLATE.md).

Minimal Grafana panel snippet (illustrative):

```json
{
  "title": "Source Failover Count",
  "type": "timeseries",
  "targets": [
    {
      "expr": "sum by (dataset, tier) (source_failover_count)",
      "legendFormat": "{{dataset}}/{{tier}}"
    }
  ],
  "fieldConfig": {
    "defaults": {
      "thresholds": {
        "mode": "absolute",
        "steps": [
          {"color": "green", "value": null},
          {"color": "yellow", "value": 1},
          {"color": "red", "value": 2}
        ]
      }
    }
  }
}
```

Notes:

- Replace `source_failover_count` with your metrics backend naming.
- Use labels for `catalog.tier` and `ownership.team`.

### 8.6 Backup, Snapshot, and Restore (Minimal)

> **Goal**: Align RPO/RTO targets with dataset tier.

Tier matrix (minimum):

| Tier   | RPO       | RTO        | Snapshot cadence | Restore drill |
| ------ | --------- | ---------- | ---------------- | ------------- |
| Gold   | \<= 5 min | \<= 60s    | every 15 min     | monthly       |
| Silver | \<= 1 h   | \<= 30 min | daily            | quarterly     |
| Bronze | \<= 24 h  | \<= 4 h    | weekly           | semiannual    |

Notes:

- Backups include metadata, access policies, and job configs.
- Restore drills must record `restore_run_id` and verification results.

### 8.7 Streaming HA and Subscription Failover (Minimal)

> **Goal**: Recover streaming subscriptions without breaking L1 SLAs.

Minimum flow:

1. Detect subscription timeout or disconnect.
2. Resolve new leader and rebuild subscription.
3. Replay from `last_offset` to close gaps.
4. Validate `row_count` and `quality.pass`.

Notes:

- Record failover events in the incident log.
- Replay and validation must not consume L1 hot path pools.

### 8.8 Vendor SLA and Backup Mapping (Minimal)

> **Goal**: Make external vendor SLAs explicit and auditable.

| Vendor   | Datasets      | Ingest mode  | SLA        | Backup      | Notes       |
| -------- | ------------- | ------------ | ---------- | ----------- | ----------- |
| vendor_a | tick/snapshot | private feed | P99 \<= 2s | vendor_b    | dual-source |
| vendor_c | fundamentals  | FTP          | T+1        | local cache | batch       |
| vendor_d | news          | API          | \<= 30m    | local cache | dedupe      |

Notes:

- L1 hot path must have dual sources or a switchable backup.
- Vendor incidents are recorded in `vendor_incident_log`.

### 8.9 Cross-Region and Data Sovereignty (Minimal)

> **Goal**: Meet data sovereignty and HA needs without violating compliance.

| Scenario        | Pattern                            | Evidence                                         |
| --------------- | ---------------------------------- | ------------------------------------------------ |
| Low-latency     | cross-region subscribe (read-only) | `replication.log`                                |
| Historical sync | batch export/import                | `export_event`                                   |
| Restricted data | masked views only                  | `governance.classification`, `governance.region` |

Notes:

- `governance.classification` + `governance.region` tags drive allowed sync.
- Failover promotion must be approved and audited.

### 8.10 Chaos Drills and Fault Injection (Minimal)

> **Goal**: Validate RTO/RPO and alerting under controlled failures.

| Drill              | Fault             | Expected            | Evidence     |
| ------------------ | ----------------- | ------------------- | ------------ |
| Source outage      | stop primary feed | failover within SLA | drill report |
| Storage loss       | snapshot restore  | restore \<= RTO     | restore log  |
| Orchestrator stall | pause scheduler   | backlog alert       | incident log |

Notes:

- Run quarterly for gold-tier datasets.
- Record `drill_id`, `release.version`, and `ownership.team`.

### 9. Orchestrator Implementation Checklist

> **Goal**: Map connector rules to orchestration behavior.

| Orchestrator     | Required mapping                       | Minimum enforcement       | Notes                                  |
| ---------------- | -------------------------------------- | ------------------------- | -------------------------------------- |
| Airflow          | retries + SLA + dataset inlets/outlets | preserve `inputs/outputs` | map pools to `resource.queue`          |
| Dagster          | op retry policy + assets               | preserve `inputs/outputs` | use asset checks for `quality.*`       |
| Prefect          | task retries + concurrency             | preserve `inputs/outputs` | tag with `ownership.team`              |
| DolphinScheduler | task retry + queue                     | preserve `inputs/outputs` | use worker groups for `resource.queue` |

Notes:

- Retries should not exceed connector retry budget.
- Export lineage via native dataset/asset metadata where possible.

### 10. Orchestrator Differences - Quick

| Orchestrator     | Limitation                | Impact            | Workaround               |
| ---------------- | ------------------------- | ----------------- | ------------------------ |
| Airflow          | dataset lineage is coarse | fewer edges       | use `Dataset` ids        |
| Dagster          | asset checks required     | extra config      | define check assets      |
| Prefect          | retries per task          | no DAG-level      | keep retries low         |
| DolphinScheduler | limited datasets          | no native lineage | external lineage adapter |

Behavior contract (minimal):

| Aspect      | Rule                       | Policy keys                       | Failure mode  |
| ----------- | -------------------------- | --------------------------------- | ------------- |
| Idempotency | sinks honor `sink.mode`    | `sink.mode`, `backfill.dedup_key` | fail fast     |
| Checkpoint  | resume with `checkpoint.*` | `checkpoint.*`                    | safe replay   |
| Schema      | validate on read/write     | `schema.*`                        | block         |
| Metrics     | emit `obs.*`               | `obs.*`                           | warn          |
| Timeouts    | explicit in config         | `source.params`                   | retry/timeout |

Error taxonomy (connector-level):

| Error class   | Examples               | Action             | Retry profile |
| ------------- | ---------------------- | ------------------ | ------------- |
| Transient IO  | network reset, timeout | retry              | fast          |
| Rate limit    | throttling, 429        | retry with backoff | slow          |
| Auth          | expired token, denied  | fail fast          | none          |
| Data contract | schema mismatch        | fail fast          | none          |
| Conflict      | duplicate key on merge | idempotent retry   | bounded       |
| Corruption    | checksum mismatch      | quarantine         | none          |

Retry/backoff profiles (adapter-owned):

| Profile | Backoff              | Max attempts | Use case             |
| ------- | -------------------- | ------------ | -------------------- |
| fast    | exponential + jitter | 3            | transient IO         |
| slow    | exponential + jitter | 6            | rate limit           |
| bounded | linear + jitter      | 2            | idempotent conflicts |
| none    | no retry             | 0            | contract/auth        |

Notes:

- Configure profile via `source.params.retry_profile` or `SQL_PARAMS["retry_profile"]`.
- Connector retries handle transient IO; orchestrator retries handle step-level failure.
- Avoid double-retry: if connector retries, keep orchestrator retries low.
- Retry only after idempotent write or with `backfill.dedup_key`.

Retry profile config (minimal):

```python
from di_effect_data.metadata_keys import SQL_DIALECT
from di_effect_data.metadata_keys import SQL_PARAMS

retry_profile_override = {
    "steps": [
        {
            "name": "extract_orders",
            "metadata": {
                "source.type": "rdbms",
                "resource.uri": "res://di-effect/examples/sql/postgres/examples/orders/orders_extract@v1",
                SQL_DIALECT: "postgres",
                SQL_PARAMS: {"retry_profile": "slow"},
            },
        },
        {
            "name": "load_orders",
            "metadata": {
                "sink.type": "duckdb",
                "sink.table": "orders_detail",
                "sink.mode": "merge",
                "backfill.dedup_key": "order_id",
                "source.params": {"retry_profile": "bounded"},
            },
        },
    ]
}
```

Capability matrix (minimal):

| Capability  | Source        | Sink          | Notes              |
| ----------- | ------------- | ------------- | ------------------ |
| Incremental | watermark     | merge         | required for large |
| Partitioned | `partition.*` | `partition.*` | required           |
| Bulk load   | batch fetch   | bulk write    | optional           |
| Pushdown    | predicates    | n/a           | prefer             |

Connector capability matrix (by source/sink):

| System    | Incremental | Idempotent | Replay  | Notes                          |
| --------- | ----------- | ---------- | ------- | ------------------------------ |
| RDBMS     | yes         | yes        | window  | use `resource.uri` + watermark |
| S3/File   | partial     | yes        | window  | rely on partitioning           |
| API       | partial     | no         | bounded | rate limits                    |
| FTP       | no          | no         | manual  | extract-only                   |
| DuckDB    | n/a         | yes        | window  | local sink                     |
| DolphinDB | yes         | yes        | window  | `DDB_*` scripts                |

Acceptance checklist (end-to-end):

| Check     | Signal                | Scope     | Pass          |
| --------- | --------------------- | --------- | ------------- |
| Row count | `obs.volume.min/max`  | partition | within bounds |
| Checksum  | hash diff             | window    | match         |
| Latency   | `data.freshness.s`    | pipeline  | \<= SLA       |
| Drift     | `obs.drift.threshold` | window    | \<= threshold |
| Replay    | `backfill.window`     | window    | consistent    |

Connector test checklist:

- Deterministic row counts and checksums.
- Idempotent writes for retries.
- Checkpoint resume within window.
- Error classification mapping validated.
- Lineage emission on success.

### 11. Multi-Cloud and Multi-Env Migration

> **Goal**: Keep migrations predictable and reversible.

| Step    | Action        | Notes                 |
| ------- | ------------- | --------------------- |
| Plan    | diff configs  | isolate env overrides |
| Dry run | replay window | compare checksums     |
| Cutover | pin release   | rollback path ready   |

Notes:

- Keep env config in external YAML or typed config.
- Always pin `release.version` for migrations.

Config layering (recommended):

| Layer  | Owner    | Scope           | Example             |
| ------ | -------- | --------------- | ------------------- |
| Base   | platform | shared defaults | `resource.*`        |
| Env    | ops      | dev/test/prod   | `trigger.*`         |
| Region | infra    | residency       | `governance.region` |
| Secret | security | credentials     | vault ref           |

Migration modes:

| Mode           | Use                | Risk   | Notes           |
| -------------- | ------------------ | ------ | --------------- |
| Dual run       | validation         | low    | compare outputs |
| Canary         | limited partitions | medium | fast rollback   |
| Blue/green     | cutover            | medium | isolate risk    |
| Lift-and-shift | infra move         | high   | re-validate     |

### 12. Migration Runbook Flow - Cutover/Rollback

> **Goal**: Make cutover reversible with explicit gates.

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 30, "rankSpacing": 36, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
graph LR
 subgraph Plan["Plan/Prep"]
 direction LR
 A["Plan Diff"]
 B["Baseline Snapshot"]
 end
 subgraph Validate["Validate"]
 direction LR
 C["Dual Run Window"]
 D["Compare Checksums"]
 E{Gate Pass}
 K["Fix Config"]
 end
 subgraph Cutover["Cutover"]
 direction LR
 F["Cutover Release"]
 end
 subgraph Observe["Observe"]
 direction LR
 G["Monitor SLO"]
 H{Stable}
 I["Finalize Cleanup"]
 J["Rollback Release"]
 end

 A --> B --> C --> D --> E
 E -->|Yes| F --> G --> H
 E -->|No| K --> C
 H -->|Yes| I
 H -->|No| J

 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
 class A,B,C,D,F,G,I,J,K step
 class E,H decision
```

Parity checks:

- Dataset counts and checksums match.
- `quality.pass` matches by window.
- Lineage edges stable after cutover.
- Alert volume does not increase.

Data residency rules:

- Keep data in-region when required.
- Enforce `source.uri`/`sink.uri` locality.
- Audit cross-region transfers.

### 13. Dev/Test/Prod Promotion Gates

> **Goal**: Provide a clear release path with rollback guards.

| Stage | Entry criteria    | Required checks                    | Blockers          |
| ----- | ----------------- | ---------------------------------- | ----------------- |
| Dev   | policy lint       | unit tests                         | schema errors     |
| Test  | replay window     | checksum + quality + impact report | drift > threshold |
| Prod  | approval + canary | SLA + lineage + impact report      | audit missing     |

Notes:

- Use `release.version` and the script registry hash (`script.hash`) for promotion.
- If `quality.pass=false`, block promotion.
- Lineage gate assumes `lineage.emit=true` in metadata.
- Impact report uses Appendix N template and must be stored in the audit sink.

### 13.1 Release Event Stream - Publish and Rollback

> **Goal**: Make release lifecycle auditable with minimal, stable events.

Key takeaways:

- Release events are signals, not metadata keys.
- Events are emitted by adapters or CI gates.

| Event                    | When          | Required fields                                    |
| ------------------------ | ------------- | -------------------------------------------------- |
| `release.proposed`       | pre-gate      | `release.version`, `script.hash` (registry), `env` |
| `release.canary.started` | canary start  | `release.version`, `run_id`, `env`                 |
| `release.promoted`       | prod promote  | `release.version`, `env`, `actor`                  |
| `release.blocked`        | gate fail     | `release.version`, `reason`, `env`                 |
| `release.rolled_back`    | rollback      | `release.version`, `prior.version`, `env`          |
| `release.finalized`      | stable window | `release.version`, `env`, `time`                   |

Rules:

- Always include `release.version` and the script registry hash (`script.hash`) where available.
- Capture `reason` for blocked or rollback events.

Release and rollback runbook (compact):

| Step      | Action                 | Signal             | Fallback      |
| --------- | ---------------------- | ------------------ | ------------- |
| Preflight | lock config + validate | policy lint pass   | stop          |
| Canary    | run small window       | `quality.pass`     | rollback      |
| Monitor   | check SLA + lineage    | `data.freshness.s` | freeze        |
| Promote   | pin version            | `release.version`  | rollback      |
| Rollback  | re-pin prior           | `release.version`  | manual replay |

Release acceptance checklist (compact):

| Check     | Signal                 | Pass          | Action           |
| --------- | ---------------------- | ------------- | ---------------- |
| Quality   | `quality.pass`         | true          | promote          |
| Lineage   | `lineage.emitted`      | true          | promote          |
| Freshness | `data.freshness.s`     | \<= SLA       | promote          |
| Data map  | `data.map.index.lag_s` | \<= SLA       | promote          |
| Cost      | cost per row           | within budget | optimize         |
| Audit     | `audit.sink`           | present       | block if missing |

Acceptance signal map:

| Domain    | Signal                 | Source          | Gate     |
| --------- | ---------------------- | --------------- | -------- |
| Quality   | `quality.pass`         | quality adapter | block    |
| Lineage   | `lineage.emitted`      | lineage adapter | block    |
| Freshness | `data.freshness.s`     | obs             | warn     |
| Data map  | `data.map.index.lag_s` | index job       | warn     |
| Cost      | cost per row           | finops          | optimize |

Governance exception flow (minimal):

| Step    | Action            | Approval | Audit              |
| ------- | ----------------- | -------- | ------------------ |
| Request | submit exception  | owner    | `access.requested` |
| Review  | risk assessment   | security | `access.reviewed`  |
| Grant   | time-bound access | admin    | `access.granted`   |
| Expire  | auto revoke       | system   | `access.revoked`   |

Release runbook flow:

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 30, "rankSpacing": 36, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
graph LR
 subgraph Preflight["Preflight"]
 direction LR
 A["Preflight Validate"]
 end
 subgraph Canary["Canary"]
 direction LR
 B["Canary Run"]
 C{Quality Pass}
 D["Rollback Version"]
 end
 subgraph Observe["Observe"]
 direction LR
 E["Monitor SLA"]
 F{Stable}
 end
 subgraph Promote["Promote"]
 direction LR
 G["Promote Release"]
 H["Record Audit"]
 end

 A --> B --> C
 C -->|No| D
 C -->|Yes| E --> F
 F -->|No| D
 F -->|Yes| G --> H

 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
 class A,B,D,E,G,H step
 class C,F decision
```

### Data Map Operations - Refresh, Gap Detection, Ownership Sync

> **Goal**: Keep the data map accurate and reliable with explicit operational runbooks.

Key takeaways:

- Refresh pipelines are scheduled and monitored like production jobs.
- Gap detection compares expected vs emitted lineage.
- Ownership sync is enforced before prod promotion for gold tier.

Refresh jobs (minimal):

| Job                   | Cadence | Input                               | Output               | Owner    |
| --------------------- | ------- | ----------------------------------- | -------------------- | -------- |
| Catalog sync          | hourly  | script registry + pipeline registry | catalog entities     | platform |
| Lineage consolidation | hourly  | lineage events + DAG edges          | lineage edges        | platform |
| Search index refresh  | hourly  | catalog + lineage snapshot          | search index         | platform |
| Ownership sync        | daily   | `ownership.team` + `catalog.owner`  | normalized ownership | platform |

Gap detection rules:

| Rule                           | Signal                  | Action         | Notes                       |
| ------------------------------ | ----------------------- | -------------- | --------------------------- |
| Missing expected lineage edges | `lineage.gap.count`     | alert + replay | compare expected vs emitted |
| Low coverage for gold tier     | `lineage.coverage_pct`  | page + freeze  | block prod promotion        |
| Stale lineage snapshot         | `lineage.refresh.lag_s` | resync job     | refresh cadence breach      |
| Stale catalog snapshot         | `catalog.refresh.lag_s` | resync job     | refresh cadence breach      |

Ownership sync rules:

| Rule                            | Signal                   | Action                  | Notes                     |
| ------------------------------- | ------------------------ | ----------------------- | ------------------------- |
| Missing owner for gold datasets | `catalog.owner.missing`  | block prod + notify     | must set `catalog.owner`  |
| Owner mismatch vs registry      | `ownership.drift.count`  | open ticket + reconcile | registry vs catalog       |
| Missing operational team        | `ownership.team.missing` | block prod + notify     | `ownership.team` required |

Runbook (compact):

| Step     | Signal                  | Action                   | Exit criteria     |
| -------- | ----------------------- | ------------------------ | ----------------- |
| Detect   | `lineage.gap.count`     | alert + freeze           | gap closed        |
| Resync   | `catalog.refresh.lag_s` | run catalog sync job     | lag \<= SLA       |
| Repair   | `ownership.drift.count` | reconcile ownership      | drift == 0        |
| Validate | `lineage.coverage_pct`  | replay window + checksum | coverage >= 0.99  |
| Restore  | `data.map.index.lag_s`  | rebuild index + verify   | index lag \<= SLA |

Index rebuild strategy:

| Mode         | Trigger                    | Latency | Cost |
| ------------ | -------------------------- | ------- | ---- |
| Incremental  | hourly sync, small diffs   | low     | low  |
| Full rebuild | schema change, large drift | high    | high |

| Mode         | Risk                 | Use case                  |
| ------------ | -------------------- | ------------------------- |
| Incremental  | missed edges         | default path              |
| Full rebuild | lowest inconsistency | major change or incidents |

Decision rule (minimal):

- If `lineage.gap.count` > 0 or index lag > 2x SLA, run full rebuild.
- Otherwise use incremental rebuild.

Notes:

- Signals are metrics, not metadata keys.
- Ownership sync does not require script content access.

#### Data Map Backfill and Rebuild (Minimal)

> **Goal**: Recover the data map from authoritative logs when gaps occur.

Key takeaways:

- Backfill uses audit + lineage events; no script access required.
- Rebuild is a controlled, time-bounded operation.

| Step     | Input                       | Action                    | Exit criteria     |
| -------- | --------------------------- | ------------------------- | ----------------- |
| Freeze   | `lineage.gap.count` > 0     | pause index refresh       | gap confirmed     |
| Backfill | lineage + audit logs        | replay events for window  | coverage >= 0.99  |
| Rebuild  | catalog snapshot + lineage  | rebuild search index      | index lag \<= SLA |
| Verify   | coverage + freshness checks | compare to SLO thresholds | alerts cleared    |

Notes:

- Prefer incremental backfill; use full rebuild after schema changes or large drift.
