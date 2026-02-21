# 02 POC and Strategy: Validation Checklist

- **Last Updated**: 2026-02-20

______________________________________________________________________

## DDB-02.01 POC Validation Checklist

- Ingest throughput: multi-TB tick/bar import rate + compression ratio.
- Query patterns: `aj`/window joins, multi-table joins, window aggregates.
- Real-time latency: end-to-end latency and subscription throughput.
- Mixed workload: research queries + streaming + backfill concurrency.
- Failure recovery: Raft HA failover and recovery time.
- API and plugin integration: Python or Java write and subscription consistency plus plugin install and load validation.
- Acceptance thresholds: DDB-07.05 in `docs/research/vendors/dolphindb/sections/07_poc_acceptance_metrics.md`; evidence pack template: DDB-09.01 in `docs/research/vendors/dolphindb/sections/09_evidence_pack.md`.

### DDB-02.01.01 L1 SLA gates

- Acceptance thresholds per DDB-07.05 in `docs/research/vendors/dolphindb/sections/07_poc_acceptance_metrics.md` for L1 end-to-end latency.
- Validate backpressure and watermarks for throughput and latency stability.
- Validate patch/backfill behavior on read-side consistency.
- Validate isolation under concurrent research queries.
