# 05 Implementation Core

## 5.1 Execution Checklist

### Design

- Confirm target version and license scope.
- Freeze domain modeling and partition strategy.
- Define SLO/SLA thresholds anchored to 7.5 (L1) and governance 6.7 (L2/L3).

### Delivery

- Cluster deployment and node sizing.
- Ingest and cleaning pipelines.
- Streaming engines and batch scheduling.

### Production readiness

- Monitoring and alerting.
- Backup and restore drills.
- Upgrade and rollback rehearsals.

## 5.2 Reference Implementation Blueprint

### Cluster layers

- Control plane: controller HA with agent daemons.
- Data plane: data nodes for DFS partitions and recompute.
- Compute plane: compute nodes for high concurrency and streaming.
- Job plane: batch worker pool for long-running tasks.

### Typical pipeline

- Ingest: external sources -> plugins/APIs -> Raw Zone.
- Clean: schema normalization -> Clean Zone.
- Feature: batch backfill + streaming -> Feature Zone.
- Serving: API/subscription -> strategy and risk consumers.

### Real-time and batch alignment

- Real-time chain for signals and monitoring.
- Offline chain for backtests and verification.
- Replay aligns batch and streaming logic to reduce dual code paths.

## 5.3 Observability and Alerting (Minimum Viable)

### System metrics

- CPU, RAM, disk IO, network.
- DFS chunk replication and node availability.

### Streaming metrics

- End-to-end lag.
- Backlog size.
- Subscription success rate and disconnects.

### Query metrics

- P50/P95/P99 latency.
- Concurrency and queue depth.
- Slow query and full-scan ratios.

### Alert guidance

- Stream lag over threshold.
- Replica count below target.
- Critical task failures or excessive retries.

### Metric naming alignment

| Metric | Meaning | Notes |
| --- | --- | --- |
| `hot.e2e_latency_ms` | Hot path P99 latency | L1 key metric |
| `hot.minute_publish_delay_ms` | Minute publish delay | L1 key metric |
| `patch.backlog_rows` | Patch backlog size | Tied to runbook thresholds |
| `data.freshness.s` | Data freshness | Align with SLA |
| `quality.pass` | Quality gate status | Fail blocks publish |
| `pit.gap.count` | PIT gap count | Must be zero |

Notes:

- Metrics are signals and should not be written as metadata keys.
- Keep thresholds consistent with runbook definitions.

### L1 health score mapping

| Signal | DolphinDB source | Data map field | Target (ref) | Notes |
| --- | --- | --- | --- | --- |
| E2E P99 | stream tables/subscriptions | `hot_e2e_latency_p99_ms` | 7.5 (L1 P99) | event_time -> publish |
| Publish delay P99 | minute_base/minute_rt | `minute_publish_delay_p99_ms` | 7.5 (publish delay) | minute_end -> publish |
| Patch backlog | minute_patch | `patch_backlog_rows` | 7.5 (patch backlog) | aligned with runbook |
| Watermark lag | stream engine watermark | `watermark_lag_ms` | 7.5 (watermark lag) | short buffering only |
| quality.pass | custom checks | `quality_pass` | 7.5 (quality.pass) | fail forces red |
| lineage coverage | external lineage | `lineage_coverage_pct` | 7.5 (lineage coverage) | gold default |

Notes:

- `health_score` and `health_status` are derived by runbook rules.
- Health fields write to data map snapshots, not policy metadata keys.

## 5.4 Test and Validation Matrix

- Data quality: schema, type, nullability, and key checks.
- Performance: ingest throughput, query latency, streaming throughput.
- Consistency: batch/stream parity, replay alignment, idempotent subscriptions.

## 5.5 Risk Register and Mitigations

### Technical risks

- Poor partitioning leads to query degradation.
- Mixed batch and streaming contend for resources.
- Compatibility upgrades introduce semantic drift.

### Operational risks

- License constraints block required features.
- Plugin/SDK versions drift.
- Single configuration changes trigger instability.

### Mitigations

- Partition reviews with baseline benchmarks.
- Batch/stream isolation and quota enforcement.
- Pre-upgrade regression and staged rollout.

## 5.6 Migration and Cutover Strategy

### Dual-write phase

- Dual-write to legacy and DolphinDB.
- Consistency reconciliation.

### Gradual cutover

- Switch lower-risk workloads first.
- Cut core paths after stability.

### Rollback strategy

- Roll back within compatibility constraints.
- Use replay to repair data if needed.
