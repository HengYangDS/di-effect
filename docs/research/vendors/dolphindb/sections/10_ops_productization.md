# 10 Ops Productization

## 10.1 Naming and Metadata Standards

### Dataset naming

- `{domain}_{zone}_{granularity}`: `md_raw_tick`, `md_clean_bar`, `factor_feature_daily`.
- Consistent domain prefixes: `md`, `trade`, `risk`, `nav`.

### Field naming

- Time fields: `ts` (event time) + `date` (partition).
- Symbol fields: `sym`.
- Account fields: `account`.

### Metadata registration

- owner, schema_version, refresh_sla, quality_level.
- All changes recorded in metadata and audit logs.

### Minimal metadata for onboarding

- `dataset.id`, `catalog.owner`, `catalog.tier`.
- `schema.name`, `schema.version`.
- `governance.classification`, `ownership.team`.
- `obs.freshness_sla_s` (L1/L2).
- `lifecycle.retention_days`, `lifecycle.archive_uri`.
- `lineage.emit` and `inputs/outputs` (traceability).

## 10.2 Multi-Tenant and Resource Isolation

- Separate research and production compute pools.
- Isolate batch jobs from streaming to protect P99.
- Control high-risk queries via queues or throttling.
- Logical isolation: `tenant_id` + row-level filters + masked views.
- Physical isolation for critical tenants (dedicated DB/table).
- Hybrid strategy: Gold uses physical isolation; Silver/Bronze logical.

Notes:

- Permissions and masking triggered by `governance.classification`.
- `ownership.team` binds operational responsibility.

## 10.3 Release and Change Management

- Verify compatibility levels and change lists pre-upgrade.
- Regression-test critical scripts.
- Use canary releases for production upgrades.

### Production change gate template

| Gate | Minimum requirement | Audit fields |
| --- | --- | --- |
| Change request | impact analysis, replay window | `release.version`, `ownership.team` |
| Canary | 10% traffic or 1-2 trading days | `canary.percent`, `canary.window` |
| Gate | `quality.pass` and SLA compliance | `obs.freshness_sla_s`, `quality.profile` |
| Rollback | trigger conditions and target | `rollback.trigger`, `rollback.target` |

Notes:

- High-impact changes include lineage diff and impact scope.
- Gate rules align with runbook to avoid double standards.

## 10.4 Data Productization and Service Layer

- Separate feature tables from serving tables.
- Downstream access reads serving views or materialized tables.
- Data products carry quality and SLA metrics.

### L1/L2/L3 release flow

- L1 (Hot): publish v0 minute_base + patch; low latency first, health and SLA snapshots visible.
- L2 (Warm): enrich within 1-5 minutes, aligned with governance baselines (see platform governance 6.7).
- L3 (Cold/PIT): T+0/T+1 archive with PIT consistency and replay evidence.

## 10.5 Research-to-Production Delivery Flow

1. Factor development with batch validation.
2. Replay validation for batch/stream parity.
3. Streaming rollout via Reactive State Engine.
4. Production monitoring for SLA and quality.

## 10.6 SLI/SLO Templates

- SLI: P99 stream latency, P95 query latency, ingest throughput.
- SLO: L1 P99 per 7.5; L2/L3 per governance baselines (6.7).
- SLA: availability and traceability per SLA contracts and baselines.

### Dataset tier and SLA matrix

| Tier | Use case | L1 E2E P99 | L2 availability | L3 archive | Notes |
| --- | --- | --- | --- | --- | --- |
| Gold | trading/risk | L1 baseline (see 7.5) | L2 baseline (see governance 6.7) | T+0/T+1 | critical |
| Silver | research/mining | relaxed vs L1 baseline | relaxed vs governance 6.7 | T+1 | tolerable delay |
| Bronze | experiments | best-effort | best-effort | T+2 | low priority |

Notes:

- SLA defaults to `catalog.tier` and can be overridden per dataset.
- L1 acceptance targets anchor in 7.5; L2/L3 baselines anchor in governance 6.7.
- Overrides require audit and rollback plans.

## 10.7 Operations Runbook (High-Frequency Actions)

### Daily health checks

- Subscription lag and backlog trend.
- Write stability and error rate.
- Critical view readability and consistency.

### Subscription incident handling

- Identify upstream vs network issues.
- Rebuild subscriptions from last offset.
- Route late data into patch paths.

### Backfill workflow

- Confirm window and data domain.
- Replay history and recompute.
- Reconcile and publish fixes.

### L1 hot path degradation (short list)

| Trigger | Signal | Degrade action | Recovery |
| --- | --- | --- | --- |
| E2E P99 > SLO threshold (see 10.6) | `e2e_latency_ms` | drop heavy metrics, keep OHLCV | 3 windows stable |
| publish_delay > SLO threshold (see 10.6) | `publish_delay_ms` | raise watermark or shorten window | backlog cleared |
| patch backlog spike | `patch_backlog_rows` | bulk patch replay | backlog low |
| subscription errors | `sub_error_rate` | restart subscription or failover | subscription stable |
| write failures | `write_error_rate` | switch hot standby | writes stable |

Notes:

- Record degradation actions with start/end times.
- Trigger backfill and consistency checks after recovery.

## 10.8 Data Ingest and Standardization

### Unified event fields

- `event_time`: time of the source event.
- `ingest_time`: time of ingestion.
- `source_id`: source identifier.
- `seq`: idempotent sequence.

### Ingest patterns

- Batch: file/object storage -> `loadTextEx` -> Raw Zone.
- Streaming: stream table -> engines -> Clean/Feature Zones.
- CDC: change stream -> PKEY current state -> OLAP snapshots.

## 10.9 Schema Evolution and Regression

- Prefer additive fields to avoid breaking changes.
- Critical fields require dual-write and comparison.
- Maintain equivalent views across versions for smooth migration.
- Version `schema.name` and `schema.version` with backward compatibility.
- Non-backward changes require replay windows and rollback paths.
- Use PIT/patch mechanisms to avoid rewriting hot tables.
