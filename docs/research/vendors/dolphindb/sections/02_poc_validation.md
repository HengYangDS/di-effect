# 02 POC and Strategy: Validation Checklist

## DDB-02.01 POC Validation Checklist

- Ingest throughput: multi-TB tick/bar import rate + compression ratio.
- Query patterns: `aj`/window joins, multi-table joins, window aggregates.
- Real-time latency: end-to-end latency and subscription throughput.
- Mixed workload: research queries + streaming + backfill concurrency.
- Failure recovery: Raft HA failover and recovery time.
- Python/Java APIs: write and subscription consistency.
- Use DDB-07.05 (`docs/research/vendors/dolphindb/sections/07_poc_acceptance_metrics.md`) for acceptance thresholds and DDB-09.01 (`docs/research/vendors/dolphindb/sections/09_evidence_pack.md`) for the evidence pack.

### DDB-02.01.01 L1 SLA gates

- Use acceptance thresholds in DDB-07.05 (`docs/research/vendors/dolphindb/sections/07_poc_acceptance_metrics.md`) for L1 end-to-end latency.
- Validate backpressure and watermarks for throughput and latency stability.
- Validate patch/backfill behavior on read-side consistency.
- Validate isolation under concurrent research queries.
