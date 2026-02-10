# 12 Ops Tooling

## 12.1 Operations Script Templates

### Subscription rebuild

- Stop old subscriptions.
- Rebuild and resume from offset.
- Confirm backlog reduction.

### Backfill drill

- Run historical replay.
- Generate patch tables.
- Reconcile and publish fixes.

## 12.2 Data Domain Dictionary (Example)

| Domain | Table | Key fields | Quality rules |
| --- | --- | --- | --- |
| md | tick | ts, sym, price | ts not null, price >= 0 |
| trade | trade | ts, sym, qty | qty > 0 |
| risk | risk_metrics | date, var | var not null |

## 12.3 Automated Regression Scenarios

- Full query comparisons after compatibility upgrades.
- Batch/stream parity checks.
- SLA regression tests.

## 12.4 Interface Contract Examples (REST/JDBC/Stream)

### REST query (example)

```json
{
  "query": "select * from md_clean_tick_v where sym in ['A','B'] and date>=2025.01.01",
  "timeout_ms": 3000,
  "limit": 100000
}
```

### JDBC query constraints

- Read-only accounts and views.
- Forced timeouts and row limits.

### Stream subscription contract

- Topics: `tick`, `bar`, `factor`.
- Schema: `ts`, `sym`, `payload`.
- Incremental push only; no full scans.

## 12.5 Monitoring Dashboard Layout

- Ingest: throughput, error rate, latency.
- Stream: end-to-end lag, backlog, subscription success.
- Query: P50/P95/P99, slow query ratio.
- Storage: partition sizes, DFS replica status.
- System: CPU/RAM/disk IO/network.

## 12.6 Capacity Estimation Formula (Simple)

- Storage = daily rows * row size * retention days * replicas.
- Hot memory = hot partition size * access ratio.
- Compute = peak QPS * average cost / concurrency target.

## 12.7 Partition and Index Tuning

- Core tables include `date` and `sym` partition keys.
- Hash bucket count scales with data nodes.
- For TSDB, tune `sortKey` for query patterns.

## 12.8 Resource Governance

- L1 hot path uses fixed pools; isolate streaming and batch.
- Research queries use quotas and throttling.
- Storage cost is driven by tier + retention and requires approval for overages.
- Reserve 10-15% capacity for replay and backfill.
- Budget controls tie to `ownership.team`.

## 12.9 Release Mechanism

- Version control for research code.
- Canary release after replay validation.
- Keep rollback windows after production cutover.

## 12.10 Multi-Cluster Collaboration (Optional)

- Cross-cluster subscriptions for DR and multi-region distribution.
- Single write source for critical data to avoid conflicts.
