# 05 Implementation Core: Observability and Alerting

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
