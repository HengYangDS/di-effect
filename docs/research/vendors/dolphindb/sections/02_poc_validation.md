# 02 POC and Strategy: Validation Checklist

## 2.1 POC Validation Checklist

- Ingest throughput: multi-TB tick/bar import rate + compression ratio.
- Query patterns: `aj`/window joins, multi-table joins, window aggregates.
- Real-time latency: end-to-end latency and subscription throughput.
- Mixed workload: research queries + streaming + backfill concurrency.
- Failure recovery: Raft HA failover and recovery time.
- Python/Java APIs: write and subscription consistency.
- Use 7.5 for acceptance thresholds and 9.1 for the evidence pack.

### 2.1.1 L1 SLA gates

- Use acceptance thresholds in 7.5 for L1 end-to-end latency.
- Validate backpressure and watermarks for throughput and latency stability.
- Validate patch/backfill behavior on read-side consistency.
- Validate isolation under concurrent research queries.
