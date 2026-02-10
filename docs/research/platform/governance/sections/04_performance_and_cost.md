# 04 Performance and Cost

## 4.1 Serving Performance and Query Acceleration

Goal: pull hot queries out of analytical paths and stabilize P95/P99.

- Pre-aggregate: minute/daily tables as serving base.
- Hot cache: memory tables or local compute caches.
- Template queries with fixed `date+sym` filters and field pruning.
- Separate wide tables for offline analytics and narrow tables for realtime.

Validation metrics:

- P95 latency, cache hit rate, hot partition ratio.

## 4.2 Large-Scale Replay and Backtest Acceleration

Goal: run replays without impacting hot paths.

- Shard by `date`/`sym` with batch pool isolation.
- Use replay to drive streaming engines for batch/stream parity.
- Track `run_id` and `checkpoint` to support resume.
- Feed outputs into quality and PIT reconciliation.

## 4.3 Cost Attribution and Usage Metrics

Goal: make cost and value measurable.

Key fields:

- `ownership.team`, `cost.center`, `dataset.tier`.
- Usage metrics: `query_count`, `bytes_read`, `cpu_seconds`.

Simple cost formula:

- `cost = storage_gb * unit_price + cpu_seconds * unit_price + bytes_read * unit_price`.

Use cases:

- Detect high-cost/low-value datasets and trigger downgrade or archive.
- Provide evidence for capacity and budget planning.

## 4.4 Capability Maturity Model

- L0: data available (ingest only).
- L1: structural standardization (schema/partition).
- L2: SLA control (latency/quality observable).
- L3: data productization (contracts/version/services).
- L4: automated governance (health + cost loops).

Triggers:

- L1 -> L2: hot path SLA met and replayable.
- L2 -> L3: contracts and gates enforced.
- L3 -> L4: quality/cost/lineage unified in governance dashboards.

## 4.5 Multi-Asset Partition and Field Differences

| Asset | Field extensions | Partitioning | PIT/semantics |
| --- | --- | --- | --- |
| Equity | sym, adj_factor, suspend_flag | date+sym | adjustments replayable |
| Futures | inst_id, expiry, roll_tag | date+inst_id | roll rules fixed |
| Options | opt_id, strike, call_put, expiry | date+opt_id | strike/expiry consistent |
| FX | ccy_pair, venue, quote_type | date+ccy_pair | 24x5 sessions via calendar |
| Index | index_id, member_set, weight | date+index_id | constituent changes traceable |

Notes:

- Trading dates and timezones must follow `calendar`.
- Asset classes must share consistent symbol standards.

## 4.6 Multi-Tenant Billing and Capacity Forecasting

Billing fields:

- `tenant_id`, `cost_center`, `workload_type`, `dataset.tier`.

Allocation formulas:

- `compute_cost = cpu_core_hours * price_cpu + mem_gb_hours * price_mem`.
- `storage_cost = hot_gb_month * price_hot + cold_gb_month * price_cold`.
- `network_cost = egress_gb * price_egress`.

Capacity estimation:

- `daily_ingest_gb = rows_per_day * avg_row_bytes / 1e9`.
- `storage_gb = daily_ingest_gb * retention_days * replica_factor / compression_ratio`.
- `peak_write_mb_s = peak_rows_s * avg_row_bytes / 1e6`.

Notes:

- L1 hot path billed independently to avoid research contention.
- Forecasts include 20-30% peak headroom.

## 4.7 Data Product Release Acceptance Checklist

Gates:

- L1 tick/snapshot/minute P99 meets the baseline in 6.7 with required trading-hour coverage.
- Quality gate passes (see 2.3).
- PIT gaps = 0.
- Data map/lineage/audit complete; access roles validated.
- Rollback and degradation drills completed.

Deliverables:

- `sla_metrics.csv`, `quality_report.json`, `lineage_snapshot.json`.
- `release_notes.md`, `runbook.md`, `diff_report.md`.

Notes:

- Failed acceptance blocks release and sends data to quarantine.
- Service-layer rate limits and quotas must be configured before go-live.
- Use this deliverables list as the evidence pack template for related sections.

## 4.8 Data Map Health Score and Alert Routing

| Status | Score | Example trigger | Response |
| --- | --- | --- | --- |
| green | >= 90 | all SLA met | routine check |
| yellow | 75-89 | P99 near threshold | confirm in 30 min |
| red | < 75 | SLA breach/quality fail | stabilize in 5 min |

Alert event (JSON):

```json
{
  "event_type": "health_alert",
  "dataset_id": "ds://market/minute_rt",
  "score": 72,
  "status": "red",
  "signals": {"e2e_latency_ms_p99": 6200, "quality_pass": false},
  "runbook_id": "rbk_l1_hotpath_001",
  "owner": "data-platform",
  "ts": "2026-02-10T12:00:00Z"
}
```

Notes:

- Alert rules must align with runbook thresholds.
- `status` drives routing only; runbooks define actions.
- Thresholds align with SLA baselines in 6.7.
