# Data Platform - Operations Runbook - Reliability and Integration

- **Status**: Active
- **Last Updated**: 2026-03-24
- **Index**: [Data Platform Guide](../README.md)
- **Reference map**: [Operations](../operations.md)
- **Back**: [Operations](../operations.md)

## Connector Consistency Standard

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](#other-focus-areas---reliability-and-integration)

> **Goal**: Keep connectors behaviorally consistent.

| Aspect      | Standard           | Notes              |
| ----------- | ------------------ | ------------------ |
| Errors      | classify by type   | retry vs fail      |
| Idempotency | required for sinks | use `sink.mode`    |
| Timeouts    | explicit           | no hidden defaults |

______________________________________________________________________

## Source Failover and Degradation (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](#other-focus-areas---reliability-and-integration)

> **Goal**: Keep pipelines available without hiding data risk.

Key takeaways:

- Primary/secondary is explicit and ordered.
- Failover is adapter-owned and audit-visible.
- Degradation is time-bounded and never silent.

Minimal policy keys (see [Policy DSL - Metadata Keys](../appendix.md#policy-dsl---metadata-keys)):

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
  [Data Platform - Connectors and IO - Schema and
  Checkpoint](../connectors.md#multi-source-failover-and-degradation-minimal).

______________________________________________________________________

## Failover/Degrade Runbook (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](#other-focus-areas---reliability-and-integration)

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

______________________________________________________________________

## Failover Drill Plan (Quarterly, Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](#other-focus-areas---reliability-and-integration)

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

______________________________________________________________________

## Failover Alerting Policy (Env + Tier, Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](#other-focus-areas---reliability-and-integration)

> **Goal**: Keep failover noise low while preserving safety.

| Signal/Condition                           | Dev              | Test             | Prod (Gold/Silver/Bronze)    |
| ------------------------------------------ | ---------------- | ---------------- | ---------------------------- |
| `source.failover.count` > 0                | warn             | ticket           | page / ticket / warn         |
| `source.degraded=true`                     | warn             | ticket           | page / ticket / warn         |
| `data.freshness.s` > `obs.freshness_sla_s` | warn             | ticket           | page / ticket / warn         |
| `staleness_s` > `source.degrade.max_*`     | fail fast + page | fail fast + page | fail fast + page (all tiers) |

Notes:

- Gold tier pages on any failover/degrade event; Silver is ticket; Bronze is warn.
- Use [Default Thresholds (Minimal)](../appendix.md#default-thresholds-minimal) and
  [Tier-to-Threshold Matrix (Minimal)](../appendix.md#tier-to-threshold-matrix-minimal) for
  default thresholds and tier overrides.

______________________________________________________________________

## Source Failover Dashboard (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](#other-focus-areas---reliability-and-integration)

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
- Incident template: [Data Platform - Operations Runbook - Incident Template
  (Minimal)](incident-template.md).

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

______________________________________________________________________

## Backup, Snapshot, and Restore (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](#other-focus-areas---reliability-and-integration)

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

______________________________________________________________________

## Streaming HA and Subscription Failover (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](#other-focus-areas---reliability-and-integration)

> **Goal**: Recover streaming subscriptions without breaking L1 SLAs.

Minimum flow:

1. Detect subscription timeout or disconnect.
1. Resolve new leader and rebuild subscription.
1. Replay from `last_offset` to close gaps.
1. Validate `row_count` and `quality.pass`.

Notes:

- Record failover events in the incident log.
- Replay and validation must not consume L1 hot path pools.

______________________________________________________________________

## Vendor SLA and Backup Mapping (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](#other-focus-areas---reliability-and-integration)

> **Goal**: Make external vendor SLAs explicit and auditable.

| Vendor   | Datasets      | Ingest mode  | SLA        | Backup      | Notes       |
| -------- | ------------- | ------------ | ---------- | ----------- | ----------- |
| vendor_a | tick/snapshot | private feed | P99 \<= 2s | vendor_b    | dual-source |
| vendor_c | fundamentals  | FTP          | T+1        | local cache | batch       |
| vendor_d | news          | API          | \<= 30m    | local cache | dedupe      |

Notes:

- L1 hot path must have dual sources or a switchable backup.
- Vendor incidents are recorded in `vendor_incident_log`.

______________________________________________________________________

## Cross-Region and Data Sovereignty (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](#other-focus-areas---reliability-and-integration)

> **Goal**: Meet data sovereignty and HA needs without violating compliance.

| Scenario        | Pattern                            | Evidence                                         |
| --------------- | ---------------------------------- | ------------------------------------------------ |
| Low-latency     | cross-region subscribe (read-only) | `replication.log`                                |
| Historical sync | batch export/import                | `export_event`                                   |
| Restricted data | masked views only                  | `governance.classification`, `governance.region` |

Notes:

- `governance.classification` + `governance.region` tags drive allowed sync.
- Failover promotion must be approved and audited.

______________________________________________________________________

## Chaos Drills and Fault Injection (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](#other-focus-areas---reliability-and-integration)

> **Goal**: Validate RTO/RPO and alerting under controlled failures.

| Drill              | Fault             | Expected            | Evidence     |
| ------------------ | ----------------- | ------------------- | ------------ |
| Source outage      | stop primary feed | failover within SLA | drill report |
| Storage loss       | snapshot restore  | restore \<= RTO     | restore log  |
| Orchestrator stall | pause scheduler   | backlog alert       | incident log |

Notes:

- Run quarterly for gold-tier datasets.
- Record `drill_id`, `release.version`, and `ownership.team`.

______________________________________________________________________

## Orchestrator Implementation Checklist

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](#other-focus-areas---reliability-and-integration)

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

______________________________________________________________________

## Orchestrator Differences - Quick

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](#other-focus-areas---reliability-and-integration)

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

______________________________________________________________________

## Multi-Cloud and Multi-Env Migration

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](#other-focus-areas---reliability-and-integration)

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

______________________________________________________________________

## Migration Runbook Flow - Cutover/Rollback

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](#other-focus-areas---reliability-and-integration)

> **Goal**: Make cutover reversible with explicit gates.

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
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

______________________________________________________________________

## Dev/Test/Prod Promotion Gates

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](#other-focus-areas---reliability-and-integration)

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
- Impact report uses Impact Analysis Report Template template and must be stored in the audit sink.

______________________________________________________________________

## Release Event Stream - Publish and Rollback

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](#other-focus-areas---reliability-and-integration)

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
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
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

______________________________________________________________________

## Data Map Operations - Refresh, Gap Detection, Ownership Sync

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](#other-focus-areas---reliability-and-integration)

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

______________________________________________________________________

## Data Map Backfill and Rebuild (Minimal)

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

______________________________________________________________________

## Other Focus Areas - Reliability and Integration
