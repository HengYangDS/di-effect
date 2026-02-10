# 09 Ops Foundation

## 9.1 POC Evidence Pack Template

### Evidence checklist

- `sla_metrics.csv`: L1/L2/L3 latency and throughput metrics.
- `health_snapshot.json`: data map health snapshot (health fields included).
- `quality_report.json`: quality gate results and drift metrics.
- `backfill_report.json`: backfill windows and reconciliation results.
- `lineage_snapshot.json`: lineage output snapshot.
- `audit_report.json`: access and change audit coverage.
- `ops_drill.md`: HA failover and incident drill records.

### Evidence pack summary (JSON)

```json
{
  "run_id": "poc_2026_02_10",
  "window": "2026-02-01/2026-02-10",
  "datasets": ["ds://market/minute_rt", "ds://market/minute_pit"],
  "sla": {
    "p99_e2e_s": 4.8,
    "p99_publish_delay_s": 4.6,
    "patch_backlog_rows": 80000
  },
  "quality": {
    "gate_pass": true,
    "rule_fail_count": 0,
    "lineage_coverage": 0.96
  },
  "consistency": {
    "pit_diff_pct": 0.3,
    "replay_idempotent": true
  },
  "audit": {
    "event_coverage": 1.0,
    "exceptions": 0
  },
  "reliability": {
    "availability_pct": 99.92,
    "rto_s": 45
  },
  "notes": ["pass", "ready for pilot"]
}
```

## 9.2 Subscription and Fault Tolerance

### Subscription strategy

- Use explicit `actionName` for repeatable subscriptions and recovery.
- Prefer batch mode (`msgAsTable=true`) to reduce callback overhead.
- Decouple subscription handlers from storage writes to avoid blocking.

### Idempotency and dedup

- Use `seq`/`trade_id`/`order_id` as idempotent keys.
- Dedup or upsert before writing in critical paths.

### Recovery

- Persist last processed `ts/seq` and replay from the offset on restart.
- Route delayed or out-of-order data into patch paths.

### Monitoring

- Use `getStreamingStat` for backlog and throughput.
- Alert on lag thresholds to prevent backlog runaway.

## 9.3 Patch and Backfill

- Real-time outputs feed L1; delayed or out-of-order records go to patch tables.
- Merge patch tables with base tables via a view for downstream use.
- Replay historical windows to recompute metrics and factors.
- Ensure replay aligns with streaming logic for consistency.

## 9.4 PIT/CDC Template

### PIT table design

- Define `as_of_date`/`snapshot_date` partition columns.
- Record version, change time, and source system.

### CDC and state tables

- Use PKEY for current state.
- Snapshot to OLAP for historical views.

### As-of query example

```sql
asof_ts = timestamp("2026.02.10 09:35:00")
select * from minute_pit
where asof_ts >= valid_from and asof_ts < valid_to
```

Notes:

- `valid_from/valid_to` are produced by PIT/CDC pipelines.
- When patches exist, prefer PIT views over base tables.

## 9.5 Key Query Optimization

- Always include partition keys (e.g., `date`, `sym`) to enable pruning.
- Use `aj` for trade/quote alignment.
- Use moving window functions for rolling metrics.

## 9.6 Performance and Reliability Tuning (Short List)

- Partition design follows access patterns; avoid over-fragmentation.
- Isolate critical real-time pipelines from batch jobs.
- Use compute nodes for high concurrency and streaming.
- Track stream lag, backlog, and resource headroom.
